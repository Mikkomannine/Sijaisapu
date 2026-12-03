---
spec: 004
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 004 – Tehtävät

Säännöt:
- Yksi tehtävä kerrallaan (`/sdd-impl 004`).
- Jokaisen tehtävän jälkeen kaikki testit menevät läpi.
- Hyväksytyssä listassa muuttuvat vain ruksit ja toteutusmerkinnät.

Huomioita:
- Uusia riippuvuuksia ei tarvita (design).
- **Järjestys: ensin domain, sitten backend ja lopuksi frontend.** T1–T3 tekevät puhtaat funktiot. T4–T10 tekevät rajapinnat. Sovellus toimii koko ajan kuten ennen, ja uudet reitit näkyvät `/docs`-sivulla. T11–T15 tekevät käyttöliittymän. Jokainen frontend-tehtävä jättää sivun toimivaan tilaan.
- **Tapahtumaloki tehdään ennen toimenpiteitä (T4).** Vahvistus, lähetys ja kysymys lisäävät tapahtumansa samassa tehtävässä, jossa ne toteutetaan. Väliaikaista tilaa ilman lokia ei synny.
- **Generoidut tyypit päivitetään samassa tehtävässä.** Jokainen tehtävä, joka muuttaa API:a (T4–T6, T8 ja T9), ajaa komennon `npm run types`, jotta `npm run check` (`types:check`) pysyy vihreänä. Generoituja tiedostoja (`frontend/openapi.json`, `frontend/src/api/schema.d.ts`) ei muokata käsin.
- **Testit ensin.** Testit kirjoitetaan ennen toteutusta, ja niiden pitää epäonnistua oikeasta syystä. Testien nimet ovat designin testisuunnitelman mukaiset. Poikkeus on T7 ja T10: niiden integraatio- ja skenaariotestit yhdistävät jo valmiit osat ja voivat mennä läpi heti. Jos ne epäonnistuvat, korjaus tehdään designin rajoissa.
- **Testit kirjoitetaan rajapinnan kautta.** API-testit hakevat keikat ja siivoojat skenaarion nimillä (`app.seed.scenario`) funktioilla `job_by_customer` ja `cleaner_by_name`. Skenaariotestit kirjaavat Lauran poissaolon API:n kautta (`record_laura_absence`). Muuttumattomuus tarkistetaan funktiolla `tests.helpers.snapshot`.
- **Käyttöliittymä tarkistetaan käsin.** AC-25–AC-30 tarkistetaan komennolla `npm run dev` designin tarkistuslistan kohdilla 1–7. Toteutusmerkintään kirjataan, mitkä kohdat tarkistettiin.
- Jokaisen tehtävän lopuksi ajetaan `npm run check`, ja tiedostoon `docs/tekoalyloki.md` lisätään rivi.

## Tehtävät

### Domain

- [x] **T1 – Vahvistuksen esteet ja virhekoodit (domain)** · AC: AC-6, AC-9, AC-11 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/assignment.py` (uusi), `backend/app/domain/texts.py` ja `backend/tests/test_assignment_rules.py` (uusi). Testit: `test_assignment_violation_order` (7 tapausta: karsittu kahdella syyllä, ei ehdokas, avain haltijalla ja tuntemattomalla haltijalla, ovi ilman kuittausta ja kuittauksella sekä kunnossa; koodi, koko viesti ja palautettu ehdokas), `test_assignment_violation_threshold_in_message`, `test_job_error_codes` (11 koodia, `CLEANER_INACTIVE` mukana M-2:n mukaan) ja `test_format_time_fi` (3 tapausta). 12 passed. `npm run check` exit 0 (296 passed).
  - Sisältö:
    - `JobErrorCode` (StrEnum, designin taulukon 11 koodia) ja `RuleViolation` (`domain/assignment.py`)
    - `assignment_violation(result, cleaner_id, cleaner_name, *, door_confirmed, key_holder_name, door_threshold_min)`: tarkistusjärjestys karsittu → ei ehdokas → avain → ovi ilman kuittausta → kunnossa. Viestit designin taulukon mukaan (karsintasyyt puolipisteellä, "toisella siivoojalla", kun haltijaa ei tiedetä).
    - `format_time_fi(time)` → "9.00" (`domain/texts.py`).
  - Testit ensin (`test_assignment_rules.py`): `test_assignment_violation_order` (parametrisoitu: karsittu, ei ehdokas, avain, ovi ilman kuittausta, ovi kuittauksella, kunnossa; myös viestien sisältö) ja `test_format_time_fi`.
  - Tiedostot: `backend/app/domain/assignment.py` (uusi), `backend/app/domain/texts.py`, `backend/tests/test_assignment_rules.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_assignment_rules.py` ja `npm run check` menevät läpi.

- [x] **T2 – Viestien tekstit (domain)** · AC: AC-16, AC-20 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/messages.py` (uusi) ja `backend/tests/test_messages.py` (uusi). M-3 (hyväksytty): toimiston alue annetaan parametrina `cleaner_message(visit, *, office_area)`, koska domain ei saa importata `app.config`-moduulia. Testit: `test_customer_message_on_time`, `test_customer_message_time_changed` (myös nimi ilman loppupistettä), `test_cleaner_message_lines` (9 tapausta: neljä sisäänpääsytapaa, lemmikit, hälytys, ohjeet, kaikki tiedot ja tyhjät tiedot), `test_cleaner_message_duration_and_office_area`, `test_cleaner_message_door_confirmed` ja `test_door_question_message`. Testit vertaavat koko tekstiä. 14 passed. `npm run check` exit 0 (310 passed).
  - Sisältö (`domain/messages.py`):
    - `VisitInfo` (jäädytetty dataclass designin kentillä)
    - `customer_message` (aika ennallaan tai "klo 12.30 → klo 13.15")
    - `cleaner_message` (sisäänpääsytavan rivi neljälle tavalle, `OFFICE_AREA` configista, kuittauksen lisärivi, valinnaiset rivit "Lemmikit", "Hälytys" ja "Ohjeet", kesto `format_duration`-funktiolla)
    - `door_question_message`.
    - Poissaolon syytä ei mainita (P-009).
  - Testit ensin (`test_messages.py`): `test_customer_message_on_time`, `test_customer_message_time_changed`, `test_cleaner_message_lines` (parametrisoitu: jokainen sisäänpääsytapa, lemmikit, hälytys, ohjeet ja tyhjät tiedot), `test_cleaner_message_door_confirmed` ja `test_door_question_message`.
  - Tiedostot: `backend/app/domain/messages.py` (uusi), `backend/tests/test_messages.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_messages.py` ja `npm run check` menevät läpi.

