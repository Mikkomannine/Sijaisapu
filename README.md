# Sijaisapu

Minidemo siivousyrityksen päivittäiseen työnjohtoon. Kun siivooja sairastuu, työkalu näyttää keikat, joihin poissaolo vaikuttaa, ehdottaa sijaisia perusteluineen ja hoitaa poikkeustilanteet: sijaista ei löydy, oven avaus pitää varmistaa asiakkaalta tai avain on poissaolevalla.

> Työn alla. Tällä hetkellä valmiina on sovelluksen runko: etusivu näyttää demopäivän ja palvelimen tilan. "Kokeile näin" -ohje lisätään specissä 008.

Kaikki demon tiedot ovat keksittyjä.

## Demo

**https://sijaisapu.onrender.com**

Demo pyörii Renderin ilmaisversiossa:
- Palvelu sammuu, kun sitä ei ole käytetty 15 minuuttiin. Ensimmäinen lataus tauon jälkeen kestää noin minuutin, ja sivu näyttää sillä välin tekstin "Yhdistetään palvelimeen…".
- Levy on väliaikainen, joten demon tiedot nollautuvat, kun palvelu sammuu tai julkaistaan uudelleen.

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
