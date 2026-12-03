"""Spec 004: assignment blockers and error codes (AC-6, AC-9, AC-11, unit)."""

from datetime import time

import pytest

from app.domain.assignment import JobErrorCode, RuleViolation, assignment_violation
from app.domain.selection_models import (
    Candidate,
    CandidateResult,
    Exclusion,
    ExclusionCode,
    ExclusionReason,
)
from app.domain.texts import format_time_fi

SARI_ID = 2
MARKO_ID = 3
VILLE_ID = 4
EXCLUDED_ID = 5
UNKNOWN_ID = 99
THRESHOLD = 30


def _candidate(
    cleaner_id: int,
    name: str,
    *,
    start_time: time = time(9, 0),
    lateness_min: int = 0,
    door_confirmation_required: bool = False,
    key_available: bool = True,
) -> Candidate:
    return Candidate(
        cleaner_id=cleaner_id,
        name=name,
        total=50.0,
        factors=(),
        start_time=start_time,
        lateness_min=lateness_min,
        travel_min=15,
        door_confirmation_required=door_confirmation_required,
        key_available=key_available,
    )


SARI = _candidate(SARI_ID, "Sari T.")
MARKO_LATE = _candidate(
    MARKO_ID,
    "Marko N.",
    start_time=time(13, 15),
    lateness_min=45,
    door_confirmation_required=True,
)
VILLE_NO_KEY = _candidate(VILLE_ID, "Ville E.", key_available=False)

RESULT = CandidateResult(
    job_id=1000,
    candidates=(SARI, MARKO_LATE, VILLE_NO_KEY),
    excluded=(
        Exclusion(
            cleaner_id=EXCLUDED_ID,
            name="Pekka L.",
            reasons=(
                ExclusionReason(ExclusionCode.ABSENT, "Poissa"),
                ExclusionReason(ExclusionCode.NEXT_JOB, "Ei ehdi seuraavalle keikalle klo 13.00"),
            ),
        ),
    ),
)


@pytest.mark.parametrize(
    (
        "cleaner_id",
        "cleaner_name",
        "door_confirmed",
        "key_holder_name",
        "expected_candidate",
        "expected_violation",
    ),
    [
        pytest.param(
            EXCLUDED_ID,
            "Pekka L.",
            True,
            None,
            None,
            RuleViolation(
                JobErrorCode.CANDIDATE_NOT_AVAILABLE,
                "Pekka L. ei enää sovi keikalle: Poissa; Ei ehdi seuraavalle keikalle klo 13.00.",
            ),
            id="excluded",
        ),
        pytest.param(
            UNKNOWN_ID,
            "Laura K.",
            True,
            None,
            None,
            RuleViolation(JobErrorCode.CANDIDATE_NOT_AVAILABLE, "Laura K. ei ole keikan ehdokas."),
            id="not_a_candidate",
        ),
        pytest.param(
            VILLE_ID,
            "Ville E.",
            True,
            "Laura K.",
            VILLE_NO_KEY,
            RuleViolation(
                JobErrorCode.KEY_NOT_AVAILABLE,
                "Avain on siivoojalla Laura K., joten Ville E. ei pääse kohteeseen. "
                "Sijaista ei voi vahvistaa.",
            ),
            id="key_holder_known",
        ),
        pytest.param(
            VILLE_ID,
            "Ville E.",
            False,
            None,
            VILLE_NO_KEY,
            RuleViolation(
                JobErrorCode.KEY_NOT_AVAILABLE,
                "Avain on toisella siivoojalla, joten Ville E. ei pääse kohteeseen. "
                "Sijaista ei voi vahvistaa.",
            ),
            id="key_holder_unknown",
        ),
        pytest.param(
            MARKO_ID,
            "Marko N.",
            False,
            None,
            MARKO_LATE,
            RuleViolation(
                JobErrorCode.DOOR_CONFIRMATION_REQUIRED,
                "Marko N. ehtii perille 45 min myöhässä (klo 13.15). "
                "Kun myöhästyminen on yli 30 min, oven avaus on varmistettava "
                "asiakkaalta ennen vahvistusta.",
            ),
            id="door_without_confirmation",
        ),
        pytest.param(
            MARKO_ID, "Marko N.", True, None, MARKO_LATE, None, id="door_with_confirmation"
        ),
        pytest.param(SARI_ID, "Sari T.", False, None, SARI, None, id="ok"),
    ],
)
def test_assignment_violation_order(
    cleaner_id: int,
    cleaner_name: str,
    door_confirmed: bool,
    key_holder_name: str | None,
    expected_candidate: Candidate | None,
    expected_violation: RuleViolation | None,
) -> None:
    candidate, violation = assignment_violation(
        RESULT,
        cleaner_id,
        cleaner_name,
        door_confirmed=door_confirmed,
        key_holder_name=key_holder_name,
        door_threshold_min=THRESHOLD,
    )

    assert candidate == expected_candidate
    assert violation == expected_violation


def test_assignment_violation_threshold_in_message() -> None:
    """The limit in the message comes from the argument, not a constant."""
    _, violation = assignment_violation(
        RESULT,
        MARKO_ID,
        "Marko N.",
        door_confirmed=False,
        key_holder_name=None,
        door_threshold_min=20,
    )

    assert violation is not None
    assert "yli 20 min" in violation.message


def test_job_error_codes() -> None:
    assert {code.value for code in JobErrorCode} == {
        "JOB_NOT_FOUND",
        "JOB_NOT_ACTIONABLE",
        "CLEANER_NOT_FOUND",
        "CLEANER_INACTIVE",
        "CLEANER_ALREADY_ASSIGNED",
        "CANDIDATE_NOT_AVAILABLE",
        "KEY_NOT_AVAILABLE",
        "DOOR_CONFIRMATION_REQUIRED",
        "DOOR_CONFIRMATION_NOT_REQUIRED",
        "JOB_HAS_NO_MESSAGES",
        "MESSAGES_ALREADY_SENT",
        "RESCHEDULE_OPTION_NOT_AVAILABLE",
    }


@pytest.mark.parametrize(
    ("value", "expected"),
    [(time(9, 0), "9.00"), (time(13, 15), "13.15"), (time(0, 5), "0.05")],
)
def test_format_time_fi(value: time, expected: str) -> None:
    assert format_time_fi(value) == expected


def test_every_error_code_has_http_status() -> None:
    from app.api.jobs import _STATUS_BY_CODE

    assert set(_STATUS_BY_CODE) == set(JobErrorCode)
    assert set(_STATUS_BY_CODE.values()) <= {404, 409, 422}
    assert _STATUS_BY_CODE[JobErrorCode.JOB_NOT_FOUND] == 404
