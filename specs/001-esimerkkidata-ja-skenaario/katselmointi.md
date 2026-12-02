---
spec: 001
katselmoitu: 2026-12-02
katselmoija: spec-reviewer-aliagentti (`/sdd-review 001`)
commitit: d1442fb..efe52bb (T1–T8)
---

# 001 – Katselmointi

## Jälkikirjaus 2026-12-02 (katselmoinnin jälkeen)
- **AC-11: OK.** Kehittäjä tarkisti designin käsipolun selaimessa: modaali, Peruuta ilman verkkokutsua, Esc, taustan klikkaus, "Nollataan…" ja painike poissa käytöstä, onnistumisviesti, health ja meta haettiin uudelleen ja virheviesti backend pysäytettynä. Samalla tarkistuivat E1:n ja E2:n käyttöliittymäosuudet. Alla olevan raportin tila EPÄSELVÄ on siis ratkaistu. Merkintä on myös T8:n toteutusmerkinnässä (`tasks.md`).
- **Suositus 3 (fokus):** fokus oli Peruuta-painikkeessa modaalin avautuessa, joten designin vaatimus täyttyy. Fokus asettuu `showModal()`-kutsussa, ei `autoFocus`-propin kautta.
- **Suositukset 1 ja 2** korjattiin pikakorjauksena 2026-12-02. AC-7:n testi tarkistaa tilarajan molemmat puolet ja loppupäivän 18.12. Nollausrajapinta palauttaa dokumentoidun 500:n kaikista virheistä (muutosehdotus M-1, `muutokset.md`).
- **Suositus 4** (sijaisosuuden marginaali) jää huomioitavaksi specissä 002.

Alla on katselmoijan raportti sellaisenaan.

---

Katselmoin specin 001 toteutuksen (commitit d1442fb..efe52bb, T1–T8). Toteutus täyttää AC-1–AC-10:n ja poikkeukset E1–E3 testein. AC-11:n koodi vastaa designia, mutta selainpolkua ei ole vielä tarkistettu, joten sen tila on EPÄSELVÄ. En muokannut tiedostoja, ja työpuu on puhdas.

## 1. Kriteerit