- [x] **T3 – Tapahtumien kuvaukset (domain)** · AC: AC-23 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/events.py` (uusi), `backend/app/domain/texts.py` ja `backend/tests/test_events.py` (uusi). Testit: `test_describe_event` (9 tapausta: poissaolo usealle päivälle ja yhdelle päivälle, vahvistus ajallaan, siirretyllä ajalla ja siirretyllä ajalla kuittauksen kanssa, viestit, kysymys, nollaus ja tuntematon toiminto; koko kuvausteksti), `test_describe_event_many_recipients`, `test_audit_actions` ja `test_format_job_count_fi` (0, 1, 2 ja 4). 15 passed. `npm run check` exit 0 (325 passed).
  - Sisältö:
    - `AuditAction` (StrEnum: `ABSENCE_RECORDED`, `JOB_ASSIGNED`, `MESSAGES_SENT`, `DOOR_QUESTION_SENT` ja `DEMO_RESET`) (`domain/events.py`)
    - `describe_event(action, details)`: kuvaukset designin taulukon mukaan. Tuntematon toiminto palauttaa nimensä.
    - `format_job_count_fi(n)` → "1 keikka" tai "4 keikkaa" (`domain/texts.py`).
  - Testit ensin (`test_events.py`): `test_describe_event` (parametrisoitu jokaisella toiminnolla, `JOB_ASSIGNED` myös siirretyllä ajalla ja kuittauksella, ja tuntemattomalla toiminnolla) ja `test_format_job_count_fi`.
  - Tiedostot: `backend/app/domain/events.py` (uusi), `backend/app/domain/texts.py`, `backend/tests/test_events.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_events.py` ja `npm run check` menevät läpi.

### Backend

- [x] **T4 – Tapahtumaloki: `GET /api/events`, poissaolon ja nollauksen kirjaus** · AC: AC-22 (poissaolo ja nollaus), AC-23 · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot:
    - uudet: `backend/app/services/audit.py`, `backend/app/schemas/common.py`, `backend/app/schemas/events.py`, `backend/app/api/logs.py` ja `backend/tests/test_api_logs.py`
    - muutetut: `backend/app/services/views.py`, `backend/app/services/absences.py`, `backend/app/seed/loader.py`, `backend/app/api/demo.py`, `backend/app/api/__init__.py`, `backend/tests/helpers.py` ja `backend/tests/test_api_demo.py`
    - generoidut tyypit
    - M-4 (hyväksytty): `backend/tests/test_api_absences.py`.
  - Testit (`test_api_logs.py`): `test_ac23_log_empty_after_startup`, `test_ac22_absence_event_without_reason`, `test_ac22_reset_logs_only_reset_event`, `test_ac22_failed_reset_logs_nothing`, `test_ac23_events_newest_first` ja lisäksi `test_ac23_same_time_ordered_by_id_with_customer` (sama aika → `id`, asiakkaan nimi ulkoliitoksella, `Z`-pääte).
  - Specin 001 testit (M-1): `test_ac10_reset_restores_initial_data` ja samalla perusteella myös `test_e2_two_resets_give_same_state` vertaavat snapshotia ilman `audit_event`-taulua ja tarkistavat, että lokissa on täsmälleen yksi `DEMO_RESET`. Designin mukaan E2-testi olisi pysynyt ennallaan, mutta se tekee nollaukset API:n kautta, joten AC-22 koskee myös sitä.
  - Tulokset: `pytest tests/test_api_logs.py tests/test_api_demo.py tests/test_api_absences.py` 42 passed. `npm run check` exit 0 (331 passed).
  - Sisältö:
    - `services/audit.py`: `add_event` (ei committia) ja `list_events` (ulkoliitos `job` → `customer`, järjestys `occurred_at DESC, id DESC`, kuvaus `describe_event`-funktiolla)
    - `EventView` (`services/views.py`)
    - `schemas/common.py` (uusi): `UtcDatetime` (P-028)
    - `schemas/events.py` (uusi): `AuditEventOut`
    - `api/logs.py` (uusi): `GET /events`. Reititin rekisteröidään (`api/__init__.py`).
    - `record_absence` lisää tapahtuman `ABSENCE_RECORDED` ennen committia (nimi, päivät, määrä ja keikkojen tunnisteet, ei syytä).
    - `reset_demo_data(session, *, reset_at=None)` lisää tapahtuman `DEMO_RESET` samassa transaktiossa, kun `reset_at` on annettu. `api/demo.py` antaa ajan, käynnistys ei.
    - M-1 (hyväksytty, specin 001 AC-10:n teksti päivitetty 2026-12-02): testi `test_ac10_reset_restores_initial_data` vertaa snapshotia ilman `audit_event`-taulua ja tarkistaa, että lokissa on täsmälleen yksi `DEMO_RESET`.
    - `tests/helpers.py`: `record_laura_absence`.
    - Tyypit generoidaan.
  - Testit ensin (`test_api_logs.py`):
    - `test_ac22_absence_event_without_reason` (lisätietojen avaimet täsmälleen määritellyt)
    - `test_ac22_reset_logs_only_reset_event` (tässä vaiheessa poissaolo + nollaus; vahvistus lisätään T6:ssa)
    - `test_ac22_failed_reset_logs_nothing` (specin 001 E1:n tapaus)
    - `test_ac23_log_empty_after_startup`
    - `test_ac23_events_newest_first` (poissaolo ja nollaus: järjestys, kentät `actor`, `action`, `description` ja `UtcDatetime`-muoto).
  - Tiedostot: `backend/app/services/audit.py` (uusi), `backend/app/services/views.py`, `backend/app/services/absences.py`, `backend/app/seed/loader.py`, `backend/app/api/demo.py`, `backend/app/schemas/common.py` (uusi), `backend/app/schemas/events.py` (uusi), `backend/app/api/logs.py` (uusi), `backend/app/api/__init__.py`, generoidut tyypit, `backend/tests/helpers.py`, `backend/tests/test_api_logs.py` (uusi), `backend/tests/test_api_demo.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_logs.py tests/test_api_demo.py tests/test_api_absences.py` ja `npm run check` menevät läpi.

- [x] **T5 – Ehdotukset `GET /api/jobs/{id}/candidates`** · AC: AC-1, AC-2, AC-3 · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot:
    - uudet: `backend/app/services/errors.py`, `backend/app/services/assignment.py`, `backend/app/schemas/candidates.py`, `backend/app/api/jobs.py` ja `backend/tests/test_api_candidates.py`
    - muutetut: `backend/app/services/views.py`, `backend/app/schemas/common.py`, `backend/app/api/__init__.py`, `backend/tests/helpers.py` ja `backend/tests/test_assignment_rules.py`
    - generoidut tyypit.
  - `_visit_info` asettaa `original_start_time=None` ja `door_confirmed=False`, kunnes T6 lisää kentät keikalle. Kysymysteksti käyttää vain päivää ja alkuaikaa.
  - Testit:
    - `test_api_candidates.py`: `test_ac1_candidates_match_service_result` (Leppävaara: ehdokkaat ja karsitut vertailtiin `evaluate_job_candidates`-funktion tulokseen, `job`-kentät, snapshot ennallaan), `test_ac1_door_question_only_when_confirmation_required`, `test_ac2_unknown_job_is_404` (tarkka runko), `test_ac2_candidates_for_job_in_any_status`, `test_ac3_lauttasaari_best_is_sari_via_api` ja lisäksi `test_ac1_key_holder_name` (Kerava "Laura K.", Lauttasaari `None`)
    - `test_assignment_rules.py`: `test_every_error_code_has_http_status`.
  - Tulokset: kaksi testitiedostoa 19 passed. `npm run check` exit 0 (338 passed).
  - Sisältö:
    - `services/errors.py` (uusi): `JobError(code, message)`
    - `CandidateView` ja `CandidatesView` (`services/views.py`)
    - `services/assignment.py` (uusi): `get_candidates` (ei kirjoita; `JOB_NOT_FOUND`; `door_question` vain ehdokkaille, joilla varmistus tarvitaan; `key_holder_name`). Kokoaa `VisitInfo`n keikasta ja asiakkaasta.
    - `schemas/common.py`: `JobErrorResponse`
    - `schemas/candidates.py` (uusi): `ScoreFactorOut`, `CandidateOut`, `ExclusionReasonOut`, `ExclusionOut` ja `CandidatesResponse`
    - `api/jobs.py` (uusi): `GET /jobs/{job_id}/candidates`, `JobError` → `JSONResponse`, `_STATUS_BY_CODE` ja `responses`-ilmoitukset. Reititin rekisteröidään.
    - `tests/helpers.py`: `app_session`, `job_by_customer` ja `cleaner_by_name`.
    - Tyypit generoidaan.
  - Testit ensin:
    - `test_api_candidates.py`: `test_ac1_candidates_match_service_result`, `test_ac1_door_question_only_when_confirmation_required`, `test_ac2_unknown_job_is_404`, `test_ac2_candidates_for_job_in_any_status` ja `test_ac3_lauttasaari_best_is_sari_via_api`
    - `test_assignment_rules.py`: `test_every_error_code_has_http_status`.
  - Tiedostot: `backend/app/services/errors.py` (uusi), `backend/app/services/views.py`, `backend/app/services/assignment.py` (uusi), `backend/app/schemas/common.py`, `backend/app/schemas/candidates.py` (uusi), `backend/app/api/jobs.py` (uusi), `backend/app/api/__init__.py`, generoidut tyypit, `backend/tests/helpers.py`, `backend/tests/test_api_candidates.py` (uusi), `backend/tests/test_assignment_rules.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_candidates.py tests/test_assignment_rules.py` ja `npm run check` menevät läpi.

- [x] **T6 – Vahvistus `POST /api/jobs/{id}/assign`** · AC: AC-4, AC-5, AC-7, AC-8, AC-9, AC-10, AC-11, AC-22 (vahvistus) · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot:
    - uudet: `backend/app/schemas/assignment.py` ja `backend/tests/test_api_assign.py`
    - muutetut: `backend/app/models/tables.py`, `backend/app/services/views.py`, `backend/app/services/schedule.py`, `backend/app/services/assignment.py`, `backend/app/schemas/jobs.py`, `backend/app/api/jobs.py` ja `backend/tests/test_api_logs.py`
    - generoidut tyypit.
  - `_visit_info` lukee nyt keikan alkuperäisen ajan ja kuittauksen.
  - Tapahtuman `door_confirmed` on tosi vain, kun kuittaus tallentui (tarvittiin ja annettiin), eli se vastaa `door_confirmed_at`-kenttää.
  - Testit:
    - `test_api_assign.py`: designin 12 testiä (AC-7 ja AC-9 parametrisoituina 2+2 tapausta) ja lisäksi `test_assign_request_rejects_unknown_fields`
    - `test_api_logs.py`: `test_ac22_assign_event_details` (avaimet ja arvot täsmälleen, kuvaus) ja laajennettu `test_ac22_reset_logs_only_reset_event` (poissaolo + vahvistus + nollaus → `[DEMO_RESET]`, `notification` tyhjä).
  - Tulokset: `pytest tests/test_api_assign.py tests/test_api_logs.py tests/test_api_day.py tests/test_api_queue.py` 43 passed. `npm run check` exit 0 (354 passed).
  - Sisältö:
    - `Job.original_start_time` ja `Job.messages_sent_at` (`models/tables.py`, P-027)
    - `JobView`-malliin uudet kentät (`services/views.py`) ja niiden täyttö `_job_views`-funktiossa (`services/schedule.py`)
    - `JobDetail(JobSummary)` (`schemas/jobs.py`) ja `AssignRequest` (`schemas/assignment.py`, `extra="forbid"`)
    - `services/assignment.py`: `_check_target` (järjestys `JOB_NOT_FOUND` → `JOB_NOT_ACTIONABLE` → `CLEANER_NOT_FOUND` / `CLEANER_INACTIVE` → `CLEANER_ALREADY_ASSIGNED`) ja `assign_substitute` (uudelleenlaskenta, `assignment_violation`, muutokset, `JOB_ASSIGNED`-tapahtuma, commit tai rollback)
    - `api/jobs.py`: `POST /jobs/{job_id}/assign`
    - `test_ac22_reset_logs_only_reset_event` laajennetaan designin mukaiseksi (poissaolo + vahvistus + nollaus).
    - Tyypit generoidaan.
  - Testit ensin:
    - `test_api_assign.py`: `test_ac4_assign_moves_job_to_substitute`, `test_ac5_late_start_moves_job_start_time`, `test_ac5_on_time_start_unchanged`, `test_ac7_unknown_or_inactive_cleaner_rejected`, `test_ac7_current_assignee_rejected`, `test_ac8_job_not_in_queue_rejected`, `test_ac8_unknown_job_is_404`, `test_ac9_leppavaara_without_door_confirmation_rejected`, `test_ac9_no_confirmation_needed_when_on_time`, `test_ac10_door_confirmation_stored`, `test_ac10_unneeded_confirmation_ignored` ja `test_ac11_key_not_available_rejected`
    - `test_api_logs.py`: `test_ac22_assign_event_details`.
  - Tiedostot: `backend/app/models/tables.py`, `backend/app/services/views.py`, `backend/app/services/schedule.py`, `backend/app/services/assignment.py`, `backend/app/schemas/jobs.py`, `backend/app/schemas/assignment.py` (uusi), `backend/app/api/jobs.py`, generoidut tyypit, `backend/tests/test_api_assign.py` (uusi), `backend/tests/test_api_logs.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_assign.py tests/test_api_logs.py tests/test_api_day.py tests/test_api_queue.py` ja `npm run check` menevät läpi.

- [x] **T7 – Uudelleentarkistus, muuttumattomuus ja skenaariot (vahvistus)** · AC: AC-6, AC-12, AC-13, AC-14, AC-15 · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/tests/test_api_assign.py`. Tuotantokoodi ei muuttunut.
  - Testit:
    - `test_ac6_excluded_cleaner_rejected_with_reasons` (viesti "Sari T. ei enää sovi keikalle: Poissa.", snapshot ennallaan)
    - `test_ac6_recheck_uses_current_schedule`
    - `test_ac12_rejected_assign_changes_nothing` (9 tapausta: AC-6, AC-7 ×3, AC-8 ×2, AC-9 ×2 ja AC-11; koko snapshot, myös `notification` ja `audit_event`)
    - `test_ac13_assigned_job_counts_in_substitute_day`
    - `test_ac14_leppavaara_after_sari_needs_door_confirmation`
    - `test_ac15_kerava_any_candidate_rejected`.
  - Apukeikka lisätään testin paikallisella funktiolla. Lauttasaaren keikan tunniste haetaan ennen apukeikkaa, koska sen jälkeen asiakkaalla on kaksi keikkaa samana päivänä.
  - Tarkistukset:
    - Testit menivät läpi ilman tuotantokoodin muutoksia.
    - Mutaatiotarkistus: kun esteiden tarkistus ohitettiin väliaikaisesti `assign_substitute`-funktiossa, 8 estoja koskevaa testiä kaatui. Tiedosto palautettiin.
  - Tulokset: `test_api_assign.py` 29 passed. `npm run check` exit 0 (368 passed).
  - Sisältö: integraatiotestit T6:n vahvistukselle. Tuotantokoodiin ei odoteta muutoksia. Jos testi epäonnistuu, korjaus tehdään designin rajoissa ja kirjataan toteutusmerkintään.
  - Testit (`test_api_assign.py`):
    - `test_ac6_excluded_cleaner_rejected_with_reasons` (Sarin poissaolo 8.12. API:n kautta)
    - `test_ac6_recheck_uses_current_schedule` (apukeikka Koti Saarela ti 9.00, 60 min)
    - `test_ac12_rejected_assign_changes_nothing` (parametrisoitu AC-6–AC-11:n tapauksilla, snapshot myös `notification` ja `audit_event`)
    - `test_ac13_assigned_job_counts_in_substitute_day`
    - `test_ac14_leppavaara_after_sari_needs_door_confirmation`
    - `test_ac15_kerava_any_candidate_rejected`.
  - Tiedostot: `backend/tests/test_api_assign.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_assign.py` ja `npm run check` menevät läpi.

