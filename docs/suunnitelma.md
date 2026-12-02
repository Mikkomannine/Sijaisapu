# Sijaisapu – minidemo sairastumistapausten hallintaan (suunnitelma)

Versio 2, 1.12.2026. Tämä tiedosto on kaikkien specien lähde. Kohdat, jotka on merkitty **(oletus)**, eivät perustu Kotovan julkisiin tietoihin, ja ne kirjataan palautuksen kuvaukseen. Tekniset päätökset perusteluineen: `docs/paatokset.md`.

---

## 1. Ongelma ja tavoite

**Tilanne:** kello 6.45 vakiosiivooja ilmoittaa sairastuneensa. Hänellä on tänään noin kaksi kotia ja huomenna lisää. Työnjohtajan pitää ennen ensimmäistä siivousta:
- selvittää, mihin keikkoihin poissaolo vaikuttaa
- löytää jokaiselle keikalle sijainen, jolla on aikaa ja jolle matka ja tauot sopivat
- varmistaa, että sijainen pääsee sisään (avain toimistolla, avain sairastuneella tai asiakas avaa oven)
- ilmoittaa asiakkaalle ja sijaiselle
- tai siirtää siivouksen tai perua sen, jos sijaista ei ole.

**Miksi tämä kannattaa ratkaista:**
- Vakiosiivooja on Kotovan palvelulupaus. Sijainen, joka on käynyt kohteessa ennenkin, on asiakkaalle seuraavaksi paras vaihtoehto.
- Yksi työvuorosuunnittelija vastaa noin 80 siivoojasta, ja tavoitteena on kasvaa. Flunssakaudella tällaisia aamuja tulee viikoittain.
- Sopimusehdoissa on sääntöjä (30 minuutin oven avauksen varmistus, veloitus kun sisäänpääsy estyy), joita kiireessä on helppo unohtaa.

**Tavoite:** työnjohtaja hoitaa sairastumisen muutamassa minuutissa ja sopimusehtojen mukaisesti. Järjestelmä ehdottaa ja perustelee, ihminen päättää.

**Mistä demon onnistumisen tunnistaa:** arvioija pystyy kahdessa minuutissa kokeilemaan normaalin kulun ja kolme poikkeusta README:n "Kokeile näin" -ohjeella.

## 2. Käyttäjä ja rajaus

Käyttäjä on työvuorosuunnittelija tai työnjohtaja tietokoneen selaimessa.

**Mukana:** poissaolon kirjaus, vaikutusten näyttäminen, sijaisehdotukset perusteluineen, vahvistus, siirto ja peruutus, viestiluonnokset (simuloitu lähetys) ja tapahtumaloki.

**Ei mukana (perustelu kuvaukseen):**
- siivoojan oma mobiilinäkymä
- oikea SMS- tai sähköpostilähetys (vain rajapinta ja demotoimitus)
- oikea reititys tai karttapalvelu (yksinkertaistettu matka-aika-arvio)
- kirjautuminen ja roolit
- laskutus
- usean viikon optimointi.

## 3. Pääpolku

1. **Päivänäkymä:** siivoojat riveinä ja keikat aikajanalla. Ylhäällä on painike "Ilmoita poissaolo".
2. **Poissaolon kirjaus:** valitaan siivooja, alkupäivä ja arvioitu loppupäivä. Ennen vahvistusta näytetään vaikutus, esimerkiksi "4 keikkaa tänään ja huomenna".
3. **Vahvistus:** keikkojen tila muuttuu muotoon *Vaatii toimenpiteen*, ja ne siirtyvät työjonoon aikajärjestyksessä, kiireellisin ensin.
4. **Sijaisehdotukset:** jonosta avataan keikka, ja sivupaneeli näyttää 3 parasta sijaista. Jokaisesta näkyvät pisteet ja perustelut, kuten "käynyt kohteessa 3 kertaa", "siirtymä 12 min", "alkaa ajallaan" ja "avain: nouto toimistolta +15 min". Alla on kohta "Näytä karsitut (n)", josta näkee jokaisen karsitun syyn.
5. **Valinta:** työnjohtaja valitsee sijaisen. Palvelin tarkistaa aikataulun uudelleen, keikka siirtyy sijaiselle ja tilaksi tulee *Sijainen vahvistettu*.
6. **Viestit:** järjestelmä tekee viestiluonnokset asiakkaalle (sijaisen nimi, aika, mahdollinen muutos) ja sijaiselle (osoite, sisäänpääsy, lemmikit, hälytysohje, lisäpalvelut). "Lähetä" vie ne viestilokiin.
7. **Seuraava keikka:** ehdotukset lasketaan uudelleen, koska edellinen valinta muutti sijaisen päivää.
8. **Tapahtumaloki:** kirjaa kaikki toimenpiteet (kuka, mitä, milloin).

