"""Message drafts of a reassigned, rescheduled or cancelled job and their sending.

Specs 004 and 005, P-021, P-025.
"""

import datetime as dt

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased

from app.config import OFFICE_AREA
from app.domain.assignment import JobErrorCode
from app.domain.enums import JobStatus, RecipientType
from app.domain.events import AuditAction
from app.domain.messages import (
    cancelled_customer_message,
    cleaner_message,
    customer_message,
    rescheduled_customer_message,
)
from app.models import Cleaner, Customer, Job, Notification
from app.notifications.sender import NotificationSender, OutgoingMessage
from app.services.assignment import _job_not_found, _visit_info
from app.services.audit import add_event
from app.services.errors import JobError
from app.services.schedule import _job_views
from app.services.views import JobMessagesView, MessageDraft, NotificationView, SentMessages

# Statuses whose job has messages to send (spec 004 AC-17, spec 005 AC-24, M-2).
_MESSAGE_STATUSES = (JobStatus.REASSIGNED, JobStatus.RESCHEDULED, JobStatus.CANCELLED_COMPANY)


def _job_with_messages(session: Session, job_id: int) -> Job:
    job = session.get(Job, job_id)
    if job is None:
        raise _job_not_found()
    if job.status not in _MESSAGE_STATUSES or job.assigned_cleaner_id is None:
        raise JobError(JobErrorCode.JOB_HAS_NO_MESSAGES, "Keikalla ei ole lähetettäviä viestejä.")
    return job


def _drafts(session: Session, job: Job) -> tuple[MessageDraft, ...]:
    """Customer first, then the cleaner if they get a message, from the job's current data.

    Reassigned: customer and substitute (spec 004 AC-16). Rescheduled: customer, and the
    cleaner only when they are not the regular one (spec 005 AC-21). Cancelled: customer only
    (AC-22).
    """
    customer = session.get(Customer, job.customer_id)
    cleaner = session.get(Cleaner, job.assigned_cleaner_id)
    assert customer is not None and cleaner is not None  # foreign keys, checked status
    visit = _visit_info(job, customer)
    is_regular = cleaner.id == customer.regular_cleaner_id

    match job.status:
        case JobStatus.REASSIGNED:
            customer_text = customer_message(visit, cleaner.name)
            message_to_cleaner = True
        case JobStatus.RESCHEDULED:
            customer_text = rescheduled_customer_message(visit, cleaner.name, is_regular)
            message_to_cleaner = not is_regular
        case _:  # CANCELLED_COMPANY
            customer_text = cancelled_customer_message(visit)
            message_to_cleaner = False

    drafts = [
        MessageDraft(
            recipient_type=RecipientType.CUSTOMER,
            recipient_id=customer.id,
            recipient_name=customer.name,
            text=customer_text,
        )
    ]
    if message_to_cleaner:
        drafts.append(
            MessageDraft(
                recipient_type=RecipientType.CLEANER,
                recipient_id=cleaner.id,
                recipient_name=cleaner.name,
                text=cleaner_message(visit, office_area=OFFICE_AREA),
            )
        )
    return tuple(drafts)


def get_job_messages(session: Session, job_id: int) -> JobMessagesView:
    """Drafts of a reassigned, rescheduled or cancelled job (AC-16, AC-17). Never writes."""
    job = _job_with_messages(session, job_id)
    return JobMessagesView(
        job=_job_views(session, Job.id == job_id)[0],
        sent_at=job.messages_sent_at,
        messages=_drafts(session, job),
    )


def send_job_messages(
    session: Session, job_id: int, sender: NotificationSender, *, now: dt.datetime
) -> SentMessages:
    """Sends the drafts through the sender. All or nothing (AC-18, AC-19, E6)."""
    job = _job_with_messages(session, job_id)
    if job.messages_sent_at is not None:
        raise JobError(JobErrorCode.MESSAGES_ALREADY_SENT, "Keikan viestit on jo lähetetty.")

    drafts = _drafts(session, job)
    try:
        for draft in drafts:
            sender.send(
                OutgoingMessage(
                    job_id=job.id,
                    recipient_type=draft.recipient_type,
                    recipient_id=draft.recipient_id,
                    text=draft.text,
                ),
                now=now,
            )
        # The job's status does not change, so neither does its version.
        job.messages_sent_at = now
        add_event(
            session,
            AuditAction.MESSAGES_SENT,
            now=now,
            job_id=job.id,
            details={
                "customer_name": drafts[0].recipient_name,
                "recipients": [
                    {"type": d.recipient_type, "id": d.recipient_id, "name": d.recipient_name}
                    for d in drafts
                ],
            },
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    return SentMessages(sent_at=now, messages=drafts)


def list_notifications(session: Session) -> list[NotificationView]:
    """The message log, newest first; the id decides between equal times (AC-21)."""
    recipient_customer = aliased(Customer)
    recipient_cleaner = aliased(Cleaner)
    rows = session.execute(
        select(
            Notification,
            Customer.name,
            Job.date,
            Job.start_time,
            func.coalesce(recipient_customer.name, recipient_cleaner.name),
        )
        .join(Job, Notification.job_id == Job.id)
        .join(Customer, Job.customer_id == Customer.id)
        .outerjoin(
            recipient_customer,
            and_(
                Notification.recipient_type == RecipientType.CUSTOMER,
                Notification.recipient_id == recipient_customer.id,
            ),
        )
        .outerjoin(
            recipient_cleaner,
            and_(
                Notification.recipient_type == RecipientType.CLEANER,
                Notification.recipient_id == recipient_cleaner.id,
            ),
        )
        .order_by(Notification.created_at.desc(), Notification.id.desc())
    )
    return [
        NotificationView(
            id=notification.id,
            created_at=notification.created_at,
            channel=notification.channel,
            message=notification.message,
            job_id=notification.job_id,
            customer_name=customer_name,
            job_date=job_date,
            job_start_time=job_start_time,
            recipient_type=notification.recipient_type,
            recipient_id=notification.recipient_id,
            recipient_name=recipient_name,
        )
        for notification, customer_name, job_date, job_start_time, recipient_name in rows
    ]
