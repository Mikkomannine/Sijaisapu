"""Audit event actions and their Finnish descriptions (specs 004 and 005, P-026).

The description is built when the log is read, from the event details alone. Names are stored
in the details when the event happens, so no database lookups are needed.
"""

from collections.abc import Mapping, Sequence
from datetime import date, time
from enum import StrEnum
from typing import Any

from app.domain.enums import RecipientType
from app.domain.texts import (
    format_date_fi,
    format_date_range_fi,
    format_job_count_fi,
    format_time_fi,
)


class AuditAction(StrEnum):
    ABSENCE_RECORDED = "ABSENCE_RECORDED"
    JOB_ASSIGNED = "JOB_ASSIGNED"
    MESSAGES_SENT = "MESSAGES_SENT"
    DOOR_QUESTION_SENT = "DOOR_QUESTION_SENT"
    DEMO_RESET = "DEMO_RESET"
    JOB_RESCHEDULED = "JOB_RESCHEDULED"
    JOB_CANCELLED = "JOB_CANCELLED"


_RECIPIENT_ROLES_FI = {
    RecipientType.CUSTOMER: "asiakas",
    RecipientType.CLEANER: "sijainen",
}


def _join_fi(items: Sequence[str]) -> str:
    """Finnish list: "a", "a ja b" or "a, b ja c"."""
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} ja {items[-1]}"


def _absence(details: Mapping[str, Any]) -> str:
    end = details["end_date"]
    period = format_date_range_fi(
        date.fromisoformat(details["start_date"]),
        date.fromisoformat(end) if end is not None else None,
    )
    return (
        f"Poissaolo kirjattu: {details['cleaner_name']} {period}. "
        f"{format_job_count_fi(details['affected_count'])} työjonoon."
    )


def _assigned(details: Mapping[str, Any]) -> str:
    start = time.fromisoformat(details["start_time"])
    planned = time.fromisoformat(details["planned_start_time"])
    text = (
        f"{details['cleaner_name']} vahvistettu sijaiseksi: "
        f"{details['customer_name']} ({details['area']}) "
        f"{format_date_fi(date.fromisoformat(details['date']))} klo {format_time_fi(start)}."
    )
    if start != planned:
        text += f" Alkamisaika siirtyi (suunniteltu klo {format_time_fi(planned)})."
    if details.get("door_confirmed"):
        text += " Oven avaus varmistettu asiakkaalta."
    return text


def _messages(details: Mapping[str, Any]) -> str:
    recipients = [
        f"{r['name']} ({_RECIPIENT_ROLES_FI[RecipientType(r['type'])]})"
        for r in details["recipients"]
    ]
    return f"Viestit lähetetty: {_join_fi(recipients)}."


def _door_question(details: Mapping[str, Any]) -> str:
    return (
        f"Kysymys oven avauksesta lähetetty asiakkaalle {details['customer_name']} "
        f"(sijaisehdokas {details['cleaner_name']})."
    )


def _date_and_time(details: Mapping[str, Any], date_key: str, time_key: str) -> str:
    day = date.fromisoformat(details[date_key])
    start = time.fromisoformat(details[time_key])
    return f"{format_date_fi(day)} klo {format_time_fi(start)}"


def _rescheduled(details: Mapping[str, Any]) -> str:
    return (
        f"Siivous siirretty: {details['customer_name']} ({details['area']}) "
        f"{_date_and_time(details, 'previous_date', 'previous_start_time')} → "
        f"{_date_and_time(details, 'date', 'start_time')}, {details['cleaner_name']}"
    )


def _cancelled(details: Mapping[str, Any]) -> str:
    return (
        f"Siivous peruttu yrityksen syystä: {details['customer_name']} ({details['area']}) "
        f"{_date_and_time(details, 'date', 'start_time')}. Ei veloitusta."
    )


def describe_event(action: str, details: Mapping[str, Any]) -> str:
    """Finnish description; an unknown action returns its name so old rows do not break."""
    match action:
        case AuditAction.ABSENCE_RECORDED:
            return _absence(details)
        case AuditAction.JOB_ASSIGNED:
            return _assigned(details)
        case AuditAction.MESSAGES_SENT:
            return _messages(details)
        case AuditAction.DOOR_QUESTION_SENT:
            return _door_question(details)
        case AuditAction.DEMO_RESET:
            return "Demo nollattu alkutilaan."
        case AuditAction.JOB_RESCHEDULED:
            return _rescheduled(details)
        case AuditAction.JOB_CANCELLED:
            return _cancelled(details)
        case _:
            return action
