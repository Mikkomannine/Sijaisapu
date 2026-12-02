"""Finnish date, time and duration formats for texts shown to the supervisor."""

from datetime import date, time

# Fixed table so the output does not depend on the system locale.
_WEEKDAYS_FI = ("ma", "ti", "ke", "to", "pe", "la", "su")


def format_date_fi(d: date) -> str:
    """Date as "ti 8.12.2026"."""
    return f"{_WEEKDAYS_FI[d.weekday()]} {d.day}.{d.month}.{d.year}"


def format_date_range_fi(start: date, end: date | None) -> str:
    """Period as "ti 8.12.2026–ke 9.12.2026", one day if equal, "… alkaen" if open."""
    if end is None:
        return f"{format_date_fi(start)} alkaen"
    if end == start:
        return format_date_fi(start)
    return f"{format_date_fi(start)}–{format_date_fi(end)}"


def format_clock(minutes: int) -> str:
    """Minutes from midnight as "9.00" or "13.15"."""
    return f"{minutes // 60}.{minutes % 60:02d}"


def format_time_fi(value: time) -> str:
    """Time of day as "9.00" or "13.15"."""
    return format_clock(value.hour * 60 + value.minute)


def format_job_count_fi(n: int) -> str:
    """Job count as "1 keikka" or "4 keikkaa"."""
    return f"{n} keikka" if n == 1 else f"{n} keikkaa"


def format_duration(minutes: int) -> str:
    """Minutes as "45 min", "8 h" or "2 h 30 min"."""
    hours, rest = divmod(minutes, 60)
    if hours == 0:
        return f"{rest} min"
    if rest == 0:
        return f"{hours} h"
    return f"{hours} h {rest} min"
