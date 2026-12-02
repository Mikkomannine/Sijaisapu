---
spec: 002
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 002 – Tehtävät

Säännöt:
- Yksi tehtävä kerrallaan (`/sdd-impl 002`).
- Jokaisen tehtävän jälkeen kaikki testit menevät läpi.
- Hyväksytyssä listassa muuttuvat vain ruksit ja toteutusmerkinnät.

Huomioita:
- Uusia riippuvuuksia ei tarvita. OpenAPI-skeema ja generoidut tyypit eivät muutu, joten `npm run types:check` pysyy vihreänä.
- **M-1 on hyväksytty** (kehittäjän päätös 2026-12-02), joten T1 säätää esimerkkidatan `muutokset.md`:n mukaisesti.
- **M-2 on hyväksytty** (kehittäjän päätös 2026-12-02), joten T8:n Kerava-testi vaatii lisäksi vähintään yhden sopivan ehdokkaan.
- Domain-moduulit kasvavat järjestyksessä travel → mallit ja säännöt → sovitus → karsinta → pisteytys → kokoaminen. Jokainen tehtävä lisää valmiin, testatun funktion, eikä mikään sovelluksen osa kutsu domainia ennen T8:aa. Sovellus toimii siksi koko ajan kuten ennen.
- Testit kirjoitetaan ensin, ja niiden pitää epäonnistua oikeasta syystä ennen toteutusta. Testien nimet ovat designin testisuunnitelman mukaiset.
- Jokaisen tehtävän lopuksi ajetaan `npm run check`, ja tiedostoon `docs/tekoalyloki.md` lisätään rivi.

## Tehtävät

- [x] **T1 – Esimerkkidatan säätö (M-1)** · AC: edellytys AC-24–AC-27 · Koko: S
  - Sisältö designin kohdan "Esimerkkidatan säätö" mukaan:
    - Sari T.:n kotialue Munkkiniemi
    - `MARKO_NAME` ja `SUPPORTING_CUSTOMERS` (Koti Pitkänen, ti 9.00–12.30)
    - uudet lukitukset `LOCKED_PATTERNS`-sanakirjaan
    - `scenario_by_slot` kattaa myös tukiasiakkaat.
  - Testit: ei uusia testejä. Specin 001 testit (`test_seed.py`, `test_api_demo.py`) varmistavat, että data on yhä eheä. Skenaarion vaikutus testataan T8:ssa.
  - Tiedostot: `backend/app/seed/reference.py`, `backend/app/seed/scenario.py`, `backend/app/seed/generator.py`
  - Tarkistus: `npm run check` menee läpi. Lisäksi tulostetaan käsin `build_seed_data()`:sta Sari T.:n kotialue (Munkkiniemi), Marko N.:n keikat ti 8.12. (vain 9.00–12.30 Pitäjänmäellä), Ville E.:n keikat ke 9.12. (ei yhtään) ja keikkojen määrä (analyysissä 956).
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/seed/reference.py`, `backend/app/seed/scenario.py` ja `backend/app/seed/generator.py`. Testit: ei uusia. `npm run check` exit 0 (69 passed). Käsin: Sari T.:n kotialue on Munkkiniemi, Marko N.:lla ti 8.12. on vain Koti Pitkänen 9.00 (210 min, Pitäjänmäki), Ville E.:llä ke 9.12. ei keikkoja, ja ti 8.12. iltapäivällä keikka on kaikilla muilla paitsi Markolla. Asiakkaita on 170 ja keikkoja 956.

- [x] **T2 – Matka-aika-arvio** · AC: AC-1, AC-2 · Koko: S
  - Sisältö: `Point`, `haversine_km`, `minutes_for_distance` (pyöristys kuuteen desimaaliin ennen `ceil`-kutsua), `TravelEstimator` (Protocol) ja `DemoTravelEstimator`.
  - Testit ensin: `test_ac1_minutes_for_distance` (myös tasaraja 20 × 35 / 78 km → 25), `test_ac1_haversine_one_degree_latitude`, `test_ac1_demo_estimator_seed_areas` ja `test_ac2_same_point_is_parking_only`.
  - Tiedostot: `backend/app/domain/travel.py`, `backend/tests/test_travel.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_travel.py` ja `npm run check` menevät läpi.
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/travel.py` (uusi) ja `backend/tests/test_travel.py` (uusi). Testit: `test_ac1_minutes_for_distance` (5 parametria), `test_ac1_haversine_one_degree_latitude`, `test_ac1_demo_estimator_seed_areas` (3 parametria, myös Munkkiniemi → Pitäjänmäki 15) ja `test_ac2_same_point_is_parking_only`, yhteensä 10 passed. `npm run check` exit 0 (79 passed).