- [x] **T8 – Viestiluonnokset ja lähetys `GET`/`POST /api/jobs/{id}/messages`** · AC: AC-16 (API), AC-17, AC-18, AC-19, AC-22 (lähetys) · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot:
    - uudet: `backend/app/notifications/__init__.py`, `backend/app/notifications/sender.py`, `backend/app/services/messages.py`, `backend/app/schemas/messages.py` ja `backend/tests/test_api_messages.py`
    - muutetut: `backend/app/services/views.py`, `backend/app/api/jobs.py`, `backend/tests/helpers.py` ja `backend/tests/test_api_logs.py`
    - generoidut tyypit.
  - Sijaisen viesti saa toimiston alueen parametrina `office_area=OFFICE_AREA` (M-3). Lähettäjän poikkeus ei muutu vastaukseksi reitissä: palvelu tekee rollbackin, ja FastAPI palauttaa 500.
  - Testit:
    - `test_api_messages.py`:
      - designin testit `test_ac16_drafts_after_assign`, `test_ac17_messages_need_reassigned_job` (GET ja POST), `test_ac17_unknown_job_is_404` (GET ja POST), `test_ac18_send_stores_messages_via_demo_outbox`, `test_ac18_sender_can_be_replaced`, `test_send_failure_rolls_back` ja `test_ac19_second_send_rejected`
      - lisäksi `test_ac16_drafts_with_moved_start_time` (Leppävaara: "klo 12.30 → klo 13.15" ja kuittausrivi)
      - E6:ssa kaksi tapausta: ensimmäinen lähetys kaatuu, tai ensimmäinen viesti tallentuu `DemoOutbox`iin ja toinen kaatuu.
    - `test_api_logs.py`: `test_ac22_messages_event`.
  - Mutaatiotarkistus: kun palveluun lisättiin väliaikaisesti commit jokaisen viestin jälkeen, osittaisen lähetyksen testi kaatui. Tiedosto palautettiin.
  - Tulokset: `pytest tests/test_api_messages.py tests/test_api_logs.py` 19 passed. `npm run check` exit 0 (380 passed).
  - Sisältö:
    - `notifications/__init__.py` ja `notifications/sender.py` (uusia): `OutgoingMessage`, `NotificationSender` (Protocol), `DemoOutbox` (lisää rivin sessioon, ei committia) ja `DEMO_CHANNEL = "Demo"`
    - `MessageDraft`, `JobMessagesView` ja `SentMessages` (`services/views.py`)
    - `services/messages.py` (uusi): `_drafts`, `get_job_messages` ja `send_job_messages` (tarkistusjärjestys, lähetys järjestyksessä asiakas ja sijainen, `messages_sent_at`, `MESSAGES_SENT`-tapahtuma, rollback poikkeuksessa)
    - `schemas/messages.py` (uusi): `MessageDraftOut`, `JobMessagesResponse` ja `MessagesSentResponse`
    - `api/jobs.py`: riippuvuus `get_notification_sender` sekä reitit `GET` ja `POST /jobs/{job_id}/messages`
    - `tests/helpers.py`: `RecordingSender` (kerää viestit, voi nostaa poikkeuksen).
    - Tyypit generoidaan.
  - Testit ensin:
    - `test_api_messages.py`: `test_ac16_drafts_after_assign`, `test_ac17_messages_need_reassigned_job`, `test_ac17_unknown_job_is_404`, `test_ac18_send_stores_messages_via_demo_outbox`, `test_ac18_sender_can_be_replaced`, `test_send_failure_rolls_back` (E6) ja `test_ac19_second_send_rejected`
    - `test_api_logs.py`: `test_ac22_messages_event`.
  - Tiedostot: `backend/app/notifications/__init__.py` (uusi), `backend/app/notifications/sender.py` (uusi), `backend/app/services/views.py`, `backend/app/services/messages.py` (uusi), `backend/app/schemas/messages.py` (uusi), `backend/app/api/jobs.py`, generoidut tyypit, `backend/tests/helpers.py`, `backend/tests/test_api_messages.py` (uusi), `backend/tests/test_api_logs.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_messages.py tests/test_api_logs.py` ja `npm run check` menevät läpi.