## 4. Poikkeustilanteet

| # | Poikkeus | Mistä syntyy | Mitä järjestelmä tekee | Prioriteetti |
|---|---|---|---|---|
| P1 | Sopivaa sijaista ei ole | Kaikilla on täyttä, matka on liian pitkä tai työaika ylittyisi | Ehdotuslista on tyhjä, ja karsintasyyt näkyvät. Tarjotaan 3 siirtoaikaa, ensisijaisesti vakiosiivoojan paluun jälkeen, tai peruutus yrityksen syystä ilman maksua **(oletus)**. Viestiluonnos tehdään valinnan mukaan. | Must |
| P2 | Asiakas avaa oven, ja sijainen ehtii perille yli 30 min myöhässä | Sopimusehdot, kohta 3 | Vahvistus estetään, kunnes työnjohtaja kuittaa "oven avaus varmistettu asiakkaalta". Järjestelmä tekee asiakkaalle kysymysluonnoksen. Palvelin palauttaa ilman kuittausta virheen `422 DOOR_CONFIRMATION_REQUIRED`. | Must |
| P3 | Avain on sairastuneella vakiosiivoojalla | Sisäänpääsytapa "avain siivoojalla" | Kaikki ehdokkaat merkitään "avain ei saatavilla". Vaihtoehdot ovat: pyydä asiakasta avaamaan ovi tällä kertaa (jolloin P2-logiikka pätee) tai siirrä siivous. | Should |
| P4 | Samanaikainen muutos | Sijainen ehti saada toisen keikan, tai kaksi käyttäjää muokkaa samaa keikkaa | Keikalla on versionumero. Vanhentunut vahvistus palauttaa virheen `409`, ja käyttöliittymä päivittää ehdotukset ja kertoo syyn. | Should |
| P5 | Monipäiväinen poissaolo | Loppupäivä on myöhemmin tai avoin | Jono näyttää tämän ja huomisen keikat, ja myöhemmät näkyvät koosteena "+6 keikkaa ensi viikolla". | Should |
| P6 | Sijainen perääntyy | Sijainen ilmoittaa, ettei pääse | "Peru sijaisuus" palauttaa keikan jonoon, ja ehdotukset lasketaan uudelleen. | Could |

## 5. Sijaisen valintalogiikka

Logiikka toteutetaan puhtaina funktioina ilman tietokantaa tai HTTP:tä, jotta niille voi kirjoittaa kattavat yksikkötestit.

### 5.1 Kovat ehdot (karsinta)
Jokaiselle karsitulle tallennetaan syy, ja syy näytetään käyttöliittymässä.
1. Ehdokas ei ole itse poissa sinä päivänä.
2. **Aikataulu sopii:**
   - aikaisin mahdollinen alku = max(suunniteltu alku, edellisen keikan loppu + siirtymä + 30 min tauko). Kotova varaa kohteiden väliin aina puolen tunnin lounastauon.
   - Keikan loppu + siirtymä + 30 min tauko ≤ seuraavan keikan alku.
   - Keikan loppu ≤ työpäivän loppu (oletuksena klo 17) **(oletus)**.
