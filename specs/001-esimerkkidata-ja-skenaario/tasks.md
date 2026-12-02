---
spec: 001
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 001 – Tehtävät

Säännöt:
- Yksi tehtävä kerrallaan (`/sdd-impl 001`).
- Jokaisen tehtävän jälkeen kaikki testit menevät läpi.
- Hyväksytyssä listassa muuttuvat vain ruksit ja toteutusmerkinnät.

Huomioita:
- Uusia riippuvuuksia ei tarvita.
- Generaattori (`app/seed/generator.py`) ja skenaariomoduuli (`app/seed/scenario.py`) kasvavat tehtävissä T2–T5. Jokaisen tehtävän jälkeen `build_seed_data()` palauttaa eheän osajoukon: ensin siivoojat, sitten myös asiakkaat ja lopuksi keikat.
- Käynnistys lisää datan vasta tehtävästä T6 alkaen. Siihen asti data on käytössä vain `seeded_session`-fixturen kautta, joten sovellus toimii kuten ennen.
- Testit kirjoitetaan ensin, ja niiden pitää epäonnistua oikeasta syystä ennen toteutusta.

## Tehtävät

- [x] **T1 – Tietomalli, enumit ja viiteavaimet** · AC: AC-4 · Koko: M
  - Sisältö:
    - `JobStatus`, `AccessType` ja `RecipientType` (`StrEnum`)
    - taulut `Cleaner`, `Customer`, `Job`, `Absence`, `Notification` ja `AuditEvent` designin kentin, CHECK-ehdoin ja indeksein. Enumit tallennetaan muodossa `Enum(native_enum=False, validate_strings=True)`.
    - `models/__init__.py` vie taulut, jotta `Base.metadata` tuntee ne
    - `PRAGMA foreign_keys=ON` SQLite-yhteyksille (P-019)
    - vakiot `OFFICE_AREA`, `OFFICE_LAT` ja `OFFICE_LON`.
  - Testit ensin: `test_ac4_absence_table_has_no_reason_field`. Lisäksi `test_sqlite_foreign_keys_enabled` (viittaus olemattomaan siivoojaan nostaa `IntegrityError`:n), joka varmistaa P-019:n.
  - Tiedostot: `backend/app/domain/__init__.py`, `backend/app/domain/enums.py`, `backend/app/models/__init__.py`, `backend/app/models/tables.py`, `backend/app/db/session.py`, `backend/app/config.py`, `backend/tests/test_seed.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py` menee läpi, ja `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: uudet `backend/app/domain/__init__.py`, `backend/app/domain/enums.py`, `backend/app/models/tables.py` ja `backend/tests/test_seed.py`, muutetut `backend/app/models/__init__.py`, `backend/app/db/session.py` ja `backend/app/config.py`. Testit `test_ac4_absence_table_has_no_reason_field` ja `test_sqlite_foreign_keys_enabled`: 2 passed. `npm run check`: 31 passed.

- [x] **T2 – Viitedata, siivoojat ja datan lataus** · AC: AC-3, AC-5 (siivoojat) · Koko: M
  - Sisältö:
    - `reference.py`: alueet (kunta, postinumero, koordinaatit), 12 siivoojaa (nimi, koti, palvelualueet, `no_pets`), sukunimet, kadunnimet, lemmikit ja ohjeet
    - `scenario.py`: nimivakiot `LAURA_NAME` ja `SARI_NAME`
    - `generator.py`: `build_seed_data()` palauttaa tässä vaiheessa siivoojat (tunnisteet 1–12, työpäivä 8–17, `max_work_minutes = 480`), ajanjaksovakiot `HISTORY_START` ja `PLAN_END` sekä `random.Random(20261208)`
    - `loader.py`: `recreate_schema(engine)` ja `reset_demo_data(session) -> SeedCounts` (poistot riippuvuusjärjestyksessä, lisäys, commit ja rollback virheessä)
    - `tests/helpers.py`: `snapshot(session)`
    - `conftest.py`: moduulikohtainen fixture `seeded_session`.
  - Testit ensin: `test_ac3_seed_is_deterministic`, `test_ac5_cleaners_are_twelve_with_initial_names` ja `test_ac5_cleaner_fields_are_filled`
  - Tiedostot: `backend/app/seed/__init__.py`, `backend/app/seed/reference.py`, `backend/app/seed/scenario.py`, `backend/app/seed/generator.py`, `backend/app/seed/loader.py`, `backend/tests/helpers.py`, `backend/tests/conftest.py`, `backend/tests/test_seed.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py` menee läpi, ja `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: uudet `backend/app/seed/__init__.py`, `reference.py`, `scenario.py`, `generator.py` ja `loader.py` sekä `backend/tests/helpers.py`, muutetut `backend/tests/conftest.py` ja `backend/tests/test_seed.py`. Testit `test_ac3_seed_is_deterministic`, `test_ac5_cleaners_are_twelve_with_initial_names` ja `test_ac5_cleaner_fields_are_filled`: `test_seed.py` 5 passed. `npm run check`: 34 passed.

