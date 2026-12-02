"""Fixed set-up of the scenario "Laura K. sairastuu" (plan chapter 9).

Nothing here depends on the random seed. Later specs look rows up by these names, not by id.
If spec 002 needs the data adjusted, the change is made here (decision 2026-12-02).
"""

from dataclasses import dataclass
from datetime import time

from app.domain.enums import AccessType

LAURA_NAME = "Laura K."
SARI_NAME = "Sari T."

# Surnames that are not in reference.SURNAMES, so the names are unique.
LAUTTASAARI_CUSTOMER_NAME = "Koti Saarela"
LEPPAVAARA_CUSTOMER_NAME = "Koti Lehtimäki"
KERAVA_CUSTOMER_NAME = "Koti Keränen"
NURMIJARVI_CUSTOMER_NAME = "Koti Nurminen"

# Weekdays as date.weekday() returns them.
TUESDAY = 1
WEDNESDAY = 2
THURSDAY = 3

SLOT_A = "A"  # morning
SLOT_B = "B"  # afternoon

type SlotKey = tuple[str, int, str]  # (cleaner name, weekday, slot)


@dataclass(frozen=True)
class ScenarioCustomer:
    name: str
    area: str
    street_address: str
    access_type: AccessType
    slot: SlotKey
    start_time: time
    duration_min: int
    instructions: str = ""


# All four are weekly, have no pets and are Laura's regular customers. A KEY_WITH_CLEANER
# customer gets the regular cleaner as key holder.
SCENARIO_CUSTOMERS = (
    ScenarioCustomer(
        name=LAUTTASAARI_CUSTOMER_NAME,
        area="Lauttasaari",
        street_address="Kanervakuja 7 B",
        access_type=AccessType.KEY_OFFICE,
        slot=(LAURA_NAME, TUESDAY, SLOT_A),
        start_time=time(9, 0),
        duration_min=150,
    ),
    ScenarioCustomer(
        name=LEPPAVAARA_CUSTOMER_NAME,
        area="Leppävaara",
        street_address="Pihlajapolku 12",
        access_type=AccessType.CUSTOMER_OPENS,
        slot=(LAURA_NAME, TUESDAY, SLOT_B),
        start_time=time(12, 30),
        duration_min=180,
    ),
    ScenarioCustomer(
        name=KERAVA_CUSTOMER_NAME,
        area="Kerava",
        street_address="Koivurinne 3",
        access_type=AccessType.KEY_WITH_CLEANER,
        slot=(LAURA_NAME, WEDNESDAY, SLOT_A),
        start_time=time(9, 0),
        duration_min=150,
    ),
    ScenarioCustomer(
        name=NURMIJARVI_CUSTOMER_NAME,
        area="Rajamäki",
        street_address="Peltotie 21",
        access_type=AccessType.KEY_OFFICE,
        slot=(LAURA_NAME, WEDNESDAY, SLOT_B),
        start_time=time(13, 0),
        duration_min=180,
    ),
)

# Slots whose rotation pattern is fixed before the random fill.
LOCKED_PATTERNS: dict[SlotKey, str] = {
    **{customer.slot: "W" for customer in SCENARIO_CUSTOMERS},
    # Laura has jobs after Wednesday too, so a multi-day absence has an effect (AC-9).
    (LAURA_NAME, THURSDAY, SLOT_A): "W",
    # Sari is free on Tuesday mornings (main path).
    (SARI_NAME, TUESDAY, SLOT_A): "____",
}

# Sari has visited the Lauttasaari customer exactly three times, on the Tuesdays of history
# weeks 2, 4 and 6 (27.10., 10.11. and 24.11.). Laura did the other visits (AC-9).
SARI_LAUTTASAARI_WEEKS = (2, 4, 6)
