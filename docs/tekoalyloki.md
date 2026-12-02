# Tekoälyloki

Kirjaa, mitä Claude Code teki ja miten tuotos varmistettiin. `/sdd-impl` lisää rivin jokaisen tehtävän jälkeen. Kehittäjä täyttää viimeisen sarakkeen: mitä hän muutti, korjasi tai hylkäsi.

Lokista kootaan palautuskuvauksen (KUVAUS.md) kohta "Tekoälyn käyttö".

| Päivä | Spec / tehtävä | Mitä Claude teki | Miten varmistettiin | Kehittäjän muutokset |
|---|---|---|---|---|
| 2026-12-01 | Työnkulku | Luonnosteli SDD-työnkulun: CLAUDE.md, komennot, hook, pohjat | Hook testattu testitapauksilla, JSON ja frontmatterit validoitu | |
| 2026-12-02 | 000 / T1 | Loi backendin rungon: uv-projekti (Python 3.12), riippuvuudet, `config.py`, `create_app`, `GET /api/meta`, juuren npm-skriptit `setup`, `dev:api`, `test` ja `lint`, `.gitattributes` ja `.gitignore`-rivi | Testi kirjoitettiin ensin ja se epäonnistui (`ModuleNotFoundError`). Toteutuksen jälkeen 1 passed. ruff OK. Palvelin käynnistettiin ja `/api/meta` ja `/docs` tarkistettiin curlilla. | |
| 2026-12-02 | 000 / T2 | Lisäsi tietokantakerroksen (`make_engine` StaticPoolilla, `get_db`, `Base`), lifespanin, joka luo SQLite-kansion, `GET /api/health` (200/503, 503 OpenAPI:ssa) ja fixturen `db_session` | Testit kirjoitettiin ensin ja ne epäonnistuivat (`ModuleNotFoundError: app.db`). Toteutuksen jälkeen 6 passed, AC-8:n testit myös käänteisessä järjestyksessä. ruff OK. Palvelin käynnistettiin ja `/api/health` ja `.db`-tiedoston syntyminen tarkistettiin. Kehittäjän Pylance-havainnon jälkeen lifespanin paluutyypiksi vaihdettiin `AsyncGenerator[None, None]`, ja tarkistukset ajettiin uudelleen (6 passed, ruff OK). | |
| 2026-12-02 | 000 / pikakorjaus | Vaihtoi testiriippuvuuden `httpx` → `httpx2` (`uv remove` ja `uv add --dev`), päivitti P-014:n ja kirjasi designpoikkeaman M-2:ksi | `npm run test`: 6 passed, Starlette-varoitus poistui. `npm run lint` OK. | |
| 2026-12-02 | 000 / T3 | Lisäsi `mount_frontend`-funktion (yksi catch-all-reitti, `api/`-polut saavat JSON-muotoisen 404:n, polkujen ohitus estetty, `index.html`-fallback), `FRONTEND_DIST`-asetuksen ja SPA-testit. Testien `settings`-fixture saa asetuksen `frontend_dist=None`. | Testit kirjoitettiin ensin ja ne epäonnistuivat (`TypeError: frontend_dist`). Toteutuksen jälkeen 15 passed, ruff OK. Mutaatiotarkistus: polkujen ohitustesti kaatuu ilman suojausta. Palvelin tarkistettiin curlilla väliaikaisella `dist`-hakemistolla. | |
