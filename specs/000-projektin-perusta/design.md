---
spec: 000
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 000 – Design

## Yhteenveto
Repo jaetaan kahteen osaan: `backend/` (FastAPI) ja `frontend/` (Vite ja React). Juuren `package.json` toimii npm-työtilana (workspaces) ja kokoaa kehityskomennot (P-012).

Backendin Python-ympäristöä hallitaan uv:llä (P-013). Python 3.12 ja kaikki riippuvuudet lukitaan tiedostoihin `backend/.python-version` ja `backend/uv.lock`. Python-komennot ajetaan muodossa `uv run --directory backend …`, joten samat npm-skriptit toimivat Windowsissa, Linuxissa, CI:ssä ja Dockerissa.

Backend tarjoaa kaksi endpointia, `/api/health` ja `/api/meta`. Jos frontendin käännös on olemassa, backend tarjoilee myös sen ja ohjaa tuntemattomat reitit SPA:n `index.html`:ään. Tuntemattomat `/api/`-polut saavat JSON-muotoisen 404:n.

OpenAPI-skeema viedään tiedostoon ilman käynnissä olevaa palvelinta. Siitä generoidaan `schema.d.ts`, ja molemmat tiedostot commitoidaan. Tarkistus generoi ne uudelleen väliaikaishakemistoon ja vertaa niitä commitoituihin.

Docker-image rakennetaan kahdessa vaiheessa: Node kääntää frontendin, ja Python 3.12 ajaa FastAPI:n uv:n asentamilla riippuvuuksilla. CI ajaa `npm run check` ja rakentaa imagen. Render julkaisee main-haaran `render.yaml`-Blueprintin mukaan.