- [x] **T3 – Syöte- ja tulosmallit, konfiguraatio, apusäännöt ja muotoilut** · AC: AC-5 (`is_absent_on`), AC-15 (`count_recent_visits`), AC-22 (`door_confirmation_required`) · Koko: M
  - Sisältö:
    - `selection_models.py`: kaikki designin dataclassit, `ExclusionCode` ja `FactorKey`
    - `rules.py`: `SelectionConfig`, `DEFAULT_CONFIG`, `is_absent_on`, `count_recent_visits`, `KeyAccess`, `key_access` ja `door_confirmation_required`
    - `texts.py`: `format_clock` ja `format_duration`
    - testien rakentajat `cleaner()`, `site()`, `day_job()` ja `selection_input()` sekä `FixedTravelEstimator`.
  - Testit ensin: `test_ac5_is_absent_on`, `test_ac15_count_recent_visits_window_and_status` ja `test_ac22_door_confirmation_threshold` (sääntöfunktio: 29, 30 ja 31 min × neljä sisäänpääsytapaa). Muotoilut testataan T5:n ja T6:n tarkoilla tekstitesteillä.
  - Tiedostot: `backend/app/domain/selection_models.py`, `backend/app/domain/rules.py`, `backend/app/domain/texts.py`, `backend/tests/domain_builders.py`, `backend/tests/test_feasibility.py`, `backend/tests/test_scoring.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_feasibility.py tests/test_scoring.py` ja `npm run check` menevät läpi.
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/selection_models.py`, `backend/app/domain/rules.py`, `backend/app/domain/texts.py`, `backend/tests/domain_builders.py`, `backend/tests/test_feasibility.py` ja `backend/tests/test_scoring.py` (kaikki uusia). Testit: `test_ac5_is_absent_on` (6 parametria), `test_ac15_count_recent_visits_window_and_status` ja `test_ac22_door_confirmation_threshold` (12 parametria), yhteensä 19 passed. `npm run check` exit 0 (98 passed).

- [x] **T4 – Ehdokkaan päivä ja keikan sovitus** · AC: AC-3, AC-6, AC-7 · Koko: M
  - Sisältö: `candidate_day` ja `plan_insertion` sekä tulostyyppi `Insertion` (lähtöpiste, `direct_min`, `travel_min`, alku, myöhästyminen, loppu, `booked_min`, `next` ja `next_travel_min`).
  - Testit ensin: `test_candidate_day_filters_status_and_target`, `test_ac6_first_job_starts_from_home_at_workday_start`, `test_ac7_previous_job_end_travel_and_break` ja `test_ac3_key_office_route_goes_via_office` (siirtymä 30 ja suora 15. "+15 min" -perustelu tarkistetaan T6:ssa).
  - Tiedostot: `backend/app/domain/feasibility.py`, `backend/tests/test_feasibility.py`, `backend/tests/test_travel.py`, `backend/tests/domain_builders.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_feasibility.py tests/test_travel.py` ja `npm run check` menevät läpi.
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/feasibility.py` (uusi), `backend/tests/test_feasibility.py` ja `backend/tests/test_travel.py`. `domain_builders.py` ei muuttunut. Testit: `test_candidate_day_filters_status_and_target`, `test_ac6_first_job_starts_from_home_at_workday_start` (2 parametria), `test_ac7_previous_job_end_travel_and_break` (2 parametria) ja `test_ac3_key_office_route_goes_via_office`. `test_feasibility.py` ja `test_travel.py` yhteensä 22 passed. `npm run check` exit 0 (104 passed).

