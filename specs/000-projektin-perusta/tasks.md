---
spec: 000
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 000 – Tehtävät

Säännöt:
- Yksi tehtävä kerrallaan (`/sdd-impl 000`).
- Jokaisen tehtävän jälkeen kaikki testit menevät läpi.
- Hyväksytyssä listassa muuttuvat vain ruksit ja toteutusmerkinnät.

Huomioita:
- Juuren `package.json`-skriptit kasvavat tehtävä kerrallaan. Jokaisessa tehtävässä on olemassa vain ne skriptit, joiden osat on jo tehty. Täysi `npm run check` on käytössä tehtävästä T5 alkaen.
- Riippuvuuksien asennus (`uv add`, `uv lock`, `npm install`) ja `docker`-komennot kysyvät aina luvan.
- T8–T10 edellyttävät kehittäjän toimia: GitHub-repo ja push (T8) sekä Render-palvelu (T9). Claude ei pushaa.

## Tehtävät

- [x] **T1 – Backendin runko ja `/api/meta`** · AC: AC-4 (backend) · Koko: M
  - Sisältö:
    - uv-projekti (`package = false`) ja Python 3.12
    - riippuvuudet fastapi, uvicorn[standard] ja sqlalchemy, dev-ryhmään pytest, httpx ja ruff
    - `Settings`, `load_settings()`, `APP_NAME` ja `DEMO_DATE`
    - `create_app(settings)` ja `api_router`, jossa on `GET /api/meta`
    - `.gitattributes` (LF) ja `.gitignore`-rivi `backend/data/`
    - juuren `package.json` skripteillä `setup`, `dev:api`, `test` ja `lint` (tässä vaiheessa vain ruff).
  - Testit ensin: `test_ac4_meta_returns_fixed_demo_date`
  - Tiedostot: `backend/.python-version`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/main.py`, `backend/app/schemas/__init__.py`, `backend/app/schemas/system.py`, `backend/app/api/__init__.py`, `backend/app/api/system.py`, `backend/tests/__init__.py`, `backend/tests/conftest.py`, `backend/tests/test_api_system.py`, `package.json`, `.gitattributes`, `.gitignore`
  - Tarkistus: `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: kaikki listatut tiedostot luotu tai muutettu. Testit: 1 passed (1 varoitus: Starlette suosittaa httpx2:ta). ruff check ja ruff format --check OK. Käsin: `uvicorn` → `/api/meta` palauttaa `{"app_name":"Sijaisapu","demo_date":"2026-12-08"}` ja `/docs` palauttaa 200. Python 3.12.16 ja uv 0.13.12.

- [x] **T2 – Tietokantakerros ja `/api/health`** · AC: AC-1, AC-8, E1 · Koko: M
  - Sisältö:
    - `make_engine` (StaticPool muistinvaraiselle kannalle), `make_session_factory` ja `get_db`
    - `Base` ilman tauluja
    - lifespan luo SQLite-kansion
    - `GET /api/health` palauttaa 200 tai 503, ja 503 näkyy OpenAPI:ssa
    - fixture `db_session`.
  - Testit ensin: `test_ac1_health_ok_when_database_responds`, `test_e1_health_503_when_database_fails`, `test_ac8_db_isolation_first` ja `test_ac8_db_isolation_second`
  - Tiedostot: `backend/app/db/__init__.py`, `backend/app/db/session.py`, `backend/app/models/__init__.py`, `backend/app/main.py`, `backend/app/api/system.py`, `backend/app/schemas/system.py`, `backend/tests/conftest.py`, `backend/tests/test_api_system.py`, `backend/tests/test_db.py`
  - Tarkistus: `npm run test` ja `npm run lint` menevät läpi. `npm run dev:api` → `curl localhost:8000/api/health` palauttaa 200.
  - Toteutettu 2026-12-02: kaikki listatut tiedostot. Testit: 6 passed (lisäksi `test_e1_health_503_documented_in_openapi`; AC-8:n testit ajettu myös käänteisessä järjestyksessä). ruff OK. Käsin: `uvicorn` → `/api/health` palauttaa 200 `{"status":"ok","database":"ok"}`, ja `backend/data/sijaisapu.db` syntyy käynnistyksessä.

