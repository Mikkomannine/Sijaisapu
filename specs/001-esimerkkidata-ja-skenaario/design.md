---
spec: 001
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 001 – Design

## Yhteenveto
Tietomallin kuusi taulua tehdään SQLAlchemy 2.0:lla yhteen moduuliin (`app/models/tables.py`). Tilat ja sisäänpääsytavat ovat Pythonin `StrEnum`-luokkia moduulissa `app/domain/enums.py`, jotta specin 002 puhtaat funktiot voivat käyttää niitä ilman tietokantamalleja.

Esimerkkidata **generoidaan koodissa kiinteällä satunnaissiemenellä** (`random.Random(20261208)`), eikä dataa tallenneta tiedostoon (P-018). Generaattori `build_seed_data()` on puhdas funktio: se palauttaa samat oliot samassa järjestyksessä ja samoilla eksplisiittisillä tunnisteilla joka kerta. Skenaarion "Laura K. sairastuu" keikat ja Sari T.:n kolme käyntiä eivät ole satunnaisia. Ne määritellään käsin moduulissa `app/seed/scenario.py`, ja generaattori varaa niille paikat ennen satunnaista täyttöä.

Aikataulu rakennetaan **viikkopohjasta**: jokaisella siivoojalla on jokaisena arkipäivänä kaksi keikkapaikkaa, aamu (A) ja iltapäivä (B). Jokaiselle paikalle valitaan neljän viikon kiertomalli (esim. yksi viikoittainen asiakas tai kaksi joka toinen viikko käyvää asiakasta). Kun aloitusajat ja kestot rajataan paikkakohtaisesti, keikat eivät voi mennä päällekkäin, ja asiakkaiden tiheydet täsmäävät rakenteen ansiosta.

Käynnistyksessä taulut pudotetaan ja luodaan uudelleen (`drop_all` ja `create_all`), ja data lisätään (E3). Nollaus `POST /api/demo/reset` tyhjentää kaikki taulut ja lisää datan uudelleen yhdessä transaktiossa (E1). Frontendin banneriin tulee painike "Nollaa demo", joka avaa natiiviin `<dialog>`-elementtiin perustuvan vahvistusmodaalin (P-020).

## Tiedostot
| Polku | Uusi / muutos | Mitä |
|---|---|---|
| `backend/app/domain/__init__.py` | uusi | tyhjä |
| `backend/app/domain/enums.py` | uusi | `JobStatus`, `AccessType` ja `RecipientType` (`StrEnum`) |
| `backend/app/models/__init__.py` | muutos | `Base` pysyy. Tuo ja vie taulut tiedostosta `tables.py`, jotta `Base.metadata` tuntee ne. |
| `backend/app/models/tables.py` | uusi | `Cleaner`, `Customer`, `Job`, `Absence`, `Notification` ja `AuditEvent` |
| `backend/app/db/session.py` | muutos | SQLiten viiteavainten valvonta päälle (`PRAGMA foreign_keys=ON` yhteyden avauksessa) (P-019) |
| `backend/app/config.py` | muutos | Vakiot `OFFICE_AREA = "Pitäjänmäki"`, `OFFICE_LAT` ja `OFFICE_LON` (toimiston sijainti yhdessä paikassa, spec 002 lukee ne) |
| `backend/app/seed/__init__.py` | uusi | tyhjä |
| `backend/app/seed/reference.py` | uusi | Kiinteät taulukot: alueet (kunta, postinumero, koordinaatit), 12 siivoojaa (nimi, koti, palvelualueet, ei lemmikkikohteisiin), sukunimet, kadunnimet, lemmikit ja ohjetekstit |
| `backend/app/seed/scenario.py` | uusi | Skenaarion vakiot: nimet, neljä skenaarioasiakasta, Lauran lukitut paikat, Sarin käyntiviikot ja vapaa paikka |
| `backend/app/seed/generator.py` | uusi | `build_seed_data() -> list[Base]`: puhdas ja deterministinen. Ajanjaksot ja määrät ovat vakioina. |
| `backend/app/seed/loader.py` | uusi | `recreate_schema(engine)` ja `reset_demo_data(session, *, reset_at=None) -> SeedCounts` |
| `backend/app/main.py` | muutos | Lifespan ajaa käynnistyksessä funktiot `recreate_schema` ja `reset_demo_data` |
| `backend/app/schemas/demo.py` | uusi | `DemoResetResponse` |
| `backend/app/api/demo.py` | uusi | `POST /demo/reset` |
| `backend/app/api/__init__.py` | muutos | `api_router.include_router(demo.router)` |
| `backend/tests/helpers.py` | uusi | `snapshot(session) -> dict[str, list[tuple]]`: kaikkien taulujen rivit id-järjestyksessä |
| `backend/tests/conftest.py` | muutos | Fixture `seeded_session` (moduulikohtainen, vain luku) |
| `backend/tests/test_seed.py` | uusi | Testit AC-3–AC-9 ja historian sijaiskäyntien osuus |
| `backend/tests/test_api_demo.py` | uusi | Testit AC-1, AC-2, AC-10, E1, E2 ja E3 |
| `frontend/openapi.json`, `frontend/src/api/schema.d.ts` | muutos (generoitu) | `npm run types` |
| `frontend/src/api/client.ts` | muutos | `postJson<T>(path, body?)` |
| `frontend/src/api/hooks.ts` | muutos | `useResetDemo()` (`useMutation`) ja tyyppi `DemoResetResponse` |
| `frontend/src/components/ConfirmDialog.tsx` | uusi | Uudelleenkäytettävä vahvistusmodaali (`<dialog>` ja `showModal()`) |
| `frontend/src/components/ResetDemoButton.tsx` | uusi | Painike, modaali ja tilaviestit |
| `frontend/src/App.tsx` | muutos | Banneriin tulee demopäivän lisäksi `ResetDemoButton` |