- [x] **T5 – Karsintaehdot ja -syyt** · AC: AC-8, AC-9, AC-10, AC-11, AC-12, AC-13, AC-14 · Koko: M
  - Sisältö: `exclusion_reasons` designin järjestyksessä ja teksteillä. Rajat ovat tiukkoja (`>`).
  - Testit ensin: `test_ac8_next_job_boundary`, `test_ac9_workday_end_boundary`, `test_ac10_lateness_limit_boundary`, `test_ac10_limit_is_configurable`, `test_ac11_work_hours_limit_boundary`, `test_ac12_travel_limit_boundary`, `test_ac12_limit_applies_to_route_via_office`, `test_ac12_limit_is_configurable`, `test_ac13_no_pets_cleaner_and_pet_home`, `test_ac14_all_broken_rules_listed_in_order`, `test_ac14_reason_texts` ja `test_e2_job_between_two_jobs_checks_both`.
  - Tiedostot: `backend/app/domain/feasibility.py`, `backend/tests/test_feasibility.py`, `backend/tests/domain_builders.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_feasibility.py` ja `npm run check` menevät läpi.
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/feasibility.py` ja `backend/tests/test_feasibility.py`. `domain_builders.py` ei muuttunut. Testit: kaikki 12 tehtävälistan testiä, ja rajatapaukset on parametrisoitu. `test_feasibility.py` 31 passed. `npm run check` exit 0 (124 passed).

- [x] **T6 – Pisteytys ja perustelut** · AC: AC-15, AC-16, AC-17, AC-18, AC-19 · Koko: M
  - Sisältö: `score_factors` (viisi tekijää kiinteässä järjestyksessä, `round(x, 2)` ja negatiivinen arvo nostetaan nollaan) ja perustelutekstit designin mukaan, myös "Avain: nouto toimistolta +N min".
  - Testit ensin: `test_ac15_familiarity_points`, `test_ac16_travel_points` (myös E5: 60 min → 0), `test_ac17_punctuality_points_and_reason`, `test_ac18_key_points_by_access_type` (myös `KEY_OFFICE`-perustelu "+15 min" AC-3:n esimerkillä) ja `test_ac19_workload_points`.
  - Tiedostot: `backend/app/domain/scoring.py`, `backend/tests/test_scoring.py`, `backend/tests/domain_builders.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_scoring.py` ja `npm run check` menevät läpi.
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/scoring.py` (uusi), `backend/tests/test_scoring.py` ja `backend/tests/domain_builders.py` (rakentaja `insertion()`). Testit: `test_ac15_familiarity_points`, `test_ac16_travel_points` (myös E5), `test_ac17_punctuality_points_and_reason`, `test_ac18_key_points_by_access_type` ja `test_ac19_workload_points`. Lisäksi erilliset `test_ac15_factors_have_fixed_order_labels_and_maximums` ja `test_ac18_key_office_reason_tells_extra_time` (AC-3:n esimerkki `plan_insertion`-funktion kautta, "+15 min"). `test_scoring.py` 32 passed. `npm run check` exit 0 (143 passed).

