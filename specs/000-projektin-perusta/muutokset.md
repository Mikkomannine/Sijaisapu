# 000 – Muutosehdotukset

## M-1 Paikallinen Python-versio (designvaihe, 2026-12-01)

**Havainto:** specin kohdassa "Säännöt ja oletukset" tekniikaksi mainitaan Python 3.12 (suunnitelman luku 10). Kehittäjä päätti designvaiheessa, että paikallisesti käytetään Python 3.11:tä (koneella ei ole 3.12:ta) ja Dockerissa ja Renderissä 3.12:ta (P-013).

**Ehdotus:** täsmennetään specin ensimmäinen sääntö muotoon "Python 3.12 Docker-imagessa ja julkaisussa. Paikallinen kehitys ja CI tukevat myös Python 3.11:tä (lähde: kehittäjän päätös 2026-12-01, P-013)". Vastaava täsmennys tehdään tarvittaessa CLAUDE.md:n ja suunnitelman luvun 10 tekniikkatauluun.

**Vaikutus:** design (`design.md`) on jo kirjoitettu tämän mukaan: `requires-python >= 3.11`, ruffin `target-version = "py311"` ja CI:n matriisi 3.11/3.12. Hyväksymiskriteereihin ei tule muutoksia.

**Päätös:** ~~Sama Python versio 3.11 paikallisesti, Dockerissa ja Renderissä.~~ (2026-12-01, peruttu)

Python 3.12 kaikkialla (paikallisesti, CI:ssä, Dockerissa ja Renderissä), ja ympäristöä hallitaan uv:llä (kehittäjän päätös 2026-12-02, P-013). Specin, suunnitelman luvun 10 ja CLAUDE.md:n tekniikkarivillä lukee Python 3.12. Design on päivitetty uv:lle: `requires-python = "==3.12.*"`, ruffin `target-version = "py312"` eikä CI-matriisia. Hyväksymiskriteereihin ei tule muutoksia.

## M-2 Testiriippuvuus httpx → httpx2 (pikakorjaus, 2026-12-02)

**Havainto:** Starlette varoittaa: "Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead." Hyväksytyssä designissa (Tiedostot → `backend/pyproject.toml` ja Uudet päätökset → P-014) testiriippuvuutena on `httpx`.

**Toteutettu:** kehittäjä pyysi vaihdon pikakorjauksena. `backend/pyproject.toml`:n dev-ryhmässä on nyt `httpx2`, ja `uv.lock` on päivitetty. P-014 on päivitetty vastaavasti. Hyväksymiskriteereihin ei tule muutoksia.

**Ehdotus:** designin kaksi mainintaa (`httpx`) päivitetään muotoon `httpx2`. Hyväksytyn designin muuttaa kehittäjä.

**Päätös:** Hyväksytty. Designin maininnat `httpx` → `httpx2` (kehittäjän päätös 2026-12-02, M-2).

## M-3 Renderin `autoDeploy` on vanhentunut (T9, 2026-12-02)

