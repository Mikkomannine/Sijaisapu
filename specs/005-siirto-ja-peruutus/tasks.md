---
spec: 005
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 005 – Tehtävät

Säännöt:
- Yksi tehtävä kerrallaan (`/sdd-impl 005`).
- Jokaisen tehtävän jälkeen kaikki testit menevät läpi.
- Hyväksytyssä listassa muuttuvat vain ruksit ja toteutusmerkinnät.

Huomioita:
- Uusia riippuvuuksia ei tarvita (design).
- **Järjestys: ensin data, sitten domain, backend ja lopuksi frontend.**
  - T1–T2 tekevät generaattorin vaihdon (M-5) ja skenaariodatan säädön. Data muuttuu kerran T1:ssä, ja T2:n lukitukset muuttavat vain omia paikkojaan (design).
  - T3–T7 tekevät tilasäännöt (M-1, M-3) ja puhtaat funktiot.
  - T8–T12 tekevät rajapinnat. Sovellus toimii koko ajan kuten ennen, ja uudet reitit näkyvät `/docs`-sivulla.
  - T13–T14 tekevät käyttöliittymän. Jokainen frontend-tehtävä jättää sivun toimivaan tilaan.
- **Tapahtuma tehdään samassa tehtävässä kuin toimenpide.** Siirto (T9) ja peruutus (T10) lisäävät tapahtumansa samassa transaktiossa. Väliaikaista tilaa ilman lokia ei synny.
- **Siirretyn ja perutun keikan viestit tulevat T11:ssä.** T9:n ja T10:n jälkeen siirretyn tai perutun keikan viestirajapinta vastaa vielä 409 (`JOB_NOT_REASSIGNED`), kuten specissä 004. Tämä on specin 004 nykyinen käytös eikä puolivalmis tila. Käyttöliittymää ei vielä ole.
- **Virhekoodit:** `test_job_error_codes` (`test_assignment_rules.py`) päivitetään siinä tehtävässä, joka muuttaa `JobErrorCode`-enumia: T9 lisää `RESCHEDULE_OPTION_NOT_AVAILABLE`, ja T11 vaihtaa `JOB_NOT_REASSIGNED` → `JOB_HAS_NO_MESSAGES` (M-2).
- **Generoidut tyypit päivitetään samassa tehtävässä.** Jokainen tehtävä, joka muuttaa API:a (T8–T11), ajaa komennon `npm run types`, jotta `npm run check` (`types:check`) pysyy vihreänä. Generoituja tiedostoja ei muokata käsin.
- **Specien 001–004 tekstit:** hyväksyttyjen muutosehdotusten tekstimuutokset (M-1: specin 002 sääntö, M-2: specin 004 AC-17, M-3: specin 003 AC-2 ja säännöt, M-5: specin 001 AC-5 "150–180 asiakasta") on tehty 2026-12-03 ennen tehtäviä. Tehtävät muuttavat koodia ja testejä. Specin 004 designin tarkistuslista (M-4) päivitetään T2:ssa.
- **Testit ensin.** Testit kirjoitetaan ennen toteutusta, ja niiden pitää epäonnistua oikeasta syystä. Testien nimet ovat designin testisuunnitelman mukaiset. Poikkeus on T12: sen skenaariotestit yhdistävät jo valmiit osat ja voivat mennä läpi heti. Jos ne epäonnistuvat, korjaus tehdään designin rajoissa.
- **API-testit** hakevat keikat ja siivoojat skenaarion nimillä (`job_by_customer`, `cleaner_by_name`), kirjaavat Lauran poissaolon API:n kautta (`record_laura_absence`) ja tarkistavat muuttumattomuuden funktiolla `snapshot`.
- **Skenaariotestit eivät lukitse tarkkoja aikoja.** AC-12 ja AC-13 tarkistavat vain specin vaatimat ominaisuudet (design, riskit).
- **Käyttöliittymä tarkistetaan käsin** designin tarkistuslistan kohdilla 1–8 (`npm run dev`). Toteutusmerkintään kirjataan, mitkä kohdat tarkistettiin.
- Jokaisen tehtävän lopuksi ajetaan `npm run check`, ja tiedostoon `docs/tekoalyloki.md` lisätään rivi.

## Tehtävät

### Data