| AC | Toteutus | Testi | Tila | Huomio |
|---|---|---|---|---|
| AC-1 | `main.py` `create_app.lifespan` → `loader.recreate_schema` ja `reset_demo_data` | `test_ac1_startup_creates_all_tables_with_seed_data` | OK | Taulut tarkistetaan `inspect`-kutsulla. Kolmessa taulussa on dataa ja kolme muuta ovat tyhjiä. |
| AC-2 | sama lifespan | `test_ac2_restart_restores_initial_data` | OK | Käyttää tiedostokantaa. Testi varmistaa ensin, että data todella muuttui (`!=`), joten se ei mene läpi triviaalisti. |
| AC-3 | `generator.build_seed_data` (`random.Random(20261208)`, eksplisiittiset id:t) | `test_ac3_seed_is_deterministic` | OK | Kaksi erillistä kantaa ja koko `snapshot` (kaikki sarakkeet). Testi ajaa molemmat saman prosessin sisällä. Koodissa ei iteroida settejä, joten hash-satunnaistus ei vaikuta dataan. |
| AC-4 | `tables.Absence` | `test_ac4_absence_table_has_no_reason_field` | OK | Sarakejoukko tarkistetaan täsmälleen, ja `end_date` saa olla tyhjä. |
| AC-5 | `reference.CLEANERS`, `AREAS`, `_build_cleaners`, `_random_customer`, `_scenario_customer` | `test_ac5_cleaners_are_twelve_with_initial_names`, `test_ac5_cleaner_fields_are_filled`, `test_ac5_customers_cover_all_municipalities`, `test_ac5_customer_fields_are_filled` | OK | Asiakkaita on 170. Spec sanoo "noin 180" ja antaa designille välin 150–200, jonka design ratkaisi luvuksi 170. |
| AC-6 | `ACCESS_TYPE_WEIGHTS`, `PATTERNS`, `PET_PROBABILITY`, `ALARM_PROBABILITY`, `no_pets` taulukossa `reference.py` | `test_ac6_seed_has_variety` (9 parametria) | OK | |
| AC-7 | `_planned_jobs`, `_workdays`, `SLOT_START_TIMES` ja `SLOT_DURATIONS`, `_assign_substitutes` | `test_ac7_jobs_only_on_weekdays`, `test_ac7_status_by_date`, `test_ac7_no_overlap_and_within_workday`, `test_ac7_scheduled_jobs_belong_to_regular_cleaner`, `test_ac7_no_pets_cleaner_never_in_pet_home`, `test_ac7_key_holder_is_regular_cleaner`, `test_ac7_average_jobs_per_workday_in_plan_period` | OK | Päällekkäisyys tarkistetaan tekijän (`assigned_cleaner_id`) mukaan, joten sijaiskäynnit ovat mukana. Keskiarvo on 1,62. Rajatapauksessa on heikkous, ks. Suositus 1. |
| AC-8 | `scenario.SCENARIO_CUSTOMERS` ja `LOCKED_PATTERNS` | `test_ac8_laura_has_exactly_four_scenario_jobs`, `test_scenario_customers_have_fixed_attributes` (4) | OK | Neljän keikan lista verrataan täsmälleen (aika, alue, kunta ja sisäänpääsy). Laura on vakiosiivooja ja Keravan avaimen haltija. |
| AC-9 | `_reserve_sari_visits`, `SARI_LAUTTASAARI_WEEKS`, Lauran to A -paikka (`W`) | `test_ac9_sari_visited_lauttasaari_exactly_three_times`, `test_ac9_laura_has_jobs_after_wednesday_and_next_week` | OK | Sarin kolme päivämäärää tarkistetaan täsmälleen, ja muut Lauttasaaren historiakäynnit ovat Lauran. |
| AC-10 | `api/demo.reset_demo` → `loader.reset_demo_data` | `test_ac10_reset_restores_initial_data`, `test_ac10_reset_documented_in_openapi` | OK | Testi muuttaa keikan tilan ja tekijän sekä lisää poissaolon, viestin ja tapahtuman. Sen jälkeen se tarkistaa vastauksen 200, määrät, `snapshot`in ja tyhjät taulut. |
| AC-11 | `ResetDemoButton.tsx`, `ConfirmDialog.tsx`, `hooks.useResetDemo`, `client.postJson`, `App.tsx` | käsin (ei tehty), tsc | EPÄSELVÄ | Koodi vastaa designin tiloja ja tekstejä. Kaikki kyselyt haetaan uudelleen (`invalidateQueries()`), ja tyyppinä on `components['schemas']['DemoResetResponse']`. Selainpolku on tarkistamatta. |
| E1 | `reset_demo_data`: try, commit ja rollback. Endpoint: `SQLAlchemyError` → 500 `{"detail":"Demo reset failed"}`. UI: `role="alert"` | `test_e1_failed_reset_rolls_back` | OK | Kaksi samaa id:tä aiheuttaa `IntegrityError`in kesken nollauksen. Testi tarkistaa 500:n, tarkan rungon ja sen, että muutettu tila on yhä kannassa. |
| E2 | Painike on poissa käytöstä `isPending`-tilassa. API on idempotentti. | `test_e2_two_resets_give_same_state` | OK | Rajapinnan osuus on testattu. UI-osuus on tarkistettava käsin. |
| E3 | `recreate_schema` (`drop_all` ja `create_all`) | `test_e3_startup_replaces_old_schema` | OK | Vanhassa `job`-taulussa on väärät sarakkeet ja rivi. |
| E4 | sama mekanismi kuin AC-2 | ei testiä (designin mukaisesti) | OK | README-osuus tulee specissä 008. |
| sääntö 10–20 % | `_assign_substitutes` | `test_history_substitute_share_between_10_and_20_percent` | OK | Toteutunut osuus on 10,5 %. |

## 2. Tarkistukset (`npm run check`)
- **ruff check:** All checks passed
- **ruff format --check:** 31 files already formatted
- **ESLint:** ei virheitä
- **tsc -b:** OK
- **types:check:** "API-tyypit ovat ajan tasalla."
- **pytest:** 68 passed (3,77 s). Näistä `test_seed.py` 32, `test_api_demo.py` 7 ja spec 000:n testit 29. Spec 000:n testitiedostoja ei ole muutettu.
- **`git status`:** puhdas
- **Riippuvuudet:** `pyproject.toml` ja `package.json` ovat ennallaan, eli uusia riippuvuuksia ei tullut.
- **`npm run build`:** en ajanut, koska build kirjoittaa `dist`-kansioon.

## 3. Löydökset

**Korjattava**
- Ei korjattavaa. Ainoa avoin asia on AC-11:n käsintarkistus, jonka design itse vaatii. Ennen kuin spec merkitään katselmoiduksi, kehittäjän pitää käydä selaimessa läpi designin polku: modaali, Peruuta ilman verkkokutsua, Esc, taustan klikkaus, "Nollataan…", onnistumisviesti 5 s, health ja meta haetaan uudelleen (DevTools) sekä virheviesti, kun backend on pysäytetty.

