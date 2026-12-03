"""Spec 004: Finnish descriptions of audit events (AC-23, unit)."""

from typing import Any

import pytest

from app.domain.events import AuditAction, describe_event
from app.domain.texts import format_job_count_fi

ASSIGNED_ON_TIME: dict[str, Any] = {
    "cleaner_id": 2,
    "cleaner_name": "Sari T.",
    "previous_cleaner_id": 1,
    "previous_cleaner_name": "Laura K.",
    "original_cleaner_id": 1,
    "customer_name": "Koti Saarela",
    "area": "Lauttasaari",
    "date": "2026-12-08",
    "planned_start_time": "09:00:00",
    "start_time": "09:00:00",
    "lateness_min": 0,
    "door_confirmed": False,
    "door_confirmed_at": None,
}

ASSIGNED_MOVED: dict[str, Any] = {
    **ASSIGNED_ON_TIME,
    "cleaner_id": 3,
    "cleaner_name": "Marko N.",
    "customer_name": "Koti Lehtimäki",
    "area": "Leppävaara",
    "planned_start_time": "12:30:00",
    "start_time": "13:15:00",
    "lateness_min": 45,
}

ASSIGNED_MOVED_CONFIRMED: dict[str, Any] = {
    **ASSIGNED_MOVED,
    "door_confirmed": True,
    "door_confirmed_at": "2026-12-02T05:42:10",
}

RECIPIENTS = [
    {"type": "CUSTOMER", "id": 10, "name": "Koti Saarela"},
    {"type": "CLEANER", "id": 2, "name": "Sari T."},
]


@pytest.mark.parametrize(
    ("action", "details", "expected"),
    [
        pytest.param(
            AuditAction.ABSENCE_RECORDED,
            {
                "cleaner_id": 1,
                "cleaner_name": "Laura K.",
                "start_date": "2026-12-08",
                "end_date": "2026-12-09",
                "affected_count": 4,
                "job_ids": [11, 12, 13, 14],
            },
            "Poissaolo kirjattu: Laura K. ti 8.12.2026–ke 9.12.2026. 4 keikkaa työjonoon.",
            id="absence",
        ),
        pytest.param(
            AuditAction.ABSENCE_RECORDED,
            {
                "cleaner_id": 1,
                "cleaner_name": "Laura K.",
                "start_date": "2026-12-08",
                "end_date": "2026-12-08",
                "affected_count": 1,
                "job_ids": [11],
            },
            "Poissaolo kirjattu: Laura K. ti 8.12.2026. 1 keikka työjonoon.",
            id="absence_one_day",
        ),
        pytest.param(
            AuditAction.JOB_ASSIGNED,
            ASSIGNED_ON_TIME,
            "Sari T. vahvistettu sijaiseksi: Koti Saarela (Lauttasaari) ti 8.12.2026 klo 9.00.",
            id="assigned_on_time",
        ),
        pytest.param(
            AuditAction.JOB_ASSIGNED,
            ASSIGNED_MOVED,
            "Marko N. vahvistettu sijaiseksi: Koti Lehtimäki (Leppävaara) ti 8.12.2026 "
            "klo 13.15. Alkamisaika siirtyi (suunniteltu klo 12.30).",
            id="assigned_moved",
        ),
        pytest.param(
            AuditAction.JOB_ASSIGNED,
            ASSIGNED_MOVED_CONFIRMED,
            "Marko N. vahvistettu sijaiseksi: Koti Lehtimäki (Leppävaara) ti 8.12.2026 "
            "klo 13.15. Alkamisaika siirtyi (suunniteltu klo 12.30). "
            "Oven avaus varmistettu asiakkaalta.",
            id="assigned_moved_door_confirmed",
        ),
        pytest.param(
            AuditAction.MESSAGES_SENT,
            {"customer_name": "Koti Saarela", "recipients": RECIPIENTS},
            "Viestit lähetetty: Koti Saarela (asiakas) ja Sari T. (sijainen).",
            id="messages",
        ),
        pytest.param(
            AuditAction.DOOR_QUESTION_SENT,
            {
                "cleaner_id": 3,
                "cleaner_name": "Marko N.",
                "customer_name": "Koti Lehtimäki",
                "recipients": [{"type": "CUSTOMER", "id": 11, "name": "Koti Lehtimäki"}],
            },
            "Kysymys oven avauksesta lähetetty asiakkaalle Koti Lehtimäki "
            "(sijaisehdokas Marko N.).",
            id="door_question",
        ),
        pytest.param(AuditAction.DEMO_RESET, {}, "Demo nollattu alkutilaan.", id="reset"),
        pytest.param(
            AuditAction.JOB_RESCHEDULED,
            {
                "customer_name": "Koti Nurminen",
                "area": "Rajamäki",
                "previous_date": "2026-12-09",
                "previous_start_time": "13:00:00",
                "date": "2026-12-10",
                "start_time": "14:00:00",
                "cleaner_id": 1,
                "cleaner_name": "Laura K.",
                "is_regular_cleaner": True,
                "previous_cleaner_id": 1,
                "previous_cleaner_name": "Laura K.",
                "original_cleaner_id": 1,
            },
            "Siivous siirretty: Koti Nurminen (Rajamäki) ke 9.12.2026 klo 13.00 "
            "→ to 10.12.2026 klo 14.00, Laura K.",
            id="rescheduled",
        ),
        pytest.param(
            AuditAction.JOB_CANCELLED,
            {
                "customer_name": "Koti Nurminen",
                "area": "Rajamäki",
                "date": "2026-12-09",
                "start_time": "13:00:00",
                "cleaner_id": 1,
                "cleaner_name": "Laura K.",
                "charged": False,
            },
            "Siivous peruttu yrityksen syystä: Koti Nurminen (Rajamäki) ke 9.12.2026 "
            "klo 13.00. Ei veloitusta.",
            id="cancelled",
        ),
        pytest.param("SOMETHING_NEW", {"x": 1}, "SOMETHING_NEW", id="unknown"),
    ],
)
def test_describe_event(action: str, details: dict[str, Any], expected: str) -> None:
    assert describe_event(action, details) == expected


def test_describe_event_many_recipients() -> None:
    recipients = [*RECIPIENTS, {"type": "CLEANER", "id": 3, "name": "Marko N."}]

    assert describe_event(
        AuditAction.MESSAGES_SENT, {"customer_name": "Koti Saarela", "recipients": recipients}
    ) == ("Viestit lähetetty: Koti Saarela (asiakas), Sari T. (sijainen) ja Marko N. (sijainen).")


def test_audit_actions() -> None:
    assert {a.value for a in AuditAction} == {
        "ABSENCE_RECORDED",
        "JOB_ASSIGNED",
        "MESSAGES_SENT",
        "DOOR_QUESTION_SENT",
        "DEMO_RESET",
        "JOB_RESCHEDULED",
        "JOB_CANCELLED",
    }


@pytest.mark.parametrize(
    ("n", "expected"),
    [(0, "0 keikkaa"), (1, "1 keikka"), (2, "2 keikkaa"), (4, "4 keikkaa")],
)
def test_format_job_count_fi(n: int, expected: str) -> None:
    assert format_job_count_fi(n) == expected