- [x] **T1 – Generaattorin satunnaisvirrat siivoojittain ja asiakkaittain (M-5)** · AC: – (M-5, P-032, spec 001 AC-3 ja AC-5) · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/seed/generator.py`, `backend/tests/test_seed.py` ja `backend/tests/test_api_assign.py`. Generaattori: `_stream(*avain)` → `random.Random("20261208:…")`, kiertomallit siivoojan virrasta `("cleaner", nimi, "patterns")` painoilla `PATTERN_COUNTS` (lukittu paikka arpoo myös), vaihe `slot_index % 4`, asiakkaan tiedot, aika ja kesto virrasta `("customer", siivooja, viikonpäivä, paikka, indeksi)` ja historian sijaisarvonta saman avaimen `"substitutes"`-virrasta. Asiakkaita 157 ja keikkoja 940 (prototyypissä 157). Testit: `test_lock_changes_only_its_slot` (lisälukitus Petra L. ma aamu → `"____"`: asiakkaat ja tulevat keikat samat muualla, historiasta eroavat vain maanantaiaamujen sijaiskeikat) ja `test_streams_are_stable` (Koti Karjalainen, Mäntypolku 34 A, Matinkylä, 9.00, 150 min), molemmat kaatuivat ensin vanhalla generaattorilla. `test_ac13_assigned_job_adds_to_substitute_workload` lukee Sarin tiistain keikkojen keston kannasta. 64 passed (`test_seed.py`, `test_api_assign.py`). `npm run check` exit 0 (392 passed).
  - Sisältö (`seed/generator.py`, muutosehdotuksen M-5 mukaan):
    - virrat `random.Random(f"{SEED}:{avain}")`: siivoojan kiertomallit `("cleaner", nimi, "patterns")`, asiakkaan tiedot, aika ja kesto `("customer", siivooja, viikonpäivä, paikka, indeksi)` ja asiakkaan historian sijaisarvonta (`… , "substitutes"`)
    - malli arvotaan myös lukitulle paikalle, ja lukitus vain korvaa tuloksen
    - kiertomallin vaihe paikan järjestysnumerosta (`slot_index % 4`).
  - Specin 004 testi `test_ac13_assigned_job_adds_to_substitute_workload` lukee Sarin päivän keikkojen keston kannasta eikä oleta 150 min (design, riskit). Kriteeri ei muutu.
  - Asiakasmäärä tarkistetaan ja raportoidaan (prototyypissä 157). Jos se on alle 150, pysähdytään: painoista päätetään erikseen (M-5:n päätös), eikä testin rajaa muuteta.
  - Testit ensin (`test_seed.py`): `test_lock_changes_only_its_slot` (data ilman lukitusta ja testin lisäämän lukituksen kanssa: asiakkaat ja tulevat keikat samat lukittua paikkaa lukuun ottamatta, historiasta eroavat vain saman viikonpäivän saman paikan sijaiskeikat) ja `test_streams_are_stable` (kiinteä odotettu arvo yhdelle asiakkaalle).
  - Tiedostot: `backend/app/seed/generator.py`, `backend/tests/test_seed.py`, `backend/tests/test_api_assign.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py tests/test_api_assign.py` ja `npm run check` menevät läpi (koko sarja, myös specien 001–004 skenaariotestit).

- [x] **T2 – Skenaariodata: Lauran torstai- ja perjantai-iltapäivät vapaiksi, specin 004 tarkistuslista (M-4)** · AC: edellytys AC-12 · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/seed/scenario.py` (`FRIDAY = 4` ja lukitukset `(LAURA_NAME, THURSDAY, SLOT_B)` ja `(LAURA_NAME, FRIDAY, SLOT_B)` → `"____"` designin kommentilla), `backend/tests/test_seed.py` ja `specs/004-sijaisehdotukset-ja-vahvistus/design.md` (tarkistuslistan kohdat 1 ja 8, M-4). Asiakkaita 154 ja keikkoja 920 (prototyypissä 154). Testi: `test_scenario_laura_free_on_thursday_and_friday_afternoons` (Lauran omat keikat ja hänelle osoitetut tulevat keikat, spec 001 AC-9 mukana), kaatui ensin 20 keikalla. M-4:n esimerkit tarkistettiin API:n kautta ennen tekstimuutosta: Lauttasaari Sari T. 70.88 ("Käynyt kohteessa 3 kertaa") ja Hanna J. 41.5, karsittuja 9. Anna M.:n poissaolo to 10.12.: Koti Tuominen klo 13.00, sopivia 4 (Ville E., Tiina P., Jussi R. ja Hanna J.). 41 passed (`test_seed.py`, `test_scenario_laura.py`). `npm run check` exit 0 (393 passed).
  - Sisältö:
    - `seed/scenario.py`: `FRIDAY = 4` sekä lukitukset `(LAURA_NAME, THURSDAY, SLOT_B)` ja `(LAURA_NAME, FRIDAY, SLOT_B)` arvoon `"____"` designin kommentilla.
    - Asiakasmäärä tarkistetaan uudelleen ja raportoidaan (prototyypissä 154).
    - M-4: specin 004 designin käsin tehtävän tarkistuslistan kohdat 1 ja 8. Esimerkit (Anna M. to 10.12., Koti Tuominen, 4 sopivaa; Lauttasaari: Sari T. ja Hanna J., karsittuja 9) tarkistetaan ensin toteutetulla datalla API:n kautta. Jos ne poikkeavat, pysähdytään ja raportoidaan ennen tekstin muutosta.
  - Testit ensin (`test_seed.py`): `test_scenario_laura_free_on_thursday_and_friday_afternoons` (spec 001 AC-9 pätee yhä, eikä Lauralla ole keikkoja torstaisin ja perjantaisin klo 12 jälkeen).
  - Tiedostot: `backend/app/seed/scenario.py`, `backend/tests/test_seed.py`, `specs/004-sijaisehdotukset-ja-vahvistus/design.md`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py tests/test_scenario_laura.py` ja `npm run check` menevät läpi.

### Domain

- [x] **T3 – Siirretty keikka varaa ajan ja siirtyy poissaolossa jonoon (M-1, M-3)** · AC: AC-3 (M-1), M-3 · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/feasibility.py` (`_BUSY_STATUSES` + `RESCHEDULED`), `backend/app/domain/absences.py` (`AFFECTED_STATUSES` + `RESCHEDULED`), `backend/tests/test_feasibility.py`, `backend/tests/test_absence_rules.py` ja `backend/tests/test_api_absences.py`. Uudet testit: `test_rescheduled_job_is_busy`, `test_absence_affects_rescheduled_job` (4 tilaa) ja `test_api_absence_moves_rescheduled_job_to_queue` (Lauran torstain keikka `RESCHEDULED`-tilaan kantaan, poissaolo to 10.12. → `NEEDS_ACTION`, tekijä säilyy). Vanhan säännön lukinneet testit päivitettiin M-1:n ja M-3:n mukaan: `test_candidate_day_filters_status_and_target` (id 5 mukana), `test_ac2_is_affected_by_absence` (odotettu joukko), `test_ac3_jobs_in_other_statuses_unchanged` (`RESCHEDULED` pois parametreista) ja `test_ac2_affected_statuses_are_scheduled_and_reassigned`, joka nimettiin muotoon `test_ac2_affected_statuses_are_scheduled_reassigned_and_rescheduled`. 7 testiä kaatui ennen toteutusta. 140 passed (kolme tiedostoa). `npm run check` exit 0 (398 passed).
  - Sisältö:
    - `domain/feasibility.py`: `_BUSY_STATUSES` saa arvon `RESCHEDULED` (M-1).
    - `domain/absences.py`: `AFFECTED_STATUSES` saa arvon `RESCHEDULED` (M-3).
  - Nykyiset tulokset eivät muutu, koska datassa ei ole `RESCHEDULED`-keikkoja.
  - Testit ensin:
    - `test_feasibility.py`: `test_rescheduled_job_is_busy` (`candidate_day` sisältää `RESCHEDULED`-keikan)
    - `test_absence_rules.py`: `test_absence_affects_rescheduled_job` (parametrisoitu tila)
    - `test_api_absences.py`: `test_api_absence_moves_rescheduled_job_to_queue` (testi asettaa keikan tilaan `RESCHEDULED` suoraan kantaan, koska siirtorajapintaa ei vielä ole).
  - Tiedostot: `backend/app/domain/feasibility.py`, `backend/app/domain/absences.py`, `backend/tests/test_feasibility.py`, `backend/tests/test_absence_rules.py`, `backend/tests/test_api_absences.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_feasibility.py tests/test_absence_rules.py tests/test_api_absences.py` ja `npm run check` menevät läpi.

