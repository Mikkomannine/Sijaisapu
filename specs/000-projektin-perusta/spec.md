---
id: 000
nimi: Projektin perusta
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
suunnitelman_luvut: [10, 11]
---

# 000 – Projektin perusta

## Ongelma ja tavoite
Ennen ominaisuuksien kehittämistä tarvitaan toimiva runko. Backend, frontend, Docker-käynnistys, laatutarkistukset, CI, API-tyyppien generointi ja julkaisu toimivat silloin päästä päähän, vaikka sovellus ei vielä tee mitään. Näin julkaisun ja työkaluketjun ongelmat tulevat esiin alussa eivätkä viimeisenä päivänä (tiekartan huomio).

Kehittäjä ja Claude Code tarvitsevat lisäksi vakiokomennot testeille, linteille ja tyyppien generoinnille, jotta jokainen myöhempi tehtävä voidaan todeta valmiiksi samalla tavalla.

**Tavoite on saavutettu, kun:**
- `docker compose up --build` käynnistää sovelluksen, ja etusivu näyttää backendin tilan
- sama versio on julkaistu Renderiin ja aukeaa julkisesta osoitteesta
- CI ajaa kaikki tarkistukset jokaisella pushilla
- CLAUDE.md:n komentotaulukko on täytetty.

## Käyttäjä ja tilanne
- **Kehittäjä ja Claude Code:** ajavat kehityspalvelimen, testit, lintit ja tyyppien generoinnin yhdellä komennolla Windowsissa ja CI:ssä.
- **Arvioija:** käynnistää demon pelkällä Dockerilla tai avaa julkaistun Render-linkin selaimessa. Arvioijalla ei ole Pythonia tai Nodea välttämättä asennettuna.

## Rajaus
**Mukana:**
- Backendin runko (FastAPI): terveystarkistus `/api/health` ja OpenAPI-dokumentaatio `/docs`.
- Tietokantakerros: SQLite-yhteys ja testien oma muistinvarainen kanta. Tauluja ei vielä ole.
- Frontendin runko (React, TypeScript, Vite, TanStack Query, Tailwind): etusivu, jossa on sovelluksen nimi, banneri "Demopäivä: ti 8.12.2026" ja backendin tila.
- API-tyyppiputki: frontendin tyypit generoidaan backendin OpenAPI-skeemasta, ja tarkistus huomaa vanhentuneet tyypit (P-005).
- Juuren npm-skriptit kehityskomennoille (P-012, kehittäjän päätös 2026-12-01).
- Docker: yksi monivaiheinen image ja `docker compose` (P-011).
- GitHub Actions -CI: kaikki tarkistukset ja Docker-imagen rakennus.
- Render-julkaisu GitHubin main-haarasta automaattisesti.
- CLAUDE.md:n komentotaulukko ja README:n käynnistysohjeet.

**Ei mukana** (ja mihin specin se kuuluu, jos tiedossa):
- Tietokantataulut, esimerkkidata ja demon nollaus → 001
- Päivänäkymä, aikajana ja muut näkymät → 003 ja myöhemmät
- Playwright ja e2e-testit → 008
- GHCR-image → ei sovittu speciä. Karsintalistalla toisena (suunnitelman luku 12).
- Demosalasana (P-008 "tarvittaessa") → ei toteuteta, ellei kehittäjä toisin päätä
- README:n "Kokeile näin" -ohje ja KUVAUS.md → 008
- mypy (P-010)
- Maksullinen Render-instanssi

## Hyväksymiskriteerit
Infrastruktuurispecissä osa kriteereistä tarkistetaan ajamalla komento tai käsin, eikä niille kirjoiteta pytest-testiä. Tarkistustapa on merkitty jokaisen kriteerin perään.