- [x] **T3 – Frontendin tarjoilu ja SPA-fallback** · AC: AC-2 (backend), AC-3, E3, E4 · Koko: M
  - Sisältö:
    - `mount_frontend(app, dist_dir)`, jossa on yksi catch-all-reitti
    - `api/`-polut saavat JSON-muotoisen 404:n
    - tiedosto palautetaan vain `dist`-hakemiston sisältä, muuten `index.html`
    - jos `dist` puuttuu, catch-all-reittiä ei rekisteröidä
    - `FRONTEND_DIST`-asetus ja fixture `spa_client` (tmp `dist`).
  - Testit ensin: `test_ac2_root_serves_frontend_index`, `test_ac3_unknown_frontend_route_serves_index`, `test_ac3_existing_asset_served_as_file`, `test_ac3_unknown_api_path_returns_json_404`, `test_ac3_path_traversal_does_not_leak_files` ja `test_e4_api_and_docs_work_without_frontend_build`
  - Tiedostot: `backend/app/spa.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/tests/conftest.py`, `backend/tests/test_api_spa.py`
  - Tarkistus: `npm run test` ja `npm run lint` menevät läpi.
  - Toteutettu 2026-12-02: kaikki listatut tiedostot. Testit: 15 passed (T3:n testit 9, kun parametrisoinnit lasketaan). ruff OK. Mutaatiotarkistus: kun polkusuojaus poistetaan, polkujen ohitustesti kaatuu. Käsin: palvelin väliaikaisella `FRONTEND_DIST`-hakemistolla → `/` ja `/jono` palauttavat HTML:n, `/assets/a.js` palauttaa JS:n, `/api/olematon` palauttaa JSON-muotoisen 404:n ja `/api/health` palauttaa 200.

- [x] **T4 – Frontendin runko ja `npm run dev`** · AC: AC-7 (osin) · Koko: M
  - Sisältö:
    - Vite, React ja TypeScript -pohja, Tailwind (`@tailwindcss/vite`), TanStack Query -provider ja ESLint
    - proxy `/api` → `localhost:8000`
    - väliaikainen `App.tsx`, joka näyttää otsikon "Sijaisapu"
    - juuren `package.json`: `workspaces`, `dev` (`concurrently`), `dev:web`, `typecheck` ja `build`, ja `lint` laajennetaan ESLintiin.
  - Tiedostot: `frontend/package.json`, `frontend/index.html`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/eslint.config.js`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/index.css`, `package.json`, `package-lock.json`
  - Tarkistus: `npm run lint`, `npm run typecheck`, `npm run build` ja `npm run test` menevät läpi.
    - Käsin: `npm run dev` → `localhost:5173` näyttää otsikon, ja `localhost:5173/api/meta` palauttaa JSONin proxyn kautta.
    - Käsin: kun `App.tsx` muuttuu, sivu päivittyy.
  - Toteutettu 2026-12-02: kaikki listatut tiedostot. Pohjana `create-vite@9` (`react-ts`), josta poistettiin esimerkkisisältö. TypeScript lukittu versioon ~5.9.3, ja oxlint korvattu ESLintillä (P-017). Tarkistukset: `npm run lint` OK (ESLint 10, ja stdin-koe osoitti sääntöjen toimivan), `npm run typecheck` OK, `npm run build` OK ja `npm run test` 15 passed. Käsin: Vite (5173) palauttaa sivun, jossa `lang="fi"` ja React-refresh ovat käytössä, ja `/api/meta` palauttaa 200 proxyn kautta. `npm run dev` (concurrently) ja HMR selaimessa jäivät kehittäjän tarkistettaviksi.