- [x] **T4 – Siirron hakuväli (domain)** · AC: AC-1, AC-2, AC-9 (avoin poissaolo) (yksikkö) · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/rescheduling.py` (uusi: `RescheduleConfig`, `RescheduleInput`, `DateWindow`, `RescheduleOption`, `RescheduleResult` ja `reschedule_window`), `backend/tests/domain_builders.py` (`reschedule_input`, oletuksena vakiosiivooja id 1 vapain päivin) ja `backend/tests/test_rescheduling.py` (uusi). Testit: `test_ac1_window_starts_on_weekday_after_absence`, `test_ac1_window_end` (5 tapausta), `test_ac1_horizon_relative_to_today_and_configurable`, `test_ac1_default_horizon_matches_plan_end`, `test_ac2_window_after_job_date_when_regular_not_absent` (ke → to, pe → ma ja toisen siivoojan poissaolo ohitetaan) ja `test_ac9_open_absence_gives_no_window` (avoin poissaolo, poissaolo jakson loppuun sekä alku lopun jälkeen). Testit kaatuivat ensin puuttuvaan moduuliin. 13 passed. `npm run check` exit 0 (411 passed).
  - Sisältö (`domain/rescheduling.py`, uusi):
    - `RescheduleConfig`, `RescheduleInput`, `DateWindow`, `RescheduleOption` ja `RescheduleResult` designin mukaan
    - `reschedule_window(job_date, regular_cleaner_id, absences, next_visit_date, today, data_end, config) -> DateWindow | None`: alku poissaolon loppupäivää tai keikan päivää seuraava arkipäivä, loppu pienin arvoista `today + horizon_days`, `data_end` ja `next_visit_date − 1`, siirto taaksepäin arkipäivään. Avoin poissaolo tai alku > loppu → `None`.
    - `tests/domain_builders.py`: `reschedule_input(...)`.
  - Testit ensin (`test_rescheduling.py`, uusi): `test_ac1_window_starts_on_weekday_after_absence`, `test_ac1_window_end` (parametrisoitu designin viidellä tapauksella), `test_ac1_horizon_relative_to_today_and_configurable`, `test_ac1_default_horizon_matches_plan_end`, `test_ac2_window_after_job_date_when_regular_not_absent` ja `test_ac9_open_absence_gives_no_window`.
  - Tiedostot: `backend/app/domain/rescheduling.py` (uusi), `backend/tests/domain_builders.py`, `backend/tests/test_rescheduling.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_rescheduling.py` ja `npm run check` menevät läpi.

- [x] **T5 – Sopivuus päivälle ja vakiosiivoojan ehdotukset (domain)** · AC: AC-1 (vain arkipäivät), AC-3, AC-4, AC-6, AC-7 (yksikkö) · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/rescheduling.py` (`_start_times`, `_reason`, `_fit`, `_workdays` ja `suggest_reschedule`, ehdotukset vain vakiosiivoojalta) ja `backend/tests/test_rescheduling.py`. `domain_builders.py` ei muuttunut. Testit: `test_ac1_only_weekdays_offered`, `test_ac3_travel_and_lateness_limits_do_not_apply`, `test_ac3_hard_rules_still_apply` (6 tapausta: ei estoa, poissa, seuraava keikka, enimmäistyöaika, työpäivän loppu ja lemmikki; työpäivä 9.00–11.30 ja siirtymä 0, joten kokeiltavia aikoja on yksi), `test_ac3_office_pickup_route_used`, `test_ac3_late_arrival_not_offered`, `test_ac4_original_time_preferred`, `test_ac4_earliest_half_hour_when_original_does_not_fit`, `test_ac4_one_option_per_day`, `test_ac6_option_fields_and_reason` (2 vakiosiivoojan tapausta, koko tulos) ja `test_ac7_key_with_regular_cleaner_only_regular_offered` (avain vakiosiivoojalla → vain hänen ehdotuksensa, avain muulla → ei ehdotuksia). Testit kaatuivat ensin puuttuvaan funktioon. 30 passed. `npm run check` exit 0 (428 passed).
  - Sisältö (`domain/rescheduling.py`):
    - `_fit(cleaner, day, …)`: aktiivisuus, poissaolo, `key_access`, `candidate_day`, kokeiltavat ajat (`preferred_start` ja sitten :00/:30 työpäivän alusta niin kauan kuin keikka mahtuu, ei kaksoiskappaleita), `plan_insertion`, hyväksyntä kun `lateness_min == 0` ja `exclusion_reasons` sisältää vain `TRAVEL` tai `LATENESS`, pisteet `score_factors`-funktiolla
    - `suggest_reschedule(input, estimator, config, reschedule)`: hakuväli, vakiosiivoojan sopivat päivät aikajärjestyksessä (enintään `max_options`), perustelu ("Vakiosiivooja" / "Siirtymä n min" + "sama kellonaika" / "alkaa klo …"). Täydennys tulee T6:ssa, joten tässä vaiheessa ehdotukset tulevat vain vakiosiivoojalta.
  - Testit ensin (`test_rescheduling.py`): `test_ac1_only_weekdays_offered`, `test_ac3_travel_and_lateness_limits_do_not_apply`, `test_ac3_hard_rules_still_apply` (parametrisoitu: poissa, ei ehdi seuraavalle, työpäivän loppu, enimmäistyöaika, lemmikki), `test_ac3_office_pickup_route_used`, `test_ac3_late_arrival_not_offered`, `test_ac4_original_time_preferred`, `test_ac4_earliest_half_hour_when_original_does_not_fit`, `test_ac4_one_option_per_day`, `test_ac6_option_fields_and_reason` (vakiosiivoojan tapaukset) ja `test_ac7_key_with_regular_cleaner_only_regular_offered`. AC-8:n testi kirjoitetaan T6:ssa, koska se odottaa muiden siivoojien ehdotuksia.
  - Tiedostot: `backend/app/domain/rescheduling.py`, `backend/tests/domain_builders.py`, `backend/tests/test_rescheduling.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_rescheduling.py` ja `npm run check` menevät läpi.

