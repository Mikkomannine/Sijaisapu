"""Spec 004: message texts for the customer and the substitute (AC-16, AC-20, unit).

The texts are an assumption (oletus) in the design; these tests lock them.
"""

from dataclasses import replace
from datetime import date, time

import pytest

from app.domain.enums import AccessType
from app.domain.messages import (
    VisitInfo,
    cancelled_customer_message,
    cleaner_message,
    customer_message,
    door_question_message,
    rescheduled_customer_message,
)

OFFICE_AREA = "Pitäjänmäki"

VISIT = VisitInfo(
    customer_name="Koti Saarela",
    street_address="Kanervakuja 7 B",
    postal_code="00200",
    municipality="Helsinki",
    area="Lauttasaari",
    access_type=AccessType.KEY_OFFICE,
    pets=None,
    has_alarm=False,
    instructions="",
    date=date(2026, 12, 8),
    start_time=time(9, 0),
    duration_min=180,
    original_start_time=None,
    door_confirmed=False,
)

HEADER = (
    "Sijaiskeikka ti 8.12.2026 klo 9.00–12.00 (3 h)\n"
    "Asiakas: Koti Saarela\n"
    "Osoite: Kanervakuja 7 B, 00200 Helsinki\n"
)


def test_customer_message_on_time() -> None:
    expected = (
        "Hei! Siivoojasi ei pääse siivoukseen ti 8.12.2026.\n"
        "Sijaisena tulee Sari T., ja siivous alkaa suunnitellusti klo 9.00.\n"
        "Terveisin työnjohto"
    )

    assert customer_message(VISIT, "Sari T.") == expected
    # An original time equal to the current one is not a change.
    same = replace(VISIT, original_start_time=time(9, 0))
    assert customer_message(same, "Sari T.") == expected


def test_customer_message_time_changed() -> None:
    moved = replace(VISIT, start_time=time(13, 15), original_start_time=time(12, 30))

    assert customer_message(moved, "Marko N.") == (
        "Hei! Siivoojasi ei pääse siivoukseen ti 8.12.2026.\n"
        "Sijaisena tulee Marko N. Siivouksen alkamisaika muuttuu: klo 12.30 → klo 13.15.\n"
        "Terveisin työnjohto"
    )
    # A name without a closing period still ends the sentence.
    assert "Sijaisena tulee Marko. Siivouksen" in customer_message(moved, "Marko")


@pytest.mark.parametrize(
    ("changes", "expected_tail"),
    [
        pytest.param(
            {"access_type": AccessType.CUSTOMER_OPENS},
            "Sisäänpääsy: Asiakas avaa oven.",
            id="customer_opens",
        ),
        pytest.param(
            {"access_type": AccessType.KEY_OFFICE},
            "Sisäänpääsy: Avain toimistolla. Nouda avain toimistolta (Pitäjänmäki) ennen keikkaa.",
            id="key_office",
        ),
        pytest.param(
            {"access_type": AccessType.KEY_WITH_CLEANER},
            "Sisäänpääsy: Avain on sinulla.",
            id="key_with_cleaner",
        ),
        pytest.param(
            {"access_type": AccessType.KEYBOX},
            "Sisäänpääsy: Avainboksi kohteessa.",
            id="keybox",
        ),
        pytest.param(
            {"access_type": AccessType.KEYBOX, "pets": "kissa"},
            "Sisäänpääsy: Avainboksi kohteessa.\nLemmikit: kissa",
            id="pets",
        ),
        pytest.param(
            {"access_type": AccessType.KEYBOX, "has_alarm": True},
            "Sisäänpääsy: Avainboksi kohteessa.\nHälytys: kohteessa on hälytysjärjestelmä.",
            id="alarm",
        ),
        pytest.param(
            {"access_type": AccessType.KEYBOX, "instructions": "Kengät pois eteisessä."},
            "Sisäänpääsy: Avainboksi kohteessa.\nOhjeet: Kengät pois eteisessä.",
            id="instructions",
        ),
        pytest.param(
            {
                "access_type": AccessType.KEYBOX,
                "pets": "kissa",
                "has_alarm": True,
                "instructions": "Kengät pois eteisessä.",
            },
            "Sisäänpääsy: Avainboksi kohteessa.\n"
            "Lemmikit: kissa\n"
            "Hälytys: kohteessa on hälytysjärjestelmä.\n"
            "Ohjeet: Kengät pois eteisessä.",
            id="all_details",
        ),
        pytest.param(
            {"access_type": AccessType.KEYBOX, "pets": "", "instructions": "  "},
            "Sisäänpääsy: Avainboksi kohteessa.",
            id="blank_details",
        ),
    ],
)
def test_cleaner_message_lines(changes: dict[str, object], expected_tail: str) -> None:
    visit = replace(VISIT, **changes)  # type: ignore[arg-type]

    assert cleaner_message(visit, office_area=OFFICE_AREA) == HEADER + expected_tail