3. Myöhästyminen on enintään 120 min (konfiguroitava) **(oletus)**.
4. Päivän työaika keikkoineen on enintään 8 h (konfiguroitava) **(oletus)**.
5. Siirtymä edellisestä kohteesta (tai kotoa) on enintään 45 min (konfiguroitava).
6. Jos kohteessa on lemmikki ja ehdokkaalla on merkintä "ei lemmikkikohteisiin", ehdokas karsitaan. Syytä ei tallenneta.

### 5.2 Pisteytys (0–100, painot konfiguraatiossa)
| Tekijä | Maksimi | Laskenta (alkuarvot, säädetään skenaarioilla) |
|---|---|---|
| Tuttu kohde | 30 | Käynyt kohteessa viimeisen 12 viikon aikana. Tukee vakiosiivoojamallia. |
| Siirtymä | 25 | 25 − lisäsiirtymä (min) / 2 |
| Täsmällisyys | 25 | 25 − myöhästyminen (min) / 4 |
| Avain | 10 | Ei lisäkäyntiä = 10, nouto toimistolta = 4 |
| Kuormitus | 10 | Mitä vähemmän tunteja päivässä jo on, sitä enemmän pisteitä. Tasaa kuormaa. |

Jokaisesta tekijästä muodostetaan perustelu, joka näytetään käyttäjälle selkokielisenä.

### 5.3 Matka-aika-arvio (yksinkertaistus)
- Kohteilla ja siivoojien kotialueilla on kuvitteelliset koordinaatit postinumeroalueen keskipisteessä.
- Matka-aika = linnuntie (km) × 1,3 / 35 km/h × 60 + 5 min pysäköinti, pyöristettynä ylös 5 minuuttiin.
- Kun avain noudetaan toimistolta (Pitäjänmäki), reitiksi lasketaan edellinen kohde → toimisto → kohde.
- Matka-aika lasketaan `TravelEstimator`-rajapinnan takana, joten oikean reitityspalvelun voi myöhemmin kytkeä samaan kohtaan.

### 5.4 Miksi sääntöpohjainen eikä optimointi tai tekoäly
- Läpinäkyvä: työnjohtaja näkee, miksi ehdokas on listalla tai karsittu.
- Testattava ja deterministinen.
- Ihminen tekee päätöksen. Kokonaisoptimointi (esim. OR-Tools) ja "täytä kaikki automaattisesti" ovat jatkokehitystä.

## 6. Tietomalli

Tietokantamallit tehdään SQLAlchemy 2.0:lla ja API-skeemat erikseen Pydanticilla (ks. luku 10).

| Taulu | Keskeiset kentät |
|---|---|
| `cleaner` | id, nimi, kotialue (koordinaatit), työpäivän alku ja loppu, max_tunnit, ei_lemmikkikohteisiin, aktiivinen |
| `customer` | id, nimi, osoite (keksitty), kunta, koordinaatit, `access_type` (CUSTOMER_OPENS / KEY_OFFICE / KEY_WITH_CLEANER / KEYBOX), key_holder_id, lemmikki, hälytysjärjestelmä, ohjeet, vakiosiivooja_id, tiheys (1/2/4 krt/kk) |
| `job` | id, customer_id, päivä, alku, kesto_min, assigned_cleaner_id, original_cleaner_id, status, door_confirmed_at, version |
| `absence` | id, cleaner_id, alku, loppu (voi olla tyhjä), kirjattu_aika, kirjaaja. **Ei syytä tai diagnoosia**, vain poissaolo (tietojen minimointi). |
| `notification` | id, job_id, vastaanottajatyyppi, vastaanottaja_id, kanava (simuloitu), viesti, luotu |
| `audit_event` | id, aika, tekijä, toiminto, job_id, lisätiedot (JSON) |

"Käynyt aiemmin" lasketaan menneistä `job`-riveistä, joiden tila on DONE.

**Keikan tilat:** `SCHEDULED` → `NEEDS_ACTION` → `REASSIGNED` | `RESCHEDULED` | `CANCELLED_COMPANY`. Lisäksi on tila `DONE` historiadataa varten.

## 7. API (FastAPI, OpenAPI-dokumentaatio osoitteessa /docs)