- [x] **T5 – API-tyyppiputki ja `npm run check`** · AC: AC-5, AC-6 · Koko: M
  - Sisältö:
    - `export_openapi.py` (deterministinen, LF, loppurivinvaihto)
    - `scripts/types.mjs` (`types` ja `--check`, CRLF-normalisointi, suomenkieliset viestit)
    - generoidut `frontend/openapi.json` ja `frontend/src/api/schema.d.ts`
    - juuren skriptit `types`, `types:check` ja `check`
    - openapi-typescript frontendin dev-riippuvuudeksi.
  - Testit ensin: `test_ac5_openapi_export_is_deterministic`
  - Tiedostot: `backend/scripts/export_openapi.py`, `backend/tests/test_openapi_export.py`, `scripts/types.mjs`, `frontend/openapi.json`, `frontend/src/api/schema.d.ts`, `frontend/package.json`, `frontend/eslint.config.js` (generoitu tiedosto ohitetaan), `package.json`, `package-lock.json`
  - Tarkistus: `npm run check` menee läpi.
    - Käsin (AC-5): lisätään väliaikaisesti kenttä `MetaResponse`:een → `npm run check` epäonnistuu viestillä "API-tyypit ovat vanhentuneet" → `npm run types` → `npm run check` menee läpi → kenttä poistetaan ja tyypit generoidaan uudelleen.
    - Käsin (AC-6): rikotaan väliaikaisesti ruff-sääntö → `npm run check` palauttaa exit-koodin ≠ 0.
  - Toteutettu 2026-12-02: kaikki listatut tiedostot. Testit: 16 passed. `npm run check` exit 0 (ruff, ESLint, tsc, types:check ja pytest). Käsin:
    - Ennen ensimmäistä generointia `types:check` palautti exit 1 ja ilmoituksen "API-tyypit ovat vanhentuneet" molemmista tiedostoista.
    - AC-5: väliaikainen kenttä `probe_field` → `check` exit 1 viestillä "API-tyypit ovat vanhentuneet" → `npm run types` → `types:check` ilmoitti "ajan tasalla". `check` kaatui silti AC-4:n testiin, koska kenttä muuttaa `/api/meta`-vastausta, kuten pitääkin. Kenttä poistettiin ja tyypit generoitiin uudelleen.
    - AC-6: väliaikainen `import sys` (F401) → `check` exit 1. Muutos palautettiin, ja `backend/app`-hakemistossa ei ole diffiä.

- [x] **T6 – Etusivu: banneri ja palvelimen tila** · AC: AC-2 (UI), AC-4 (frontend), AC-7, E2 · Koko: M
  - Sisältö:
    - `getJson` ja `ApiError`
    - `useHealth` ja `useMeta` generoiduilla tyypeillä
    - `formatDemoDate`
    - `App.tsx`: otsikko, banneri "Demopäivä: ti 8.12.2026" ja tila-kortti designin tiloineen ja teksteineen (lataus, OK, 503, ei yhteyttä ja "Yritä uudelleen").
  - Tiedostot: `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts`, `frontend/src/format.ts`, `frontend/src/App.tsx`
  - Tarkistus: `npm run check` menee läpi.
    - Käsin: `npm run dev` → etusivulla näkyvät banneri "Demopäivä: ti 8.12.2026" ja teksti "Palvelin toimii · Tietokanta OK".
    - Käsin (E2): `dev:api` pysäytetään → näkyy "Palvelimeen ei saada yhteyttä." ja painike "Yritä uudelleen".
  - Toteutettu 2026-12-02: kaikki listatut tiedostot. Uusia testejä ei ole, koska spec rajaa frontendin yksikkötestit pois. AC-4:n frontend-osan tarkistaa tsc: `useMeta` käyttää tyyppiä `components["schemas"]["MetaResponse"]`. `formatDemoDate`-funktion `Intl`-muotoilu tarkistettiin Nodella (`"ti 8.12.2026"`). `npm run check` exit 0 (16 passed), ja `npm run build` OK. Käsin: uvicorn ja Vite käynnistettiin, ja proxyn kautta `/api/meta` ja `/api/health` palauttavat 200. Vite tarjoilee uuden `App.tsx`:n, ja backend tarjoilee uuden `dist`-käännöksen. Selaimessa näkyvä banneri ja tila sekä E2 jäivät kehittäjän tarkistettaviksi.

