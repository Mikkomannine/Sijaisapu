"""Fixed set-up of the scenario "Laura K. sairastuu" (plan chapter 9).

Nothing here depends on the random seed. Later specs look rows up by these names, not by id.
If spec 002 needs the data adjusted, the change is made here (decision 2026-12-02).
"""

from dataclasses import dataclass
from datetime import time

from app.domain.enums import AccessType

LAURA_NAME = "Laura K."
SARI_NAME = "Sari T."
MARKO_NAME = "Marko N."

# Surnames that are not in reference.SURNAMES, so the names are unique.
LAUTTASAARI_CUSTOMER_NAME = "Koti Saarela"
LEPPAVAARA_CUSTOMER_NAME = "Koti Lehtimäki"
KERAVA_CUSTOMER_NAME = "Koti Keränen"
NURMIJARVI_CUSTOMER_NAME = "Koti Nurminen"
PITAJANMAKI_CUSTOMER_NAME = "Koti Pitkänen"

# Weekdays as date.weekday() returns them.
TUESDAY = 1
WEDNESDAY = 2
THURSDAY = 3
FRIDAY = 4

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

# Customers that set up the substitute choices of spec 002 (change M-1). Not Laura's, so they
# are kept apart from SCENARIO_CUSTOMERS. Weekly, no pets, the slot's cleaner is the regular one.
SUPPORTING_CUSTOMERS = (
    # Marko's long Tuesday morning: he is free at 12.30 + 30 min break and reaches the
    # Leppävaara customer at 13.15 (+45 min, spec 002 AC-25). Ends later than slot A allows.
    ScenarioCustomer(
        name=PITAJANMAKI_CUSTOMER_NAME,
        area="Pitäjänmäki",
        street_address="Vaahterakuja 4",
        access_type=AccessType.KEYBOX,
        slot=(MARKO_NAME, TUESDAY, SLOT_A),
        start_time=time(9, 0),
        duration_min=210,
    ),
)

# Everyone except Laura and Marko has a weekly job on Tuesday afternoons, so nobody else can
# take the Leppävaara customer (spec 002 AC-25, change M-1).
_BUSY_ON_TUESDAY_AFTERNOON = (
    SARI_NAME,
    "Anna M.",
    "Jussi R.",
    "Elina V.",
    "Tiina P.",
    "Olli S.",
    "Hanna J.",
    "Leena A.",
    "Petra L.",
    "Ville E.",
)

# Slots whose rotation pattern is fixed before the random fill.
LOCKED_PATTERNS: dict[SlotKey, str] = {
    **{customer.slot: "W" for customer in SCENARIO_CUSTOMERS},
    # Laura has jobs after Wednesday too, so a multi-day absence has an effect (AC-9).
    (LAURA_NAME, THURSDAY, SLOT_A): "W",
    # Laura is free on Thursday and Friday afternoons, so the Nurmijärvi job (P1) can be moved
    # to her return days (spec 005 AC-12). Friday is locked too, so that the third option does
    # not depend on the random fill.
    (LAURA_NAME, THURSDAY, SLOT_B): "____",
    (LAURA_NAME, FRIDAY, SLOT_B): "____",
    # Sari is free on Tuesday mornings (main path).
    (SARI_NAME, TUESDAY, SLOT_A): "____",
    # Spec 002, change M-1.
    **{customer.slot: "W" for customer in SUPPORTING_CUSTOMERS},
    (MARKO_NAME, TUESDAY, SLOT_B): "____",
    **{(name, TUESDAY, SLOT_B): "W" for name in _BUSY_ON_TUESDAY_AFTERNOON},
    # Ville is free on Wednesday, so the Kerava customer has a suitable candidate (M-2).
    ("Ville E.", WEDNESDAY, SLOT_A): "____",
    ("Ville E.", WEDNESDAY, SLOT_B): "____",
}

# Sari has visited the Lauttasaari customer exactly three times, on the Tuesdays of history
# weeks 2, 4 and 6 (27.10., 10.11. and 24.11.). Laura did the other visits (AC-9).
SARI_LAUTTASAARI_WEEKS = (2, 4, 6)