| Metodi | Polku | Tarkoitus |
|---|---|---|
| GET | `/api/day?date=` | Päivän siivoojat ja keikat |
| POST | `/api/absences` | Kirjaa poissaolon ja palauttaa keikat, joihin se vaikuttaa |
| GET | `/api/queue` | Keikat, jotka vaativat toimenpiteen |
| GET | `/api/jobs/{id}/candidates` | Ehdokkaat järjestyksessä pisteineen ja perusteluineen sekä karsitut syineen |
| POST | `/api/jobs/{id}/assign` | `{cleaner_id, expected_version, door_confirmed}` → 200 / 409 / 422 |
| GET | `/api/jobs/{id}/reschedule-options` | 3 siirtoehdotusta |
| POST | `/api/jobs/{id}/reschedule` | Siirtää keikan |
| POST | `/api/jobs/{id}/cancel` | Peruu yrityksen syystä |
| POST | `/api/jobs/{id}/unassign` | Sijainen perääntyy (P6) |
| GET | `/api/notifications`, `/api/events` | Viestiloki ja tapahtumaloki |
| POST | `/api/demo/reset` | Palauttaa demon alkutilaan |

Viestit kulkevat `NotificationSender`-rajapinnan kautta. Demossa toteutuksena on `DemoOutbox`, joka tallentaa viestit tietokantaan. Oikean tekstiviesti- tai sähköpostipalvelun voi kytkeä samaan rajapintaan.

Frontendin TypeScript-tyypit generoidaan FastAPI:n OpenAPI-skeemasta (openapi-typescript), joten frontend ja backend käyttävät aina samaa sopimusta.

## 8. Näkymät

1. **Päivänäkymä:** aikajana CSS-gridillä (ei raskasta kalenterikirjastoa), tilat väreinä ja ylhäällä laskuri "n keikkaa vaatii toimenpiteen". Bannerissa lukee "Demopäivä: ti 8.12.2026" ja painike "Nollaa demo".
2. **Poissaolon kirjaus:** modaali, jossa vaikutukset esikatsellaan ennen vahvistusta.
3. **Työjono:** keikkakortit, joissa näkyvät asiakas, aika, kunta, sisäänpääsytapa ja tila.
4. **Sijaispaneeli:** ehdokkaat pistepalkkeineen ja perusteluineen, karsitut syineen, oven avauksen kuittaus tarvittaessa (P2), avainvaroitus (P3) sekä painikkeet *Vahvista*, *Siirrä* ja *Peru*.
5. **Viestiloki ja tapahtumaloki.**

## 9. Esimerkkidata ja valmiit skenaariot

Kaikki tiedot ovat keksittyjä:
- 12 siivoojaa (etunimi ja sukunimen alkukirjain), noin 180 asiakasta Helsingissä, Espoossa, Vantaalla, Keravalla ja Nurmijärvellä. Määrä on mitoitettu niin, että asiakkaiden tiheydet (1, 2 tai 4 kertaa kuussa) ja noin 2 keikkaa siivoojaa kohden päivässä täsmäävät (kehittäjän päätös 2026-12-02, spec 001).
- keksityt osoitteet, keikkoja noin 2 per siivooja per päivä
- 8 viikon historia, josta "käynyt aiemmin" lasketaan.

Demopäivä on kiinteä (ti 8.12.2026), jotta skenaariot ja testit ovat deterministisiä. Data luodaan uudelleen jokaisessa käynnistyksessä ja Nollaa-painikkeella.

**Rakennettu skenaario: "Laura K. sairastuu"** (kattaa pääpolun ja kolme poikkeusta)

| Keikka | Kohde | Sisäänpääsy | Mitä tapahtuu |
|---|---|---|---|
| Ti 9.00 | Lauttasaari | Avain toimistolla | **Pääpolku:** Sari T. on käynyt kohteessa 3 kertaa, ja siirtymä on lyhyt |
| Ti 12.30 | Leppävaara | Asiakas avaa | **P2:** paras sijainen ehtii vasta 13.15 (+45 min), joten vaaditaan kuittaus |
| Ke 9.00 | Kerava | Avain Lauralla | **P3:** avain ei ole saatavilla, joten asiakasta pyydetään avaamaan tai siivous siirretään |
| Ke 13.00 | Nurmijärvi | Avain toimistolla | **P1:** kaikki ovat täynnä tai liian kaukana, joten siivous siirretään tai perutaan |

