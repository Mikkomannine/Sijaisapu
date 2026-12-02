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