- [x] **T9 – P2-kysymys `POST /api/jobs/{id}/door-question` ja viestiloki `GET /api/notifications`** · AC: AC-20 (API), AC-21, AC-22 (kysymys) · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/schemas/assignment.py`, `backend/app/services/assignment.py`, `backend/app/services/views.py`, `backend/app/services/messages.py`, `backend/app/schemas/messages.py`, `backend/app/api/jobs.py`, `backend/app/api/logs.py`, generoidut tyypit, `backend/tests/test_api_messages.py` ja `backend/tests/test_api_logs.py`.
  - `send_door_question` käyttää `assignment_violation`-funktiota kuittauksen ollessa tosi ja hylkää vain koodilla `CANDIDATE_NOT_AVAILABLE`. Sen jälkeen se tarkistaa merkinnän `door_confirmation_required`. Avaimen esto ei koske kysymystä, koska P2 ja P3 eivät osu samaan ehdokkaaseen.
  - Testit:
    - `test_api_messages.py`: `test_ac20_door_question_sent_to_log` (teksti sama kuin ehdotusten `door_question`, keikka ennallaan, tapahtuman lisätiedot ja kuvaus, uudelleenlähetys onnistuu), `test_ac20_confirmation_without_question_allowed`, `test_ac20_door_question_not_needed` ja lisäksi `test_door_question_rejected_for_excluded_or_not_in_queue` (`JOB_NOT_ACTIONABLE` ja `CANDIDATE_NOT_AVAILABLE`, snapshot ennallaan)
    - `test_api_logs.py`: `test_ac21_notifications_newest_first_with_fields` (4 riviä, kaikki kentät, sama aika ratkaistaan `id`:n mukaan, Leppävaaran alkamisaika 13.15) ja `test_ac21_empty_notifications`.
    - `test_ac20_confirmation_without_question_allowed` meni läpi jo ennen toteutusta, koska T6 salli kuittauksen ilman kysymystä.
  - Tulokset: `pytest tests/test_api_messages.py tests/test_api_logs.py` 25 passed. `npm run check` exit 0 (386 passed).
  - Sisältö:
    - `DoorQuestionRequest` (`schemas/assignment.py`, `extra="forbid"`)
    - `services/assignment.py`: `send_door_question` (`_check_target`, uudelleenlaskenta, `CANDIDATE_NOT_AVAILABLE` tai `DOOR_CONFIRMATION_NOT_REQUIRED`, sama teksti kuin ehdotuksissa, `DOOR_QUESTION_SENT`-tapahtuma, commit tai rollback). Keikka ja versio eivät muutu.
    - `api/jobs.py`: `POST /jobs/{job_id}/door-question` (201)
    - `NotificationView` (`services/views.py`), `services/messages.py`: `list_notifications` (vastaanottajan nimi ulkoliitoksilla, järjestys `created_at DESC, id DESC`)
    - `schemas/messages.py`: `NotificationOut`
    - `api/logs.py`: `GET /notifications`.
    - Tyypit generoidaan.
  - Testit ensin:
    - `test_api_messages.py`: `test_ac20_door_question_sent_to_log`, `test_ac20_confirmation_without_question_allowed` ja `test_ac20_door_question_not_needed`
    - `test_api_logs.py`: `test_ac21_notifications_newest_first_with_fields` ja `test_ac21_empty_notifications`. Tapahtuman `DOOR_QUESTION_SENT` lisätiedot tarkistetaan testissä `test_ac20_door_question_sent_to_log`.
  - Tiedostot: `backend/app/schemas/assignment.py`, `backend/app/services/assignment.py`, `backend/app/services/views.py`, `backend/app/services/messages.py`, `backend/app/schemas/messages.py`, `backend/app/api/jobs.py`, `backend/app/api/logs.py`, generoidut tyypit, `backend/tests/test_api_messages.py`, `backend/tests/test_api_logs.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_messages.py tests/test_api_logs.py` ja `npm run check` menevät läpi.

- [x] **T10 – Pääpolun skenaario ja lokien kokonaistestit** · AC: AC-22 (hylkäys), AC-23, AC-24 · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/tests/test_api_logs.py`. Tuotantokoodi ei muuttunut.
  - Testit:
    - `test_ac22_rejected_action_logs_nothing`: hylätty vahvistus (`DOOR_CONFIRMATION_REQUIRED`), lähetys keikalle ilman sijaista (`JOB_NOT_REASSIGNED`), toinen lähetys (`MESSAGES_ALREADY_SENT`) ja tarpeeton kysymys (`DOOR_CONFIRMATION_NOT_REQUIRED`). Tapahtuma- ja viestiloki pysyvät ennallaan.
    - `test_ac23_events_newest_first_with_description`: kuvaus täsmälleen "Sari T. vahvistettu sijaiseksi: Koti Saarela (Lauttasaari) ti 8.12.2026 klo 9.00."
    - `test_ac24_laura_main_path_end_to_end`: jono [Keränen, Nurminen], 4 viestiä, 5 tapahtumaa uusin ensin, Leppävaara Markon rivillä klo 13.15 ja Lauttasaari Sarin rivillä.
  - Tarkistukset:
    - Testit menivät läpi ilman tuotantokoodin muutoksia.
    - Mutaatiot: kun lokin järjestys käännettiin nousevaksi, 4 testiä kaatui. Kun toisen lähetyksen esto ohitettiin, hylkäystesti kaatui. Tiedostot palautettiin.
  - Tulokset: `test_api_logs.py` 13 passed. Koko backend-testisarja ja `npm run check` exit 0 (389 passed).
  - Sisältö: integraatiotestit valmiille osille. Tuotantokoodiin ei odoteta muutoksia (ks. T7).
  - Testit (`test_api_logs.py`):
    - `test_ac22_rejected_action_logs_nothing` (hylätty vahvistus, lähetys ja kysymys)
    - `test_ac23_events_newest_first_with_description` (kuvaus "Sari T. vahvistettu sijaiseksi: Koti Saarela (Lauttasaari) ti 8.12.2026 klo 9.00.")
    - `test_ac24_laura_main_path_end_to_end` (jono [Keränen, Nurminen], 4 viestiä, 5 tapahtumaa uusin ensin, Leppävaara Markon rivillä klo 13.15).
  - Tiedostot: `backend/tests/test_api_logs.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_logs.py` ja `npm run check` menevät läpi. Koko backend-testisarja (`npm run test`) on vihreä.