## Tietomalli
Kaikki taulut ovat uusia. Tunnisteet ovat kokonaislukuja, ja esimerkkidata antaa ne eksplisiittisesti (AC-3). Enumit tallennetaan merkkijonoina (`Enum(..., native_enum=False, validate_strings=True)`), jolloin arvo on sama kuin jäsenen nimi.

**`cleaner`**
| Kenttä | Tyyppi | Huom. |
|---|---|---|
| `id` | int PK | |
| `name` | str | "Laura K." |
| `home_area` | str | kotialueen nimi, esim. "Kerava" |
| `home_lat`, `home_lon` | float | alueen keskipiste |
| `workday_start`, `workday_end` | time | 08:00 ja 17:00 |
| `max_work_minutes` | int | 480 (8 h) |
| `no_pets` | bool | "ei lemmikkikohteisiin" |
| `active` | bool | kaikki `True` |

**`customer`**
| Kenttä | Tyyppi | Huom. |
|---|---|---|
| `id` | int PK | |
| `name` | str | "Koti Sukunimi" |
| `street_address` | str | keksitty, esim. "Kanervakuja 7 B" |
| `postal_code` | str | alueen postinumero |
| `area` | str | kaupunginosa tai taajama, esim. "Lauttasaari" |
| `municipality` | str | Helsinki, Espoo, Vantaa, Kerava tai Nurmijärvi |
| `lat`, `lon` | float | alueen keskipiste |
| `access_type` | `AccessType` | |
| `key_holder_id` | int FK → cleaner, null | asetettu vain, kun `KEY_WITH_CLEANER` |
| `pets` | str, null | esim. "kissa". `null` tarkoittaa, ettei lemmikkiä ole. |
| `has_alarm` | bool | hälytysjärjestelmä |
| `instructions` | str | lyhyt ohje, voi olla tyhjä |
| `regular_cleaner_id` | int FK → cleaner | vakiosiivooja |
| `visits_per_month` | int | CHECK `IN (1, 2, 4)` |

**`job`**
| Kenttä | Tyyppi | Huom. |
|---|---|---|
| `id` | int PK | |
| `customer_id` | int FK → customer | |
| `date` | date | indeksi |
| `start_time` | time | |
| `duration_min` | int | CHECK `> 0` |
| `assigned_cleaner_id` | int FK → cleaner, null | null esim. peruutetulla keikalla (myöhemmät specit) |
| `original_cleaner_id` | int FK → cleaner | vakiosiivooja keikan luontihetkellä |
| `status` | `JobStatus` | |
| `door_confirmed_at` | datetime, null | P2 (spec 004) |
| `version` | int | oletus 1, CHECK `>= 1` (P4, spec 007) |

Indeksi `(assigned_cleaner_id, date)`.

**`absence`** (AC-4, P-009: ei syytä)
| Kenttä | Tyyppi |
|---|---|
| `id` | int PK |
| `cleaner_id` | int FK → cleaner |
| `start_date` | date |
| `end_date` | date, null |
| `recorded_at` | datetime |
| `recorded_by` | str |