## Tiedostot
| Polku | Uusi / muutos | Mitä |
|---|---|---|
| `package.json` | uusi | npm-työtila (`workspaces: ["frontend"]`), skriptit, dev-riippuvuus `concurrently` |
| `package-lock.json` | uusi | npm:n lukkotiedosto (generoitu) |
| `scripts/types.mjs` | uusi | `npm run types` generoi tyypit, ja `--check` vertaa niitä commitoituihin |
| `.gitattributes` | uusi | `* text=auto eol=lf`, jotta generoidut tiedostot pysyvät samanlaisina Windowsissa ja Linuxissa |
| `.gitignore` | muutos | Lisätään `backend/data/` (`.venv/` on jo mukana) |
| `backend/.python-version` | uusi | `3.12`. uv hakee tulkin automaattisesti, jos sitä ei ole asennettu. |
| `backend/pyproject.toml` | uusi | `[project]`: `requires-python = "==3.12.*"`, ajonaikaiset riippuvuudet fastapi, uvicorn[standard] ja sqlalchemy. `[dependency-groups] dev`: pytest, httpx2 ja ruff. `[tool.uv] package = false` (ei paketointia). ruffin asetukset (`target-version = "py312"`) ja pytestin asetukset. |
| `backend/uv.lock` | uusi (generoitu) | uv:n lukkotiedosto, jossa myös transitiiviset riippuvuudet |
| `backend/app/__init__.py` | uusi | tyhjä |
| `backend/app/config.py` | uusi | `Settings` (frozen dataclass) ja `load_settings()` ympäristömuuttujista. Vakiot `APP_NAME` ja `DEMO_DATE` |
| `backend/app/main.py` | uusi | `create_app(settings)` ja moduulitason `app = create_app(load_settings())` |
| `backend/app/db/__init__.py` | uusi | tyhjä |
| `backend/app/db/session.py` | uusi | `make_engine(url)`, `make_session_factory(engine)` ja riippuvuus `get_db` |
| `backend/app/models/__init__.py` | uusi | `Base(DeclarativeBase)` ilman tauluja (taulut tulevat speciin 001) |
| `backend/app/schemas/__init__.py` | uusi | tyhjä |
| `backend/app/schemas/system.py` | uusi | `HealthResponse` ja `MetaResponse` |
| `backend/app/api/__init__.py` | uusi | `api_router` (prefix `/api`) |
| `backend/app/api/system.py` | uusi | `GET /health` ja `GET /meta` |
| `backend/app/spa.py` | uusi | `mount_frontend(app, dist_dir)`: staattiset tiedostot ja SPA-fallback |
| `backend/scripts/export_openapi.py` | uusi | Kirjoittaa `app.openapi()`:n JSONina annettuun tiedostoon |
| `backend/tests/__init__.py` | uusi | tyhjä |
| `backend/tests/conftest.py` | uusi | Fixturet `db_session`, `client` ja `spa_client` |
| `backend/tests/test_api_system.py` | uusi | Testit AC-1, AC-4 ja E1 |
| `backend/tests/test_api_spa.py` | uusi | Testit AC-2, AC-3, E3 ja E4 |
| `backend/tests/test_db.py` | uusi | Testi AC-8 |
| `backend/tests/test_openapi_export.py` | uusi | Testi AC-5 (deterministinen vienti) |
| `frontend/package.json` | uusi | React, TanStack Query, Tailwind, Vite, ESLint, TypeScript ja openapi-typescript. Skriptit `dev`, `build`, `lint`, `typecheck` |
| `frontend/index.html`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/eslint.config.js` | uusi | Viten React- ja TS-pohjan mukaiset. `vite.config.ts` sisältää Tailwind-pluginin ja proxyn `/api` → `http://localhost:8000` |
| `frontend/openapi.json` | uusi (generoitu) | Backendin OpenAPI-skeema |
| `frontend/src/api/schema.d.ts` | uusi (generoitu) | openapi-typescriptin tuottamat tyypit. Ei muokata käsin. |
| `frontend/src/api/client.ts` | uusi | `getJson<T>(path)` ja `ApiError(status)` |
| `frontend/src/api/hooks.ts` | uusi | `useHealth()` ja `useMeta()` (TanStack Query), tyypit tiedostosta `schema.d.ts` |
| `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/index.css` | uusi | Etusivu ja Tailwind (`@import "tailwindcss"`) |
| `frontend/src/format.ts` | uusi | `formatDemoDate("2026-12-08")` palauttaa `"ti 8.12.2026"` |
| `Dockerfile` | uusi | Monivaiheinen build (ks. Logiikka) |
| `.dockerignore` | uusi | `.git`, `node_modules`, `.venv`, `dist`, `backend/data`, `__pycache__`, `specs`, `docs` |
| `docker-compose.yml` | uusi | Palvelu `app`, portti `8000:8000` ja healthcheck |
| `render.yaml` | uusi | Render Blueprint (ks. Logiikka) |
| `.github/workflows/ci.yml` | uusi | Jobit `check` ja `docker` |
| `README.md` | muutos | Käynnistys Dockerilla, varaohje ilman Dockeria (uv ja Node), demolinkki ja Renderin rajoitukset |
| `CLAUDE.md` | muutos | Komentotaulukon täyttö |

## Tietomalli
Ei tauluja. `Base` luodaan valmiiksi specin 001 malleja varten.

Asetukset (`config.py`):

| Ympäristömuuttuja | Oletus | Käyttö |
|---|---|---|
| `DATABASE_URL` | `sqlite:///<backend>/data/sijaisapu.db` (polku lasketaan `config.py`:n sijainnista, ei työhakemistosta) | SQLAlchemyn yhteys |
| `FRONTEND_DIST` | `<repo>/frontend/dist` | Frontendin käännöksen hakemisto. Jos hakemistoa ei ole, frontendia ei tarjoilla (E4). |
| `PORT` | `8000` | Vain Dockerin `CMD` käyttää tätä. |

`DEMO_DATE = date(2026, 12, 8)` on vakio `config.py`:ssä, eikä sitä voi muuttaa ympäristömuuttujalla (P-007).

