---
spec: 003
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 003 – Tehtävät

Säännöt:
- Yksi tehtävä kerrallaan (`/sdd-impl 003`).
- Jokaisen tehtävän jälkeen kaikki testit menevät läpi.
- Hyväksytyssä listassa muuttuvat vain ruksit ja toteutusmerkinnät.

Huomioita:
- Uusia riippuvuuksia ei tarvita (design).
- **Backend ensin, frontend sitten.** T1–T7 tekevät backendin. Sovellus toimii koko ajan kuten ennen, ja uudet rajapinnat näkyvät `/docs`-sivulla. T8–T11 tekevät käyttöliittymän. Jokainen frontend-tehtävä jättää sivun toimivaan tilaan.
- **Generoidut tyypit päivitetään samassa tehtävässä.** Jokainen tehtävä, joka muuttaa API:a (T3–T7), ajaa `npm run types`, jotta `npm run check` (`types:check`) pysyy vihreänä. Generoituja tiedostoja (`frontend/openapi.json`, `frontend/src/api/schema.d.ts`) ei muokata käsin.
- **Testit ensin.** Testit kirjoitetaan ennen toteutusta, ja niiden pitää epäonnistua oikeasta syystä. Testien nimet ovat designin testisuunnitelman mukaiset. Poikkeus on T7:n integraatiotestit AC-9 ja AC-15: ne yhdistävät jo valmiit osat ja voivat mennä läpi heti. Jos ne epäonnistuvat, korjaus tehdään designin rajoissa.
- **Testit kirjoitetaan rajapinnan kautta.** API-testit hakevat keikat asiakkaan nimen ja päivän perusteella (`app.seed.scenario`-vakiot) eivätkä tunnisteella. Muuttumattomuus tarkistetaan funktiolla `tests.helpers.snapshot`.
- **Käyttöliittymä tarkistetaan käsin.** AC-18–AC-22 tarkistetaan komennolla `npm run dev` designin tarkistuslistan kohdilla 1–7. Toteutusmerkintään kirjataan, mitkä kohdat tarkistettiin.
- Jokaisen tehtävän lopuksi ajetaan `npm run check`, ja tiedostoon `docs/tekoalyloki.md` lisätään rivi.

## Tehtävät

### Backend

- [x] **T1 – Poissaolon säännöt ja päivämäärätekstit (domain)** · AC: AC-2, AC-5, AC-7 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/absences.py` (uusi), `backend/app/domain/texts.py` ja `backend/tests/test_absence_rules.py` (uusi). Testit: `test_ac2_is_affected_by_absence` (6 tilaa × 4 päivää), `test_ac2_affected_statuses_are_scheduled_and_reassigned`, `test_ac5_validate_absence_dates` (10 parametria, myös tarkistusjärjestys, `start == end` ja `start == today`), `test_ac7_periods_overlap` (12 parametria), `test_absence_error_codes`, `test_format_date_fi` (8 parametria) ja `test_format_date_range_fi` (3 parametria), yhteensä 59 passed. `npm run check` exit 0 (224 passed).
  - Sisältö:
    - `AbsenceErrorCode` (kuusi koodia)
    - `AFFECTED_STATUSES`
    - `is_affected_by_absence`
    - `validate_absence_dates` (tarkistusjärjestys: loppu puuttuu, loppu ennen alkua, alku ennen tätä päivää)
    - `periods_overlap` (avoin loppu on ääretön)
    - `format_date_fi` ja `format_date_range_fi` (kiinteät viikonpäivät, sama päivä ja avoin loppu).
  - Testit ensin: `test_ac2_is_affected_by_absence`, `test_ac5_validate_absence_dates` (myös `start == end` ja `start == today`), `test_ac7_periods_overlap` (sisäkkäiset, yksi yhteinen päivä, peräkkäiset, avoin loppu), `test_format_date_fi` ja `test_format_date_range_fi`.
  - Tiedostot: `backend/app/domain/absences.py` (uusi), `backend/app/domain/texts.py`, `backend/tests/test_absence_rules.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_absence_rules.py` ja `npm run check` menevät läpi.

- [x] **T2 – Arkipäivänavigointi ja konfiguraatio** · AC: AC-19 (yksikkö) · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/domain/calendar.py` (uusi), `backend/app/config.py`, `backend/app/seed/generator.py` ja `backend/tests/test_absence_rules.py`. Testit: `test_adjacent_workdays` (11 parametria: välin alku ja loppu, välin sisällä, perjantai → maanantai, maanantai → perjantai, la ja su, välin ulkopuolella ennen ja jälkeen sekä viikonloppu heti välin jälkeen). `test_absence_rules.py`, `test_seed.py` ja `test_api_demo.py` yhteensä 110 passed, joten data ei muuttunut. `npm run check` exit 0 (235 passed).
  - Sisältö:
    - `adjacent_workdays(day, first, last)`
    - `config.py`: `PLAN_END_DATE = date(2026, 12, 18)` ja `DEFAULT_ACTOR = "Työnjohtaja"`
    - `generator.py`: `PLAN_END = PLAN_END_DATE` configista. Data ei muutu.
  - Testit ensin: `test_adjacent_workdays` (parametrisoitu: välin alku ja loppu, perjantai → maanantai, viikonloppu, välin ulkopuolella ennen ja jälkeen).
  - Tiedostot: `backend/app/domain/calendar.py` (uusi), `backend/app/config.py`, `backend/app/seed/generator.py`, `backend/tests/test_absence_rules.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_absence_rules.py tests/test_seed.py tests/test_api_demo.py` ja `npm run check` menevät läpi. Specin 001 testit varmistavat, ettei data muutu.