**`notification`**: `id`, `job_id` (FK → job), `recipient_type` (`RecipientType`: `CUSTOMER` tai `CLEANER`), `recipient_id` (int), `channel` (str, esim. "DEMO"), `message` (text) ja `created_at` (datetime).

**`audit_event`**: `id`, `occurred_at` (datetime), `actor` (str), `action` (str), `job_id` (FK → job, null) ja `details` (JSON).

**Enumit** (`app/domain/enums.py`):
- `JobStatus`: `SCHEDULED`, `NEEDS_ACTION`, `REASSIGNED`, `RESCHEDULED`, `CANCELLED_COMPANY` ja `DONE`
- `AccessType`: `CUSTOMER_OPENS`, `KEY_OFFICE`, `KEY_WITH_CLEANER` ja `KEYBOX`
- `RecipientType`: `CUSTOMER` ja `CLEANER`.

Myöhemmät specit voivat lisätä sarakkeita (esim. lisäpalvelut viestiä varten, spec 004) ilman migraatiota, koska taulut luodaan uudelleen jokaisessa käynnistyksessä.

## API
| Metodi | Polku | Pyyntö | Vastaus | Virheet |
|---|---|---|---|---|
| POST | `/api/demo/reset` | ei runkoa | 200 `DemoResetResponse` `{"cleaners": 12, "customers": 170, "jobs": n}` | 500 `{"detail": "Demo reset failed"}`. Tietokanta jää ennalleen (E1). |

Reitti on tagissa `demo`, ja 500-vastaus dokumentoidaan OpenAPI:in (`responses={500: ...}`).

## Logiikka

### Käynnistys ja nollaus (`app/seed/loader.py`)
- **`recreate_schema(engine)`:** `Base.metadata.drop_all(engine)` ja sen jälkeen `Base.metadata.create_all(engine)`. Jos vanhassa tiedostossa on saman niminen taulu eri sarakkeilla, se pudotetaan ja luodaan uudelleen (E3). Taulut, joita metadata ei tunne, jätetään rauhaan.
- **`reset_demo_data(session, *, reset_at: datetime | None = None) -> SeedCounts`:**
  1. Poistaa kaikki rivit riippuvuusjärjestyksessä: `audit_event`, `notification`, `absence`, `job`, `customer` ja `cleaner`.
  2. Lisää funktion `build_seed_data()` oliot (`session.add_all`).
  3. Jos `reset_at` on annettu, lisää tapahtumalokiin tapahtuman `DEMO_RESET` (spec 004, M-1).
  4. Kutsuu `commit()`. Jos jokin vaihe nostaa poikkeuksen, kutsutaan `rollback()`, ja poikkeus nostetaan uudelleen. Poistot, lisäykset ja nollaustapahtuma ovat samassa transaktiossa, joten tietokanta jää ennalleen, eikä lokiin jää riviä (E1).
  5. Palauttaa siivoojien, asiakkaiden ja keikkojen määrät.
- **Lifespan:** käynnistyksessä ajetaan ensin `_ensure_sqlite_directory`, sitten `recreate_schema(engine)` ja lopuksi `reset_demo_data(session)` ilman aikaa, joten tapahtumaloki on käynnistyksen jälkeen tyhjä (AC-1). Jos lisäys epäonnistuu käynnistyksessä, sovellus ei käynnisty, ja virhe näkyy lokissa.
- **Endpoint:** kutsuu `reset_demo_data(session, reset_at=now)`, jossa `now` on nykyhetki UTC-aikana (spec 004). Jos tulee mikä tahansa poikkeus, virhe kirjataan lokiin (`logger.exception`), ja vastaus on 500 `{"detail": "Demo reset failed"}` (M-1). Peräkkäiset kutsut tuottavat saman tilan (E2). Samanaikaiset kutsut sarjallistuvat SQLiten kirjoituslukon avulla (pysqliten oletusaikakatkaisu on 5 s).

### Ajanjakso
- `HISTORY_START = DEMO_DATE − 8 viikkoa` = ti 13.10.2026, ja `PLAN_END` = pe 18.12.2026.
- Keikkapäivät ovat arkipäivät väliltä `HISTORY_START` … `PLAN_END`. Ennen päivää `DEMO_DATE` keikan tila on `DONE`, ja siitä alkaen `SCHEDULED`.
- Viikkoindeksi `k = (päivän maanantai − ma 12.10.2026) // 7`. Siten historian viikot ovat 0–7 (viikon 0 maanantai jää pois), viikko 8 on demoviikko 7.–11.12. (jonka maanantai kuuluu historiaan), ja viikko 9 on 14.–18.12.