## API
| Metodi | Polku | Pyyntö | Vastaus | Virheet |
|---|---|---|---|---|
| GET | `/api/health` | – | 200 `{"status": "ok", "database": "ok"}` | 503 `{"status": "error", "database": "error"}` (E1) |
| GET | `/api/meta` | – | 200 `{"app_name": "Sijaisapu", "demo_date": "2026-12-08"}` | – |
| GET | `/api/{mikä tahansa muu}` | – | – | 404 `{"detail": "Not Found"}` (E3) |
| GET | `/docs`, `/openapi.json` | – | FastAPI:n oletukset | – |
| GET | `/{polku}` (ei `api/`) | – | tiedosto `dist`-hakemistosta tai `index.html` | 404 JSON, jos `dist` puuttuu (E4) |

Skeemat (`schemas/system.py`):
- `HealthResponse`: `status: Literal["ok", "error"]` ja `database: Literal["ok", "error"]`
- `MetaResponse`: `app_name: str` ja `demo_date: datetime.date`.

`/api/health`-reitille ilmoitetaan `responses={503: {"model": HealthResponse}}`, jotta 503-vastaus näkyy OpenAPI-skeemassa ja generoiduissa tyypeissä.

## Logiikka

### `create_app(settings)`
1. Luo `FastAPI(title="Sijaisapu")`.
2. Luo `engine = make_engine(settings.database_url)` ja tallenna `app.state.session_factory`. Lifespan luo SQLite-tiedoston kansion (`mkdir(parents=True, exist_ok=True)`), jos URL on tiedostopohjainen. Tämä tehdään käynnistyksessä eikä import-hetkellä, jotta OpenAPI-vienti ei koske levyyn.
3. Liitä `api_router`.
4. Liitä `mount_frontend(app, settings.frontend_dist)`.

Järjestys on tärkeä: API-reitit rekisteröidään ennen catch-all-reittiä.

### `make_engine(url)`
- Jos URL on SQLite: `connect_args={"check_same_thread": False}`.
- Jos URL on muistinvarainen (`sqlite://` tai `:memory:`): `poolclass=StaticPool`, jotta kaikki saman engine-olion yhteydet näkevät saman kannan.

### `get_db`
Riippuvuus avaa sessionin `request.app.state.session_factory`-tehtaalla, yieldaa sen ja sulkee sen lopuksi.

### `GET /api/health`
1. Aja `session.execute(text("SELECT 1"))`.
2. Jos tulee `SQLAlchemyError`: palauta 503 ja `{"status": "error", "database": "error"}`. Kirjaa poikkeus lokiin `logger.exception`-kutsulla.
3. Muuten palauta 200 ja `{"status": "ok", "database": "ok"}`.

### `mount_frontend(app, dist_dir)`
1. Jos `dist_dir` on `None` tai hakemistoa ei ole, palaa tekemättä mitään (E4).
2. Muuten rekisteröi `GET /{full_path:non_api_path}`, jossa polkumuunnin ei hyväksy polkua `api` eikä `api/`-alkuisia polkuja. Tuntemattomat API-polut saavat reitittimen JSON-404:n `{"detail": "Not Found"}` kaikilla metodeilla (E3, M-4). Reitti toimii näin:
   - Muodosta `candidate = (dist_dir / full_path).resolve()`. Jos `candidate` on `dist_dir.resolve()`:n sisällä ja on tiedosto, palauta `FileResponse(candidate)`.
   - Muuten palauta `FileResponse(dist_dir / "index.html")`. Tähän osuvat juuri `/`, tuntemattomat reitit (`/jono`) ja polkuja ohittavat yritykset (`/../secret`).
3. Erillistä `StaticFiles`-mountia ei käytetä. Yksi reitti hoitaa sekä `/assets/...` että SPA-fallbackin, joten järjestyksestä ei synny virheitä.

### OpenAPI ja tyypit (`scripts/types.mjs`)
- `npm run types`:
  1. `uv run --directory backend python scripts/export_openapi.py ../frontend/openapi.json` kirjoittaa JSONin asetuksilla `indent=2`, `ensure_ascii=False`, LF-rivinvaihdot ja loppurivinvaihto. Vienti käyttää moduulin `create_app`-funktiota asetuksella `frontend_dist=None`.
  2. `openapi-typescript frontend/openapi.json -o frontend/src/api/schema.d.ts` ajetaan frontend-työtilan riippuvuudesta.
