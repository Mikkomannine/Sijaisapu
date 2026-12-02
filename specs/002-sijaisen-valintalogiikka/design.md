---
spec: 002
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 002 – Design

## Yhteenveto
Valintalogiikka toteutetaan puhtaina funktioina kansioon `backend/app/domain/` (suunnitelman luku 10). Moduulit ovat matka-aika (`travel.py`), säännöt ja konfiguraatio (`rules.py`), aikataulun sovitus ja karsinta (`feasibility.py`), pisteytys (`scoring.py`) sekä kokoava `rank_candidates` (`candidates.py`). Syötteet ja tulokset ovat jäädytettyjä dataclasseja (`selection_models.py`), joten domain ei tunne SQLAlchemya eikä FastAPI:a.

Uusi palvelukerros `backend/app/services/candidates.py` lukee keikan, siivoojat, päivän keikat, käyntihistorian ja poissaolot tietokannasta ja kutsuu domainia. Skenaariotestit (AC-24–27) käyttävät sitä esimerkkidataa vasten, ja spec 004:n rajapinta käyttää samaa funktiota.

Skenaariokriteerit eivät toteudu nykyisellä datalla. Esimerkkidataa säädetään muutosehdotuksen M-1 mukaisesti (`specs/002-sijaisen-valintalogiikka/muutokset.md`). Säätö on toteutuksen ensimmäinen osa vasta, kun kehittäjä on hyväksynyt M-1:n.

## Tiedostot
| Polku | Uusi / muutos | Mitä |
|---|---|---|
| `backend/app/domain/travel.py` | uusi | `Point`, `TravelEstimator` (Protocol), `haversine_km`, `minutes_for_distance`, `DemoTravelEstimator` |
| `backend/app/domain/selection_models.py` | uusi | Syöte- ja tulosdataclassit, `ExclusionCode`, `FactorKey` |
| `backend/app/domain/rules.py` | uusi | `SelectionConfig`, `DEFAULT_CONFIG`, `is_absent_on`, `count_recent_visits`, `key_access`, `door_confirmation_required` |
| `backend/app/domain/texts.py` | uusi | Suomenkieliset aika- ja kestomuotoilut: `format_clock`, `format_duration` |
| `backend/app/domain/feasibility.py` | uusi | `candidate_day`, `plan_insertion`, `exclusion_reasons` |
| `backend/app/domain/scoring.py` | uusi | `score_factors` |
| `backend/app/domain/candidates.py` | uusi | `rank_candidates` |
| `backend/app/services/__init__.py` | uusi | Tyhjä paketti |
| `backend/app/services/candidates.py` | uusi | `evaluate_job_candidates(session, job_id, …)`: tietokanta → domainin syöte → tulos |
| `backend/app/seed/reference.py` | muutos | M-1: Sari T.:n kotialue `Munkkiniemi` |
| `backend/app/seed/scenario.py` | muutos | M-1: `MARKO_NAME`, `SUPPORTING_CUSTOMERS` (Koti Pitkänen) ja uudet lukitukset `LOCKED_PATTERNS`-sanakirjaan |
| `backend/app/seed/generator.py` | muutos | M-1: `scenario_by_slot` kattaa myös `SUPPORTING_CUSTOMERS`-asiakkaat |
| `backend/tests/domain_builders.py` | uusi | Testien rakentajat (`cleaner()`, `site()`, `day_job()`, `selection_input()`) ja `FixedTravelEstimator` |
| `backend/tests/test_travel.py` | uusi | AC-1–AC-4 |
| `backend/tests/test_feasibility.py` | uusi | AC-5–AC-14, E1–E4 |
| `backend/tests/test_scoring.py` | uusi | AC-15–AC-19, AC-22, AC-23, E5 |
| `backend/tests/test_candidates.py` | uusi | AC-20, AC-21 ja domainin puhtauden tarkistus |
| `backend/tests/test_scenario_laura.py` | uusi | AC-24–AC-27 tietokantaa vasten palvelukerroksen kautta |