### Paikat ja kiertomallit
Jokaisella siivoojalla on 5 arkipäivää × 2 paikkaa = 10 paikkaa, yhteensä 120. Paikan aloitusajat ja kestot valitaan **asiakaskohtaisesti** kerran, joten sama asiakas on aina samaan aikaan:

| Paikka | Aloitus | Kesto | Viimeinen loppu |
|---|---|---|---|
| A (aamu) | 8.30 tai 9.00 | 120 tai 150 min | 11.30 |
| B (iltapäivä) | 12.30 tai 13.00 | 120, 150 tai 180 min | 16.00 |

Tästä seuraa ilman erillistä tarkistusta, että:
- saman siivoojan keikat eivät mene päällekkäin (aamun ja iltapäivän väli on vähintään 60 min)
- keikat ovat työpäivän (8–17) sisällä
- päivän työaika on enintään 330 min, mikä on alle 480 min.

Jokaiselle paikalle valitaan yksi neljän viikon kiertomalli. Vaihe `p` kertoo, millä viikoilla asiakas käy: viikoittainen asiakas käy joka viikko, joka toinen viikko käyvä asiakas viikoilla `k % 2 == p`, ja kerran kuussa käyvä asiakas viikoilla `k % 4 == p`.

| Malli | Asiakkaat paikassa | Käytössä viikkoja (4:stä) | Määrä |
|---|---|---|---|
| `W` | 1 × 4 krt/kk | 4 | 50 |
| `BB` | 2 × 2 krt/kk (vaiheet 0 ja 1) | 4 | 20 |
| `BMM` | 1 × 2 krt/kk ja 2 × 1 krt/kk (vapaat vaiheet) | 4 | 10 |
| `BM_` | 1 × 2 krt/kk ja 1 × 1 krt/kk | 3 | 20 |
| `MM__` | 2 × 1 krt/kk | 2 | 5 |
| `____` | ei asiakkaita | 0 | 15 |

Yhteensä 120 paikkaa ja **170 asiakasta**: 50 käy 4 kertaa kuussa, 70 kaksi kertaa ja 50 kerran kuussa. Käyntejä on keskimäärin 97,5 viikossa, eli noin 1,6 keikkaa siivoojaa kohden työpäivässä (AC-7: 1,5–2,5). Noin 19 % paikoista on vapaana, joten sijaisia löytyy, mutta ei kaikkialle.

Mallien vaiheet jaetaan **kiertävästi** (mallin i:nnes esiintymä saa siirron `i % 4`), jotta vapaat viikot jakautuvat tasaisesti eikä jokin viikko jää vajaaksi.

### Generointialgoritmi (`build_seed_data`)
1. `rng = random.Random(20261208)`. Kaikki satunnaisuus tulee tästä yhdestä oliosta kiinteässä kutsujärjestyksessä.
2. **Siivoojat** luodaan taulukosta `reference.CLEANERS` järjestyksessä, tunnisteet 1–12.
3. **Lukitut paikat** (`scenario.py`) poistetaan mallipoolista ennen sekoitusta:
   - Laura K.: ti A, ti B, ke A ja ke B ovat skenaarioasiakkaita (malli `W`), ja to A on malli `W`, jotta Lauralla on keikkoja myös myöhemmin (AC-9).
   - Sari T.: ti A on `____`, jotta hän on vapaa tiistaiaamuisin (pääpolku).
4. Jäljelle jäävä pooli sekoitetaan (`rng.shuffle`) ja jaetaan vapaille paikoille järjestyksessä (siivooja, viikonpäivä, paikka).
5. **Asiakkaat** luodaan paikkajärjestyksessä, tunnisteet 1–170. Skenaarioasiakkaat luodaan samassa järjestyksessä kuin muutkin, mutta niiden kentät tulevat tiedostosta `scenario.py`. Muille asiakkaille:
   - alue valitaan satunnaisesti vakiosiivoojan palvelualueista, kunta, postinumero ja koordinaatit tulevat alueesta
   - nimi on "Koti " + sukunimi listasta (sama sukunimi voi toistua)
   - osoite on kadunnimi listasta, numero 1–60 ja joskus porras
   - sisäänpääsytapa valitaan painoilla `CUSTOMER_OPENS` 30 %, `KEY_OFFICE` 35 %, `KEY_WITH_CLEANER` 15 % ja `KEYBOX` 20 % **(oletus)**. Kun tapa on `KEY_WITH_CLEANER`, avaimen haltija on vakiosiivooja.
   - lemmikki tulee 25 %:n todennäköisyydellä, mutta vain jos vakiosiivoojalla ei ole merkintää `no_pets` **(oletus)**
   - hälytysjärjestelmä tulee 15 %:n todennäköisyydellä **(oletus)**
   - ohje valitaan listasta tai jätetään tyhjäksi.