- `npm run types:check`:
  1. Samat vaiheet ajetaan käyttöjärjestelmän väliaikaishakemistoon.
  2. Kumpaakin tiedostoa verrataan commitoituun versioon. Vertailussa CRLF normalisoidaan LF:ksi.
  3. Jos tiedostot eroavat, tulostetaan stderriin `API-tyypit ovat vanhentuneet: <tiedosto>. Aja: npm run types` ja palautetaan exit 1. Muuten tulostetaan `API-tyypit ovat ajan tasalla.`
- Skripti ajaa lapsiprosessit `spawnSync`-kutsulla (`shell: true` Windowsissa) ja palauttaa ensimmäisen epäonnistuneen prosessin exit-koodin.

### Juuren npm-skriptit
Lyhenne `UV` tarkoittaa alla komentoa `uv run --directory backend`.

| Skripti | Ajaa |
|---|---|
| `setup` | `uv sync --directory backend && npm install` |
| `dev` | `concurrently -k -n api,web "npm:dev:api" "npm:dev:web"` |
| `dev:api` | `UV uvicorn app.main:app --reload --port 8000` |
| `dev:web` | `npm run dev -w frontend` (Vite, portti 5173, proxy `/api`) |
| `test` | `UV pytest` |
| `lint` | `UV ruff check .` → `UV ruff format --check .` → `npm run lint -w frontend` |
| `typecheck` | `npm run typecheck -w frontend` (`tsc -b --noEmit`) |
| `types` / `types:check` | `node scripts/types.mjs` / `node scripts/types.mjs --check` |
| `build` | `npm run build -w frontend` |
| `check` | `npm run lint && npm run typecheck && npm run types:check && npm run test` |

`check` pysähtyy ensimmäiseen virheeseen (`&&`) ja palauttaa sen exit-koodin (AC-6). `uv run` synkronoi venvin lukkotiedoston mukaiseksi ennen ajoa, joten erillistä asennusvaihetta ei tarvita, kun riippuvuudet muuttuvat.

### Dockerfile
1. **Vaihe `web` (`node:24-alpine`):** kopioidaan juuren ja frontendin `package.json`-tiedostot sekä `package-lock.json`. Sitten ajetaan `npm ci`, kopioidaan `frontend/` ja ajetaan `npm run build -w frontend`.
2. **Vaihe `app` (`python:3.12-slim`):**
   - uv kopioidaan versioon lukitusta imagesta: `COPY --from=ghcr.io/astral-sh/uv:<versio> /uv /bin/uv`
   - ympäristö: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `UV_COMPILE_BYTECODE=1`, `UV_LINK_MODE=copy` ja `UV_PYTHON_DOWNLOADS=never` (käytetään imagen Pythonia)
   - kopioidaan `backend/pyproject.toml`, `backend/uv.lock` ja `backend/.python-version`, ja ajetaan `uv sync --frozen --no-dev`. Tämä kerros säilyy välimuistissa, kun vain koodi muuttuu.
   - `PATH="/app/.venv/bin:$PATH"`
   - kopioidaan `backend/app` polkuun `/app/app` ja `web`-vaiheen `frontend/dist` polkuun `/app/static`
   - ympäristö: `FRONTEND_DIST=/app/static` ja `DATABASE_URL=sqlite:////app/data/sijaisapu.db`
   - luodaan käyttäjä `app`, jolle annetaan `/app/data`
   - `USER app`, `EXPOSE 8000`
   - `CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]`.

`docker-compose.yml` sisältää rivit `build: .`, `ports: ["8000:8000"]` ja healthcheckin `python -c "urllib.request.urlopen('http://localhost:8000/api/health')"`.