`docs/suunnitelma.md` nimeää kansioon `domain/` tiedostot `feasibility.py`, `scoring.py`, `travel.py` ja `rules.py`. Ne säilyvät, ja lisäksi tulevat `selection_models.py`, `texts.py` ja `candidates.py`.

## Tietomalli
Ei muutoksia tauluihin. Esimerkkidata muuttuu M-1:n mukaisesti (ks. Logiikka → Esimerkkidatan säätö).

## API
Ei muutoksia. Rajapinta `GET /api/jobs/{id}/candidates` kuuluu specciin 004. Se kutsuu tämän specin funktiota `evaluate_job_candidates` ja muuntaa tuloksen Pydantic-skeemaksi. OpenAPI-skeema ja generoidut tyypit eivät muutu.

## Logiikka

### Ajat
Kellonajat käsitellään sisäisesti minuutteina keskiyöstä (`int`). Keikat eivät ylitä keskiyötä. Tuloksessa alkamisaika on `datetime.time`.

### Matka-aika (`travel.py`, AC-1–AC-4)
- `Point(lat: float, lon: float)`, jäädytetty dataclass.
- `haversine_km(a, b)`: isoympyräetäisyys, maapallon säde 6371,0 km. Esimerkiksi (60, 24) → (61, 24) = 111,195 km.
- `minutes_for_distance(km, *, road_factor=1.3, speed_kmh=35, parking_min=5, step_min=5) -> int`:
  `raw = km × road_factor / speed_kmh × 60 + parking_min` ja `ceil(round(raw, 6) / step_min) × step_min`.
  Pyöristys kuuteen desimaaliin ennen `ceil`-kutsua on tarpeen. Ilman sitä tasan 25 minuutin raaka-arvo (km = 20 × 35 / 78) tulee liukuluvuista muodossa 25,000000000000004, joka pyöristyisi 30 minuuttiin.
- `class TravelEstimator(Protocol): def minutes(self, origin: Point, destination: Point) -> int`.
- `DemoTravelEstimator` toteuttaa rajapinnan kaavalla `minutes_for_distance(haversine_km(origin, destination))`. Kertoimet ovat konstruktorin parametreja, ja oletusarvot ovat suunnitelman luvun 5.3 mukaiset.
- Tunnettuja arvoja esimerkkidatan alueilla: Pitäjänmäki → Leppävaara 2,6 km = 15 min, Lauttasaari → Pitäjänmäki 7,2 km = 25 min, Munkkiniemi → Pitäjänmäki 2,9 km = 15 min.

### Syötteet ja tulokset (`selection_models.py`)
Kaikki ovat `@dataclass(frozen=True)`, ja kokoelmat ovat tupleja, joten tulokset voi verrata `==`-operaattorilla (AC-21).

Syötteet:
- `CleanerInfo(id, name, home: Point, workday_start: time, workday_end: time, max_work_minutes: int, no_pets: bool, active: bool)`
- `SiteInfo(customer_id, location: Point, access_type: AccessType, key_holder_id: int | None, has_pets: bool)`
- `TargetJob(id, date, start_time: time, duration_min, assigned_cleaner_id: int | None, site: SiteInfo)`
- `DayJob(job_id, assigned_cleaner_id: int | None, status: JobStatus, location: Point, start_time: time, duration_min)`: kaikki saman päivän keikat
- `PastVisit(cleaner_id: int | None, date, status: JobStatus)`: kohteen menneet keikat
- `AbsencePeriod(cleaner_id, start_date, end_date: date | None)`
- `SelectionInput(job: TargetJob, cleaners: tuple[CleanerInfo, ...], day_jobs: tuple[DayJob, ...], past_visits: tuple[PastVisit, ...], absences: tuple[AbsencePeriod, ...], office: Point)`