**Suositus**
1. `test_ac7_status_by_date` vertaa tilaa samalla kaavalla kuin toteutus (`date < DEMO_DATE`) eikä tarkista rajan kumpaakaan puolta. Se ei varmista, että `DONE`-keikkoja on 7.12. asti tai että suunnittelujakso ulottuu 18.12. asti, koska ehto on `max <= 18.12`, ei `==`. Ehdotan tarkistuksia `max(DONE) == 7.12.`, `min(SCHEDULED) == 8.12.` ja `max == 18.12.`. Data todennäköisesti täyttää ne jo.
2. Endpoint ottaa kiinni vain `SQLAlchemyError`in (`backend/app/api/demo.py`). Jos generaattori nostaa jonkin muun poikkeuksen, rollback tehdään silti (`loader` ottaa kiinni `Exception`in), mutta vastaus on FastAPI:n oletus-500 eikä dokumentoitu `{"detail": "Demo reset failed"}`. Tämä noudattaa designin logiikkakuvausta, mutta API-taulukon virhesopimus ei kata tapausta. Käyttöliittymä näyttää virheen joka tapauksessa.
3. `ConfirmDialog`in `autoFocus` ei käytännössä vaikuta. React 19 ei kirjoita `autofocus`-attribuuttia DOMiin, vaan kutsuu `focus()`-metodia mountissa, kun dialogi on vielä suljettu. Fokus päätyy silti Peruuta-painikkeeseen, koska `showModal()` kohdistaa fokuksen ensimmäiseen fokusoitavaan elementtiin, ja Peruuta on DOM-järjestyksessä ensimmäinen. Asia kannattaa varmistaa käsintestissä, tai fokus voi asettaa eksplisiittisesti `showModal()`-kutsun jälkeen.
4. Sijaisosuus 10,5 % on lähellä testin alarajaa 10 %. Jos specin 002 muutosehdotus säätää tiedostoa `scenario.py` tai satunnaiskutsujen järjestystä, testi voi kaatua. Testi kuitenkin tekee juuri tehtävänsä.

**Huomio**
- `specs/README.md` (tila "Toteutuksessa (8/8)") ei ole designin tiedostolistalla. Kyse on tiekartan kirjanpidosta, ja muoto noudattaa README:n omaa tilalistaa.
- `ErrorResponse`-skeemaa (`schemas/demo.py`) ei nimetä designissa. Se tarvitaan, jotta 500-vastaus voidaan dokumentoida OpenAPI:in kuten design vaatii.
- Historian sijaiskäyntejä voi osua myös Leppävaaran, Keravan ja Nurmijärven skenaarioasiakkaille, kaukanakin asuville siivoojille. Ehdokasehdot eivät huomioi palvelualueita, mikä noudattaa designia. Tämä voi vaikuttaa specin 002 "tuttu kohde" -pisteytykseen, mutta se kuuluu speciin 002.
- Demoympäristön säännöt täyttyvät:
  - Nimet ovat keksittyjä ("Etunimi S." ja "Koti Sukunimi"), osoitteet yleisiä kadunnimiä ja koordinaatit postinumeroalueiden keskipisteitä.
  - Ulkoisia kutsuja ei ole.
  - `absence`-taulussa ei ole syy-kenttää.
- Kirjanpito on kunnossa:
  - T1–T8 on ruksittu, ja jokaisella on toteutusmerkintä.
  - `docs/tekoalyloki.md`-tiedostossa on 8 riviä, ja sarake "Kehittäjän muutokset" on jätetty tyhjäksi.
  - `tasks.md`:ssä on muutettu vain ruksit ja merkinnät.
  - Commit-viestit noudattavat Conventional Commits -muotoa specin numerolla.
  - P-018–P-020 löytyvät tiedostosta `docs/paatokset.md`.

## 4. Johtopäätös
Toteutus täyttää specin 001 AC-1–AC-10:n ja poikkeukset E1–E4 testein ja konventioiden mukaisesti. Ennen hyväksyntää AC-11 (ja E1:n ja E2:n käyttöliittymäosuus) on vielä tarkistettava selaimessa käsin.

Keskeiset tiedostot:
- `backend/app/seed/generator.py`
- `backend/app/seed/loader.py`
- `backend/app/api/demo.py`
- `backend/tests/test_seed.py`
- `backend/tests/test_api_demo.py`
- `frontend/src/components/ConfirmDialog.tsx`
- `frontend/src/components/ResetDemoButton.tsx`