- [x] **T3 – Päivänäkymän rajapinta `GET /api/day`** · AC: AC-12, AC-13, AC-14, AC-19 (API) · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/services/views.py`, `backend/app/services/schedule.py`, `backend/app/schemas/jobs.py`, `backend/app/api/schedule.py` ja `backend/tests/test_api_day.py` (uusia), `backend/app/api/__init__.py` sekä generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts`. Testit: tehtävän kuusi testiä (`test_ac14_invalid_date_is_422` 3 parametria, `test_day_navigation_dates` 5 parametria) ja lisäksi `test_ac12_absent_flag_follows_absence_dates` (3 parametria, myös avoin loppu), `test_ac13_needs_action_job_stays_on_assignee_row` ja `test_day_cleaner_workday_times`. `test_api_day.py` 17 passed. `npm run check` exit 0 (252 passed).
  - Sisältö:
    - `JobView`, `DayCleanerView` ja `DayView` (`services/views.py`)
    - `_job_views` ja `get_day` (`services/schedule.py`): aktiiviset siivoojat järjestyksessä `name, id`, keikat siivoojittain, `absent`-tieto ja `adjacent_workdays(day, DEMO_DATE, PLAN_END_DATE)`
    - skeemat `JobSummary`, `DayCleaner` ja `DayResponse`
    - reitti `GET /day` (`date` valinnainen, oletus demopäivä)
    - reititin rekisteröidään, ja tyypit generoidaan.
  - Testit ensin (`test_api_day.py`):
    - `test_ac12_day_lists_all_active_cleaners_sorted_with_absence_flag`
    - `test_ac13_day_jobs_sorted_with_fields`
    - `test_ac14_day_defaults_to_demo_date`
    - `test_ac14_invalid_date_is_422`
    - `test_ac14_weekend_returns_cleaners_without_jobs`
    - `test_day_navigation_dates`.
  - Tiedostot: `backend/app/services/views.py` (uusi), `backend/app/services/schedule.py` (uusi), `backend/app/schemas/jobs.py` (uusi), `backend/app/api/schedule.py` (uusi), `backend/app/api/__init__.py`, `frontend/openapi.json` ja `frontend/src/api/schema.d.ts` (generoitu), `backend/tests/test_api_day.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_api_day.py` ja `npm run check` menevät läpi. `/docs` näyttää uuden reitin.