Tulokset:
- `FactorKey` (StrEnum): `FAMILIARITY`, `TRAVEL`, `PUNCTUALITY`, `KEY`, `WORKLOAD`
- `ScoreFactor(key: FactorKey, label: str, points: float, max_points: float, reason: str)`. Nimet: "Tuttu kohde", "Siirtymä", "Täsmällisyys", "Avain" ja "Kuormitus".
- `Candidate(cleaner_id, name, total: float, factors: tuple[ScoreFactor, ...], start_time: time, lateness_min: int, travel_min: int, door_confirmation_required: bool, key_available: bool)`
- `ExclusionCode` (StrEnum): `ABSENT`, `NEXT_JOB`, `WORKDAY_END`, `LATENESS`, `WORK_HOURS`, `TRAVEL`, `PETS`
- `ExclusionReason(code: ExclusionCode, text: str)`
- `Exclusion(cleaner_id, name, reasons: tuple[ExclusionReason, ...])`
- `CandidateResult(job_id, candidates: tuple[Candidate, ...], excluded: tuple[Exclusion, ...])`

Koodien ansiosta testit ja specit 004–006 voivat reagoida syyhyn tekstiä jäsentämättä.

### Konfiguraatio (`rules.py`, AC-21)
`SelectionConfig` on jäädytetty dataclass, ja `DEFAULT_CONFIG = SelectionConfig()`:

| Kenttä | Oletus | Lähde |
|---|---|---|
| `break_min` | 30 | luku 5.1 |
| `max_lateness_min` | 120 | luku 5.1 (oletus) |
| `max_travel_min` | 45 | luku 5.1 |
| `door_confirmation_threshold_min` | 30 | P2 |
| `familiarity_window_weeks` | 12 | luku 5.2 |
| `familiarity_points_per_visit` | 10 | spec AC-15 (oletus) |
| `familiarity_max` | 30 | luku 5.2 |
| `travel_max` | 25 | luku 5.2 |
| `travel_points_per_min` | 0,5 | luku 5.2 (n / 2) |
| `punctuality_max` | 25 | luku 5.2 |
| `punctuality_points_per_min` | 0,25 | luku 5.2 (n / 4) |
| `key_max` | 10 | luku 5.2 |
| `key_office_points` | 4 | luku 5.2 |
| `workload_max` | 10 | luku 5.2 |

Toimiston sijainti ei ole konfiguraatiossa vaan syötteessä (`SelectionInput.office`). Palvelukerros täyttää sen vakioista `app.config.OFFICE_LAT` ja `OFFICE_LON`, eikä domain tuo `app.config`-moduulia.

### Apusäännöt (`rules.py`)
- `is_absent_on(period, day) -> bool`: `start_date <= day` ja (`end_date is None` tai `day <= end_date`).
- `count_recent_visits(past_visits, cleaner_id, job_date, window_weeks) -> int`: lasketaan käynnit, joissa `status == DONE`, `cleaner_id` täsmää ja `job_date − 7 × window_weeks päivää <= date < job_date`. Ikkunan alkupäivä on mukana. Keikan päivä ja tulevat päivät eivät ole.
- `key_access(site, candidate_id) -> KeyAccess(available: bool, office_pickup: bool)`:
  - `KEY_OFFICE`: available = True, office_pickup = True
  - `KEY_WITH_CLEANER`: available = (`key_holder_id == candidate_id`), office_pickup = False
  - `CUSTOMER_OPENS` ja `KEYBOX`: available = True, office_pickup = False
- `door_confirmation_required(access_type, lateness_min, config) -> bool`: `access_type == CUSTOMER_OPENS` ja `lateness_min > door_confirmation_threshold_min`.

### Ehdokkaan päivä ja sovitus (`feasibility.py`, AC-5–AC-14)
`candidate_day(day_jobs, cleaner_id, target_job_id) -> tuple[DayJob, ...]`: ehdokkaalle merkityt keikat, joiden tila on `SCHEDULED` tai `REASSIGNED`, kohdekeikkaa lukuun ottamatta, alkamisajan mukaan järjestettynä.