### CI (`.github/workflows/ci.yml`)
- **Laukaisijat:** `push` (kaikki haarat) ja `pull_request`.
- **Job `check`:**
  - `actions/setup-node` (Node 24, npm-välimuisti)
  - `astral-sh/setup-uv` (versio lukittu, välimuisti päällä). Python 3.12 tulee tiedostosta `.python-version`.
  - `uv sync --directory backend --locked`. Ajo epäonnistuu, jos `uv.lock` ei vastaa `pyproject.toml`:ia.
  - `npm ci` ja `npm run check`.
- **Job `docker`:** `docker build .` (vain rakennus, ei pushia).

### Render (`render.yaml`)
Palvelu määritellään seuraavasti: `type: web`, `runtime: docker`, `plan: free`, `region: frankfurt`, `branch: main`, `autoDeployTrigger: commit`, `healthCheckPath: /api/health` ja `envVars: PORT=8000`. Kehittäjä luo palvelun Renderissä valinnalla "New → Blueprint" ja kirjaa julkisen osoitteen README:hen.

## Käyttöliittymä
Etusivu (`App.tsx`) on yksi näkymä.
- **Ylä-palkki:** otsikko "Sijaisapu".
- **Banneri:** `Demopäivä: {formatDemoDate(meta.demo_date)}`, eli "Demopäivä: ti 8.12.2026". Banneri näytetään vasta, kun `useMeta` on ladattu. Muuten paikalla on teksti "Demopäivä: –".
- **Palvelimen tila-kortti** (`useHealth`):

  | Tila | Teksti |
  |---|---|
  | lataus | "Yhdistetään palvelimeen… Ensimmäinen lataus voi kestää noin minuutin." |
  | 200 | "Palvelin toimii · Tietokanta OK" (vihreä merkki) |
  | 503 (`ApiError.status === 503`) | "Palvelin toimii, mutta tietokanta ei vastaa." (oranssi) |
  | verkkovirhe tai muu virhe | "Palvelimeen ei saada yhteyttä." (punainen) ja painike "Yritä uudelleen" (`refetch`) (E2) |

TanStack Queryn oletusuudelleenyritykset (3) pidetään.

`formatDemoDate` jäsentää ISO-päivän paikalliseksi päiväksi (`new Date(y, m - 1, d)`), jotta UTC-siirtymä ei vaihda päivää. Se muotoilee päivän kutsulla `Intl.DateTimeFormat("fi-FI", { weekday: "short", day: "numeric", month: "numeric", year: "numeric" })`.

## Testisuunnitelma
Python-testit ovat tiedostoissa `backend/tests/`. Jokainen testi luo oman sovelluksensa ja oman muistinvaraisen kantansa (`conftest.py`).

| AC | Testi | Taso |
|---|---|---|
| AC-1 | `test_ac1_health_ok_when_database_responds` | API |
| AC-1 | Käsin: `docker compose up --build` → `curl localhost:8000/api/health` | käsin |
| AC-2 | `test_ac2_root_serves_frontend_index` (tmp `dist` ja `index.html`) | API |
| AC-2 | Käsin: etusivun nimi, banneri ja tila Dockerissa | käsin |
| AC-3 | `test_ac3_unknown_frontend_route_serves_index` | API |
| AC-3 | `test_ac3_existing_asset_served_as_file` | API |
| AC-3 | `test_ac3_unknown_api_path_returns_json_404` (E3) | API |
| AC-3 | `test_ac3_path_traversal_does_not_leak_files` | API |
| AC-4 | `test_ac4_meta_returns_fixed_demo_date` | API |
| AC-4 | `tsc`: `App.tsx` käyttää tyyppiä `components["schemas"]["MetaResponse"]` | komento |
| AC-5 | `test_ac5_openapi_export_is_deterministic` (kaksi vientiä ovat tavulleen samat) | yksikkö |
| AC-5 | Käsin: lisää kenttä `MetaResponse`:een → `npm run check` epäonnistuu viestillä → `npm run types` → `npm run check` menee läpi → palauta | komento |
| AC-6 | Käsin: `npm run check` menee läpi. Rikotaan väliaikaisesti ruff-sääntö → exit ≠ 0 | komento |
| AC-7 | Käsin: `npm run dev` → `localhost:5173` näyttää tilan "Palvelin toimii". Muokataan `App.tsx`:ää → sivu päivittyy | käsin |
| AC-8 | `test_ac8_db_isolation_first` ja `test_ac8_db_isolation_second`: molemmat luovat taulun, lisäävät rivin ja odottavat rivimääräksi 1. Testit menevät läpi missä tahansa järjestyksessä vain, jos kannat ovat erilliset. | yksikkö |
| AC-9 | Käsin: vihreä CI-ajo GitHubissa (`check` ja `docker`) | käsin |
| AC-10 | Käsin: Render-osoitteen `/api/health` ja etusivu | käsin |
| AC-11 | Käsin: README ja CLAUDE.md luetaan läpi | käsin |
| E1 | `test_e1_health_503_when_database_fails` (`get_db` korvataan sessionilla, jonka `execute` nostaa `OperationalError`:n) | API |
| E2 | Käsin: backend pysäytetään `npm run dev` -tilassa → virheteksti ja "Yritä uudelleen" | käsin |
| E4 | `test_e4_api_and_docs_work_without_frontend_build` (`frontend_dist` osoittaa olemattomaan hakemistoon) | API |