- [x] **T4 – Poissaolon kirjaus `POST /api/absences`** · AC: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-8 · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/services/views.py`, `backend/app/services/absences.py`, `backend/app/schemas/absences.py` ja `backend/app/api/absences.py` (uusia lukuun ottamatta `views.py`:tä), `backend/app/api/__init__.py`, generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts` sekä `backend/tests/test_api_absences.py` (uusi). Testit: tehtävän yhdeksän testiä (`test_ac5_invalid_dates_rejected` 3 ja `test_ac6_unknown_or_inactive_cleaner_rejected` 2 parametria), `test_api_absences.py` 12 passed. `npm run check` exit 0 (264 passed). Muutosehdotus M-1 (422-vastauksen kaksi muotoa OpenAPI-skeemassa) odottaa kehittäjän päätöstä.
  - Sisältö:
    - `AbsenceImpact` ja `RecordedAbsence` (`services/views.py`)
    - `AbsenceError`
    - `plan_absence`: päivien tarkistus, siivoojan olemassaolo ja aktiivisuus ja vaikuttuvat keikat. **Ei vielä päällekkäisyystarkistusta (T5).**
    - `record_absence`: poissaolo, `NEEDS_ACTION`, `version += 1` ja commit tai rollback
    - skeemat `AbsenceRequest` (`extra="forbid"`, `end_date` valinnainen ja kuvaus), `AbsenceOut`, `AbsenceImpactResponse`, `AbsenceCreatedResponse` ja `AbsenceErrorResponse`
    - reitti `POST /absences` (201, virheet 422 `{code, detail}` P-024:n mukaan, `responses`-ilmoitukset OpenAPI:in)
    - tyypit generoidaan.
  - Testit ensin (`test_api_absences.py`):
    - `test_ac1_records_absence_with_only_dates_and_recorder`
    - `test_ac1_reason_field_is_rejected`
    - `test_ac2_jobs_in_range_move_to_needs_action`
    - `test_ac2_reassigned_job_is_affected`
    - `test_ac3_other_jobs_unchanged`
    - `test_ac4_assignee_kept_and_version_incremented`
    - `test_ac5_invalid_dates_rejected`
    - `test_ac6_unknown_or_inactive_cleaner_rejected`
    - `test_ac8_absence_without_jobs_is_recorded`.
  - Tiedostot: `backend/app/services/views.py`, `backend/app/services/absences.py` (uusi), `backend/app/schemas/absences.py` (uusi), `backend/app/api/absences.py` (uusi), `backend/app/api/__init__.py`, generoidut tyypit, `backend/tests/test_api_absences.py` (uusi)
  - Tarkistus: `uv run --directory backend pytest tests/test_api_absences.py` ja `npm run check` menevät läpi.

- [x] **T5 – Päällekkäisen poissaolon esto** · AC: AC-7, AC-10 · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/services/absences.py`, `backend/app/api/absences.py`, generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts` sekä `backend/tests/test_api_absences.py`. Testit: `test_ac7_overlapping_absence_rejected`, `test_ac7_consecutive_absences_allowed`, `test_ac10_same_absence_twice_second_rejected` ja lisäksi `test_ac7_other_cleaners_absence_does_not_overlap`. `test_api_absences.py` 16 passed. `npm run check` exit 0 (268 passed).
  - Sisältö:
    - `plan_absence` tarkistaa siivoojan olemassa olevat poissaolot `periods_overlap`-funktiolla (ensimmäinen päällekkäinen `id`-järjestyksessä) ja nostaa virheen `ABSENCE_OVERLAP`, jonka viestissä on `format_date_range_fi`
    - rajapinta palauttaa 409:n
    - `responses`-ilmoitus päivitetään, ja tyypit generoidaan.
  - Testit ensin: `test_ac7_overlapping_absence_rejected`, `test_ac7_consecutive_absences_allowed` ja `test_ac10_same_absence_twice_second_rejected`.
  - Tiedostot: `backend/app/services/absences.py`, `backend/app/api/absences.py`, generoidut tyypit, `backend/tests/test_api_absences.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_absences.py` ja `npm run check` menevät läpi.

- [x] **T6 – Esikatselu `POST /api/absences/preview`** · AC: AC-11 · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/api/absences.py`, generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts` sekä `backend/tests/test_api_absences.py`. Testit: `test_ac11_preview_matches_record_and_writes_nothing` ja `test_ac11_preview_returns_same_errors` (6 parametria: AC-5:n kolme tapausta, tuntematon ja passiivinen siivooja sekä päällekkäinen poissaolo). `test_api_absences.py` 23 passed. `npm run check` exit 0 (275 passed).
  - Sisältö: reitti kutsuu funktiota `plan_absence` ja palauttaa `AbsenceImpactResponse`n (200) tai samat virheet kuin kirjaus (422 ja 409, P-023). Tyypit generoidaan.
  - Testit ensin: `test_ac11_preview_matches_record_and_writes_nothing` ja `test_ac11_preview_returns_same_errors` (parametrisoitu AC-5–AC-7:n tapauksilla).
  - Tiedostot: `backend/app/api/absences.py`, generoidut tyypit, `backend/tests/test_api_absences.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_absences.py` ja `npm run check` menevät läpi.