- [x] **T7 – Docker-image ja compose** · AC: AC-1, AC-2 · Koko: M
  - Sisältö:
    - monivaiheinen `Dockerfile` (`node:24-alpine` → `python:3.12-slim`, uv versioon lukittuna, `uv sync --frozen --no-dev`, ei-root-käyttäjä, `PORT`)
    - `.dockerignore`
    - `docker-compose.yml` healthcheckillä.
  - Tiedostot: `Dockerfile`, `.dockerignore`, `docker-compose.yml`
  - Tarkistus:
    - `docker compose up --build` käynnistyy.
    - `curl localhost:8000/api/health` palauttaa 200 ja `{"status":"ok","database":"ok"}`.
    - `curl localhost:8000/jono` palauttaa HTML:n.
    - `curl localhost:8000/api/olematon` palauttaa JSON-muotoisen 404:n.
    - Käsin: selain `localhost:8000` näyttää bannerin ja tilan.
    - `npm run check` menee edelleen läpi.
  - Toteutettu 2026-12-02: `Dockerfile`, `.dockerignore` ja `docker-compose.yml`. uv on lukittu versioon 0.13.12 (`ghcr.io/astral-sh/uv:0.13.12`). `.dockerignore`:ssa käytetään `**/`-hakemistoja, jotta myös `frontend/node_modules` ja `backend/.venv` jäävät pois. Docker 27.2 ja image 285 MB. `docker compose up --build -d` OK, ja kontti on healthcheckin mukaan healthy. curl:
    - `/api/health` palauttaa 200 `{"status":"ok","database":"ok"}`
    - `/jono` palauttaa HTML:n
    - `/api/olematon` palauttaa JSON-muotoisen 404:n
    - `/assets/*.js` palauttaa JS:n, ja `/docs` palauttaa 200.

    Kontti ajetaan käyttäjänä `app` (uid 999), joka omistaa `/app/data`:n. `PORT=9001` toimii. `npm run check` exit 0 (16 passed). Selaintarkistus jäi kehittäjälle.

- [x] **T8 – GitHub Actions -CI** · AC: AC-9 · Koko: S
  - Sisältö: `ci.yml`.
    - Laukaisijat: `push` (kaikki haarat) ja `pull_request`.
    - Job `check`: Node 24, `astral-sh/setup-uv` (versio lukittu), `uv sync --directory backend --locked`, `npm ci` ja `npm run check`.
    - Job `docker`: `docker build .`.
  - Tiedostot: `.github/workflows/ci.yml`
  - Tarkistus: `npm run check` menee paikallisesti läpi.
    - Kehittäjä luo GitHub-repon, lisää remoten ja pushaa → molemmat jobit ovat vihreitä.
    - Käsin: väliaikainen ruff-virhe haarassa → CI punainen.
  - Toteutettu 2026-12-02: `.github/workflows/ci.yml`. Versiot:
    - `actions/checkout@v7` ja `actions/setup-node@v7`
    - `astral-sh/setup-uv@v10.4.1`. Julkaisu on lukittu, koska major-tagia ei ole. uv-versio on 0.13.12, ja välimuistin avaimena on `backend/uv.lock`.

    Oikeutena on `contents: read`. YAML jäsennettiin ja rakenne tarkistettiin. Käsin (Linux-simulaatio):
    - `node:24`-kontti, jossa uv 0.13.12, ja `git archive HEAD` -checkout: `uv sync --locked`, `npm ci` ja `npm run check` (exit 0, 16 passed)
    - `docker build` samasta checkoutista OK
    - paikallisesti `npm run check` exit 0 (16 passed).

    GitHub-repo, push ja CI:n punainen ajo jäivät kehittäjälle.

