"""Workday navigation for the day view (spec 003, AC-19)."""

from datetime import date, timedelta

_ONE_DAY = timedelta(days=1)


def _is_workday(d: date) -> bool:
    return d.weekday() < 5  # Mon-Fri


def adjacent_workdays(day: date, first: date, last: date) -> tuple[date | None, date | None]:
    """Nearest workdays before and after `day` within [first, last], or None at the edges.

    Works also when `day` is a weekend or outside the range.
    """
    previous = min(day - _ONE_DAY, last)
    while previous >= first and not _is_workday(previous):
        previous -= _ONE_DAY

    following = max(day + _ONE_DAY, first)
    while following <= last and not _is_workday(following):
        following += _ONE_DAY

    return (
        previous if previous >= first else None,
        following if following <= last else None,
    )