## Riskit ja hylätyt vaihtoehdot
- **uv on uusi työkalu (P-013):** arvioija tarvitsee uv:n vain varaohjeessa ilman Dockeria, ja README neuvoo asennuksen. Docker-käynnistys ei vaadi uv:tä koneelle. uv:n versio lukitaan CI:ssä ja Dockerfilessä, jotta lukkotiedoston muoto pysyy yhtenäisenä.
- **CRLF Windowsissa:** generoidut tiedostot voisivat erota pelkkien rivinvaihtojen takia. Lievennys: `.gitattributes`-tiedosto ja normalisointi vertailussa.
- **openapi-typescriptin versio:** eri versio tuottaa erilaisen tiedoston. Lievennys: versio lukitaan `package-lock.json`:iin, ja sama lukko on käytössä CI:ssä.
- **Renderin ilmaisversio:** herääminen kestää noin minuutin, ja levy on väliaikainen (P-011). Käyttöliittymän lataustekstissä mainitaan hidas ensimmäinen lataus.
- **Render julkaisee odottamatta CI:tä** (specin oletus): rikkinäinen commit voi päätyä tuotantoon. Demossa tämä on hyväksyttävää.
- **Hylätty: pip, venv ja requirements-tiedostot.** Transitiivisia riippuvuuksia ei lukittaisi, Python 3.12 pitäisi asentaa käsin, ja venvin polut eroavat Windowsin ja Linuxin välillä (ks. P-013).
- **Hylätty: `StaticFiles(html=True)`-mount juureen.** Se ei tee SPA-fallbackia tuntemattomille reiteille, ja juureen mountattuna se peittäisi API:n 404-käytöksen.
- **Hylätty: tyyppien generointi käynnissä olevasta palvelimesta (`/openapi.json` URL:sta).** Tarkistus vaatisi palvelimen käynnistämisen CI:ssä. Vienti suoraan `app.openapi()`:sta on nopeampi ja deterministinen.
- **Hylätty: health-vastaukseen demopäivä.** Health on Renderin terveystarkistus ja meta sovelluksen tietoja. Erillään pidettyinä 503 ei estä demopäivän näyttämistä.

## Uudet päätökset
Lisätty myös tiedostoon `docs/paatokset.md` tilassa EHDOTUS.
- **P-013:** Python-ympäristö: uv ja Python 3.12 kaikkialla.
- **P-014:** Uudet riippuvuudet, joita teknologialistalla ei ole: `uvicorn[standard]`, `httpx2` (vain testeissä), `concurrently` (vain kehityksessä) ja `@tailwindcss/vite`.
- **P-015:** OpenAPI-skeema ja generoidut tyypit commitoidaan, ja ne tarkistetaan generoimalla uudelleen ja vertaamalla.
- **P-016:** Render-julkaisu määritellään `render.yaml`-Blueprintilla.