`plan_insertion(job, cleaner, day, office, estimator, config) -> Insertion` laskee:
1. `prev` on päivän viimeinen keikka, jonka alku < kohdekeikan suunniteltu alku. `next` on ensimmäinen keikka, jonka alku >= suunniteltu alku. Kohdekeikka sijoitetaan siis aina suunniteltuun kohtaansa päivässä. Sitä ei siirretä toisen keikan jälkeen.
2. Lähtöpiste ja valmiusaika:
   - jos `prev` on: lähtöpiste = `prev.location` ja valmis = `prev` loppu + `break_min`
   - muuten: lähtöpiste = `cleaner.home` ja valmis = `cleaner.workday_start` (kotoa ei tarvita taukoa, AC-6).
3. `direct_min = estimator.minutes(lähtö, kohde)`.
4. Jos `key_access(...).office_pickup`, niin `travel_min = estimator.minutes(lähtö, office) + estimator.minutes(office, kohde)`. Muuten `travel_min = direct_min` (AC-3).
5. `start = max(suunniteltu alku, valmis + travel_min)`, `lateness = start − suunniteltu alku` ja `end = start + duration_min` (AC-6, AC-7).
6. `booked_min` = päivän keikkojen kestojen summa ilman kohdekeikkaa.
7. Jos `next` on, `next_travel_min = estimator.minutes(kohde, next.location)`.

`exclusion_reasons(job, cleaner, insertion, next, config) -> tuple[ExclusionReason, ...]` tarkistaa ehdot tässä järjestyksessä (suunnitelman luvun 5.1 järjestys). Kaikki rikotut ehdot listataan (AC-14):

| Koodi | Ehto (karsitaan, kun) | Teksti |
|---|---|---|
| `NEXT_JOB` | `end + next_travel_min + break_min > next.start` (AC-8) | "Ei ehdi seuraavalle keikalle klo 12.30" |
| `WORKDAY_END` | `end > cleaner.workday_end` (AC-9) | "Keikka päättyisi klo 17.30, työpäivä päättyy klo 17.00" |
| `LATENESS` | `lateness > max_lateness_min` (AC-10) | "Myöhästyisi 150 min (enintään 120 min)" |
| `WORK_HOURS` | `booked_min + duration_min > cleaner.max_work_minutes` (AC-11) | "Työaika olisi 8 h 30 min (enintään 8 h)" |
| `TRAVEL` | `travel_min > max_travel_min` (AC-12) | "Siirtymä 55 min (enintään 45 min)" |
| `PETS` | `site.has_pets and cleaner.no_pets` (AC-13) | "Ei lemmikkikohteisiin" |

Kaikki rajat ovat tiukkoja (`>`), joten täsmälleen rajalla oleva arvo hyväksytään. Poissaolo (`ABSENT`, "Poissa") tarkistetaan ennen sovitusta, ja silloin se on ainoa syy (AC-5).

Muotoilut (`texts.py`): `format_clock(minutes)` antaa muodon "9.00" tai "13.15". `format_duration(minutes)` antaa muodot "45 min", "8 h" ja "2 h 30 min".

### Pisteytys (`scoring.py`, AC-15–AC-19, AC-22, AC-23)
`score_factors(job, cleaner, insertion, visits, key, config) -> tuple[ScoreFactor, ...]`. Tekijät tulevat aina tässä järjestyksessä. Pisteet pyöristetään kahteen desimaaliin (`round(x, 2)`), ja negatiivinen arvo nostetaan nollaan.