- [x] **T6 – Täydennys muilla siivoojilla ja determinismi (domain)** · AC: AC-5, AC-6 (täydennys), AC-8, AC-9 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/rescheduling.py` (siivoojat id-järjestyksessä, täydennys päivillä ilman vakiosiivoojan ehdotusta, paras järjestyksessä `(-pisteet, travel_min, cleaner_id)`, lopetus `max_options`-arvoon) ja `backend/tests/test_rescheduling.py`. Testit: `test_ac5_regular_first_then_filled_by_score` (siivooja 3 voittaa kahdella käynnillä pidemmästä siirtymästä huolimatta), `test_ac5_fill_tie_break` (2 tapausta: lyhyempi siirtymä, pienempi id), `test_ac5_at_most_three_on_distinct_days`, `test_ac6_option_fields_and_reason` (uusi täydennyksen tapaus "Siirtymä 25 min, sama kellonaika"), `test_ac8_inactive_regular_cleaner_skipped`, `test_ac9_empty_when_nothing_fits` ja `test_ac9_same_input_same_result` (myös käänteinen siivoojajärjestys). Kuusi testiä kaatui T5:n koodilla oikeasta syystä. AC-9:n testit menivät läpi jo ennen toteutusta, koska T5 täytti ne. 38 passed. `npm run check` exit 0 (436 passed).
  - Sisältö (`domain/rescheduling.py`): täydennys päivillä, joilla vakiosiivoojalla ei ole ehdotusta. Jokaiselle päivälle paras muista aktiivisista järjestyksessä `(-pisteet, travel_min, cleaner_id)`. Tuloksessa ensin vakiosiivoojan ja sitten täydennyksen ehdotukset aikajärjestyksessä, enintään 3, jokainen eri päivänä.
  - Testit ensin (`test_rescheduling.py`): `test_ac5_regular_first_then_filled_by_score`, `test_ac5_fill_tie_break`, `test_ac5_at_most_three_on_distinct_days`, `test_ac6_option_fields_and_reason` (täydennyksen tapaus "Siirtymä 25 min, sama kellonaika"), `test_ac8_inactive_regular_cleaner_skipped` (ehdotukset muilta), `test_ac9_empty_when_nothing_fits` ja `test_ac9_same_input_same_result`.
  - Tiedostot: `backend/app/domain/rescheduling.py`, `backend/tests/test_rescheduling.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_rescheduling.py` ja `npm run check` menevät läpi.

- [x] **T7 – Siirron ja peruutuksen viestit ja tapahtumat (domain)** · AC: AC-21, AC-22, AC-26 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/messages.py` (`VisitInfo.original_date`, `rescheduled_customer_message`, `cancelled_customer_message`, apufunktiot `_end_sentence` ja `_date_and_time`), `backend/app/domain/events.py` (`JOB_RESCHEDULED`, `JOB_CANCELLED`, `_rescheduled`, `_cancelled`), `backend/tests/test_messages.py` ja `backend/tests/test_events.py`. Lisäksi kehittäjän luvalla generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts` (`npm run types`), koska `AuditAction` on tapahtumalokin API-skeemassa ja `types:check` kaatui. Muutos on vain enumin kaksi arvoa. Testit: `test_rescheduled_customer_message_regular`, `test_rescheduled_customer_message_substitute` (2 tapausta, myös ilman `original_*`-kenttiä), `test_rescheduled_customer_message_name_ending` (3 tapausta), `test_cancelled_customer_message`, `test_describe_event` (+2: `rescheduled`, `cancelled`, vuosi päivissä designin mukaan) ja `test_audit_actions`. Testit kaatuivat ensin puuttuviin funktioihin ja toimintoihin. 38 passed (`test_messages.py`, `test_events.py`). `npm run check` exit 0 (445 passed).
  - Sisältö:
    - `domain/messages.py`: `VisitInfo.original_date` (oletus `None`), `rescheduled_customer_message(visit, cleaner_name, is_regular)` ja `cancelled_customer_message(visit)` designin teksteillä. Ei poissaolon syytä, ei toistettua pistettä nimen lopussa.
    - `domain/events.py`: `AuditAction.JOB_RESCHEDULED` ja `JOB_CANCELLED` sekä kuvaukset designin taulukon mukaan.
  - Testit ensin:
    - `test_messages.py`: `test_rescheduled_customer_message_regular`, `test_rescheduled_customer_message_substitute`, `test_rescheduled_customer_message_name_ending` ja `test_cancelled_customer_message` (koko teksti)
    - `test_events.py`: `test_describe_event` laajennetaan toiminnoilla `JOB_RESCHEDULED` ja `JOB_CANCELLED`, ja `test_audit_actions` päivitetään.
  - Tiedostot: `backend/app/domain/messages.py`, `backend/app/domain/events.py`, `backend/tests/test_messages.py`, `backend/tests/test_events.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_messages.py tests/test_events.py` ja `npm run check` menevät läpi.

### Backend

- [x] **T8 – `original_date` ja siirtoehdotukset `GET /api/jobs/{id}/reschedule-options`** · AC: AC-1 (API), AC-10, AC-11, AC-12, AC-13 · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/models/tables.py` (`Job.original_date`), `backend/app/services/views.py` (`JobView.original_date`, `RescheduleOptionView`, `RescheduleOptionsView`), `backend/app/services/schedule.py`, `backend/app/services/rescheduling.py` (uusi: `evaluate_reschedule_options`, `get_reschedule_options`), `backend/app/schemas/jobs.py` (`JobDetail.original_date`), `backend/app/schemas/rescheduling.py` (uusi), `backend/app/api/jobs.py` (`GET /jobs/{job_id}/reschedule-options`, hakuväli muunnetaan reitissä `DateWindowOut`-muotoon), generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts`, `backend/tests/test_api_reschedule.py` (uusi) sekä kehittäjän luvalla `backend/tests/test_api_assign.py` (`DETAIL_FIELDS` + `original_date`). Testit: `test_ac1_cancelled_next_visit_not_window_end` (ti 15.12. → pe 18.12.), `test_ac10_options_match_domain_result`, `test_ac11_unknown_job_is_404`, `test_ac11_options_for_job_in_any_status`, `test_ac12_nurmijarvi_three_options_first_laura` ja `test_ac13_kerava_options_only_laura`. Testit kaatuivat ensin puuttuvaan palveluun. Skenaariodata API:n kautta täsmää designin odotusarvoihin: Nurmijärvi Laura to 14.00, Laura pe 13.30 ja Ville E. ma 13.00. Kerava Laura to 12.00 ja pe 11.30. Lauttasaari Laura to 13.00, pe 12.30 ja Sari T. ma 9.00. 57 passed (`test_api_reschedule.py`, `test_api_day.py`, `test_api_queue.py`, `test_api_assign.py`). `npm run check` exit 0 (451 passed).
  - Sisältö:
    - `models/tables.py`: `Job.original_date: date | None` (P-030). `JobView.original_date` (`services/views.py`), täyttö `_job_views`-funktiossa (`services/schedule.py`) ja `JobDetail.original_date` (`schemas/jobs.py`).
    - `services/views.py`: `RescheduleOptionView` ja `RescheduleOptionsView`.
    - `services/rescheduling.py` (uusi): `evaluate_reschedule_options` (syötteet designin mukaan, `next_visit_date` ilman perutuja ja tehtyjä, `LookupError` puuttuvalle keikalle) ja `get_reschedule_options` (`end_time`, ei kirjoita).
    - `schemas/rescheduling.py` (uusi): `DateWindowOut`, `RescheduleOptionOut` ja `RescheduleOptionsResponse`.
    - `api/jobs.py`: `GET /jobs/{job_id}/reschedule-options` ja 404-kuvaus.
    - Tyypit generoidaan.
  - Testit ensin (`test_api_reschedule.py`, uusi): `test_ac1_cancelled_next_visit_not_window_end`, `test_ac10_options_match_domain_result`, `test_ac11_unknown_job_is_404`, `test_ac11_options_for_job_in_any_status`, `test_ac12_nurmijarvi_three_options_first_laura` ja `test_ac13_kerava_options_only_laura`.
  - Tiedostot: `backend/app/models/tables.py`, `backend/app/services/views.py`, `backend/app/services/schedule.py`, `backend/app/services/rescheduling.py` (uusi), `backend/app/schemas/jobs.py`, `backend/app/schemas/rescheduling.py` (uusi), `backend/app/api/jobs.py`, generoidut tyypit, `backend/tests/test_api_reschedule.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_api_reschedule.py tests/test_api_day.py tests/test_api_queue.py` ja `npm run check` menevät läpi.

- [x] **T9 – Siirto `POST /api/jobs/{id}/reschedule`** · AC: AC-14, AC-15, AC-16, AC-17, AC-20 (siirto), AC-26 (siirto) · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/assignment.py` (`RESCHEDULE_OPTION_NOT_AVAILABLE`), `backend/app/services/rescheduling.py` (`_check_actionable`, `reschedule_job`), `backend/app/schemas/rescheduling.py` (`RescheduleRequest`), `backend/app/api/jobs.py` (`POST /jobs/{job_id}/reschedule`, `_STATUS_BY_CODE` 409, `_RESCHEDULE_ERRORS`), generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts`, `backend/tests/test_api_reschedule.py` ja `backend/tests/test_assignment_rules.py` (`test_job_error_codes`). Testit: `test_ac14_reschedule_moves_job`, `test_ac15_taken_slot_rejected`, `test_ac15_rescheduled_job_blocks_slot` (ensimmäisillä ehdotuksilla: Kerava Lauralle to 10.12. klo 12.00, jolloin Nurmijärven vanha ehdotus to 10.12. → 409, ja uusista ehdotuksista Lauran 10.12. puuttuu; designin esimerkkiaika 13.00 ei vastaa toteutettua dataa), `test_ac15_not_an_option_rejected` (3 tapausta), `test_ac16_reschedule_needs_actionable_job` (toinen siirto ja seuraavan viikon `SCHEDULED`-keikka), `test_ac16_unknown_job_is_404`, `test_ac17_reschedule_event_keeps_previous_date_and_time`, `test_ac26_reschedule_event_details` (lisätiedot ja kuvaus) ja `test_ac20_rejected_action_changes_nothing` (4 siirron tapausta, koko snapshot). Testit kaatuivat ensin puuttuvaan reittiin (404 Not Found). 33 passed (`test_api_reschedule.py`, `test_assignment_rules.py`). `npm run check` exit 0 (465 passed).
  - Sisältö:
    - `domain/assignment.py`: `JobErrorCode.RESCHEDULE_OPTION_NOT_AVAILABLE`. `test_job_error_codes` päivitetään.
    - `services/rescheduling.py`: `reschedule_job` (tarkistusjärjestys 404 → `JOB_NOT_ACTIONABLE` → uudelleen lasketuista ehdotuksista täsmälleen yksi tai `RESCHEDULE_OPTION_NOT_AVAILABLE`), muutokset designin tietomallin mukaan (`original_date` ja `original_start_time` vain tyhjiin, `door_confirmed_at = None`, `messages_sent_at = None`, versio +1), tapahtuma `JOB_RESCHEDULED`, `commit()` tai `rollback()`.
    - `schemas/rescheduling.py`: `RescheduleRequest` (`extra="forbid"`).
    - `api/jobs.py`: `POST /jobs/{job_id}/reschedule`, `_STATUS_BY_CODE` ja virhekuvaukset.
    - Tyypit generoidaan.
  - Testit ensin (`test_api_reschedule.py`): `test_ac14_reschedule_moves_job`, `test_ac15_taken_slot_rejected`, `test_ac15_rescheduled_job_blocks_slot`, `test_ac15_not_an_option_rejected` (väärä aika, tuntematon ja ei-aktiivinen siivooja), `test_ac16_reschedule_needs_actionable_job`, `test_ac16_unknown_job_is_404`, `test_ac17_reschedule_event_keeps_previous_date_and_time`, `test_ac20_rejected_action_changes_nothing` (siirron tapaukset) ja `test_ac26_reschedule_event_details`.
  - Tiedostot: `backend/app/domain/assignment.py`, `backend/app/services/rescheduling.py`, `backend/app/schemas/rescheduling.py`, `backend/app/api/jobs.py`, generoidut tyypit, `backend/tests/test_api_reschedule.py`, `backend/tests/test_assignment_rules.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_reschedule.py tests/test_assignment_rules.py` ja `npm run check` menevät läpi.

- [x] **T10 – Peruutus `POST /api/jobs/{id}/cancel`** · AC: AC-18, AC-19, AC-20 (peruutus), AC-26 (peruutus) · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/services/rescheduling.py` (`cancel_job`, sama `_check_actionable` kuin siirrossa), `backend/app/api/jobs.py` (`POST /jobs/{job_id}/cancel`, `_CANCEL_ERRORS`), generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts` sekä `backend/tests/test_api_reschedule.py`. Testit: `test_ac18_cancel_marks_job_cancelled` (tila, versio, päivä, aika, tekijät, jono ja ke 9.12. Lauran rivi tilassa `CANCELLED_COMPANY`), `test_ac19_cancel_needs_actionable_job` (kahdesti ja `SCHEDULED`), `test_ac19_unknown_job_is_404`, `test_ac26_cancel_event_details` (lisätiedot `charged: false` ja kuvaus) ja `test_ac20_rejected_action_changes_nothing` (+3 peruutuksen tapausta; setup palauttaa pyynnön tai `None` peruutukselle). 7 testiä kaatui ensin puuttuvaan reittiin. 27 passed (`test_api_reschedule.py`). `npm run check` exit 0 (472 passed).
  - Sisältö:
    - `services/rescheduling.py`: `cancel_job` (404 → `JOB_NOT_ACTIONABLE`, `status = CANCELLED_COMPANY`, versio +1, `messages_sent_at = None`, tapahtuma `JOB_CANCELLED` (`charged: false`), `commit()` tai `rollback()`).
    - `api/jobs.py`: `POST /jobs/{job_id}/cancel` ja virhekuvaukset.
    - Tyypit generoidaan.
  - Testit ensin (`test_api_reschedule.py`): `test_ac18_cancel_marks_job_cancelled`, `test_ac19_cancel_needs_actionable_job`, `test_ac19_unknown_job_is_404`, `test_ac20_rejected_action_changes_nothing` (peruutuksen tapaukset lisätään parametreihin) ja `test_ac26_cancel_event_details`.
  - Tiedostot: `backend/app/services/rescheduling.py`, `backend/app/api/jobs.py`, generoidut tyypit, `backend/tests/test_api_reschedule.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_reschedule.py` ja `npm run check` menevät läpi.

- [x] **T11 – Siirretyn ja perutun keikan viestit (M-2)** · AC: AC-21, AC-22, AC-23, AC-24, AC-25 · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/app/domain/assignment.py` (`JOB_NOT_REASSIGNED` → `JOB_HAS_NO_MESSAGES`), `backend/app/services/messages.py` (`_job_with_messages`, `_drafts` tilan mukaan: `REASSIGNED` ennallaan, `RESCHEDULED` asiakas ja tekijä vain jos ei vakiosiivooja, `CANCELLED_COMPANY` asiakas), `backend/app/services/assignment.py` (`_visit_info` täyttää `original_date`), `backend/app/api/jobs.py` (`_STATUS_BY_CODE`, viestireittien virhekuvaukset), generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts`, `backend/tests/test_api_reschedule.py`, `backend/tests/test_api_messages.py` (`test_ac17_messages_need_reassigned_job` uuteen koodiin), `backend/tests/test_assignment_rules.py` (`test_job_error_codes`) sekä kehittäjän luvalla `backend/tests/test_api_logs.py` (yksi rivi uuteen koodiin). Testit: `test_ac21_reschedule_to_regular_customer_draft_only`, `test_ac21_reschedule_to_substitute_two_drafts` (Ville E. ma 14.12.), `test_ac22_cancel_customer_draft_only`, `test_ac23_send_rescheduled_and_cancelled_messages` (2 tapausta), `test_ac23_sender_can_be_replaced`, `test_ac24_messages_need_message_status` (4 tapausta) ja `test_ac25_reschedule_and_cancel_reset_messages_sent` (2 tapausta: Sari Lauttasaareen, viestit, Sarin poissaolo, siirto tai peruutus, lähetys onnistuu). 12 testiä kaatui ensin vanhaan koodiin ja puuttuviin luonnoksiin. 80 passed (`test_api_reschedule.py`, `test_api_messages.py`, `test_assignment_rules.py`, `test_api_logs.py`). `npm run check` exit 0 (484 passed).
  - Sisältö:
    - `domain/assignment.py`: `JOB_NOT_REASSIGNED` → `JOB_HAS_NO_MESSAGES` (M-2). `test_job_error_codes` päivitetään.
    - `services/messages.py`: `_drafts` tilan mukaan (`REASSIGNED` ennallaan, `RESCHEDULED`: asiakas ja tarvittaessa tekijä, `CANCELLED_COMPANY`: asiakas), virhe `JOB_HAS_NO_MESSAGES` ("Keikalla ei ole lähetettäviä viestejä.").
    - `services/assignment.py`: `_visit_info` täyttää kentän `original_date`.
    - `api/jobs.py`: `_STATUS_BY_CODE` ja viestireittien virhekuvaukset.
    - Specin 004 testi `test_ac17_messages_need_reassigned_job` odottaa koodia `JOB_HAS_NO_MESSAGES` (M-2).
    - Tyypit generoidaan.
  - Testit ensin (`test_api_reschedule.py`): `test_ac21_reschedule_to_regular_customer_draft_only`, `test_ac21_reschedule_to_substitute_two_drafts`, `test_ac22_cancel_customer_draft_only`, `test_ac23_send_rescheduled_and_cancelled_messages`, `test_ac23_sender_can_be_replaced`, `test_ac24_messages_need_message_status` ja `test_ac25_reschedule_and_cancel_reset_messages_sent`.
  - Tiedostot: `backend/app/domain/assignment.py`, `backend/app/services/messages.py`, `backend/app/services/assignment.py`, `backend/app/api/jobs.py`, generoidut tyypit, `backend/tests/test_api_reschedule.py`, `backend/tests/test_api_messages.py`, `backend/tests/test_assignment_rules.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_reschedule.py tests/test_api_messages.py tests/test_assignment_rules.py` ja `npm run check` menevät läpi.

- [x] **T12 – Skenaario P1 alusta loppuun (siirto ja peruutus)** · AC: AC-27 · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `backend/tests/test_api_reschedule.py`. Tuotantokoodi ei muuttunut. Testit: `test_ac27_nurmijarvi_reschedule_end_to_end` (jono [Saarela, Lehtimäki, Keränen], to 10.12. Lauran rivillä Nurminen `RESCHEDULED`, ke 9.12. Lauran rivillä ei Nurmista, viestilokissa yksi asiakasviesti, tapahtumat [MESSAGES_SENT, JOB_RESCHEDULED, ABSENCE_RECORDED]) ja `test_ac27_nurmijarvi_cancel_end_to_end` (sama jono, ke 9.12. Lauran rivillä `CANCELLED_COMPANY`, yksi asiakasviesti, tapahtumat [MESSAGES_SENT, JOB_CANCELLED, ABSENCE_RECORDED]). Kulku vain API:n kautta. Testit menivät läpi heti (tehtävän poikkeus). 41 passed (`test_api_reschedule.py`). `npm run check` exit 0 (486 passed).
  - Testit (`test_api_reschedule.py`): `test_ac27_nurmijarvi_reschedule_end_to_end` (jono [Saarela, Lehtimäki, Keränen], to 10.12. Lauran rivillä `RESCHEDULED`, ke 9.12. ei Nurmista, 1 viesti asiakkaalle, tapahtumat [MESSAGES_SENT, JOB_RESCHEDULED, ABSENCE_RECORDED]) ja `test_ac27_nurmijarvi_cancel_end_to_end` (ke 9.12. tilassa `CANCELLED_COMPANY`, tapahtumat [MESSAGES_SENT, JOB_CANCELLED, ABSENCE_RECORDED]).
  - Tuotantokoodi ei muutu, ellei testi paljasta virhettä. Korjaus tehdään designin rajoissa.
  - Tiedostot: `backend/tests/test_api_reschedule.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_reschedule.py` ja `npm run check` menevät läpi.

### Frontend

- [x] **T13 – Siirto sijaispaneelissa** · AC: AC-28, AC-29, AC-31 (siirto), AC-32 (siirretty) · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/api/hooks.ts` (tyypit, `useRescheduleOptions`, `useRescheduleJob`, `useCancelJob`), `frontend/src/components/RescheduleCancelActions.tsx` (uusi) ja `frontend/src/components/SubstitutePanel.tsx`. `useCancelJob` on valmiina T14:ää varten, ja *Peru* on poissa käytöstä. Komponentin `job`-propin tyyppi on `JobSummary`, koska ehdokasvastauksen keikka on sitä tyyppiä.
  - Käsitarkistuksessa löytyi puute: kun siirto hylätään ja keikka on jo poistunut jonosta, ehdotuslista poistuu ja sen virheviesti katoaa. Korjaus: `SubstitutePanel` näyttää siirron virheen paneelin tasolla, kun keikka ei ole `NEEDS_ACTION`-tilassa (designin tarkistuslistan kohta 7).
  - Käsitarkistus (`npm run dev` ja Claude in Chrome). Nollaus ja Lauran poissaolo ti 8.12.–ke 9.12. tehtiin API:n kautta:
    - Kohta 1: Lauttasaari → "Muut vaihtoehdot", *Siirrä* ja *Peru* tavallisella tyylillä.
    - Kohta 2: Nurmijärvi → "Sopivaa sijaista ei löytynyt." ja keltainen laatikko, jossa *Siirrä* ja *Peru* korostettuina, karsitut (11).
    - Kohdat 3 ja 8: kolme ehdotusta, ensimmäinen "to 10.12. klo 14.00–17.00 · Laura K." ja "Vakiosiivooja". "Siirrä valittuun aikaan" oli poissa käytöstä ennen valintaa. Tuplaklikkaus → "Siivous siirretty to 10.12. klo 14.00.", laskuri 3, yksi luonnos asiakkaalle, ja tapahtumalokissa yksi `JOB_RESCHEDULED`.
    - Kohta 4: lähetys → viestiloki (1) ja tapahtumaloki (4). To 10.12. päivänäkymässä Nurminen violettina Lauran rivillä klo 14.00–17.00.
    - Kohta 6: Kerava → *Siirrä* → vain Laura K.:n ehdotus (pe 11.12. klo 11.30–14.00).
    - Kohta 7: kaksi välilehteä, siirto ensimmäisessä. Toisessa välilehdessä siirto toiseen Lauran aikaan → 409, paneelissa "Keikka ei ole työjonossa. Päivitä näkymä.", ja paneeli päivittyi tilaan *Siirretty*. Tapahtumalokissa yksi siirto.
  - `npm run check` exit 0 (486 passed). Frontendissä ei ole testiajuria, joten AC:t tarkistettiin käsin.
  - Sisältö:
    - `api/hooks.ts`: tyypit (`RescheduleOptionsResponse`, `RescheduleOptionOut`, `RescheduleRequest`, `DateWindowOut`), `useRescheduleOptions(jobId, enabled)` (`refetchOnMount: 'always'`, `retry: false`), `useRescheduleJob(jobId)` ja `useCancelJob(jobId)` (`onSettled` → `invalidateQueries()`).
    - `RescheduleCancelActions.tsx` (uusi): korostettu tila (keltainen laatikko, ensisijaiset painikkeet) ja tavallinen tila ("Muut vaihtoehdot"). *Siirrä* avaa ehdotuslistan: lataus, virhe ja "Yritä uudelleen", valittavat kortit (päivä, aika, siivooja, "Vakiosiivooja", perustelu), valinta tuoreesta datasta, "Siirrä valittuun aikaan" `useSingleFlight`-lukon kautta, tekstit tyhjälle listalle ja tyhjälle hakuvälille, virheen `detail`. *Peru*-painike näkyy, mutta sen modaali tulee T14:ssä (painike on tässä vaiheessa poissa käytöstä).
    - `SubstitutePanel.tsx`: mutaatiot paneelissa, `RescheduleCancelActions` `NEEDS_ACTION`-keikalle (`highlighted = candidates.length === 0`), `RESCHEDULED`-tilassa ilmoitus "Siivous siirretty … klo …." ja `JobMessages`, `JobHeader` näyttää tekijän muissa kuin `NEEDS_ACTION`-tilassa.
  - Käsin (`npm run dev`): tarkistuslistan kohdat 1–4, 6, 7 ja 8.
  - Tiedostot: `frontend/src/api/hooks.ts`, `frontend/src/components/RescheduleCancelActions.tsx` (uusi), `frontend/src/components/SubstitutePanel.tsx`
  - Tarkistus: `npm run check` menee läpi ja käsitarkistuksen kohdat on kirjattu.