**Havainto:** hyväksytyssä designissa (Logiikka → Render) ja tehtävässä T9 `render.yaml`:iin tulee `autoDeploy: true`. Renderin Blueprint-specin (https://render.com/docs/blueprint-spec) mukaan kenttä on vanhentunut: "This field replaces the deprecated `autoDeploy` field. If you include both, `autoDeployTrigger` takes precedence." Uuden kentän `autoDeployTrigger` arvot ovat:
- `commit`: julkaisee jokaisesta commitista. Vastaa vanhaa asetusta `autoDeploy: true`.
- `checksPass`: julkaisee vain, jos haaran CI-tarkistukset menevät läpi.
- `off`: automaattinen julkaisu ei ole käytössä.

Uusi palvelu käyttää oletuksena arvoa `commit`. Render hyväksyy vanhan kentän yhä.

**Vaihtoehdot:**
1. **`autoDeployTrigger: commit`** (suositus). Käytös on sama kuin designissa, mutta kenttä ei ole vanhentunut. Specin oletus "Render ei odota CI:n tulosta" säilyy.
2. **`autoDeployTrigger: checksPass`**. Render julkaisee vain vihreän CI:n jälkeen. Tämä ratkaisisi specin avoimen kysymyksen "Render ja CI" ilman deploy hookia. Specin oletus ja designin riski "Render julkaisee odottamatta CI:tä" muuttuisivat.
3. **`autoDeploy: true`** designin mukaisesti. Toimii, mutta kenttä on vanhentunut.

**Lisähuomio:** Renderin dokumentaatio ei mainitse, rajoittaako ilmaisversio terveystarkistuksia (`healthCheckPath`). Ilmaisversion rajoituslistassa niitä ei kuitenkaan mainita. Asia selviää ensimmäisessä julkaisussa.

**Vaikutus:** muuttuu yksi rivi designissa (Logiikka → Render) ja tehtävässä T9. Vaihtoehdossa 2 muuttuvat myös specin oletus ja avoin kysymys. Hyväksymiskriteeri AC-10 ("main-haaraan pushataan → Render julkaisee automaattisesti") pysyy samana kaikissa vaihtoehdoissa. Vaihtoehdossa 2 julkaisu vain odottaa vihreää CI:tä.

**Päätös:** kehittäjä valitsi vaihtoehdon 1, `autoDeployTrigger: commit` (2026-12-02, vastaus T9:n toteutuksessa). `render.yaml` on toteutettu tämän mukaan. Designin ja tehtävän T9 rivin `autoDeploy: true` päivittää kehittäjä.

## M-4 Tuntematon `/api/`-polku palauttaa 404:n kaikilla metodeilla (pikakorjaus, 2026-12-02)

**Havainto (katselmointi, suositus 1):** kun frontendin käännös on käytössä, catch-all-reitti on vain GET. Siksi esimerkiksi `POST /api/olematon` palautti 405:n eikä 404:ää. AC-3 koskee kuitenkin yleisesti olematonta `/api/`-polkua. Hyväksytyssä designissa (Logiikka → `mount_frontend`) API-polut tunnistetaan catch-all-reitin sisällä, ja reitti palauttaa niille 404:n.

**Toteutettu:** kehittäjä pyysi korjauksen pikakorjauksena.
- `backend/app/spa.py` rekisteröi oman polkumuuntimen `non_api_path` (regex `(?!api(?:/|$)).*`). Catch-all-reitti on nyt `GET /{full_path:non_api_path}`, joten se ei osu polkuun `api` eikä `api/`-alkuisiin polkuihin. Reitin sisäinen API-tarkistus poistettiin. Muuten käytös on ennallaan.
- Tuntemattomat API-polut saavat FastAPI:n JSON-404:n kaikilla metodeilla. Tunnetun API-polun väärä metodi (esim. `POST /api/health`) palauttaa edelleen 405:n.
- Uudet testit: `test_ac3_unknown_api_path_returns_json_404_for_all_methods` (POST, PUT, PATCH ja DELETE kolmella polulla) ja `test_ac3_known_api_path_with_wrong_method_returns_405`.

Hyväksymiskriteereihin ei tule muutoksia.

**Ehdotus:** designin `mount_frontend`-kohdan vaihe 2 päivitetään muotoon "Rekisteröi `GET /{full_path:non_api_path}`, jossa polkumuunnin ei hyväksy polkua `api` eikä `api/`-alkuisia polkuja. Tuntemattomat API-polut saavat reitittimen JSON-404:n kaikilla metodeilla (E3)". Ensimmäinen alakohta (`full_path == "api"` → 404) poistetaan. Hyväksytyn designin muuttaa kehittäjä.

**Päätös:** Hyväksytty. Designin `mount_frontend`-kohdan vaihe 2 päivitetään (kehittäjän päätös 2026-12-02, M-4).