- **AC-1:** Kun `docker compose up --build` ajetaan koneella, jolla on vain Docker, niin sovellus käynnistyy, ja `http://localhost:8000/api/health` vastaa 200 ja kertoo, että sekä palvelu että tietokanta toimivat. *(API-testi health-vastaukselle ja käsin tehtävä Docker-tarkistus)*
- **AC-2:** Kun selaimella avataan `http://localhost:8000/`, niin samasta osoitteesta tarjoiltu etusivu näyttää sovelluksen nimen, bannerin "Demopäivä: ti 8.12.2026" ja backendin tilan, joka on haettu API:sta. *(API-testi: `/` palauttaa frontendin HTML:n. Sisältö tarkistetaan käsin.)*
- **AC-3:** Kun pyydetään frontendin reittiä, jota ei ole tiedostona (esim. `/jono`), niin palvelin palauttaa frontendin etusivun. Kun pyydetään olematonta `/api/`-polkua, niin palvelin palauttaa JSON-muotoisen 404-vastauksen eikä etusivua. *(API-testit)*
- **AC-4:** Kun demopäivä luetaan sovelluksesta, niin se on 2026-12-08, ja frontend näyttää saman päivän, jonka backend palauttaa (P-007). *(API-testi. Frontendin osalta tsc tarkistaa, että arvo tulee generoidusta tyypistä.)*
- **AC-5:** Kun backendin API-skeema muuttuu eikä tyyppejä generoida uudelleen, niin `npm run check` ja CI epäonnistuvat, ja virheilmoitus kertoo tyyppien olevan vanhentuneet. Kun ajetaan `npm run types`, niin generoitu tiedosto päivittyy, ja tarkistus menee läpi. *(Tarkistetaan komennolla: muutetaan skeemaa väliaikaisesti ja ajetaan tarkistus.)*
- **AC-6:** Kun juuressa ajetaan `npm run check`, niin ajetaan ruff, pytest, ESLint, `tsc --noEmit` ja tyyppien ajantasaisuustarkistus. Komento palauttaa nollasta poikkeavan koodin, jos jokin niistä epäonnistuu. *(Tarkistetaan komennolla.)*
- **AC-7:** Kun juuressa ajetaan `npm run dev`, niin backend ja frontend käynnistyvät kehitystilassa, muutokset päivittyvät ilman uudelleenkäynnistystä, ja frontendin `/api`-kutsut menevät backendille. *(Käsin)*
- **AC-8:** Kun kaksi testiä käyttää tietokantaa, niin kumpikin saa oman muistinvaraisen SQLite-kannan, eikä toisen testin kirjoittama tieto näy toiselle. *(pytest)*
- **AC-9:** Kun GitHubiin pushataan mihin tahansa haaraan tai avataan pull request, niin GitHub Actions ajaa samat tarkistukset kuin `npm run check` ja rakentaa Docker-imagen. Ajo epäonnistuu, jos jokin vaihe epäonnistuu. *(Käsin: vihreä CI-ajo GitHubissa)*
- **AC-10:** Kun main-haaraan pushataan, niin Render rakentaa ja julkaisee sovelluksen automaattisesti. Julkaistun palvelun `/api/health` vastaa 200, ja etusivu aukeaa. *(Käsin julkaistusta osoitteesta)*
- **AC-11:** Kun spec on toteutettu, niin CLAUDE.md:n komentotaulukossa on oikeat komennot. README:ssä on käynnistysohje Dockerilla, varaohje ilman Dockeria (Python ja Node), demolinkki ja maininta Renderin ilmaisversion heräämisestä ja datan nollautumisesta. *(Käsin)*

## Poikkeustilanteet
Nämä ovat rungon omia poikkeuksia, eivät suunnitelman poikkeuksia P1–P6.

| Tunnus | Tilanne | Odotettu käytös | Liittyvät AC:t |
|---|---|---|---|
| E1 | Tietokanta ei vastaa | `/api/health` palauttaa 503, ja vastauksesta näkee, että tietokanta on vikatilassa. **(oletus)** | AC-1 |
| E2 | Backend ei vastaa tai herää vielä (Render) | Etusivu näyttää latausviestin ja sen jälkeen virheilmoituksen "Palvelimeen ei saada yhteyttä" eikä tyhjää sivua. **(oletus)** | AC-2 |
| E3 | Olematon `/api/`-polku | JSON-muotoinen 404, ei frontendin etusivua | AC-3 |
| E4 | Frontendin käännöstä ei ole (esim. backend ajetaan yksin kehitystilassa) | Backend käynnistyy silti, ja API ja `/docs` toimivat. **(oletus)** | AC-1, AC-7 |

## Säännöt ja oletukset
- Tekniikka: Python 3.12 (uv), FastAPI, Pydantic, SQLAlchemy 2.0, SQLite, React, TypeScript, Vite, TanStack Query, Tailwind ja openapi-typescript (lähde: suunnitelman luku 10, P-001–P-005).
- Yksi image, jossa FastAPI tarjoilee sekä API:n että frontendin. Sovellus vastaa portissa 8000 (lähde: suunnitelman luku 10, P-011).
- Tietokannan osoite luetaan ympäristömuuttujasta `DATABASE_URL`, ja oletuksena käytetään SQLite-tiedostoa (lähde: P-002).
- Generoitua tyyppitiedostoa ei muokata käsin (lähde: CLAUDE.md).
- Demopäivä on kiinteä ti 8.12.2026 (lähde: P-007). Se määritellään backendissä yhdessä paikassa, ja frontend saa sen API:sta. **(oletus)**
- Kehityskomennot ajetaan juuren npm-skripteillä `dev`, `check` ja `types` (lähde: kehittäjän päätös 2026-12-01, P-012).
- Render julkaisee main-haaran automaattisesti. Kehittäjä luo GitHub-repon ja Render-palvelun itse, ja asetukset tallennetaan repoon (lähde: kehittäjän päätös 2026-12-01).
- CI ajaa tarkistukset jokaisella pushilla (lähde: suunnitelman luku 11). Render ei odota CI:n tulosta ennen julkaisua. **(oletus)**
- Frontendille ei kirjoiteta yksikkötestejä specissä 000. Frontendin laatu tarkistetaan ESLintillä ja tsc:llä. **(oletus)**

## Avoimet kysymykset
- **Frontendin yksikkötestit:** otetaanko Vitest käyttöön myöhemmissä speceissä? Se ei ole suunnitelman teknologialistalla, joten se olisi uusi riippuvuus. Specissä 000 etusivun sisältö tarkistetaan käsin.
- **Valinnaiset osat (GHCR-image, Playwright-pohja, demosalasana):** näistä ei valittu yhtäkään, joten ne on rajattu pois. Korjaa, jos jokin niistä kuuluu tähän speciin.
- **E1, E2 ja E4:** käytös on oletus. Riittääkö esimerkiksi E2:n virheilmoituksen teksti?
- **Render ja CI:** riittääkö automaattinen julkaisu ilman CI-porttia? Vaihtoehto on deploy hook, joka julkaisee vain vihreän CI:n jälkeen.
- **P-012:** päätöslokissa päätös on yhä tilassa EHDOTUS. Kehittäjä merkitsee sen hyväksytyksi.
