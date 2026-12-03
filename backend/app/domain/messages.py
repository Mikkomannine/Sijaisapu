"""Finnish message texts for the customer and the substitute (specs 004 and 005).

The texts are an assumption (oletus) locked by unit tests. The absence reason is never
mentioned (P-009). Lines are joined with "\\n".
"""

from dataclasses import dataclass
from datetime import date, time

from app.domain.enums import AccessType
from app.domain.texts import format_clock, format_date_fi, format_duration, format_time_fi


@dataclass(frozen=True)
class VisitInfo:
    """One job and its customer, as the service layer reads them."""

    customer_name: str
    street_address: str
    postal_code: str
    municipality: str
    area: str
    access_type: AccessType
    pets: str | None
    has_alarm: bool
    instructions: str
    date: date
    start_time: time
    duration_min: int
    original_start_time: time | None
    door_confirmed: bool
    original_date: date | None = None  # the date before the first move (spec 005, P-030)


_SIGNATURE = "Terveisin työnjohto"


def _end_sentence(name: str) -> str:
    """Names are like "Marko N.", so the sentence ends without a second period."""
    return name if name.endswith(".") else f"{name}."


def _date_and_time(day: date, start: time) -> str:
    return f"{format_date_fi(day)} klo {format_time_fi(start)}"


def customer_message(visit: VisitInfo, substitute_name: str) -> str:
    original = visit.original_start_time
    if original is not None and original != visit.start_time:
        # Names are like "Marko N.", so the sentence ends without a second period.
        sentence_end = "" if substitute_name.endswith(".") else "."
        substitute_line = (
            f"Sijaisena tulee {substitute_name}{sentence_end} Siivouksen alkamisaika muuttuu: "
            f"klo {format_time_fi(original)} → klo {format_time_fi(visit.start_time)}."
        )
    else:
        substitute_line = (
            f"Sijaisena tulee {substitute_name}, ja siivous alkaa suunnitellusti "
            f"klo {format_time_fi(visit.start_time)}."
        )
    return "\n".join(
        (
            f"Hei! Siivoojasi ei pääse siivoukseen {format_date_fi(visit.date)}.",
            substitute_line,
            _SIGNATURE,
        )
    )


def _access_text(visit: VisitInfo, office_area: str) -> str:
    match visit.access_type:
        case AccessType.CUSTOMER_OPENS:
            text = "Asiakas avaa oven."
            if visit.door_confirmed:
                text += (
                    " Asiakas on vahvistanut avaavansa oven "
                    f"klo {format_time_fi(visit.start_time)}."
                )
            return text
        case AccessType.KEY_OFFICE:
            return f"Avain toimistolla. Nouda avain toimistolta ({office_area}) ennen keikkaa."
        case AccessType.KEY_WITH_CLEANER:
            # The P3 block guarantees that the substitute holds the key.
            return "Avain on sinulla."
        case AccessType.KEYBOX:
            return "Avainboksi kohteessa."


def cleaner_message(visit: VisitInfo, *, office_area: str) -> str:
    start_min = visit.start_time.hour * 60 + visit.start_time.minute
    end_min = start_min + visit.duration_min
    lines = [
        f"Sijaiskeikka {format_date_fi(visit.date)} "
        f"klo {format_clock(start_min)}–{format_clock(end_min)} "
        f"({format_duration(visit.duration_min)})",
        f"Asiakas: {visit.customer_name}",
        f"Osoite: {visit.street_address}, {visit.postal_code} {visit.municipality}",
        f"Sisäänpääsy: {_access_text(visit, office_area)}",
    ]
    if visit.pets and visit.pets.strip():
        lines.append(f"Lemmikit: {visit.pets.strip()}")
    if visit.has_alarm:
        lines.append("Hälytys: kohteessa on hälytysjärjestelmä.")
    if visit.instructions.strip():
        lines.append(f"Ohjeet: {visit.instructions.strip()}")
    return "\n".join(lines)


def door_question_message(visit: VisitInfo, substitute_name: str, arrival: time) -> str:
    return "\n".join(
        (
            f"Hei! Siivoojasi ei pääse siivoukseen {format_date_fi(visit.date)} "
            f"klo {format_time_fi(visit.start_time)}.",
            f"Sijaisena voisi tulla {substitute_name}, joka ehtii perille "
            f"klo {format_time_fi(arrival)}.",
            "Voitko avata oven hänelle silloin? Vastaa tähän viestiin.",
            _SIGNATURE,
        )
    )


def rescheduled_customer_message(visit: VisitInfo, cleaner_name: str, is_regular: bool) -> str:
    """The job was moved to visit.date and visit.start_time (spec 005 AC-21)."""
    original = _date_and_time(
        visit.original_date or visit.date, visit.original_start_time or visit.start_time
    )
    who = "vakiosiivoojasi" if is_regular else "sijaisena"
    return "\n".join(
        (
            f"Hei! Siivoojasi ei pääse siivoukseen {original}.",
            f"Siivous siirtyy: {_date_and_time(visit.date, visit.start_time)}. "
            f"Siivouksen tekee {who} {_end_sentence(cleaner_name)}",
            "Jos uusi aika ei sovi, vastaa tähän viestiin.",
            _SIGNATURE,
        )
    )


def cancelled_customer_message(visit: VisitInfo) -> str:
    """The company cancelled the job; no charge (spec 005 AC-22)."""
    return "\n".join(
        (
            f"Hei! Joudumme perumaan siivouksesi {_date_and_time(visit.date, visit.start_time)}, "
            "koska siivoojasi ei pääse paikalle.",
            "Siivous perutaan yrityksen syystä, eikä peruutuksesta veloiteta.",
            "Pahoittelemme vaivaa.",
            _SIGNATURE,
        )
    )