| Tekijä | Pisteet | Perustelu |
|---|---|---|
| Tuttu kohde | `min(familiarity_max, per_visit × visits)` | 0: "Ei aiempia käyntejä kohteessa", 1: "Käynyt kohteessa kerran", n: "Käynyt kohteessa n kertaa" |
| Siirtymä | `max(0, travel_max − travel_points_per_min × travel_min)` | "Siirtymä 12 min" |
| Täsmällisyys | `max(0, punctuality_max − punctuality_points_per_min × lateness)` | 0: "Alkaa ajallaan", muuten "Alkaa 45 min myöhässä (klo 13.15)" |
| Avain | ei saatavilla: 0. Toimistolta: `key_office_points`. Muuten `key_max`. | ei saatavilla: "Avain ei saatavilla". Toimistolta: "Avain: nouto toimistolta +N min", jossa N = `travel_min − direct_min`. Asiakas avaa: "Asiakas avaa oven". Avainboksi: "Avainboksi kohteessa". Haltija on ehdokas: "Avain on ehdokkaalla". |
| Kuormitus | `max(0, workload_max × (1 − booked_min / max_work_minutes))` | 0 min: "Ei muita keikkoja päivällä", muuten "Päivällä jo 2 h 30 min keikkoja" |

`total = round(sum(points), 2)`.

`Candidate.door_confirmation_required = door_confirmation_required(...)` (AC-22) ja `Candidate.key_available = key.available` (AC-23). Avaimen puuttuminen ei karsi ehdokasta.

### Kokoaminen (`candidates.py`, AC-20, AC-21, E3, E4)
`rank_candidates(selection: SelectionInput, estimator: TravelEstimator, config: SelectionConfig = DEFAULT_CONFIG) -> CandidateResult`:
1. Käydään siivoojat läpi tunnisteen mukaan. Ohitetaan kokonaan ei-aktiiviset (E4) ja keikan nykyinen tekijä (E3).
2. Jos jokin poissaolo kattaa keikan päivän → `Exclusion` syyllä `ABSENT`.
3. Muuten lasketaan `candidate_day`, `plan_insertion` ja `exclusion_reasons`. Jos syitä on, tulos on `Exclusion`. Muuten lasketaan `count_recent_visits`, `key_access` ja `score_factors`, ja tulos on `Candidate`.
4. Ehdokkaat järjestetään avaimella `(-total, lateness_min, travel_min, cleaner_id)` (AC-20). Karsitut ovat tunnisteen mukaan nousevassa järjestyksessä. **(oletus)**

Funktiolla ei ole sivuvaikutuksia, eikä se lue kelloa, satunnaislukuja tai ympäristöä (AC-21).

### Palvelukerros (`services/candidates.py`)
`evaluate_job_candidates(session: Session, job_id: int, *, estimator: TravelEstimator | None = None, config: SelectionConfig = DEFAULT_CONFIG) -> CandidateResult`. Jos estimaattoria ei anneta, käytetään `DemoTravelEstimator()`-oliota.
- Kohdekeikka ja sen asiakas: `session.get(Job, job_id)`. Jos keikkaa ei ole, nostetaan `LookupError`. Spec 004 muuntaa sen 404:ksi.
- Siivoojat: kaikki rivit tunnisteen mukaan (domain suodattaa ei-aktiiviset).
- Päivän keikat: `Job.date == job.date` ja asiakkaan sijainti joinilla (yksi kysely).
- Menneet käynnit: saman asiakkaan keikat, joiden `date < job.date` (domain rajaa ikkunan ja tilan).
- Poissaolot: rivit, joissa `start_date <= job.date` ja (`end_date IS NULL` tai `end_date >= job.date`).
- Toimisto: `Point(OFFICE_LAT, OFFICE_LON)`.

Kerros vain lukee eikä kirjoita tietokantaan.

