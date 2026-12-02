"""Finnish time and duration formats for reasons shown to the supervisor."""


def format_clock(minutes: int) -> str:
    """Minutes from midnight as "9.00" or "13.15"."""
    return f"{minutes // 60}.{minutes % 60:02d}"


def format_duration(minutes: int) -> str:
    """Minutes as "45 min", "8 h" or "2 h 30 min"."""
    hours, rest = divmod(minutes, 60)
    if hours == 0:
        return f"{rest} min"
    if rest == 0:
        return f"{hours} h"
    return f"{hours} h {rest} min"