### Frontend

- [x] **T11 – Frontendin perusosat: hookit, muotoilu ja tekstit** · AC: edellytys AC-25–AC-30 · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/api/hooks.ts`, `frontend/src/format.ts`, `frontend/src/labels.ts`.
  - Hookit: `useCandidates` (`refetchOnMount: 'always'`), `useAssignSubstitute` (`onSettled` → `invalidateQueries()`), `useSendDoorQuestion`, `useJobMessages(jobId, enabled)` (`retry: false`), `useSendJobMessages`, `useNotifications` ja `useEvents`. Lisäksi 14 tyyppialiasta generoidusta skeemasta.
  - Kertaluonteinen Node-kokeilu (scratchpad, aikavyöhykkeenä `TZ=America/New_York`): 7/7 OK. `formatPoints(70.875)` → "71", `formatTimestamp("2026-12-02T05:42:10Z")` → "2.12.2026 klo 7.42", lisäksi kesäaika ("1.7.2026 klo 12.05") ja vuodenvaihde ("1.1.2027 klo 0.30").
  - Tulokset: `npm run check` exit 0 (lint, tsc, types:check ja 389 passed). Näkyvä käytös ei muuttunut.
  - Sisältö:
    - `api/hooks.ts`: tyypit generoidusta skeemasta sekä `useCandidates` (`refetchOnMount: 'always'`), `useAssignSubstitute` (`invalidateQueries()` onnistuessa ja virheessä), `useSendDoorQuestion`, `useJobMessages` (`retry: false`), `useSendJobMessages`, `useNotifications` ja `useEvents`
    - `format.ts`: `formatPoints` ja `formatTimestamp` (Helsingin aika, `formatToParts`)
    - `labels.ts`: `RECIPIENT_TYPE_LABELS`.
  - Näkyvä käytös ei muutu vielä.
  - Testit: frontendille ei ole yksikkötestejä (spec 000). ESLint ja tsc tarkistavat koodin. Muotoilufunktiot kokeillaan kertaluonteisesti Nodella (esim. `formatPoints(70.875)` → "71", `formatTimestamp("2026-12-02T05:42:10Z")` → "2.12.2026 klo 7.42").
  - Tiedostot: `frontend/src/api/hooks.ts`, `frontend/src/format.ts`, `frontend/src/labels.ts`
  - Tarkistus: `npm run check` menee läpi.

- [x] **T12 – Viesti- ja tapahtumaloki välilehtinä** · AC: AC-30 · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/components/LogTabs.tsx` (uusi) ja `frontend/src/App.tsx`.
  - `LogTabs`: välilehdet `role="tablist"`/`"tab"`/`"tabpanel"`, `aria-selected` ja `aria-controls`, oletuksena viestiloki. Lukumäärä näkyy muodossa "(–)", kunnes tiedot on haettu. Yhteinen `LogBody` hoitaa lataus-, virhe- ("Yritä uudelleen") ja tyhjät tilat.
  - Käsitarkistus (`npm run dev` ja Claude in Chrome):
    - Käynnistyksen jälkeen näkyivät "Ei lähetettyjä viestejä." ja "Ei tapahtumia.".
    - "Nollaa demo" näkyi heti: "Tapahtumaloki (1)".
    - Lauran poissaolo ti 8.12.–ke 9.12. dialogista näkyi heti: "Tapahtumaloki (2)".
    - Sarin vahvistus ja viestien lähetys tehtiin curlilla API:n kautta. Uudelleenlatauksen jälkeen viestilokissa oli 2 riviä (Sari ensin, sitten Koti Saarela, Demo-merkki ja tekstit riveittäin) ja tapahtumalokissa 4 riviä uusin ensin. Ajat näkyivät Helsingin ajassa (06.01Z → klo 8.01).
  - Tulokset: `npm run check` exit 0 (lint, tsc, types:check ja 389 passed).
  - Sisältö:
    - `LogTabs.tsx`: välilehdet "Viestiloki (n)" ja "Tapahtumaloki (n)" (`role="tablist"`, `aria-selected`, oletuksena viestiloki), rivit designin mukaan, tyhjät tekstit "Ei lähetettyjä viestejä." ja "Ei tapahtumia." sekä lataus- ja virhetilat
    - `App.tsx`: `LogTabs` ruudukon alle ja palvelimen tila -kortin yläpuolelle.
  - Tiedostot: `frontend/src/components/LogTabs.tsx` (uusi), `frontend/src/App.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: tyhjät lokit näyttävät tyhjät tekstit. Poissaolon kirjaus ja "Nollaa demo" näkyvät tapahtumalokissa heti ilman sivun uudelleenlatausta. Kun Sari vahvistetaan ja viestit lähetetään `/docs`-sivulta, rivit näkyvät sivun uudelleenlatauksen jälkeen uusin ensin (kohdan 7 lokit).

- [x] **T13 – Sijaispaneeli: keikan avaus, ehdokkaat ja karsitut** · AC: AC-25, AC-26 · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/components/WorkQueue.tsx`, `frontend/src/App.tsx`, `frontend/src/components/CandidateCard.tsx` (uusi) ja `frontend/src/components/SubstitutePanel.tsx` (uusi).
  - Työjonon kortti on `<button>`. Sen sisältö on vaihdettu `<span>`-elementeiksi, koska `<div>` ja `<p>` eivät ole sallittuja painikkeen sisällä. Ulkoasu ei muuttunut.
  - Muissa tiloissa "‹ Työjono" näkyy vain kerran, paneelin yläosassa.
  - Käsitarkistus (`npm run dev` ja Claude in Chrome):
    - Kohta 1: Lauttasaari avautuu, sarake levenee ja Sari T. näkyy (71 p, "Käynyt kohteessa 3 kertaa"). Sopivia on vain yksi, joten "Näytä kaikki sopivat" tarkistettiin keikalla Koti Vainio ke 9.12. Olli S.:n poissaolon jälkeen: kolme korttia ja "Näytä kaikki sopivat (4)", jossa Elina V. Karsitut (7) avautuivat syineen. Ristiriita on kirjattu muutosehdotukseksi M-5.
    - Kohta 5: Nurmijärvellä näkyvät "Sopivaa sijaista ei löytynyt." ja karsitut (11) auki syineen.
    - Kohta 7 (paneeli): nollaus paneelin ollessa auki → "Keikka ei ole työjonossa." ja tila Suunniteltu.
  - Tulokset: `npm run check` exit 0 (lint, tsc, types:check ja 389 passed).
  - Sisältö:
    - `WorkQueue.tsx`: kortit ovat painikkeita (`onOpenJob`, hover- ja fokustyyli, `aria-label`)
    - `App.tsx`: `selectedJobId`, oikean sarakkeen sisältö (`WorkQueue` tai `SubstitutePanel key={selectedJobId}`) ja leveys (20rem tai 28rem)
    - `CandidateCard.tsx`: nimi, pisteet ja palkki, "Alkaa klo …", tekijät perusteluineen ja merkinnät. Painike "Valitse" lisätään T14:ssä.
    - `SubstitutePanel.tsx`: "‹ Työjono", keikan tiedot, lataus- ja virhetilat, kolme parasta, "Näytä kaikki sopivat (n)", "Näytä karsitut (n)", P1-teksti "Sopivaa sijaista ei löytynyt." (karsitut auki) sekä "Keikka ei ole työjonossa." muille tiloille. Vahvistusta ei vielä ole.
  - Tiedostot: `frontend/src/components/WorkQueue.tsx`, `frontend/src/App.tsx`, `frontend/src/components/CandidateCard.tsx` (uusi), `frontend/src/components/SubstitutePanel.tsx` (uusi)
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: tarkistuslistan kohdat 1 ja 5 sekä kohta 7 paneelin osalta ("Keikka ei ole työjonossa.").