6. **Keikat:** jokaiselle asiakkaalle lasketaan käyntipäivät kiertomallin ja vaiheen mukaan koko ajanjaksolle. Tekijä ja alkuperäinen tekijä on vakiosiivooja.
7. **Sarin käynnit:** Lauttasaaren skenaarioasiakkaan keikat viikoilla 2, 4 ja 6 (ti 27.10., 10.11. ja 24.11.) tekee Sari T. Hänen ti A -paikkansa on lukittu vapaaksi, joten päällekkäisyyttä ei synny. Käynnit varataan ennen satunnaisia sijaiskäyntejä, jotta arvonta ei vie Sarin paikkaa näiltä viikoilta. Muut Lauttasaaren historiakäynnit tekee Laura (AC-9: täsmälleen 3).
8. **Historian sijaiskäynnit:** jokaiselle `DONE`-keikalle (paitsi Lauttasaaren skenaarioasiakkaalle) arvotaan sijainen todennäköisyydellä 15 %. Ehdokkaita ovat siivoojat, jotka täyttävät kaikki ehdot:
   - siivooja ei ole vakiosiivooja
   - siivoojan saman viikonpäivän sama paikka on sillä viikolla vapaa (ei omaa keikkaa, Sarin varattua käyntiä eikä aiemmin arvottua sijaisuutta)
   - siivoojalla ei ole merkintää `no_pets`, jos asiakkaalla on lemmikki.

   Keikat käydään läpi päivän, siivoojan ja paikan mukaisessa järjestyksessä, ja sijainen valitaan ehdokkaista (`rng.choice`, ehdokkaat id-järjestyksessä). Jos ehdokkaita ei ole, keikka jää vakiosiivoojalle. Valittu sijainen on keikan `assigned_cleaner_id`, ja `original_cleaner_id` pysyy vakiosiivoojana. Tavoitteena on, että 10–20 % historiasta on sijaisten tekemää (kehittäjän päätös).
9. Keikat järjestetään avaimella (päivä, siivooja-id, aloitus, asiakas-id), ja ne saavat tunnisteet tässä järjestyksessä 1:stä alkaen.
10. Funktio palauttaa listan: siivoojat, asiakkaat ja keikat.

### Skenaario (`app/seed/scenario.py`)
| Asiakas | Alue (kunta) | Sisäänpääsy | Paikka | Aika ja kesto |
|---|---|---|---|---|
| Lauttasaari | Lauttasaari (Helsinki) | `KEY_OFFICE` | Laura ti A | 9.00, 150 min |
| Leppävaara | Leppävaara (Espoo) | `CUSTOMER_OPENS` | Laura ti B | 12.30, 180 min |
| Kerava | Kerava (Kerava) | `KEY_WITH_CLEANER`, avain Lauralla | Laura ke A | 9.00, 150 min |
| Nurmijärvi | Rajamäki (Nurmijärvi) | `KEY_OFFICE` | Laura ke B | 13.00, 180 min |

Kaikki neljä ovat viikoittaisia, eikä niissä ole lemmikkiä. Siksi niillä on myös historiaa Lauran kanssa. Moduuli vie nimet vakioina (`LAURA_NAME`, `SARI_NAME` ja skenaarioasiakkaiden nimet), joten specin 002 testit voivat hakea rivit nimellä eivätkä tunnisteella.

**Lähtöasetelma specin 002 lopputuloksille** (ei testata tässä specissä):
- **Pääpolku:** Sari asuu Lauttasaaressa, on vapaa tiistaiaamuisin ja on käynyt kohteessa 3 kertaa.
- **P1:** vain Laura palvelee Nurmijärveä, eikä kukaan muu asu Keravaa tai Myyrmäkeä pohjoisempana. Rajamäki on yli 20 km:n päässä jokaisen muun siivoojan kodista ja palvelualueista. Siirtymäraja on 45 min, mikä vastaa noin 18:aa kilometriä linnuntietä.
- **P2:** ehtiikö paras sijainen vasta klo 13.15, selviää vasta specin 002 laskennasta. Jos ajat pitää säätää, muutetaan lukittuja paikkoja tai yksittäisen siivoojan malleja tiedostossa `scenario.py` (specin 002 muutosehdotus).

