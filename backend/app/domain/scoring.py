"""Scoring of a suitable candidate with reasons (spec 002 AC-15-AC-19, AC-23, plan chapter 5.2).

Five factors in a fixed order; their maximums add up to 100. Points are rounded to two
decimals and never negative.
"""

from app.domain.enums import AccessType
from app.domain.feasibility import Insertion
from app.domain.rules import KeyAccess, SelectionConfig
from app.domain.selection_models import CleanerInfo, FactorKey, ScoreFactor, TargetJob
from app.domain.texts import format_clock, format_duration


def _points(value: float) -> float:
    return round(max(0.0, value), 2)


def _familiarity(visits: int, config: SelectionConfig) -> ScoreFactor:
    if visits == 0:
        reason = "Ei aiempia käyntejä kohteessa"
    elif visits == 1:
        reason = "Käynyt kohteessa kerran"
    else:
        reason = f"Käynyt kohteessa {visits} kertaa"
    return ScoreFactor(
        key=FactorKey.FAMILIARITY,
        label="Tuttu kohde",
        points=_points(min(config.familiarity_max, config.familiarity_points_per_visit * visits)),
        max_points=config.familiarity_max,
        reason=reason,
    )


def _travel(insertion: Insertion, config: SelectionConfig) -> ScoreFactor:
    return ScoreFactor(
        key=FactorKey.TRAVEL,
        label="Siirtymä",
        points=_points(config.travel_max - config.travel_points_per_min * insertion.travel_min),
        max_points=config.travel_max,
        reason=f"Siirtymä {insertion.travel_min} min",
    )


def _punctuality(insertion: Insertion, config: SelectionConfig) -> ScoreFactor:
    lateness = insertion.lateness_min
    if lateness == 0:
        reason = "Alkaa ajallaan"
    else:
        reason = f"Alkaa {lateness} min myöhässä (klo {format_clock(insertion.start_min)})"
    return ScoreFactor(
        key=FactorKey.PUNCTUALITY,
        label="Täsmällisyys",
        points=_points(config.punctuality_max - config.punctuality_points_per_min * lateness),
        max_points=config.punctuality_max,
        reason=reason,
    )


def _key(
    job: TargetJob, insertion: Insertion, key: KeyAccess, config: SelectionConfig
) -> ScoreFactor:
    if not key.available:
        points, reason = 0.0, "Avain ei saatavilla"
    elif key.office_pickup:
        extra = insertion.travel_min - insertion.direct_min
        points, reason = config.key_office_points, f"Avain: nouto toimistolta +{extra} min"
    elif job.site.access_type == AccessType.CUSTOMER_OPENS:
        points, reason = config.key_max, "Asiakas avaa oven"
    elif job.site.access_type == AccessType.KEYBOX:
        points, reason = config.key_max, "Avainboksi kohteessa"
    else:  # KEY_WITH_CLEANER and the candidate holds the key
        points, reason = config.key_max, "Avain on ehdokkaalla"
    return ScoreFactor(
        key=FactorKey.KEY,
        label="Avain",
        points=_points(points),
        max_points=config.key_max,
        reason=reason,
    )


def _workload(cleaner: CleanerInfo, insertion: Insertion, config: SelectionConfig) -> ScoreFactor:
    booked = insertion.booked_min
    if booked == 0:
        reason = "Ei muita keikkoja päivällä"
    else:
        reason = f"Päivällä jo {format_duration(booked)} keikkoja"
    return ScoreFactor(
        key=FactorKey.WORKLOAD,
        label="Kuormitus",
        points=_points(config.workload_max * (1 - booked / cleaner.max_work_minutes)),
        max_points=config.workload_max,
        reason=reason,
    )


def score_factors(
    job: TargetJob,
    cleaner: CleanerInfo,
    insertion: Insertion,
    visits: int,
    key: KeyAccess,
    config: SelectionConfig,
) -> tuple[ScoreFactor, ...]:
    """The five factors of a suitable candidate, always in the same order."""
    return (
        _familiarity(visits, config),
        _travel(insertion, config),
        _punctuality(insertion, config),
        _key(job, insertion, key, config),
        _workload(cleaner, insertion, config),
    )
