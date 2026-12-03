# Sijaisapu

Minidemo siivousyrityksen päivittäiseen työnjohtoon. Kun siivooja sairastuu, työkalu näyttää keikat, joihin poissaolo vaikuttaa, ehdottaa sijaisia perusteluineen ja hoitaa poikkeustilanteet: sijaista ei löydy, oven avaus pitää varmistaa asiakkaalta tai avain on poissaolevalla.

Ongelma, tärkeimmät valinnat, testaus ja keskeneräiset asiat: [`KUVAUS.md`](KUVAUS.md).

Kaikki demon tiedot ovat keksittyjä.

## Demo

**https://sijaisapu.onrender.com**

Demo pyörii Renderin ilmaisversiossa:
- Palvelu sammuu, kun sitä ei ole käytetty 15 minuuttiin. Ensimmäinen lataus tauon jälkeen kestää noin minuutin, ja sivu näyttää sillä välin tekstin "Yhdistetään palvelimeen…".
- Levy on väliaikainen, joten demon tiedot nollautuvat, kun palvelu sammuu tai julkaistaan uudelleen.

## Kokeile näin (noin 3 min)

Skenaario: siivooja **Laura K.** sairastuu. Hänellä on neljä keikkaa tiistaina ja keskiviikkona, ja jokainen näyttää eri tilanteen. Demopäivä on ti 8.12.2026. Jos demossa näkyy jo jonkun muun tekemiä muutoksia, aloita painikkeella *Nollaa demo*.

1. **Kirjaa poissaolo:** *Ilmoita poissaolo* → valitse Laura K. ja päivät ti 8.12.–ke 9.12. Ennen vahvistusta näet, mihin keikkoihin poissaolo vaikuttaa. *Kirjaa poissaolo* siirtää keikat työjonoon.
2. **Pääpolku – Koti Saarela (Lauttasaari, ti 9.00):** avaa keikka työjonosta. Sari T. on ehdotuksissa ensimmäisenä, koska hän on käynyt kohteessa aiemmin (3 kertaa). Jokaisen pisteen perustelu näkyy, samoin karsitut ehdokkaat syineen. *Vahvista sijaiseksi* → tarkista viestiluonnokset → *Lähetä viestit*.
3. **Oven avauksen varmistus (P2) – Koti Lehtimäki (Leppävaara, ti 12.30):** asiakas avaa oven itse, ja ainoa sopiva sijainen ehtii perille noin 45 min myöhässä. Vahvistus onnistuu vasta, kun oven avaus on varmistettu asiakkaalta (kysymysluonnos ja kuittaus).
4. **Avain sairastuneella (P3) – Koti Keränen (Kerava, ke 9.00):** avain on Lauralla, joten avainvaroitus näkyy ja vahvistus on estetty. Siivouksen voi siirtää Lauralle hänen paluunsa jälkeen.
5. **Ei sijaista (P1) – Koti Nurminen (Rajamäki, Nurmijärvi, ke 13.00):** sopivaa sijaista ei löydy. Valitse siirtoaika (ensisijaisesti vakiosiivooja Laura) tai peru siivous ilman veloitusta.
6. **Lokit:** viestiloki näyttää lähetetyt viestit, ja tapahtumaloki kaikki toimenpiteet.
7. **Nollaa demo** palauttaa alkutilan, ja voit aloittaa alusta.

Rajapinnan dokumentaatio: [`/docs`](https://sijaisapu.onrender.com/docs).

## Käynnistys Dockerilla

Tarvitaan vain [Docker](https://docs.docker.com/get-docker/) (Docker Desktop tai Docker Engine ja Compose).

```sh
docker compose up --build
```

Avaa selaimessa http://localhost:8000. Sovellus pysähtyy näppäimillä `Ctrl+C` tai komennolla `docker compose down`.

## Käynnistys ilman Dockeria

Tarvitaan:
- [Node.js](https://nodejs.org/) 24
- [uv](https://docs.astral.sh/uv/getting-started/installation/), joka hallitsee Pythonia. uv hakee Python 3.12:n itse, joten Pythonia ei tarvitse asentaa erikseen.
  - Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
  - macOS ja Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`

Repon juuressa:

```sh
npm run setup   # asentaa backendin ja frontendin riippuvuudet
npm run dev     # käynnistää backendin (portti 8000) ja frontendin (portti 5173)
```

Avaa selaimessa http://localhost:5173. Muutokset päivittyvät ilman uudelleenkäynnistystä.

## Kehityskomennot

| Komento | Mitä tekee |
|---|---|
| `npm run check` | Kaikki tarkistukset: lintit, tyyppitarkistus, API-tyyppien ajantasaisuus ja testit. Sama komento ajetaan CI:ssä. |
| `npm run test` | Backendin testit (pytest) |
| `npm run lint` | ruff ja ESLint |
| `npm run typecheck` | TypeScriptin tyyppitarkistus |
| `npm run types` | Generoi frontendin API-tyypit uudelleen backendin OpenAPI-skeemasta |

## Lisätietoa

- Suunnitelma: [`docs/suunnitelma.md`](docs/suunnitelma.md)
- Kehitystapa (spec-ohjattu kehitys Claude Coden kanssa): [`docs/sdd-tyonkulku.md`](docs/sdd-tyonkulku.md)
- Tiekartta: [`specs/README.md`](specs/README.md)
