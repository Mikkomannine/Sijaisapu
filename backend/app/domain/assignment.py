"""Blockers of a substitute assignment and the job error codes (spec 004).

The rules come from the candidate result of spec 002; this module only checks the chosen
cleaner against it and builds the Finnish message for the supervisor.
"""

from dataclasses import dataclass
from enum import StrEnum

from app.domain.selection_models import Candidate, CandidateResult
from app.domain.texts import format_time_fi


class JobErrorCode(StrEnum):
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    JOB_NOT_ACTIONABLE = "JOB_NOT_ACTIONABLE"
    CLEANER_NOT_FOUND = "CLEANER_NOT_FOUND"
    CLEANER_INACTIVE = "CLEANER_INACTIVE"
    CLEANER_ALREADY_ASSIGNED = "CLEANER_ALREADY_ASSIGNED"
    CANDIDATE_NOT_AVAILABLE = "CANDIDATE_NOT_AVAILABLE"
    KEY_NOT_AVAILABLE = "KEY_NOT_AVAILABLE"
    DOOR_CONFIRMATION_REQUIRED = "DOOR_CONFIRMATION_REQUIRED"
    DOOR_CONFIRMATION_NOT_REQUIRED = "DOOR_CONFIRMATION_NOT_REQUIRED"
    JOB_HAS_NO_MESSAGES = "JOB_HAS_NO_MESSAGES"  # spec 005, M-2
    MESSAGES_ALREADY_SENT = "MESSAGES_ALREADY_SENT"
    RESCHEDULE_OPTION_NOT_AVAILABLE = "RESCHEDULE_OPTION_NOT_AVAILABLE"


@dataclass(frozen=True)
class RuleViolation:
    code: JobErrorCode
    message: str


def assignment_violation(
    result: CandidateResult,
    cleaner_id: int,
    cleaner_name: str,
    *,
    door_confirmed: bool,
    key_holder_name: str | None,
    door_threshold_min: int,
) -> tuple[Candidate | None, RuleViolation | None]:
    """The chosen cleaner's candidate and the first blocker, checked in a fixed order:
    excluded, not a candidate, key (P3, AC-11), door confirmation (P2, AC-9)."""
    exclusion = next((e for e in result.excluded if e.cleaner_id == cleaner_id), None)
    if exclusion is not None:
        reasons = "; ".join(reason.text for reason in exclusion.reasons)
        return None, RuleViolation(
            JobErrorCode.CANDIDATE_NOT_AVAILABLE,
            f"{cleaner_name} ei enää sovi keikalle: {reasons}.",
        )

    candidate = next((c for c in result.candidates if c.cleaner_id == cleaner_id), None)
    if candidate is None:
        return None, RuleViolation(
            JobErrorCode.CANDIDATE_NOT_AVAILABLE, f"{cleaner_name} ei ole keikan ehdokas."
        )

    if not candidate.key_available:
        holder = f"siivoojalla {key_holder_name}" if key_holder_name else "toisella siivoojalla"
        return candidate, RuleViolation(
            JobErrorCode.KEY_NOT_AVAILABLE,
            f"Avain on {holder}, joten {cleaner_name} ei pääse kohteeseen. "
            "Sijaista ei voi vahvistaa.",
        )

    if candidate.door_confirmation_required and not door_confirmed:
        return candidate, RuleViolation(
            JobErrorCode.DOOR_CONFIRMATION_REQUIRED,
            f"{cleaner_name} ehtii perille {candidate.lateness_min} min myöhässä "
            f"(klo {format_time_fi(candidate.start_time)}). "
            f"Kun myöhästyminen on yli {door_threshold_min} min, oven avaus on "
            "varmistettava asiakkaalta ennen vahvistusta.",
        )

    return candidate, None
