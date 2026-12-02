# Tiekartta

Ominaisuudet toteutetaan tässä järjestyksessä. Jokainen ominaisuus kulkee SDD-vaiheiden läpi (ks. `docs/sdd-tyonkulku.md`).

**Tilat:**
1. Ei aloitettu
2. Spec luonnos → Spec hyväksytty
3. Design luonnos → Design hyväksytty
4. Tehtävät luonnos → Tehtävät hyväksytty
5. Toteutuksessa (x/y)
6. Katselmoitu
7. Valmis

| ID | Ominaisuus | Prioriteetti | Suunnitelman luvut | Tila |
|---|---|---|---|---|
| 000 | Projektin perusta: rungot, Docker, CI, API-tyyppiputki, komennot ja ensimmäinen julkaisu Renderiin | Must | 10, 11 | Toteutuksessa (10/10) |
| 001 | Esimerkkidata ja skenaario "Laura K. sairastuu", demon nollaus | Must | 6, 9 | Ei aloitettu |
| 002 | Sijaisen valintalogiikka: karsinta, pisteytys, matka-aika | Must | 5 | Ei aloitettu |
| 003 | Poissaolon kirjaus, päivänäkymä ja työjono | Must | 3 (1–3), 7, 8 | Ei aloitettu |
| 004 | Sijaisehdotukset ja vahvistus, viestit, tapahtumaloki, oven avauksen varmistus (P2) | Must | 3 (4–8), 4, 7, 8 | Ei aloitettu |
| 005 | Siirto ja peruutus, kun sijaista ei ole (P1) | Must | 4, 7 | Ei aloitettu |
| 006 | Avainpoikkeus (P3) | Should | 4, 6 | Ei aloitettu |
| 007 | Rinnakkaiset muutokset (P4) | Should | 4, 7 | Ei aloitettu |
| 008 | Viimeistely: e2e-testi, README, KUVAUS.md, lopputarkistus julkaistusta versiosta | Must | 11, 13 | Ei aloitettu |
| 009 | Monipäiväinen poissaolo (P5) ja sijaisen perääntyminen (P6) | Could | 4 | Ei aloitettu |

**Huomioita:**
- **000 voi olla kevyt spec.** Infrastruktuurille riittää lyhyt spec, jonka kriteerit ovat tarkistettavia asioita, esim. "`docker compose up --build` käynnistää sovelluksen ja `/api/health` vastaa 200".
- **Julkaisu tehdään heti specissä 000.** Ensimmäinen versio, joka ei vielä tee mitään, julkaistaan Renderiin jo alussa. Näin julkaisun ongelmat tulevat esiin ajoissa eivätkä viimeisenä päivänä.
- **Aikapulassa karsitaan tässä järjestyksessä:** 009 → 007 → 006. Must-rivit (000–005 ja 008) tehdään aina.