def test_cleaner_message_duration_and_office_area() -> None:
    visit = replace(VISIT, start_time=time(13, 15), duration_min=150)

    message = cleaner_message(visit, office_area="Kalasatama")

    assert message.splitlines()[0] == "Sijaiskeikka ti 8.12.2026 klo 13.15–15.45 (2 h 30 min)"
    assert "Nouda avain toimistolta (Kalasatama) ennen keikkaa." in message


def test_cleaner_message_door_confirmed() -> None:
    visit = replace(
        VISIT,
        access_type=AccessType.CUSTOMER_OPENS,
        start_time=time(13, 15),
        duration_min=120,
        original_start_time=time(12, 30),
        door_confirmed=True,
    )

    assert cleaner_message(visit, office_area=OFFICE_AREA) == (
        "Sijaiskeikka ti 8.12.2026 klo 13.15–15.15 (2 h)\n"
        "Asiakas: Koti Saarela\n"
        "Osoite: Kanervakuja 7 B, 00200 Helsinki\n"
        "Sisäänpääsy: Asiakas avaa oven. Asiakas on vahvistanut avaavansa oven klo 13.15."
    )


def test_door_question_message() -> None:
    visit = replace(VISIT, access_type=AccessType.CUSTOMER_OPENS, start_time=time(12, 30))

    assert door_question_message(visit, "Marko N.", time(13, 15)) == (
        "Hei! Siivoojasi ei pääse siivoukseen ti 8.12.2026 klo 12.30.\n"
        "Sijaisena voisi tulla Marko N., joka ehtii perille klo 13.15.\n"
        "Voitko avata oven hänelle silloin? Vastaa tähän viestiin.\n"
        "Terveisin työnjohto"
    )


# Spec 005: messages of a rescheduled and a cancelled job (AC-21, AC-22).

# Nurmijärvi, moved from Wednesday 9.12. 13.00 to Thursday 10.12. 14.00.
RESCHEDULED = replace(
    VISIT,
    customer_name="Koti Nurminen",
    date=date(2026, 12, 10),
    start_time=time(14, 0),
    original_date=date(2026, 12, 9),
    original_start_time=time(13, 0),
)


def test_rescheduled_customer_message_regular() -> None:
    assert rescheduled_customer_message(RESCHEDULED, "Laura K.", is_regular=True) == (
        "Hei! Siivoojasi ei pääse siivoukseen ke 9.12.2026 klo 13.00.\n"
        "Siivous siirtyy: to 10.12.2026 klo 14.00. "
        "Siivouksen tekee vakiosiivoojasi Laura K.\n"
        "Jos uusi aika ei sovi, vastaa tähän viestiin.\n"
        "Terveisin työnjohto"
    )


@pytest.mark.parametrize(
    ("visit", "original"),
    [
        (RESCHEDULED, "ke 9.12.2026 klo 13.00"),
        # Not moved before: the original date and time are the job's own (no fields set).
        (
            replace(RESCHEDULED, original_date=None, original_start_time=None),
            "to 10.12.2026 klo 14.00",
        ),
    ],
)
def test_rescheduled_customer_message_substitute(visit: VisitInfo, original: str) -> None:
    assert rescheduled_customer_message(visit, "Petra L.", is_regular=False) == (
        f"Hei! Siivoojasi ei pääse siivoukseen {original}.\n"
        "Siivous siirtyy: to 10.12.2026 klo 14.00. "
        "Siivouksen tekee sijaisena Petra L.\n"
        "Jos uusi aika ei sovi, vastaa tähän viestiin.\n"
        "Terveisin työnjohto"
    )


@pytest.mark.parametrize(
    ("name", "is_regular", "expected_end"),
    [
        ("Laura K.", True, "vakiosiivoojasi Laura K.\n"),
        ("Laura", True, "vakiosiivoojasi Laura.\n"),
        ("Petra", False, "sijaisena Petra.\n"),
    ],
)
def test_rescheduled_customer_message_name_ending(
    name: str, is_regular: bool, expected_end: str
) -> None:
    message = rescheduled_customer_message(RESCHEDULED, name, is_regular=is_regular)

    assert expected_end in message
    assert ".." not in message


def test_cancelled_customer_message() -> None:
    visit = replace(RESCHEDULED, date=date(2026, 12, 9), start_time=time(13, 0))

    message = cancelled_customer_message(visit)

    assert message == (
        "Hei! Joudumme perumaan siivouksesi ke 9.12.2026 klo 13.00, "
        "koska siivoojasi ei pääse paikalle.\n"
        "Siivous perutaan yrityksen syystä, eikä peruutuksesta veloiteta.\n"
        "Pahoittelemme vaivaa.\n"
        "Terveisin työnjohto"
    )
