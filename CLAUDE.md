# Sijaisapu – ohjeet Claude Codelle

Minidemo Kotova Oy:n ennakkotehtävään: työnjohtajan työkalu sairastumistapauksiin. Kun siivooja on poissa, työkalu näyttää keikat, joihin poissaolo vaikuttaa, ehdottaa sijaisia perusteluineen ja hoitaa poikkeukset (ei sijaista, oven avauksen varmistus, avain).

- Suunnitelma (lähde kaikille specseille): `docs/suunnitelma.md`
- Tiekartta ja specien tilat: `specs/README.md`
- Tehdyt päätökset: `docs/paatokset.md`
- Työnkulun ohje ihmiselle: `docs/sdd-tyonkulku.md`

## Työnkulku: spec-ohjattu kehitys (SDD)

Kehitys etenee jokaisessa ominaisuudessa vaiheittain, ja kehittäjä hyväksyy jokaisen vaiheen:

`/sdd-spec` → hyväksyntä → `/sdd-design` → hyväksyntä → `/sdd-tasks` → hyväksyntä → `/sdd-impl` (yksi tehtävä kerrallaan) → `/sdd-review`

### Säännöt (noudata aina)

1. **Ei tuotantokoodia ilman hyväksyttyä tehtävälistaa.** Koodia kirjoitetaan vain `/sdd-impl`-komennolla tehtävään, jonka `tasks.md` on tilassa `HYVÄKSYTTY`. Poikkeus: kehittäjä aloittaa pyynnön sanalla **"pikakorjaus:"**. Silloinkin testit ajetaan ja tekoälylokiin lisätään rivi.
2. **Vain kehittäjä hyväksyy.** Älä koskaan kirjoita riviä `tila: HYVÄKSYTTY` mihinkään tiedostoon. Hook estää tämän Edit- ja Write-työkaluilla. Älä yritä kiertää estoa muilla keinoilla (esim. sed, echo, Python).
3. **Hyväksytyt `spec.md` ja `design.md` ovat lukittuja.** Jos huomaat virheen, ristiriidan tai puutteen, pysähdy ja kirjoita muutosehdotus tiedostoon `specs/<NNN>-*/muutokset.md`. Kehittäjä päättää muutoksesta. Hyväksytystä `tasks.md`:stä saat muuttaa vain tehtävien valintaruutuja ja toteutusmerkintöjä.
4. **Yksi tehtävä kerrallaan.** Kun tehtävä on valmis, pysähdy ja raportoi. Älä aloita seuraavaa tehtävää pyytämättä.
5. **Testit ensin.** Kirjoita hyväksymiskriteerin testi ennen toteutusta. Testin nimessä on kriteerin tunnus, esim. `test_ac3_door_confirmation_required_over_30_min`.
6. **Pysy rajauksessa.** Muokkaa vain designissa ja tehtävässä mainittuja tiedostoja. Muut havaintosi kirjataan raportin kohtaan "Havainnot", eikä niitä korjata.
7. **Ei uusia riippuvuuksia kysymättä.** Perustele tarve ja odota lupa.
8. **Ei committeja tai pusheja.** Ehdota commit-viesti, kehittäjä commitoi itse.
9. **Päätökset kirjataan.** Uusi tekninen valinta lisätään tiedostoon `docs/paatokset.md` tilassa `EHDOTUS`.
10. **Älä keksi liiketoimintasääntöjä.** Jos sääntö ei tule suunnitelmasta, specistä tai kehittäjältä, kysy tai merkitse se **(oletus)**.

## Demoympäristön säännöt

- Vain keksittyä dataa. Ei oikeita henkilötietoja, osoitteita tai yrityksen aineistoa.
- Ei yhteyksiä oikeisiin järjestelmiin tai ulkoisiin palveluihin. Viestit ja matka-ajat kulkevat rajapintojen (`NotificationSender`, `TravelEstimator`) demototeutusten kautta.
- Poissaolosta tallennetaan vain päivämäärät, ei syytä tai diagnoosia.

## Tekniikka

- Backend: Python 3.12 (uv), FastAPI, Pydantic, SQLAlchemy 2.0, SQLite, pytest, ruff
- Frontend: React, TypeScript, Vite, TanStack Query, Tailwind CSS, openapi-typescript
- Toimitus: Docker (monivaiheinen build), docker compose, GitHub Actions, Render
- Perustelut: `docs/paatokset.md`

## Konventiot

- Koodi, tunnisteet ja koodikommentit englanniksi. Käyttöliittymän tekstit suomeksi. Specit ja dokumentaatio suomeksi.
- Commit-viestit: Conventional Commits ja specin numero, esim. `feat(002): T3 add break and travel feasibility rules`.
- Domain-logiikka (`backend/app/domain/`) koostuu puhtaista funktioista ilman tietokantaa tai HTTP:tä.
- Tietokantamallit (`models/`) ja API-skeemat (`schemas/`) pidetään erillään.
- Frontendin API-tyypit generoidaan OpenAPI-skeemasta. Generoitua tiedostoa ei muokata käsin.

## Komennot

Ajetaan repon juuressa.

| Tarkoitus | Komento |
|---|---|
| Riippuvuuksien asennus (uv ja npm) | `npm run setup` |
| Kehityspalvelimet (backend :8000 ja frontend :5173) | `npm run dev` |
| Backendin testit (pytest) | `npm run test` |
| Lint (ruff check, ruff format --check ja ESLint) | `npm run lint` |
| Frontendin tyyppitarkistus (tsc) | `npm run typecheck` |
| API-tyyppien generointi | `npm run types` |
| Kaikki tarkistukset (lint, typecheck, types:check ja test). Sama ajetaan CI:ssä. | `npm run check` |
| Koko sovellus Dockerilla (http://localhost:8000) | `docker compose up --build` |

## Valmiin tehtävän määritelmä

- Tehtävän hyväksymiskriteereillä on nimetyt testit, ja ne menevät läpi.
- Kaikki testit ja lintit menevät läpi (ei vain uudet).
- Tehtävä on ruksittu `tasks.md`:ssä, ja toteutusmerkintä on lisätty.
- Tiedostoon `docs/tekoalyloki.md` on lisätty rivi.
- Kehittäjälle on raportoitu muutetut tiedostot, testitulokset, havainnot ja commit-ehdotus.