### Viitedata (`app/seed/reference.py`)
**Alueet** (koordinaatit ovat postinumeroalueen keskipisteen likiarvoja, kolme desimaalia):

| Kunta | Alue | Postinumero |
|---|---|---|
| Helsinki | Lauttasaari, Kallio, Töölö, Munkkiniemi, Pitäjänmäki, Herttoniemi, Vuosaari, Malmi, Kannelmäki | 00200, 00530, 00250, 00330, 00370, 00800, 00980, 00700, 00420 |
| Espoo | Leppävaara, Tapiola, Matinkylä, Espoon keskus | 02600, 02100, 02230, 02770 |
| Vantaa | Myyrmäki, Tikkurila, Hakunila, Koivukylä | 01600, 01300, 01200, 01360 |
| Kerava | Kerava | 04200 |
| Nurmijärvi | Nurmijärvi (kirkonkylä), Rajamäki | 01900, 05200 |

**Siivoojat** (nimet ovat keksittyjä):

| # | Nimi | Koti | Palvelualueet | Ei lemmikkikohteisiin |
|---|---|---|---|---|
| 1 | Laura K. | Kerava | Kerava, Tikkurila, Koivukylä, Nurmijärvi, Rajamäki | |
| 2 | Sari T. | Lauttasaari | Lauttasaari, Töölö, Munkkiniemi | |
| 3 | Anna M. | Kallio | Kallio, Töölö, Herttoniemi | |
| 4 | Jussi R. | Herttoniemi | Herttoniemi, Vuosaari, Kallio | ✓ |
| 5 | Elina V. | Vuosaari | Vuosaari, Hakunila, Malmi | |
| 6 | Tiina P. | Malmi | Malmi, Kannelmäki, Tikkurila | |
| 7 | Olli S. | Kannelmäki | Kannelmäki, Pitäjänmäki, Myyrmäki | |
| 8 | Hanna J. | Myyrmäki | Myyrmäki, Kannelmäki, Leppävaara | ✓ |
| 9 | Marko N. | Leppävaara | Leppävaara, Tapiola, Pitäjänmäki | |
| 10 | Leena A. | Tapiola | Tapiola, Matinkylä, Lauttasaari | |
| 11 | Petra L. | Matinkylä | Matinkylä, Espoon keskus, Tapiola | |
| 12 | Ville E. | Tikkurila | Tikkurila, Hakunila, Kerava | |

Kaikilla on työpäivä 8–17 ja `max_work_minutes = 480`.

Kadunnimet ovat yleisiä keksittyjä yhdistelmiä (esim. "Kanervakuja" tai "Pihlajapolku"). Nimi voi olla olemassa jossain, mutta yhdessä keksityn asiakasnimen kanssa osoite ei viittaa oikeaan kotiin.

## Käyttöliittymä
**Banneri** (`App.tsx`): rivillä on vasemmalla "Demopäivä: ti 8.12.2026" ja oikealla painike "Nollaa demo".

**`ResetDemoButton`**
| Tila | Näkyy |
|---|---|
| perus | Painike "Nollaa demo" |
| modaali auki | `ConfirmDialog`: otsikko "Nollataanko demo?", teksti "Kaikki tehdyt muutokset katoavat, ja demo palautuu alkutilaan.", painikkeet "Peruuta" ja "Nollaa demo" |
| peruttu (Peruuta, Esc tai taustan klikkaus) | Modaali sulkeutuu, eikä kutsua tehdä. |
| nollaus käynnissä | Modaali sulkeutuu, ja painike on poissa käytöstä tekstillä "Nollataan…" (E2). |
| onnistui | `queryClient.invalidateQueries()` hakee kaiken näkyvän datan uudelleen. Viesti "Demo palautettu alkutilaan." (`role="status"`) näkyy 5 s. |
| epäonnistui | Viesti "Demon nollaus epäonnistui. Yritä uudelleen." (`role="alert"`) näkyy, kunnes nollausta yritetään uudelleen (E1). |