## 10. Tekniikka

Valinnat perusteluineen ja hylätyt vaihtoehdot: `docs/paatokset.md` (P-001–P-012).

| Osa | Valinta |
|---|---|
| Backend | Python 3.12 (uv), FastAPI, Pydantic, SQLAlchemy 2.0, SQLite |
| Frontend | React, TypeScript, Vite, TanStack Query, Tailwind CSS, openapi-typescript |
| Laatu ja testaus | ruff, ESLint, `tsc --noEmit`, pytest ja TestClient, Playwright (yksi pääpolun testi) |
| Toimitus | Docker (monivaiheinen build), docker compose, GitHub Actions, Render |
| Kirjautuminen | Ei kirjautumista. Tarvittaessa jaettu demosalasana ympäristömuuttujalla. |

### Docker-käynnistys
- Yksi image: Node-vaihe kääntää frontendin, ja Python-vaihe ajaa FastAPI:n, joka tarjoilee sekä API:n että frontendin. SQLite on kontin sisällä, ja esimerkkidata luodaan käynnistyksessä.
- `docker compose up --build`, ja demo aukeaa osoitteesta `http://localhost:8000`.
- Arvioija tarvitsee vain Dockerin (Docker Desktop tai Docker ja Compose-lisäosa), koodin (git tai ZIP) ja selaimen. Ensimmäinen rakennus vaatii nettiyhteyden ja kestää muutaman minuutin.
- README:hen tulee varaohje ilman Dockeria (Python + Node).
- Valinnainen: GitHub Actions julkaisee valmiin imagen GHCR:ään, jolloin käynnistys onnistuu ilman koodin lataamista komennolla `docker run -p 8000:8000 ghcr.io/<käyttäjä>/sijaisapu`.

### Renderin ilmaisversion rajat
- Palvelu sammuu 15 minuutin käyttämättömyyden jälkeen, ja herääminen kestää noin minuutin.
- Tiedostojärjestelmä on väliaikainen, joten SQLite-data katoaa uudelleenkäynnistyksessä ja sammutuksessa. Demolle tämä sopii, koska data nollautuu joka tapauksessa. Arvioijan muutokset voivat kuitenkin hävitä tauon aikana.
- Toimenpiteet:
  - palautusviestiin ja README:hen maininta "ensimmäinen lataus voi kestää noin minuutin, data palautuu alkutilaan tauon jälkeen"
  - tai maksullinen instanssi arviointijakson ajaksi, joka estää sammumisen.

**Kansiorakenne**
```
sijaisapu/
  backend/app/        main.py, api/, schemas/ (Pydantic), models/ (SQLAlchemy),
                      domain/ (feasibility.py, scoring.py, travel.py, rules.py),
                      db/, seed/, notifications/
  backend/tests/      test_feasibility.py, test_scoring.py, test_travel.py, test_api_*.py
  frontend/src/       pages/, components/, api/ (generoitu schema.d.ts + hookit)
  e2e/                Playwright-testi
  specs/              SDD-spesifikaatiot (ks. docs/sdd-tyonkulku.md)
  docs/               suunnitelma, päätökset, tekoälyloki
  Dockerfile, docker-compose.yml, README.md, KUVAUS.md
  .github/workflows/ci.yml
```

**Käynnistys:** `docker compose up --build` (yksi komento). Kehityskomentojen ajotapa (Make vai npm-skriptit) päätetään specissä 000, ks. P-012.

## 11. Testaus