### Esimerkkidatan säätö (M-1, vain jos kehittäjä hyväksyy)
- `reference.py`: Sari T.:n `home_area` muutetaan arvosta "Lauttasaari" arvoon "Munkkiniemi".
- `scenario.py`:
  - `MARKO_NAME = "Marko N."`. `reference.py` käyttää vakiota kuten Lauran ja Sarin nimissä.
  - `SUPPORTING_CUSTOMERS = (ScenarioCustomer(name="Koti Pitkänen", area="Pitäjänmäki", street_address="Vaahterakuja 4", access_type=KEYBOX, slot=(MARKO_NAME, TUESDAY, SLOT_A), start_time=9.00, duration_min=210),)`. `SCENARIO_CUSTOMERS` pysyy Lauran neljänä asiakkaana, koska specin 001 AC-8:n testi olettaa sen. "Pitkänen" ei ole `SURNAMES`-listassa, joten nimi on yksilöllinen.
  - `LOCKED_PATTERNS`-sanakirjaan lisätään:
    - Markon ti A = "W" (tukiasiakas)
    - Markon ti B = "____"
    - Sarin, Annan, Jussin, Elinan, Tiinan, Ollin, Hannan, Leenan, Petran ja Villen ti B = "W"
    - Villen ke A ja ke B = "____".
- `generator.py`: `scenario_by_slot` rakennetaan sekä `SCENARIO_CUSTOMERS`- että `SUPPORTING_CUSTOMERS`-asiakkaista. `_scenario_customer` toimii sellaisenaan: vakiosiivooja on paikan siivooja, tiheys 4 ja ei lemmikkiä.
- Säätö tehdään ensimmäisenä tehtävänä, ja specin 001 testit ajetaan heti sen jälkeen. Analyysissä ne menivät läpi (ks. M-1).

## Käyttöliittymä
Ei muutoksia.

## Testisuunnitelma
Yksikkötestit rakentavat syötteet apufunktioilla (`tests/domain_builders.py`). Ne käyttävät `FixedTravelEstimator`-oliota, joka palauttaa matka-ajat sanakirjasta `{(lähtö, kohde): min}` ja muille pareille oletusarvon. Näin rajatapaukset voi asettaa minuutin tarkkuudella. Skenaariotestit luovat jokaiselle testille oman muistinvaraisen kannan (`recreate_schema` ja `reset_demo_data`), lisäävät Lauran poissaolon 8.–9.12. ja kutsuvat `evaluate_job_candidates`-funktiota. Keikat haetaan asiakkaan nimellä ja päivällä, ei tunnisteella.