**`ConfirmDialog`** (props `open`, `title`, `message`, `confirmLabel`, `onConfirm` ja `onCancel`): natiivi `<dialog>`, jota ohjataan `useEffect`:ssä kutsuilla `showModal()` ja `close()`. Selain hoitaa fokuksen ja Esc-näppäimen (`cancel`-tapahtuma → `onCancel`). Fokus on oletuksena Peruuta-painikkeessa, jotta Enter ei nollaa vahingossa. Tailwind-tyylit. Komponentti käy myöhemmin myös poissaolon kirjaukseen (spec 003).

`postJson` heittää `ApiError`:n, jos vastaus ei ole 2xx, kuten `getJson`.

## Testisuunnitelma
Python-testit ovat tiedostoissa `backend/tests/`. Fixture `seeded_session` luo muistinvaraisen kannan, ajaa funktiot `recreate_schema` ja `reset_demo_data` ja palauttaa session. Se on moduulikohtainen, ja sitä käyttävät vain lukevat testit. Muutoksia tekevät testit käyttävät omaa `client`-fixturea tai `tmp_path`-tiedostokantaa.

| AC | Testi | Taso |
|---|---|---|
| AC-1 | `test_ac1_startup_creates_all_tables_with_seed_data` (`client`: taulut `inspect`-kutsulla, `cleaner`/`customer`/`job` > 0, kolme muuta 0) | API |
| AC-2 | `test_ac2_restart_restores_initial_data` (`tmp_path`-tiedostokanta: sovellus 1 → muutetaan keikan tila ja lisätään poissaolo → sovellus 2 → `snapshot` on sama kuin tuoreessa kannassa) | API |
| AC-3 | `test_ac3_seed_is_deterministic` (kaksi erillistä kantaa, `snapshot` on sama, myös tunnisteet) | yksikkö |
| AC-4 | `test_ac4_absence_table_has_no_reason_field` (sarakkeet ovat täsmälleen `id`, `cleaner_id`, `start_date`, `end_date`, `recorded_at` ja `recorded_by`, ja `end_date` on nullable) | yksikkö |
| AC-5 | `test_ac5_cleaners_are_twelve_with_initial_names` (regex `^[A-ZÅÄÖ][a-zåäö]+ [A-ZÅÄÖ]\.$`), `test_ac5_customers_cover_all_municipalities` (määrä 150–200 ja viisi kuntaa), `test_ac5_customer_fields_are_filled` (nimi muotoa `^Koti [A-ZÅÄÖ][a-zåäö]+$`) ja `test_ac5_cleaner_fields_are_filled` | yksikkö |
| AC-6 | `test_ac6_seed_has_variety` (parametrisoitu: 4 sisäänpääsytapaa, 3 tiheyttä, lemmikki, hälytys ja `no_pets`) | yksikkö |
| AC-7 | `test_ac7_jobs_only_on_weekdays`, `test_ac7_status_by_date` (`DONE` < 8.12. ≤ `SCHEDULED` ≤ 18.12. ja ensimmäinen päivä 13.10.), `test_ac7_no_overlap_and_within_workday`, `test_ac7_scheduled_jobs_belong_to_regular_cleaner`, `test_ac7_no_pets_cleaner_never_in_pet_home`, `test_ac7_key_holder_is_regular_cleaner` ja `test_ac7_average_jobs_per_workday_in_plan_period` | yksikkö |
| AC-8 | `test_ac8_laura_has_exactly_four_scenario_jobs` (ti ja ke: aika, alue, kunta, sisäänpääsy, Laura vakiosiivoojana ja Keravan avaimen haltijana) | yksikkö |
| AC-9 | `test_ac9_sari_visited_lauttasaari_exactly_three_times` ja `test_ac9_laura_has_jobs_after_wednesday_and_next_week` | yksikkö |
| sääntö | `test_history_substitute_share_between_10_and_20_percent` | yksikkö |
| AC-10 | `test_ac10_reset_restores_initial_data` (muutetaan keikan tila ja tekijä, lisätään poissaolo, viesti ja tapahtuma → `POST /api/demo/reset` → 200 ja määrät → `snapshot` ilman `audit_event`-taulua on sama kuin alkutilassa, `absence` ja `notification` ovat tyhjiä, ja tapahtumalokissa on täsmälleen yksi tapahtuma `DEMO_RESET`; spec 004, M-1) | API |
| AC-10 | `test_ac10_reset_documented_in_openapi` (200 ja 500) | API |
| AC-11 | Käsin: `npm run dev` → "Nollaa demo" → modaali → Peruuta (ei verkkokutsua) → uudelleen → Nollaa demo → "Nollataan…" → "Demo palautettu alkutilaan." ja health/meta haetaan uudelleen (DevTools) → Esc sulkee modaalin. Virhe: backend pysäytetään → "Demon nollaus epäonnistui…". `tsc` tarkistaa, että `useResetDemo` käyttää tyyppiä `components["schemas"]["DemoResetResponse"]`. | käsin |
| E1 | `test_e1_failed_reset_rolls_back` (`build_seed_data` korvataan monkeypatchilla funktiolla, jonka listassa on kaksi samaa tunnistetta → 500, ja aiemmin tehty muutos on yhä kannassa) | API |
| E2 | `test_e2_two_resets_give_same_state` | API |
| E3 | `test_e3_startup_replaces_old_schema` (`tmp_path`-kantaan luodaan vanha `job`-taulu väärillä sarakkeilla ja rivillä → sovellus käynnistyy, ja `snapshot` on sama kuin alkutilassa) | API |