- [x] **T3 – Paikat, kiertomallit ja asiakkaat** · AC: AC-5 (asiakkaat), AC-6, AC-8 (asiakkaiden tiedot) · Koko: M
  - Sisältö:
    - mallipooli (`W` 50, `BB` 20, `BMM` 10, `BM_` 20, `MM__` 5, `____` 15) ja kiertävät vaiheet
    - lukitut paikat `scenario.py`:ssä: Lauran ti A, ti B, ke A, ke B ja to A sekä Sarin ti A (`____`)
    - sekoitus `rng.shuffle` ja jako paikoille järjestyksessä (siivooja, viikonpäivä, paikka)
    - asiakkaat paikkajärjestyksessä (tunnisteet 1–170): alue vakiosiivoojan palvelualueista, nimi "Koti Sukunimi", keksitty osoite, sisäänpääsytavan painot, avaimen haltija, lemmikki (ei `no_pets`-siivoojalle), hälytys ja ohje
    - neljä skenaarioasiakasta kiintein tiedoin ja asiakaskohtaiset aloitusajat ja kestot paikan rajoissa (käytetään T4:ssä)
    - `build_seed_data()` palauttaa siivoojat ja asiakkaat.
  - Testit ensin: `test_ac5_customers_cover_all_municipalities`, `test_ac5_customer_fields_are_filled`, `test_ac6_seed_has_variety` (parametrisoitu) ja `test_scenario_customers_have_fixed_attributes` (AC-8:n asiakastiedot: alue, kunta, sisäänpääsy, vakiosiivoojana Laura ja Keravan avaimen haltijana Laura)
  - Tiedostot: `backend/app/seed/scenario.py`, `backend/app/seed/generator.py`, `backend/app/seed/reference.py` (tarvittaessa), `backend/tests/test_seed.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py` menee läpi, ja `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: muutetut `backend/app/seed/scenario.py`, `backend/app/seed/generator.py` ja `backend/tests/test_seed.py`. Testit `test_ac5_customers_cover_all_municipalities`, `test_ac5_customer_fields_are_filled`, `test_ac6_seed_has_variety` (9 tapausta) ja `test_scenario_customers_have_fixed_attributes` (4 tapausta): `test_seed.py` 21 passed. `npm run check`: 50 passed.

- [x] **T4 – Keikat** · AC: AC-7, AC-8, AC-9 (Lauran myöhemmät keikat) · Koko: M
  - Sisältö:
    - keikkapäivät arkipäivinä väliltä ti 13.10.–pe 18.12.2026 kiertomallin ja vaiheen mukaan (viikkoindeksi ma 12.10. alkaen)
    - tila `DONE` ennen 8.12. ja `SCHEDULED` siitä alkaen
    - tekijä ja alkuperäinen tekijä on vakiosiivooja
    - järjestys (päivä, siivooja-id, aloitus, asiakas-id) ja tunnisteet 1:stä alkaen
    - `build_seed_data()` palauttaa siivoojat, asiakkaat ja keikat.
  - Testit ensin: `test_ac7_jobs_only_on_weekdays`, `test_ac7_status_by_date`, `test_ac7_no_overlap_and_within_workday`, `test_ac7_scheduled_jobs_belong_to_regular_cleaner`, `test_ac7_no_pets_cleaner_never_in_pet_home`, `test_ac7_key_holder_is_regular_cleaner`, `test_ac7_average_jobs_per_workday_in_plan_period`, `test_ac8_laura_has_exactly_four_scenario_jobs` ja `test_ac9_laura_has_jobs_after_wednesday_and_next_week`
  - Tiedostot: `backend/app/seed/generator.py`, `backend/tests/test_seed.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py` menee läpi, ja `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: muutetut `backend/app/seed/generator.py` ja `backend/tests/test_seed.py`. Tehtävän yhdeksän testiä: `test_seed.py` 30 passed. `npm run check`: 59 passed. Keikkoja 955 (`DONE` 780, `SCHEDULED` 175), suunnittelujakson keskiarvo 1,62 keikkaa siivoojaa ja työpäivää kohden.