| AC | Testi | Taso |
|---|---|---|
| AC-1 | `test_ac1_minutes_for_distance` (parametrit: 0 km → 5, 1 → 10, 10 → 30, 20 → 50, tasaraja 20 × 35 / 78 km → 25), `test_ac1_haversine_one_degree_latitude` (111,195 km ± 0,01), `test_ac1_demo_estimator_seed_areas` (Pitäjänmäki → Leppävaara 15, Lauttasaari → Pitäjänmäki 25) | yksikkö |
| AC-2 | `test_ac2_same_point_is_parking_only` | yksikkö |
| AC-3 | `test_ac3_key_office_route_goes_via_office` (lähtö → toimisto 10, toimisto → kohde 20, suora 15 → siirtymä 30, perustelu "+15 min") | yksikkö |
| AC-4 | `test_ac4_fixed_estimator_drives_result` (sama syöte kahdella eri `FixedTravelEstimator`-oliolla → eri siirtymä, alku ja pisteet) | yksikkö |
| AC-5 | `test_ac5_absent_candidate_has_only_absent_reason`, `test_ac5_is_absent_on` (parametrit: ennen, alkupäivä, välissä, loppupäivä, jälkeen, avoin loppu) | yksikkö |
| AC-6 | `test_ac6_first_job_starts_from_home_at_workday_start` (parametrit: 8.00 + 20 min → alku 8.20 ja myöhästyminen 20; 9.00 → ajallaan) | yksikkö |
| AC-7 | `test_ac7_previous_job_end_travel_and_break` (parametrit: valmis täsmälleen alkuun → 0 min; minuutin myöhemmin → 1 min) | yksikkö |
| AC-8 | `test_ac8_next_job_boundary` (parametrit: yhtä suuri → hyväksytään, +1 min → `NEXT_JOB`) | yksikkö |
| AC-9 | `test_ac9_workday_end_boundary` (17.00 → hyväksytään, 17.01 → `WORKDAY_END`) | yksikkö |
| AC-10 | `test_ac10_lateness_limit_boundary` (120 → hyväksytään, 121 → `LATENESS`), `test_ac10_limit_is_configurable` | yksikkö |
| AC-11 | `test_ac11_work_hours_limit_boundary` (480 → hyväksytään, 481 → `WORK_HOURS`, siirtymät eivät kasvata summaa) | yksikkö |
| AC-12 | `test_ac12_travel_limit_boundary` (45 → hyväksytään, 46 → `TRAVEL`), `test_ac12_limit_applies_to_route_via_office`, `test_ac12_limit_is_configurable` | yksikkö |
| AC-13 | `test_ac13_no_pets_cleaner_and_pet_home` (parametrit: lemmikki ja merkintä → `PETS` ja teksti "Ei lemmikkikohteisiin"; ilman lemmikkiä → ei syytä) | yksikkö |
| AC-14 | `test_ac14_all_broken_rules_listed_in_order`, `test_ac14_reason_texts` (jokaisen koodin tarkka teksti) | yksikkö |
| AC-15 | `test_ac15_familiarity_points` (0 → 0, 1 → 10, 3 → 30, 5 → 30 ja perustelut), `test_ac15_count_recent_visits_window_and_status` (ikkunan alkupäivä mukana, päivää aiemmin ei; vain `DONE`; vain kyseinen siivooja; keikan päivä ei) | yksikkö |
| AC-16 | `test_ac16_travel_points` (0 → 25, 12 → 19, 50 → 0, 60 → 0) | yksikkö |
| AC-17 | `test_ac17_punctuality_points_and_reason` (0 → 25 ja "Alkaa ajallaan", 45 → 13,75 ja "Alkaa 45 min myöhässä (klo 13.15)") | yksikkö |
| AC-18 | `test_ac18_key_points_by_access_type` (parametrit: neljä tapaa ja haltija = ehdokas) | yksikkö |
| AC-19 | `test_ac19_workload_points` (0 → 10, 150/480 → 6,88, 480/480 → 0 ja perustelut) | yksikkö |
| AC-20 | `test_ac20_total_is_sum_of_factors`, `test_ac20_order_and_tiebreakers` (tasapisteissä myöhästyminen, sitten siirtymä, sitten tunniste) | yksikkö |
| AC-21 | `test_ac21_same_input_same_output`, `test_ac21_config_changes_result` (siirtymäraja 45 → 30 karsii, `familiarity_max` muuttaa pisteitä ja järjestystä) | yksikkö |
| AC-22 | `test_ac22_door_confirmation_threshold` (parametrit: 29, 30 ja 31 min × neljä sisäänpääsytapaa) | yksikkö |
| AC-23 | `test_ac23_key_unavailable_when_holder_is_not_candidate` (ei karsita, 0 p, "Avain ei saatavilla", `key_available` False) | yksikkö |
| AC-24 | `test_ac24_lauttasaari_best_is_sari` | integraatio (tietokanta) |
| AC-25 | `test_ac25_leppavaara_best_starts_13_15_with_door_confirmation`, `test_ac25_same_after_sari_assigned_to_lauttasaari` (Lauttasaaren keikka Sarille tilaan `REASSIGNED` ennen laskentaa) | integraatio (tietokanta) |
| AC-26 | `test_ac26_kerava_candidates_have_no_key` (lisäksi vähintään yksi ehdokas, jos M-2 hyväksytään) | integraatio (tietokanta) |
| AC-27 | `test_ac27_nurmijarvi_has_no_candidates` (ehdokkaita 0, karsittuja 11 ja kaikilla syy) | integraatio (tietokanta) |
| E1 | `test_e1_no_other_jobs_uses_home_and_full_workload` | yksikkö |
| E2 | `test_e2_job_between_two_jobs_checks_both` | yksikkö |
| E3 | `test_e3_assigned_cleaner_not_listed` | yksikkö |
| E4 | `test_e4_inactive_cleaner_not_listed` | yksikkö |
| E5 | sisältyy testeihin AC-16 ja AC-17 (60 min → 0) | yksikkö |
| Säännöt | `test_domain_has_no_db_or_http_imports` (`app/domain/*.py` ei tuo `sqlalchemy`-, `fastapi`- eikä `app.db`-moduuleja) | yksikkö |
| Säännöt | `test_candidate_day_filters_status_and_target` (vain `SCHEDULED` ja `REASSIGNED`, ilman kohdekeikkaa) | yksikkö |