- [x] **T14 – Sijaisen valinta ja vahvistus paneelissa (P2 ja P3)** · AC: AC-27, AC-28, AC-29 (vahvistus) · Koko: M
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/components/CandidateCard.tsx` ja `frontend/src/components/SubstitutePanel.tsx`.
  - Valittu ehdokas johdetaan tuoreesta datasta, joten valinta poistuu, kun valittu ei ole enää sopivien joukossa. Vahvistusvirhe näkyy silloinkin. `useAssignSubstitute` on paneelissa, jotta vihreä ilmoitus säilyy `REASSIGNED`-tilaan siirryttäessä.
  - `useSingleFlight` (ref-lukko) vahvistukselle ja kysymykselle. Ensimmäisessä käsitarkistuksessa tuplaklikkaus tuotti kaksi `JOB_ASSIGNED`-tapahtumaa, koska TanStack Query päivittää `isPending`-tilan vasta notify-kierroksella ja backend hyväksyi molemmat rinnakkaiset pyynnöt (designin riski, korjaus specissä 007). Korjauksen jälkeen tapahtumia tuli yksi.
  - P3-tekstissä pistettä ei toisteta, kun nimi päättyy pisteeseen ("Laura K.." → "Laura K.").
  - Käsitarkistus (`npm run dev` ja Claude in Chrome):
    - Kohta 2 ilman viestejä: Sari vahvistettu, ilmoitus "Sari T. vahvistettu sijaiseksi.", laskuri 3 ja Saarela vihreänä Sarin rivillä.
    - Kohta 3: Marko 13.15 ja keltainen merkintä, kysymysluonnos, Vahvista poissa käytöstä ennen ruutua, "Lähetä kysymys" → "Kysymys lähetetty viestilokiin.", "Lähetä uudelleen" ja "Viestiloki (1)". Ruudun jälkeen vahvistus, ja Leppävaara 13.15–16.15 Markon rivillä.
    - Kohta 4: Kerava, punainen varoitus Lauran nimellä ja Vahvista poissa käytöstä.
    - Kohta 6: tuplaklikkaus → yksi `JOB_ASSIGNED` (korjauksen jälkeen).
    - `CANDIDATE_NOT_AVAILABLE`: Sarin poissaolo curlilla paneelin ollessa auki → "Sari T. ei enää sovi keikalle: Poissa.", Sari karsituissa ja valinta poistunut.
  - Tulokset: `npm run check` exit 0 (lint, tsc, types:check ja 389 passed).
  - Sisältö:
    - `CandidateCard.tsx`: painike "Valitse" tai "Valittu" ja valitun korostus
    - `SubstitutePanel.tsx`: valinta (ei oletusta), toimintoalue:
      - P3: punainen avainvaroitus (`key_holder_name`), *Vahvista* poissa käytöstä
      - P2: keltainen laatikko (myöhästyminen), kysymysluonnos, "Lähetä kysymys" / "Lähetä uudelleen" ja "Kysymys lähetetty viestilokiin.", valintaruutu "Oven avaus varmistettu asiakkaalta" (nollautuu ehdokkaan vaihtuessa), *Vahvista* käytössä vasta ruudun jälkeen
      - "Vahvista sijaiseksi" / "Vahvistetaan…" (poissa käytöstä pyynnön ajan)
      - virhe (`role="alert"`) palvelimen `detail`-viestinä, valinnan poisto, jos valittu ei ole enää sopivien joukossa
    - `REASSIGNED`-tilassa vihreä ilmoitus "{nimi} vahvistettu sijaiseksi." (viestit lisätään T15:ssä).
  - Tiedostot: `frontend/src/components/CandidateCard.tsx`, `frontend/src/components/SubstitutePanel.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: tarkistuslistan kohdat 2 (ilman viestejä), 3, 4 ja 6. `CANDIDATE_NOT_AVAILABLE`-virhe kokeillaan kirjaamalla valitulle siivoojalle poissaolo toisessa välilehdessä ennen vahvistusta.