Olemassa olevat testit (`test_api_system.py`, `test_api_spa.py` ja `test_db.py`) pysyvät ennallaan. `client`-fixture ajaa nyt käynnistyksessä myös datan lisäyksen.

## Riskit ja hylätyt vaihtoehdot
- **Specin 002 skenaariotulokset eivät välttämättä toteudu tällä datalla** (etenkään P2:n 13.15). Lievennys: skenaarion asetelma on koottu tiedostoon `scenario.py`, ja säätö tehdään specin 002 muutosehdotuksena (kehittäjän päätös).
- **Satunnaisuuden toistettavuus:** `random.Random` antaa saman sarjan samalla Python-versiolla, ja versio on lukittu 3.12:een (P-013). Kutsujärjestyksen muutos muuttaa dataa. Siksi skenaarion kannalta olennaiset tiedot on lukittu käsin eivätkä riipu siemenestä.
- **Käynnistysaika:** noin 1 000 keikkaa ja 170 asiakasta lisätään joka käynnistyksessä ja jokaisessa `client`-testissä. Arvio on alle sekunti. Jos testit hidastuvat selvästi, lukevat testit käyttävät moduulikohtaista fixturea.
- **Kehityspalvelimen `--reload` nollaa datan** jokaisen tiedostomuutoksen jälkeen. Spec hyväksyy tämän (säännöt).
- **SQLiten viiteavaimet (P-019):** kun valvonta on päällä, poistojärjestyksellä on väliä. Järjestys on kiinteä ja testattu (AC-10).
- **Hylätty: data commitoituna JSON- tai CSV-tiedostona.** Diff näyttäisi datan muutokset, mutta noin 1 000 keikan tiedostoa on hankala tarkistaa ja säätää käsin, ja skenaarion säätö vaatisi generointiskriptin joka tapauksessa.
- **Hylätty: Alembic-migraatiot.** Data luodaan uudelleen joka käynnistyksessä, joten migraatioista ei ole hyötyä. Lisäksi se olisi uusi riippuvuus.
- **Hylätty: täysin satunnainen asiakkaiden jako siivoojille.** Päällekkäisyydet ja tiheydet pitäisi korjata jälkikäteen. Paikat ja kiertomallit takaavat ne rakenteen avulla.
- **Hylätty: selaimen `confirm()`.** Kehittäjä päätti oman modaalin.
- **Hylätty: UI-kirjasto modaaliin (esim. Radix tai Headless UI).** Natiivi `<dialog>` hoitaa fokuksen ja Esc-näppäimen ilman uutta riippuvuutta (P-020).
- **Hylätty: datan "sormenjälkitesti"** (koko datan tiiviste). Se kaatuisi jokaisessa tarkoituksellisessa säädössä. Specin 002 skenaariotestit suojaavat olennaisen.

## Uudet päätökset
Lisätty myös tiedostoon `docs/paatokset.md` tilassa EHDOTUS.
- **P-018:** Esimerkkidata generoidaan koodissa kiinteällä siemenellä ja viikkopohjalla. Taulut luodaan uudelleen jokaisessa käynnistyksessä ilman migraatioita.
- **P-019:** SQLiten viiteavainten valvonta on päällä (`PRAGMA foreign_keys=ON`).
- **P-020:** Modaalit tehdään natiivilla `<dialog>`-elementillä ilman UI-kirjastoa.
