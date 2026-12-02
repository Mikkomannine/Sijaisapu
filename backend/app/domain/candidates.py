"""Substitute candidates for one job: exclusion, scoring and order (spec 002 AC-20, AC-21).

rank_candidates is pure: no clock, randomness, environment or side effects, so the same input
always gives the same result.
"""

from datetime import time

from app.domain.feasibility import candidate_day, exclusion_reasons, plan_insertion
from app.domain.rules import (
    DEFAULT_CONFIG,
    SelectionConfig,
    count_recent_visits,
    door_confirmation_required,
    is_absent_on,
    key_access,
)
from app.domain.scoring import score_factors
from app.domain.selection_models import (
    Candidate,
    CandidateResult,
    Exclusion,
    ExclusionCode,
    ExclusionReason,
    SelectionInput,
)
from app.domain.travel import TravelEstimator

ABSENT_REASON = ExclusionReason(ExclusionCode.ABSENT, "Poissa")


def _clock(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def rank_candidates(
    selection: SelectionInput,
    estimator: TravelEstimator,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> CandidateResult:
    job = selection.job
    candidates: list[Candidate] = []
    excluded: list[Exclusion] = []

    for cleaner in sorted(selection.cleaners, key=lambda c: c.id):
        # Inactive cleaners and the job's current cleaner are not listed at all (E3, E4).
        if not cleaner.active or cleaner.id == job.assigned_cleaner_id:
            continue

        # Absence is the only reason when it applies (AC-5).
        if any(
            period.cleaner_id == cleaner.id and is_absent_on(period, job.date)
            for period in selection.absences
        ):
            excluded.append(Exclusion(cleaner.id, cleaner.name, (ABSENT_REASON,)))
            continue

        day = candidate_day(selection.day_jobs, cleaner.id, job.id)
        insertion = plan_insertion(job, cleaner, day, selection.office, estimator, config)
        reasons = exclusion_reasons(job, cleaner, insertion, insertion.next, config)
        if reasons:
            excluded.append(Exclusion(cleaner.id, cleaner.name, reasons))
            continue

        visits = count_recent_visits(
            selection.past_visits, cleaner.id, job.date, config.familiarity_window_weeks
        )
        key = key_access(job.site, cleaner.id)
        factors = score_factors(job, cleaner, insertion, visits, key, config)
        candidates.append(
            Candidate(
                cleaner_id=cleaner.id,
                name=cleaner.name,
                total=round(sum(factor.points for factor in factors), 2),
                factors=factors,
                start_time=_clock(insertion.start_min),
                lateness_min=insertion.lateness_min,
                travel_min=insertion.travel_min,
                door_confirmation_required=door_confirmation_required(
                    job.site.access_type, insertion.lateness_min, config
                ),
                key_available=key.available,
            )
        )

    # Ties: smaller lateness, then shorter travel, then id (AC-20). Excluded stay in id order.
    candidates.sort(key=lambda c: (-c.total, c.lateness_min, c.travel_min, c.cleaner_id))
    return CandidateResult(job_id=job.id, candidates=tuple(candidates), excluded=tuple(excluded))