- [x] **T7 – Työjono `GET /api/queue` ja skenaariotestit** · AC: AC-16, AC-17, AC-15, AC-9 · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `backend/app/services/schedule.py`, `backend/app/api/schedule.py`, generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts`, `backend/tests/test_api_queue.py` (uusi), `backend/tests/test_api_day.py` ja `backend/tests/test_api_absences.py`. Testit: `test_ac16_queue_sorted_with_fields`, `test_ac16_empty_queue_is_empty_list`, `test_ac17_laura_scenario_queue_order`, `test_ac15_laura_absent_on_tuesday_with_needs_action_jobs` ja `test_ac9_recorded_absence_excludes_cleaner_from_candidates`. Kolme tiedostoa yhteensä 45 passed. `npm run check` exit 0 (280 passed).
  - Sisältö:
    - `get_queue`: `_job_views(Job.status == NEEDS_ACTION)`, järjestys päivä, alkuaika ja `id`
    - reitti `GET /queue` (`list[JobSummary]`)
    - tyypit generoidaan.
  - Testit ensin:
    - `test_api_queue.py`: `test_ac16_queue_sorted_with_fields` (kahden siivoojan poissaolot, joiden keikat lomittuvat), `test_ac16_empty_queue_is_empty_list` ja `test_ac17_laura_scenario_queue_order`
    - integraatiotestit: `test_ac15_laura_absent_on_tuesday_with_needs_action_jobs` (`test_api_day.py`) ja `test_ac9_recorded_absence_excludes_cleaner_from_candidates` (`test_api_absences.py`).
  - Tiedostot: `backend/app/services/schedule.py`, `backend/app/api/schedule.py`, generoidut tyypit, `backend/tests/test_api_queue.py` (uusi), `backend/tests/test_api_day.py`, `backend/tests/test_api_absences.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_queue.py tests/test_api_day.py tests/test_api_absences.py` ja `npm run check` menevät läpi.

### Frontend

- [x] **T8 – Frontendin perusosat: virheet, hookit, tekstit ja Modal** · AC: edellytys AC-18–AC-22 · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot: `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts`, `frontend/src/labels.ts` (uusi), `frontend/src/format.ts`, `frontend/src/components/Modal.tsx` (uusi) ja `frontend/src/components/ConfirmDialog.tsx`. Testit: ei yksikkötestejä (spec 000). Muotoilufunktiot kokeiltiin kertaluonteisesti Nodella (esim. "4 keikkaa: ti 8.12. ja ke 9.12.", "1 keikka vaatii toimenpiteen", "9.00"). `npm run check` exit 0 (280 passed). Käsin (kehittäjä, `npm run dev`): "Nollaa demo" kysyy vahvistuksen kuten ennen, ja Peruuta, Esc ja taustan klikkaus sulkevat modaalin (spec 001 AC-11).
  - Sisältö:
    - `ApiError` lukee kentät `code` ja `detail` virhevastauksen JSON-rungosta. Listamuotoinen `detail` ohitetaan.
    - Hookit `useDay`, `useQueue`, `useAbsencePreview` (`retry: false`) ja `useRecordAbsence` (`invalidateQueries()`) sekä niiden tyypit generoidusta skeemasta
    - `labels.ts`: tilojen ja sisäänpääsytapojen tekstit ja tilojen värit designin taulukon mukaan
    - `format.ts`: `formatShortDay`, `formatClock`, `toMinutes`, `formatJobCount` ja `formatAffectedSummary`
    - `Modal.tsx` (`<dialog>`-logiikka siirretään `ConfirmDialog`ista), ja `ConfirmDialog` käyttää sitä.
  - Näkyvä käytös ei muutu vielä.
  - Testit: frontendille ei ole yksikkötestejä (spec 000). ESLint ja tsc tarkistavat koodin.
  - Tiedostot: `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts`, `frontend/src/labels.ts` (uusi), `frontend/src/format.ts`, `frontend/src/components/Modal.tsx` (uusi), `frontend/src/components/ConfirmDialog.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: "Nollaa demo" kysyy vahvistuksen kuten ennen, ja Peruuta, Esc ja taustan klikkaus sulkevat modaalin (spec 001 AC-11).