- [x] **T7 – Ehdokkaiden kokoaminen ja järjestys** · AC: AC-4, AC-5, AC-20, AC-21, AC-22, AC-23 · Koko: M
  - Sisältö: `rank_candidates`:
    - E3 ja E4 ohitetaan
    - poissaolo on ainoa syy
    - sovitus → karsinta → pisteytys
    - `door_confirmation_required` ja `key_available` tulevat ehdokkaalle
    - ehdokkaat järjestetään avaimella `(-total, lateness_min, travel_min, cleaner_id)`, ja karsitut tunnisteen mukaan.
  - Testit ensin:
    - tiedostossa `test_candidates.py`: `test_ac20_total_is_sum_of_factors`, `test_ac20_order_and_tiebreakers`, `test_ac21_same_input_same_output`, `test_ac21_config_changes_result` ja `test_domain_has_no_db_or_http_imports`
    - tiedostossa `test_feasibility.py`: `test_ac5_absent_candidate_has_only_absent_reason`, `test_e1_no_other_jobs_uses_home_and_full_workload`, `test_e3_assigned_cleaner_not_listed` ja `test_e4_inactive_cleaner_not_listed`
    - tiedostossa `test_scoring.py`: `test_ac23_key_unavailable_when_holder_is_not_candidate`. Lisäksi `test_ac22_door_confirmation_threshold` laajennetaan tarkistamaan ehdokkaan merkintä `rank_candidates`-funktion kautta.
    - tiedostossa `test_travel.py`: `test_ac4_fixed_estimator_drives_result`.
  - Tiedostot: `backend/app/domain/candidates.py`, `backend/tests/test_candidates.py`, `backend/tests/test_feasibility.py`, `backend/tests/test_scoring.py`, `backend/tests/test_travel.py`, `backend/tests/domain_builders.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_candidates.py tests/test_feasibility.py tests/test_scoring.py tests/test_travel.py` ja `npm run check` menevät läpi.
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/candidates.py` ja `backend/tests/test_candidates.py` (uusia) sekä `backend/tests/test_feasibility.py`, `backend/tests/test_scoring.py` ja `backend/tests/test_travel.py`. `domain_builders.py` ei muuttunut. Testit: kaikki tehtävälistan testit. `test_ac22_door_confirmation_threshold` tarkistaa merkinnän nyt myös `rank_candidates`-funktion kautta, ja `test_ac23_…` on parametrisoitu kolmella haltijalla. Neljä testitiedostoa 87 passed. `npm run check` exit 0 (156 passed).

- [x] **T8 – Palvelukerros ja skenaario "Laura K. sairastuu"** · AC: AC-24, AC-25, AC-26, AC-27 · Koko: M
  - Sisältö: `evaluate_job_candidates` (keikka, siivoojat, päivän keikat ja sijainnit yhdellä joinilla, menneet käynnit, päivän poissaolot, toimisto vakioista ja `LookupError`, jos keikkaa ei ole). Kerros vain lukee.
  - Testit ensin: tiedostossa `test_scenario_laura.py` on fixture, joka luo jokaiselle testille oman kannan esimerkkidatalla ja Lauran poissaololla 8.–9.12. Testit:
    - `test_ac24_lauttasaari_best_is_sari`
    - `test_ac25_leppavaara_best_starts_13_15_with_door_confirmation`
    - `test_ac25_same_after_sari_assigned_to_lauttasaari`
    - `test_ac26_kerava_candidates_have_no_key` (lisäksi vähintään yksi sopiva ehdokas, M-2)
    - `test_ac27_nurmijarvi_has_no_candidates`.

    Keikat haetaan asiakkaan nimellä ja päivällä.
  - Tiedostot: `backend/app/services/__init__.py`, `backend/app/services/candidates.py`, `backend/tests/test_scenario_laura.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_scenario_laura.py` ja `npm run check` menevät läpi. Jos jokin skenaariotesti ei mene läpi säädetyllä datalla, pysähdytään ja kirjataan muutosehdotus (spec, Säännöt ja oletukset).
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/services/__init__.py`, `backend/app/services/candidates.py` ja `backend/tests/test_scenario_laura.py` (uusia). Testit: viisi tehtävälistan skenaariotestiä ja lisäksi `test_missing_job_raises_lookup_error`. AC-24-testi tarkistaa myös, että kanta on kutsun jälkeen ennallaan. `test_scenario_laura.py` 6 passed. `npm run check` exit 0 (162 passed). Käsin: Sari T. 70,88 p klo 9.00, Marko N. klo 13.15 ja oven avauksen varmistus, Kerava: Ville E. ilman avainta, Nurmijärvi: 0 ehdokasta ja 11 karsittua.

## Kattavuus

| AC | Tehtävät |
|---|---|
| AC-1 | T2 |
| AC-2 | T2 |
| AC-3 | T4, T6 |
| AC-4 | T7 |
| AC-5 | T3, T7 |
| AC-6 | T4 |
| AC-7 | T4 |
| AC-8 | T5 |
| AC-9 | T5 |
| AC-10 | T5 |
| AC-11 | T5 |
| AC-12 | T5 |
| AC-13 | T5 |
| AC-14 | T5 |
| AC-15 | T3, T6 |
| AC-16 | T6 |
| AC-17 | T6 |
| AC-18 | T6 |
| AC-19 | T6 |
| AC-20 | T7 |
| AC-21 | T7 |
| AC-22 | T3, T7 |
| AC-23 | T7 |
| AC-24 | T1, T8 |
| AC-25 | T1, T8 |
| AC-26 (ja M-2) | T1, T8 |
| AC-27 | T8 |
| E1 | T7 |
| E2 | T5 |
| E3 | T7 |
| E4 | T7 |
| E5 | T6 |

Kaikki hyväksymiskriteerit AC-1–AC-27 ja poikkeustilanteet E1–E5 ovat katettuja. P1, P2 ja P3 katetaan kriteerien AC-27, AC-22 ja AC-25 sekä AC-23 ja AC-26 kautta.