- [x] **T15 – Viestiluonnokset ja lähetys paneelissa** · AC: AC-29 (viestit), AC-30 · Koko: S
  - *Toteutettu 2026-12-03.* Tiedostot: `frontend/src/components/JobMessages.tsx` (uusi), `frontend/src/components/SubstitutePanel.tsx` ja `frontend/src/api/hooks.ts` (kehittäjän luvalla: `useSingleFlight` siirrettiin sinne, jotta `JobMessages` voi käyttää sitä ilman kehäriippuvuutta, P-029).
  - Lähetyksen vastauksen `sent_at` otetaan käyttöön heti, joten "Lähetä viestit" ei palaa käyttöön uudelleenhaun ajaksi. Vahvista pysyy samasta syystä poissa käytöstä onnistuneen vahvistuksen jälkeen.
  - Käsitarkistus (`npm run dev` ja Claude in Chrome), koko lista nollatusta demosta, nollaus ja poissaolo käyttöliittymän kautta:
    - Kohta 1 (M-5:n ehdottamalla tavalla): Lauttasaari, Sari ainoana sopivana. Lopuksi Olli S.:n poissaolo ja Koti Vainio: kolme parasta ja "Näytä kaikki sopivat (4)".
    - Kohta 2: vahvistus, luonnokset "Asiakkaalle: Koti Saarela" ja "Sijaiselle: Sari T.", tuplaklikattu "Lähetä viestit" → "Viestit lähetetty viestilokiin." ja "Viestit lähetetty 3.12.2026 klo 8.32", ei virhettä. Viestiloki (2) ja tapahtumaloki (4).
    - Kohdat 3 ja 6: Marko, kysymys → viestiloki (3), ruutu ja tuplaklikattu Vahvista → yksi vahvistus (tapahtumaloki 6), ja Leppävaara 13.15–16.15 Markon rivillä.
    - Kohta 4: Kerava, varoitus "Avain on poissa olevalla siivoojalla Laura K. …" ja Vahvista poissa käytöstä.
    - Kohta 5: Nurmijärvi, "Sopivaa sijaista ei löytynyt." ja karsitut (11) auki.
    - Kohta 7: nollaus paneelin ollessa auki → "Keikka ei ole työjonossa.", Viestiloki (0) "Ei lähetettyjä viestejä." ja Tapahtumaloki (1).
  - Tulokset: `npm run check` exit 0 (lint, tsc, types:check ja 389 passed).
  - Sisältö:
    - `JobMessages.tsx`: laatikot "Asiakkaalle: …" ja "Sijaiselle: …" (`whitespace-pre-line`, ei muokattava), "Lähetä viestit" / "Lähetetään…", ilmoitus "Viestit lähetetty viestilokiin.", "Viestit lähetetty {aika}" ja virhe `detail`-viestinä
    - `SubstitutePanel.tsx`: `JobMessages` `REASSIGNED`-tilassa.
  - Tiedostot: `frontend/src/components/JobMessages.tsx` (uusi), `frontend/src/components/SubstitutePanel.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: designin koko tarkistuslista (kohdat 1–7) nollatusta demosta alkaen.

## Kattavuus

| AC | Tehtävät |
|---|---|
| AC-1 | T5 |
| AC-2 | T5 |
| AC-3 | T5 |
| AC-4 | T6 |
| AC-5 | T6 |
| AC-6 | T1 (yksikkö), T7 (API) |
| AC-7 | T6 |
| AC-8 | T6 |
| AC-9 | T1 (yksikkö), T6 (API) |
| AC-10 | T6 |
| AC-11 | T1 (yksikkö), T6 (API) |
| AC-12 | T7 |
| AC-13 | T7 |
| AC-14 | T7 |
| AC-15 | T7 |
| AC-16 | T2 (yksikkö), T8 (API) |
| AC-17 | T8 |
| AC-18 | T8 |
| AC-19 | T8 |
| AC-20 | T2 (yksikkö), T9 (API) |
| AC-21 | T9 |
| AC-22 | T4 (poissaolo, nollaus), T6 (vahvistus), T8 (lähetys), T9 (kysymys), T10 (hylkäys) |
| AC-23 | T3 (yksikkö), T4 (API), T10 (vahvistuksen kuvaus) |
| AC-24 | T10 |
| AC-25 | T11 (edellytys), T13 |
| AC-26 | T13 |
| AC-27 | T14 |
| AC-28 | T14 |
| AC-29 | T11 (edellytys), T14 (vahvistus), T15 (viestit) |
| AC-30 | T11 (edellytys), T12, T15 (koko tarkistuslista) |

Poikkeustilanteet: P1 (osittain) → T5, T13. P2 → T1, T2, T6, T7, T9, T14. P3 (osittain) → T1, T6, T7, T14. P4 (osittain) → T7, T14. E1 → T5, T6. E2 → T6. E3 → T6. E4 → T6, T14. E5 → T8. E6 → T7, T8, T10, T14, T15.

Kaikki kriteerit AC-1–AC-30 on katettu.