- [x] **T9 – Päivänäkymä ja aikajana** · AC: AC-18, AC-19, AC-22 (laskuri) · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot: `frontend/src/components/Timeline.tsx` (uusi), `frontend/src/components/DayView.tsx` (uusi) ja `frontend/src/App.tsx`. Testit: ei yksikkötestejä (spec 000). `npm run check` exit 0 (280 passed). Käsin Chromessa (`npm run dev`), tarkistuslistan kohdat 1 (ilman jonoa), 2 ja 7 päivänäkymän osalta: ti 8.12.2026, 12 riviä aakkosjärjestyksessä, tuntiasteikko 8–17, Laura K.:n keikat 9.00–11.30 ja 12.30–15.30 (sarakkeet 14 ja 56), selitys, laskuri "0 keikkaa vaatii toimenpiteen" ja "Nollaa demo" toimii. Navigointi 8.12.→18.12. ja takaisin (11.12.→14.12., reunoilla painikkeet poissa käytöstä). API:n kautta kirjatun poissaolon jälkeen "Poissa", raidoitus, punaiset lohkot ja punertava laskuri 4. Backend pysäytettynä virhe "Päivän keikkoja ei saatu haettua." ja "Yritä uudelleen", joka palauttaa näkymän backendin käynnistyttyä.
  - Sisältö:
    - `Timeline.tsx`: CSS-grid, jossa on sarake viittä minuuttia kohden. Aikaväli lasketaan työpäivistä ja keikoista, ja ylhäällä on tuntiasteikko. Lohkojen paikka ja väri määräytyvät tilan mukaan, ja `title`-attribuutissa on keikan tiedot. Poissa olevan rivillä on merkintä "Poissa" ja raidoitus.
    - `DayView.tsx`: "‹ Edellinen" ja "Seuraava ›" (`previous_date` ja `next_date`), päivä, laskuri `formatJobCount` (`useQueue`), värien selitys sekä lataus- ja virhetilat ("Yritä uudelleen"). Painike "Ilmoita poissaolo" lisätään T11:ssä.
    - `App.tsx`: asettelu `max-w-7xl` ja `selectedDate`. Palvelimen tila -kortti siirtyy alas.
  - Tiedostot: `frontend/src/components/Timeline.tsx` (uusi), `frontend/src/components/DayView.tsx` (uusi), `frontend/src/App.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`, tarkistuslistan kohdat 1 (ilman jonoa) ja 2 sekä kohta 7 päivänäkymän osalta. Laura K.:n keikat näkyvät ti 8.12. klo 9.00 ja 12.30.