- [x] **T14 – Peruutus sijaispaneelissa ja perutun keikan esitys** · AC: AC-30, AC-31 (peruutus), AC-32 (peruttu) · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/components/RescheduleCancelActions.tsx` (*Peru* → `ConfirmDialog`, vahvistus `useSingleFlight`-lukon kautta, painike poissa käytöstä pyynnön aikana ja onnistumisen jälkeen, virheen `detail`), `frontend/src/components/SubstitutePanel.tsx` (`useCancelJob` paneelissa, `CANCELLED_COMPANY`-tilassa "Siivous peruttu." ja `JobMessages`, hylätyn peruutuksen virhe paneelin tasolla kuten siirrossa T13:ssa) ja `frontend/src/components/Timeline.tsx` (perutun keikan asiakasrivi `line-through`). `labels.ts` ei muuttunut.
  - Käsitarkistus (`npm run dev` ja Claude in Chrome), kohta 5. Nollaus ja poissaolo tehtiin API:n kautta:
    - Nurmijärvi → *Peru* → modaali "Peru siivous?" ja "Koti Nurminen ke 9.12. klo 13.00 perutaan yrityksen syystä. Asiakasta ei veloiteta."
    - *Peruuta* → modaali sulkeutui, keikka pysyi tilassa *Vaatii toimenpiteen*, eikä tapahtumia tullut.
    - *Peru* → *Peru siivous* → "Siivous peruttu.", tila *Peruttu*, "Tekijä: Laura K." ja asiakkaan luonnos, jossa "eikä peruutuksesta veloiteta". Tapahtumalokissa yksi `JOB_CANCELLED`.
    - Ke 9.12. aikajanalla keikka harmaana ja yliviivattuna Lauran rivillä, `title`-tekstissä "Peruttu".
  - `npm run check` exit 0 (486 passed). Frontendissä ei ole testiajuria, joten AC:t tarkistettiin käsin.
  - Sisältö:
    - `RescheduleCancelActions.tsx`: *Peru* avaa `ConfirmDialog`-modaalin ("Peru siivous?", viesti asiakkaan nimellä, päivällä ja ajalla sekä "Asiakasta ei veloiteta.", `confirmLabel` "Peru siivous"). Vahvistus `useSingleFlight`-lukon kautta, painike poissa käytöstä pyynnön ajan, virheen `detail`.
    - `SubstitutePanel.tsx`: `CANCELLED_COMPANY`-tilassa ilmoitus "Siivous peruttu." ja `JobMessages`.
    - `Timeline.tsx`: perutun keikan asiakasrivi yliviivattuna (`line-through`). `labels.ts` ei muutu.
  - Käsin (`npm run dev`): tarkistuslistan kohta 5.
  - Tiedostot: `frontend/src/components/RescheduleCancelActions.tsx`, `frontend/src/components/SubstitutePanel.tsx`, `frontend/src/components/Timeline.tsx`
  - Tarkistus: `npm run check` menee läpi ja käsitarkistuksen kohta on kirjattu.

## Kattavuus

| AC | Tehtävät |
|---|---|
| AC-1 | T4, T5, T8 |
| AC-2 | T4 |
| AC-3 | T3, T5 |
| AC-4 | T5 |
| AC-5 | T6 |
| AC-6 | T5, T6 |
| AC-7 | T5 |
| AC-8 | T6 |
| AC-9 | T4, T6 |
| AC-10 | T8 |
| AC-11 | T8 |
| AC-12 | T2, T8 |
| AC-13 | T8 |
| AC-14 | T9 |
| AC-15 | T9 |
| AC-16 | T9 |
| AC-17 | T9 |
| AC-18 | T10 |
| AC-19 | T10 |
| AC-20 | T9, T10 |
| AC-21 | T7, T11 |
| AC-22 | T7, T11 |
| AC-23 | T11 |
| AC-24 | T11 |
| AC-25 | T11 |
| AC-26 | T7, T9, T10 |
| AC-27 | T12 |
| AC-28 | T13 |
| AC-29 | T13 |
| AC-30 | T14 |
| AC-31 | T13, T14 |
| AC-32 | T13, T14 |
| M-1 | T3 |
| M-2 | T11 |
| M-3 | T3 |
| M-4 | T2 |
| M-5 | T1 |
