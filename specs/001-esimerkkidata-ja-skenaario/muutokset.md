# 001 – Muutosehdotukset

## M-1 Nollausrajapinta palauttaa dokumentoidun 500:n kaikista virheistä (pikakorjaus, 2026-12-02)

**Havainto (katselmointi, suositus 2):** hyväksytyssä designissa (Logiikka → Endpoint) lukee, että `SQLAlchemyError` kirjataan lokiin ja vastaus on 500. Jos nollaus kaatuu muuhun virheeseen, esimerkiksi generaattorin poikkeukseen, `reset_demo_data` tekee silti rollbackin, koska se ottaa kiinni kaikki poikkeukset. Vastaus oli kuitenkin FastAPI:n oletus-500 eikä API-taulukon dokumentoitu `{"detail": "Demo reset failed"}`.

**Toteutettu:** kehittäjä pyysi korjauksen pikakorjauksena.
- `backend/app/api/demo.py` ottaa kiinni kaikki poikkeukset (`Exception`) eikä vain `SQLAlchemyError`ia. Virhe kirjataan lokiin edelleen `logger.exception`-kutsulla, ja vastaus on 500 `{"detail": "Demo reset failed"}`. OpenAPI-skeema ei muutu.
- Uusi testi `test_e1_unexpected_error_rolls_back_with_documented_500`: generaattori nostaa `RuntimeError`in, vastaus on dokumentoitu 500, ja aiemmin tehdyt muutokset ovat yhä kannassa.

Hyväksymiskriteereihin ei tule muutoksia.

**Ehdotus:** designin Logiikka → Endpoint -kohta päivitetään muotoon "kutsuu `reset_demo_data`. Jos tulee mikä tahansa poikkeus, virhe kirjataan lokiin (`logger.exception`), ja vastaus on 500 `{"detail": "Demo reset failed"}`". Hyväksytyn designin muuttaa kehittäjä.

**Päätös:** Hyväksytty. Designin Logiikka → Endpoint -kohta päivitetään (kehittäjän päätös 2026-12-02, M-1).