- [x] **T10 – Työjono** · AC: AC-22 · Koko: S
  - *Toteutettu 2026-12-02.* Tiedostot: `frontend/src/components/WorkQueue.tsx` (uusi) ja `frontend/src/App.tsx`. Testit: ei yksikkötestejä (spec 000). `npm run check` exit 0 (280 passed). Käsin Chromessa (`npm run dev`): tyhjän jonon teksti "Ei toimenpiteitä vaativia keikkoja." ja lukumäärä 0. Lauran poissaolo 8.–9.12. kirjattiin API:n kautta (fetch sivulta, ei `/docs`-sivulta), ja uudelleenlatauksen jälkeen jonossa oli neljä korttia järjestyksessä Saarela ti 9.00, Lehtimäki ti 12.30, Keränen ke 9.00 ja Nurminen ke 13.00, ja jokaisella kortilla oli päivä ja aika, alue ja kunta, sisäänpääsytapa, tilamerkki ja "Poissa: Laura K.". Laskuri näytti 4. Kohta 7 jonon osalta: backend pysäytettynä "Työjonoa ei saatu haettua." ja "Yritä uudelleen", joka palauttaa jonon backendin käynnistyttyä.
  - Sisältö:
    - `WorkQueue.tsx`: otsikko "Työjono" ja lukumäärä
    - kortit, joissa on asiakas, "ti 8.12. klo 9.00–12.00", alue ja kunta, sisäänpääsytapa suomeksi, tilamerkki ja "Poissa: <nimi>"
    - tyhjän jonon teksti "Ei toimenpiteitä vaativia keikkoja." sekä lataus- ja virhetilat
    - `App.tsx`: työjono päivänäkymän oikealle puolelle (`lg`) tai alle.
  - Tiedostot: `frontend/src/components/WorkQueue.tsx` (uusi), `frontend/src/App.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: tyhjän jonon teksti näkyy. Kun poissaolo kirjataan `/docs`-sivulta (Laura K., 8.–9.12.) ja sivu ladataan uudelleen, jonossa on neljä korttia oikeassa järjestyksessä ja laskuri näyttää 4. Kohta 7 jonon osalta.

- [x] **T11 – Poissaolon kirjausmodaali** · AC: AC-20, AC-21 · Koko: M
  - *Toteutettu 2026-12-02.* Tiedostot: `frontend/src/components/AbsenceDialog.tsx` (uusi) ja `frontend/src/components/DayView.tsx`. Testit: ei yksikkötestejä (spec 000). `npm run check` exit 0 (280 passed). Käsin Chromessa nollatusta demosta: kohdat 3–6 (esikatselu "4 keikkaa: ti 8.12. ja ke 9.12." ja neljä riviä, ei syykenttää; kirjaus → ilmoitus "Poissaolo kirjattu. 4 keikkaa siirtyi työjonoon.", "Poissa", punaiset lohkot, laskuri 4 ja neljä korttia ilman uudelleenlatausta; sama kirjaus uudelleen → päällekkäisyysviesti ja kirjaus estetty; loppupäivä ennen alkupäivää → "Loppupäivä on ennen alkupäivää."). Lisäksi loppupäivä seuraa alkupäivää, lomake tyhjenee avattaessa, Peruuta, Esc ja taustan klikkaus sulkevat modaalin tallentamatta ja ilmoitus katoaa. Kohdat 1, 2 ja 7 tarkistettiin T9:ssä ja T10:ssä, ja "Nollaa demo" kokeiltiin uudelleen. Kirjausvirheen viestiä ("Poissaolon kirjaus epäonnistui.") ei kokeiltu käsin.
  - Sisältö:
    - `AbsenceDialog.tsx`:
      - kentät siivooja, alkupäivä ja loppupäivä (oletukset, `min`-rajat, loppupäivä seuraa alkupäivää)
      - automaattinen esikatselu, jossa on yhteenveto, keikkalista ja lataus- ja virhetilat
      - "Kirjaa poissaolo" käytössä vain onnistuneen esikatselun jälkeen, kirjauksen ajan "Kirjataan…"
      - virheviesti `detail`-kentästä tai "Poissaolon kirjaus epäonnistui."
      - Peruuta, Esc ja taustan klikkaus.
    - `DayView.tsx`: painike "Ilmoita poissaolo" ja 5 sekunnin onnistumisilmoitus.
  - Tiedostot: `frontend/src/components/AbsenceDialog.tsx` (uusi), `frontend/src/components/DayView.tsx`
  - Tarkistus: `npm run check` menee läpi. Käsin `npm run dev`: designin koko tarkistuslista (kohdat 1–7) nollatusta demosta alkaen.

## Kattavuus

| AC | Tehtävät |
|---|---|
| AC-1 | T4 |
| AC-2 | T1 (yksikkö), T4 (API) |
| AC-3 | T4 |
| AC-4 | T4 |
| AC-5 | T1 (yksikkö), T4 (API), T6 (esikatselu) |
| AC-6 | T4, T6 (esikatselu) |
| AC-7 | T1 (yksikkö), T5 (API), T6 (esikatselu) |
| AC-8 | T4 |
| AC-9 | T7 |
| AC-10 | T5 |
| AC-11 | T6 |
| AC-12 | T3 |
| AC-13 | T3 |
| AC-14 | T3 |
| AC-15 | T7 |
| AC-16 | T7 |
| AC-17 | T7 |
| AC-18 | T8 (edellytys), T9 |
| AC-19 | T2 (yksikkö), T3 (API), T9 (käsin) |
| AC-20 | T8 (edellytys), T11 |
| AC-21 | T8 (edellytys), T11 |
| AC-22 | T9 (laskuri), T10 (työjono) |

Poikkeustilanteet: P5 (osittain) → T4, T7. E1 → T5, T11. E2 → T4, T11. E3 → T4. E4 → T4, T11. E5 → T5, T11. E6 → T9, T10, T11. E7 → T4.

Kaikki kriteerit AC-1–AC-22 on katettu.