- [x] **T9 – Render-julkaisu** · AC: AC-10 · Koko: S
  - Sisältö: `render.yaml` (`type: web`, `runtime: docker`, `plan: free`, `region: frankfurt`, `branch: main`, `autoDeployTrigger: commit`, `healthCheckPath: /api/health`, `PORT=8000`).
  - Tiedostot: `render.yaml`
  - Tarkistus: kehittäjä luo palvelun Renderissä (New → Blueprint) ja pushaa main-haaraan.
    - Julkaistun osoitteen `/api/health` palauttaa 200.
    - Etusivu näyttää bannerin ja tilan.
  - Toteutettu 2026-12-02: `render.yaml` (palvelu `sijaisapu`). `autoDeploy: true` on korvattu kentällä `autoDeployTrigger: commit` (M-3, kehittäjän valinta). Tarkistukset:
    - `uvx check-jsonschema` Renderin skeemaa (`render.com/schema/render.yaml.json`) vasten OK. Virheelliset arvot (`autoDeployTrigger: always`, `region: helsinki`) hylätään.
    - `npm run check` exit 0 (16 passed).
    - T8:n CI-ajo GitHubissa on vihreä (`gh run list`).

    Palvelun luonti Renderissä ja julkaistun osoitteen tarkistus jäivät kehittäjälle.

- [x] **T10 – README ja CLAUDE.md:n komennot** · AC: AC-11 · Koko: S
  - Sisältö:
    - README:
      - käynnistys Dockerilla (`docker compose up --build` → `http://localhost:8000`)
      - varaohje ilman Dockeria: uv:n asennus, `npm run setup` ja `npm run dev` → `http://localhost:5173`
      - demolinkki (T9:n osoite)
      - Renderin ilmaisversio: noin minuutin herääminen ja datan nollautuminen tauon jälkeen.
    - CLAUDE.md: komentotaulukko (`npm run test`, `npm run lint`, `npm run typecheck`, `npm run types`, `npm run check`, `npm run dev`, `npm run setup`, `docker compose up --build`).
  - Tiedostot: `README.md`, `CLAUDE.md`
  - Tarkistus: `npm run check` menee läpi. Käsin: README:n ohjeet kokeillaan sellaisinaan, ja demolinkki aukeaa.
  - Toteutettu 2026-12-02: `README.md` ja `CLAUDE.md` (vain Komennot-osio).
    - README:n osiot: Demo (https://sijaisapu.onrender.com ja ilmaisversion rajoitukset), Käynnistys Dockerilla, Käynnistys ilman Dockeria (Node 24, uv, `setup` ja `dev`), Kehityskomennot ja Lisätietoa.
    - Demolinkki tarkistettiin curlilla: `/api/health` palauttaa 200 `{"status":"ok","database":"ok"}`, `/` palauttaa HTML:n, `/api/meta` demopäivän 2026-12-08 ja `/api/olematon` JSON-muotoisen 404:n.
    - README:n komennot `setup`, `test`, `lint`, `typecheck`, `types` ja `check` ajettiin: kaikki exit 0, `check` 16 passed. Ne eivät muuttaneet tiedostoja.
    - `dev` ja `docker compose up --build` kokeiltiin T6:ssa ja T7:ssä.

<!-- Toteutusmerkintä lisätään ruksitun tehtävän alle, esim.:
  - Toteutettu 2026-12-03: muutetut tiedostot …, testit 12 passed
-->

## Kattavuus

| AC | Tehtävät |
|---|---|
| AC-1 | T2 (API-testi), T7 (Docker) |
| AC-2 | T3 (tarjoilu), T6 (sisältö), T7 (Docker) |
| AC-3 | T3 |
| AC-4 | T1 (backend), T6 (frontend) |
| AC-5 | T5 |
| AC-6 | T5 |
| AC-7 | T4, T6 |
| AC-8 | T2 |
| AC-9 | T8 |
| AC-10 | T9 |
| AC-11 | T10 |
| E1 | T2 |
| E2 | T6 |
| E3 | T3 |
| E4 | T3 |
