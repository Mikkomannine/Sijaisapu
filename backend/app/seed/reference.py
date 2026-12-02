"""Fixed reference tables for the seed data. All names and addresses are made up.

Coordinates are approximate centres of postal code areas, not addresses (plan chapter 5.3).
"""

from dataclasses import dataclass

from app.seed.scenario import LAURA_NAME, MARKO_NAME, SARI_NAME


@dataclass(frozen=True)
class Area:
    name: str
    municipality: str
    postal_code: str
    lat: float
    lon: float


@dataclass(frozen=True)
class CleanerSpec:
    name: str
    home_area: str
    service_areas: tuple[str, ...]
    no_pets: bool = False


_AREA_LIST = (
    # Helsinki
    Area("Lauttasaari", "Helsinki", "00200", 60.158, 24.875),
    Area("Kallio", "Helsinki", "00530", 60.184, 24.950),
    Area("Töölö", "Helsinki", "00250", 60.181, 24.917),
    Area("Munkkiniemi", "Helsinki", "00330", 60.197, 24.877),
    Area("Pitäjänmäki", "Helsinki", "00370", 60.222, 24.860),
    Area("Herttoniemi", "Helsinki", "00800", 60.195, 25.031),
    Area("Vuosaari", "Helsinki", "00980", 60.209, 25.144),
    Area("Malmi", "Helsinki", "00700", 60.251, 25.010),
    Area("Kannelmäki", "Helsinki", "00420", 60.240, 24.880),
    # Espoo
    Area("Leppävaara", "Espoo", "02600", 60.219, 24.813),
    Area("Tapiola", "Espoo", "02100", 60.176, 24.805),
    Area("Matinkylä", "Espoo", "02230", 60.159, 24.739),
    Area("Espoon keskus", "Espoo", "02770", 60.205, 24.656),
    # Vantaa
    Area("Myyrmäki", "Vantaa", "01600", 60.262, 24.854),
    Area("Tikkurila", "Vantaa", "01300", 60.292, 25.044),
    Area("Hakunila", "Vantaa", "01200", 60.277, 25.107),
    Area("Koivukylä", "Vantaa", "01360", 60.318, 25.063),
    # Kerava
    Area("Kerava", "Kerava", "04200", 60.403, 25.105),
    # Nurmijärvi: "Nurmijärvi" is the church village (kirkonkylä).
    Area("Nurmijärvi", "Nurmijärvi", "01900", 60.464, 24.807),
    Area("Rajamäki", "Nurmijärvi", "05200", 60.524, 24.748),
)

AREAS: dict[str, Area] = {area.name: area for area in _AREA_LIST}

MUNICIPALITIES = ("Helsinki", "Espoo", "Vantaa", "Kerava", "Nurmijärvi")

# Order gives the ids 1-12.
CLEANERS = (
    CleanerSpec(
        LAURA_NAME, "Kerava", ("Kerava", "Tikkurila", "Koivukylä", "Nurmijärvi", "Rajamäki")
    ),
    # Sari lives in Munkkiniemi, so her route home → office → Lauttasaari fits the travel limit
    # (spec 002, change M-1).
    CleanerSpec(SARI_NAME, "Munkkiniemi", ("Lauttasaari", "Töölö", "Munkkiniemi")),
    CleanerSpec("Anna M.", "Kallio", ("Kallio", "Töölö", "Herttoniemi")),
    CleanerSpec("Jussi R.", "Herttoniemi", ("Herttoniemi", "Vuosaari", "Kallio"), no_pets=True),
    CleanerSpec("Elina V.", "Vuosaari", ("Vuosaari", "Hakunila", "Malmi")),
    CleanerSpec("Tiina P.", "Malmi", ("Malmi", "Kannelmäki", "Tikkurila")),
    CleanerSpec("Olli S.", "Kannelmäki", ("Kannelmäki", "Pitäjänmäki", "Myyrmäki")),
    CleanerSpec("Hanna J.", "Myyrmäki", ("Myyrmäki", "Kannelmäki", "Leppävaara"), no_pets=True),
    CleanerSpec(MARKO_NAME, "Leppävaara", ("Leppävaara", "Tapiola", "Pitäjänmäki")),
    CleanerSpec("Leena A.", "Tapiola", ("Tapiola", "Matinkylä", "Lauttasaari")),
    CleanerSpec("Petra L.", "Matinkylä", ("Matinkylä", "Espoon keskus", "Tapiola")),
    CleanerSpec("Ville E.", "Tikkurila", ("Tikkurila", "Hakunila", "Kerava")),
)

SURNAMES = (
    "Aaltonen", "Ahola", "Heikkilä", "Hiltunen", "Honkanen", "Huttunen", "Hämäläinen",
    "Jokinen", "Kallio", "Karjalainen", "Kettunen", "Kinnunen", "Koivisto", "Koskinen",
    "Lahtinen", "Laine", "Lehtonen", "Leinonen", "Lindqvist", "Manninen", "Mattila",
    "Miettinen", "Mäkelä", "Nieminen", "Nurmi", "Ojala", "Peltonen", "Pesonen",
    "Rantanen", "Räsänen", "Saarinen", "Salminen", "Seppälä", "Sundström", "Tuominen",
    "Turunen", "Väisänen", "Vainio", "Valtonen", "Virtanen",
)  # fmt: skip

STREET_NAMES = (
    "Ahomansikkakuja", "Haapakuja", "Hiekkarinne", "Joutsenkuja", "Kalliotie",
    "Kanervakuja", "Katajatie", "Kielokuja", "Koivurinne", "Kurjenkuja",
    "Kuusitie", "Lehmustie", "Myllypolku", "Mustikkapolku", "Mäntypolku",
    "Niittykuja", "Pajutie", "Peltotie", "Pihlajapolku", "Puolukkatie",
    "Pääskytie", "Rantapolku", "Ruiskukkapolku", "Sinivuokontie", "Sorsapolku",
    "Tervaleppätie", "Tiiranpolku", "Vaahterakuja",
)  # fmt: skip

PETS = ("kissa", "koira", "kaksi kissaa", "pieni koira", "kani")

INSTRUCTIONS = (
    "Kengät pois eteisessä.",
    "Imuri on eteisen kaapissa.",
    "Kukat kastellaan keittiön ikkunalla.",
    "Pyyhkeet vaihdetaan kylpyhuoneessa.",
    "Työhuoneen pöydälle ei kosketa.",
    "Siivousaineet ovat pesuhuoneen kaapissa.",
    "Parveke lakaistaan kesäkaudella.",
)