- [x] **T5 – Sarin käynnit ja historian sijaiskäynnit** · AC: AC-9 (Sari), AC-7 (uudelleen) · Koko: M
  - Sisältö:
    - Sarin kolme Lauttasaaren käyntiä viikoilla 2, 4 ja 6 `scenario.py`:n vakioista (varataan ennen arvontaa)
    - satunnaiset sijaiskäynnit `DONE`-keikoille todennäköisyydellä 15 % designin ehdoilla: vapaa paikka, ei vakiosiivooja ja ei `no_pets` lemmikkikohteessa. Lauttasaaren skenaarioasiakas jätetään arvonnan ulkopuolelle.
    - `original_cleaner_id` pysyy vakiosiivoojana.
  - Testit ensin: `test_ac9_sari_visited_lauttasaari_exactly_three_times` ja `test_history_substitute_share_between_10_and_20_percent`. T4:n AC-7-testit (päällekkäisyys ja lemmikit) kattavat nyt myös sijaiskäynnit.
  - Tiedostot: `backend/app/seed/scenario.py`, `backend/app/seed/generator.py`, `backend/tests/test_seed.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_seed.py` menee läpi, ja `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: muutetut `backend/app/seed/scenario.py`, `backend/app/seed/generator.py` ja `backend/tests/test_seed.py`. Testit `test_ac9_sari_visited_lauttasaari_exactly_three_times` ja `test_history_substitute_share_between_10_and_20_percent`: `test_seed.py` 32 passed. `npm run check`: 61 passed. Sijaisosuus historiasta 10,5 % (82/780).

- [x] **T6 – Data luodaan käynnistyksessä** · AC: AC-1, AC-2, E3 · Koko: S
  - Sisältö: lifespan ajaa `_ensure_sqlite_directory`-funktion jälkeen `recreate_schema(engine)` ja `reset_demo_data(session)`.
  - Testit ensin: `test_ac1_startup_creates_all_tables_with_seed_data`, `test_ac2_restart_restores_initial_data` (`tmp_path`-tiedostokanta) ja `test_e3_startup_replaces_old_schema`
  - Tiedostot: `backend/app/main.py`, `backend/tests/test_api_demo.py`
  - Tarkistus: `uv run --directory backend pytest tests/test_api_demo.py` menee läpi, ja `npm run test` menee läpi (myös spec 000:n testit, joiden `client` lisää nyt datan). Käsin: `npm run dev:api` käynnistyy, ja `/api/health` palauttaa 200.
  - Toteutettu 2026-12-02: muutettu `backend/app/main.py`, uusi `backend/tests/test_api_demo.py`. Testit `test_ac1_startup_creates_all_tables_with_seed_data`, `test_ac2_restart_restores_initial_data` ja `test_e3_startup_replaces_old_schema`: 3 passed. `npm run check`: 64 passed. Käsin: `npm run dev:api`, `/api/health` 200, ja tiedostokannassa 12/170/955 riviä ja muut taulut tyhjiä.

- [x] **T7 – Nollausrajapinta `POST /api/demo/reset`** · AC: AC-10, E1, E2 · Koko: M
  - Sisältö:
    - `DemoResetResponse` (`cleaners`, `customers` ja `jobs`)
    - reitti `POST /demo/reset` tagissa `demo`: `SQLAlchemyError` kirjataan lokiin, ja vastaus on 500 `{"detail": "Demo reset failed"}`. 500 dokumentoidaan OpenAPI:in.
    - reitti lisätään `api_router`:iin
    - `npm run types` päivittää generoidut tyypit.
  - Testit ensin: `test_ac10_reset_restores_initial_data`, `test_ac10_reset_documented_in_openapi`, `test_e1_failed_reset_rolls_back` ja `test_e2_two_resets_give_same_state`
  - Tiedostot: `backend/app/schemas/demo.py`, `backend/app/api/demo.py`, `backend/app/api/__init__.py`, `backend/tests/test_api_demo.py`, `frontend/openapi.json` (generoitu), `frontend/src/api/schema.d.ts` (generoitu)
  - Tarkistus: `npm run check` menee läpi (myös `types:check`).
  - Toteutettu 2026-12-02: uudet `backend/app/schemas/demo.py` ja `backend/app/api/demo.py`, muutetut `backend/app/api/__init__.py`, `backend/tests/test_api_demo.py`, `frontend/openapi.json` (generoitu) ja `frontend/src/api/schema.d.ts` (generoitu). Testit `test_ac10_reset_restores_initial_data`, `test_ac10_reset_documented_in_openapi`, `test_e1_failed_reset_rolls_back` ja `test_e2_two_resets_give_same_state`: `test_api_demo.py` 7 passed. `npm run check`: 68 passed, `types:check` exit 0.

- [x] **T8 – Banneri: "Nollaa demo" ja vahvistusmodaali** · AC: AC-11, E1 (UI), E2 (UI) · Koko: M
  - Sisältö:
    - `postJson<T>(path, body?)`, joka heittää `ApiError`:n, jos vastaus ei ole 2xx
    - `useResetDemo()` (`useMutation`, onnistuessa `queryClient.invalidateQueries()`) ja tyyppi `DemoResetResponse` generoidusta skeemasta
    - `ConfirmDialog` (natiivi `<dialog>`, `showModal()`, Esc → `onCancel`, fokus Peruuta-painikkeessa) (P-020)
    - `ResetDemoButton` designin tiloilla ja teksteillä: "Nollaa demo", "Nollataanko demo?", "Nollataan…", "Demo palautettu alkutilaan." (5 s) ja "Demon nollaus epäonnistui. Yritä uudelleen."
    - banneriin tulee demopäivä vasemmalle ja painike oikealle.
  - Testit: frontendille ei ole yksikkötestejä (spec 000). Tarkistus tehdään tsc:llä, ESLintillä ja käsin.
  - Tiedostot: `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts`, `frontend/src/components/ConfirmDialog.tsx`, `frontend/src/components/ResetDemoButton.tsx`, `frontend/src/App.tsx`
  - Tarkistus: `npm run check` ja `npm run build` menevät läpi. Käsin designin AC-11-polku (`npm run dev`): modaali, Peruuta, Esc, nollaus, onnistumisviesti, health ja meta haetaan uudelleen, ja kun backend pysäytetään, näkyy virheviesti.
  - Toteutettu 2026-12-02: uudet `frontend/src/components/ConfirmDialog.tsx` ja `frontend/src/components/ResetDemoButton.tsx`, muutetut `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts` ja `frontend/src/App.tsx`. Ei yksikkötestejä (spec 000). `npm run check` exit 0 (68 passed, tsc ja ESLint OK), `npm run build` OK. Viten proxyn kautta: `POST /api/demo/reset` kahdesti → 200 ja samat määrät, ja backend pysäytettynä → 502. Selaimessa tehtävä AC-11-polku jäi kehittäjälle, koska selainlaajennus ei ollut yhteydessä.
  - Kehittäjä tarkisti käsin 2026-12-02: AC-11-polku selaimessa OK (modaali, Peruuta ilman verkkokutsua, Esc, taustan klikkaus, "Nollataan…" ja painike poissa käytöstä, onnistumisviesti, health ja meta haettiin uudelleen, virheviesti backend pysäytettynä). Fokus oli Peruuta-painikkeessa modaalin avautuessa.

<!-- Toteutusmerkintä lisätään ruksitun tehtävän alle, esim.:
  - Toteutettu 2026-12-03: muutetut tiedostot …, testit 12 passed
-->

## Kattavuus

| AC | Tehtävät |
|---|---|
| AC-1 | T6 |
| AC-2 | T6 |
| AC-3 | T2 (testi kattaa kasvavan datan myös tehtävissä T3–T5) |
| AC-4 | T1 |
| AC-5 | T2, T3 |
| AC-6 | T3 |
| AC-7 | T4, T5 |
| AC-8 | T3, T4 |
| AC-9 | T4, T5 |
| AC-10 | T7 |
| AC-11 | T8 |
| E1 | T7, T8 |
| E2 | T7, T8 |
| E3 | T6 |
| E4 | T6 (sama mekanismi kuin AC-2. Render tarkistetaan käsin julkaisun jälkeen.) |
| sääntö: sijaiskäynnit 10–20 % | T5 |