- **Yksikkötestit (pytest, parametrisoidut):** tauko ja siirtymä rajatapauksissa, työpäivän loppu, maksimityöaika, poissa oleva ehdokas, lemmikkikohde, 30 minuutin oven avaussääntö (29 / 30 / 31 min), avain sairastuneella, pisteytyksen järjestys, siirtoehdotukset ja matka-aika-arvio.
- **API-testit (pytest ja TestClient, oma muistinvarainen SQLite jokaiselle testille):** poissaolo → NEEDS_ACTION, vahvistus onnistuu, 422 ilman oven kuittausta, 409 vanhentuneella versiolla, siirto, peruutus ja nollaus.
- **E2E (Playwright, yksi polku):** poissaolon kirjaus → sijaisen vahvistus → viesti näkyy lokissa. Jos aikaa jää, toinen testi P2-kuittaukselle. Tämä karsitaan ensimmäisenä aikapulassa, ja kattavuus tulee silloin API-testeistä ja manuaalisesta tarkistuslistasta.
- **CI (GitHub Actions):** ruff, ESLint, `tsc --noEmit`, generoitujen API-tyyppien ajantasaisuus, pytest ja e2e jokaisella pushilla.
- **Manuaalinen tarkistuslista** README:hen skenaariotaulukon pohjalta. Lopuksi tarkistetaan myös julkaistu Render-versio.

## 12. Toteutusjärjestys

Toteutus etenee tiekartan (`specs/README.md`) mukaan. Aikaraami on noin 3 työpäivää **(oletus)**. Must-tason sisältö (pääpolku, P1 ja P2) valmistuu ensin, ja siitä eteenpäin kaikki on lisäarvoa.

**Karsintajärjestys aikapulassa:**
1. Playwright
2. GHCR-image
3. P5 ja P6
4. P4

Pääpolkua, P1:tä, P2:ta ja niiden testejä ei karsita.

## 13. Palautettavan kuvauksen runko (KUVAUS.md)

1. **Ongelma:** sairastumisaamu, vakiosiivoojalupaus ja yhden suunnittelijan kuorma.
2. **Tärkeimmät valinnat:**
   - ihminen päättää ja järjestelmä perustelee
   - sääntöpohjainen pisteytys
   - sopimusehtojen säännöt koodissa (30 min, peruutus)
   - sisäänpääsytapa omana tietonaan
   - tietojen minimointi (ei sairauden syytä)
   - rajapinnat viesteille ja matka-ajalle
   - SQLite ja kiinteä demopäivä
   - tietokantamallit ja API-skeemat erillään
   - frontendin tyypit generoitu API:sta.
3. **Testaus:** mitä testattiin ja miten (luvut testiajosta).
4. **Tekoälyn käyttö:** spec-ohjattu kehitys Claude Coden kanssa (`docs/sdd-tyonkulku.md`), ja miten tuotokset tarkistettiin (`docs/tekoalyloki.md`).
5. **Keskeneräistä ja jatkokehitys:** oikea reititys ja viestipalvelu, siivoojan mobiilinäkymä, kokonaisoptimointi ja integraatio omaan toiminnanohjausjärjestelmään.
6. **Oletukset**, jotka kannattaisi tarkistaa (luku 14).
7. **Käytännön huomio demolinkistä:** ensimmäinen lataus voi kestää noin minuutin (Renderin ilmaisversio), ja data palautuu alkutilaan tauon jälkeen.

## 14. Oletukset (tarkistettava)

- Sijaisten nykyistä hakutapaa ei tunneta. Demo olettaa, että työnjohtaja tekee valinnan itse.
- Avainten säilytystapaa ei tunneta. Demo tukee neljää sisäänpääsytapaa: asiakas avaa, avain toimistolla, avain vakiosiivoojalla ja koodi tai avainboksi.
- Työpäivä päättyy klo 17, ja siivous saa myöhästyä enintään 120 min. Molemmat ovat konfiguroitavia.
- Yrityksen perumasta siivouksesta ei veloiteta asiakasta.
- Asiakkailla ei ole nimettyä varasiivoojaa. "Tuttu kohde" päätellään käyntihistoriasta.
- Ilmoituskanavaa (tekstiviesti, sähköposti, puhelu) ei tunneta, joten viestit kulkevat rajapinnan kautta simuloituina.
