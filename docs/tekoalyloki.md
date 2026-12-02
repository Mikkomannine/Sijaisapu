# Tekoälyloki

Kirjaa, mitä Claude Code teki ja miten tuotos varmistettiin. `/sdd-impl` lisää rivin jokaisen tehtävän jälkeen. Kehittäjä täyttää viimeisen sarakkeen: mitä hän muutti, korjasi tai hylkäsi.

Lokista kootaan palautuskuvauksen (KUVAUS.md) kohta "Tekoälyn käyttö".

| Päivä | Spec / tehtävä | Mitä Claude teki | Miten varmistettiin | Kehittäjän muutokset |
|---|---|---|---|---|
| 2026-12-01 | Työnkulku | Luonnosteli SDD-työnkulun: CLAUDE.md, komennot, hook, pohjat | Hook testattu testitapauksilla, JSON ja frontmatterit validoitu | |
| 2026-12-02 | 000 / T1 | Loi backendin rungon: uv-projekti (Python 3.12), riippuvuudet, `config.py`, `create_app`, `GET /api/meta`, juuren npm-skriptit `setup`, `dev:api`, `test` ja `lint`, `.gitattributes` ja `.gitignore`-rivi | Testi kirjoitettiin ensin ja se epäonnistui (`ModuleNotFoundError`). Toteutuksen jälkeen 1 passed. ruff OK. Palvelin käynnistettiin ja `/api/meta` ja `/docs` tarkistettiin curlilla. | |