## Riskit ja hylätyt vaihtoehdot
**Riskit**
- **Datan säätö arpoo satunnaisdatan uudelleen.** Lukitukset muuttavat poolin sekoitusta. Analyysissä specin 001 testit menivät läpi (40 passed), mutta toteutuksessa ne ajetaan heti säädön jälkeen. Kehittäjän käsin tarkistamat esimerkit (esim. T4:n keikkamäärät) muuttuvat hieman.
- **Skenaario on "rakennettu".** Tiistai-iltapäivänä kaikilla muilla on keikka, ja Markon aamukeikka on poikkeuksellisen pitkä (9.00–12.30). Tarina on uskottava ("kaikilla on täyttä"), mutta arvioija voi huomata sen.
- **Liukulukujen pyöristys.** Matka-ajan `ceil` vaatii pyöristyksen ennen jakoa (ks. Logiikka), ja testi kattaa tasarajan.
- **Sijoitus suunniteltuun kohtaan.** Kohdekeikka sijoitetaan aina ehdokkaan päivään suunnitellun alkunsa kohdalle. Jos ehdokkaalla on keikka, joka alkaa ennen kohdekeikkaa mutta päättyy sen jälkeen, kohdekeikka siirtyy myöhemmäksi ja karsiutuu yleensä myöhästymisen takia. Vaihtoehtoista paikkaa toisen keikan jälkeen ei etsitä. Tämä on yksinkertaistus (suunnitelman luku 5.4).
- **Skenaariotestien hitaus.** Jokainen skenaariotesti luo esimerkkidatan (noin 0,3 s). Viisi testiä lisää ajoon noin 2 s.

**Hylätyt vaihtoehdot**
- **Specin AC-12 lieventäminen (raja vain suoralle matkalle) datan säädön sijaan.** Spec on hyväksytty, ja AC-25 vaatisi silti datan säätöä.
- **Domain lukee tietokantaa suoraan.** Rikkoo CLAUDE.md:n säännön puhtaista funktioista.
- **Skenaariotestit suoraan `build_seed_data()`-funktion olioista ilman tietokantaa.** Kevyempi, mutta silloin specin 004 tarvitsema tietokantaluku jäisi testaamatta.
- **Konfiguraatio ympäristömuuttujista.** Demossa riittää koodin oletus, ja testit voivat antaa oman `SelectionConfig`-olion. Ympäristömuuttujat lisäisivät validointia ilman hyötyä.
- **Tasomainen etäisyys (lat/lon kertoimin) haversinen sijaan.** Ero on tällä alueella alle prosentin, mutta haversine on "linnuntie" sellaisenaan.
- **Karsintasyyt pelkkänä tekstinä ilman koodia.** Testit ja käyttöliittymä joutuisivat jäsentämään tekstiä.

## Uudet päätökset
Lisätty tiedostoon `docs/paatokset.md` tilassa EHDOTUS:
- **P-021 Palvelukerros `app/services/`:** kokoaa domainin syötteet tietokannasta. Rajapinnat (004–) kutsuvat palvelua, ja domain pysyy puhtaana.
- **P-022 Valintalogiikan konfiguraatio koodissa:** `SelectionConfig`-dataclass oletusarvoineen, ei ympäristömuuttujia.

Ei uusia riippuvuuksia.
