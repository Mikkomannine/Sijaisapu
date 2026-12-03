# Sijaisapu – kuvaus

**Demo:** https://sijaisapu.onrender.com (ei tunnuksia; ensimmäinen lataus voi kestää noin minuutin)
**Lähdekoodi ja käynnistysohje:** [README.md](README.md)

## Ratkaistu ongelma

Kello 6.45 vakiosiivooja ilmoittaa sairastuneensa. Hänellä on tänään ja huomenna useita kotisiivouksia. Ennen ensimmäistä siivousta työnjohdon pitää löytää jokaiselle keikalle sijainen, jolle aikataulu, matka ja tauko sopivat, varmistaa sisäänpääsy (avain toimistolla, avain sairastuneella tai asiakas avaa oven) ja ilmoittaa asiakkaalle ja sijaiselle. Jos sijaista ei ole, siivous pitää siirtää tai perua.

Valitsin tämän ongelman, koska se toistuu viikoittain etenkin flunssakaudella, ja koska vakiosiivooja on kotisiivouksen palvelulupaus: paras sijainen on usein se, joka on käynyt kohteessa ennenkin. Kiireessä on myös helppo unohtaa sopimusehtojen sääntöjä, kuten sen, että asiakkaalta varmistetaan oven avaus, jos siivooja on tulossa yli 30 minuuttia myöhässä.

**Demon työnkulku:** poissaolon kirjaus → vaikutuksen alaiset keikat työjonoon → sijaisehdotukset perusteluineen → vahvistus → viestit asiakkaalle ja sijaiselle → tapahtumaloki.

**Poikkeustilanteet:**
- **Sijaista ei löydy (P1):** näytetään, miksi jokainen ehdokas karsittiin, ja tarjotaan siirtoajat (ensisijaisesti vakiosiivoojalle hänen paluunsa jälkeen) tai peruutus ilman veloitusta.
- **Asiakas avaa oven ja sijainen ehtii yli 30 min myöhässä (P2):** vahvistus estetään, kunnes oven avaus on varmistettu asiakkaalta.
- **Avain on sairastuneella (P3, osittain):** avainvaroitus näkyy ja vahvistus estetään. Siivouksen voi siirtää.

## Tärkeimmät valinnat

- **Järjestelmä ehdottaa, ihminen päättää.** Sijaisen valinta on sääntöpohjainen: kovat ehdot karsivat (poissaolo, aikataulu, 30 min tauko, työaika, siirtymä, lemmikit), ja painotettu pisteytys järjestää sopivat (tuttu kohde, siirtymä, täsmällisyys, avain, kuormitus). Jokaisella pisteellä ja karsinnalla on näkyvä perustelu. Valitsin tämän tekoälyn tai optimoinnin sijaan, koska työnjohtajan pitää ymmärtää ja voida perustella valinta, ja koska logiikka on testattava ja deterministinen.
- **Sopimusehtojen säännöt ovat koodissa**, esimerkiksi oven avauksen 30 minuutin raja ja peruutus ilman veloitusta.
- **Sisäänpääsytapa on kohteen oma tieto**, koska se ratkaisee, kuka sijaisista pääsee sisään.
- **Tietojen minimointi:** poissaolosta tallennetaan vain päivämäärät, ei syytä.
- **Puhdas domain-kerros.** Valintalogiikka on puhtaita funktioita ilman tietokantaa tai HTTP:tä. Viestit ja matka-ajat kulkevat rajapintojen takana (`NotificationSender`, `TravelEstimator`), joten oikean tekstiviestipalvelun tai reitityksen voi kytkeä samaan kohtaan.
- **Tekniikka:** FastAPI, SQLAlchemy 2.0 ja SQLite; React, TypeScript, Vite ja TanStack Query. Frontendin API-tyypit generoidaan backendin OpenAPI-skeemasta, joten rajapinta ei voi ajautua epäsynkkaan.
- **Yksi palvelu:** FastAPI tarjoilee myös frontendin. Ei CORS-asetuksia, yksi Docker-image, yksi demolinkki ja käynnistys yhdellä komennolla.
- **Deterministinen esimerkkidata:** kiinteä demopäivä (ti 8.12.2026) ja kiinteällä siemenellä generoitu data. Jokaisella siivoojalla ja asiakkaalla on oma satunnaislukuvirta, jotta skenaarion säätö ei muuta muuta dataa.

Kaikki päätökset perusteluineen ja hylättyine vaihtoehtoineen: [docs/paatokset.md](docs/paatokset.md) (P-001–P-032).

## Testaus

- **Automaattiset testit:** 486 backendin testiä (`npm run check`). Yksikkötestit kattavat valintalogiikan rajatapaukset parametrisoituina (esim. 29 / 30 / 31 min), API-testit jokaisen rajapinnan virhekoodit, ja skenaariotestit ajavat Laura-skenaarion alusta loppuun.
- **Jokainen hyväksymiskriteeri on testi**, jonka nimessä on kriteerin tunnus (esim. `test_ac3_...`).
- **CI (GitHub Actions)** ajaa lintit, tyyppitarkistukset, API-tyyppien ajantasaisuuden, testit ja Docker-buildin jokaisella pushilla.
- **Käyttöliittymä** tarkistettiin käsin designien tarkistuslistoilla. Selaintestiä (Playwright) ei ehditty tehdä.

## Tekoälyn käyttö

Kehitin demon Claude Coden kanssa spec-ohjatusti ([docs/sdd-tyonkulku.md](docs/sdd-tyonkulku.md)). Jokainen ominaisuus kulki vaiheiden spec → design → tehtävät → toteutus → katselmointi läpi, ja hyväksyin jokaisen vaiheen itse. Tekoälyn tuotoksia valvottiin näin:
- **Hook** estää Claudea hyväksymästä dokumentteja ja muokkaamasta hyväksyttyjä specejä. Kun toteutus paljasti ongelman, Claude kirjasi muutosehdotuksen, ja minä päätin siitä. Muutosehdotuksia tuli 18 (`specs/*/muutokset.md`).
- **Testit ensin:** jokaisen tehtävän testit kirjoitettiin ennen toteutusta, ja niiden piti epäonnistua oikeasta syystä.
- **Riippumaton katselmointi:** erillinen katselmoija-agentti vertasi toteutusta speciin omassa kontekstissaan.
- **Esimerkkejä löydöksistä:** katselmointi huomasi, että POST olemattomaan API-polkuun palautti 405:n eikä 404:ää. Specin 005 suunnittelussa huomattiin, että yhden skenaariosäädön lisääminen arpoi koko esimerkkidatan uudelleen ja rikkoi testejä. Juurisyy korjattiin satunnaisvirroilla, jolloin yksi säätö muutti 135 asiakkaan sijaan kahta.
- **Loki:** jokainen tehtävä ja sen varmistus on kirjattu: [docs/tekoalyloki.md](docs/tekoalyloki.md).

## Keskeneräistä ja jatkokehitys

- **Avainpoikkeuksen vaihtoehdot (P3):** "pyydä asiakasta avaamaan ovi tällä kertaa" puuttuu. Nyt vahvistus estetään ja siivouksen voi siirtää.
- **Rinnakkaiset muutokset (P4):** keikalla on versionumero, mutta vanhentuneen vahvistuksen 409-tarkistusta ei ole tehty.
- **Monipäiväinen poissaolo ja sijaisen perääntyminen (P5, P6).**
- **Selaintesti** pääpolulle.
- **Oikeat integraatiot:** tekstiviesti- tai sähköpostipalvelu ja reitityspalvelu nykyisten demototeutusten tilalle, ja liitos yrityksen omaan toiminnanohjausjärjestelmään.
- **Siivoojan oma mobiilinäkymä** ja kirjautuminen rooleineen.

## Oletukset

Demo perustuu Kotovan julkisiin tietoihin (vakiosiivoojamalli, 30 minuutin tauko kohteiden välissä, sopimusehtojen oven avaus- ja peruutussäännöt). Seuraavat asiat ovat oletuksia, jotka tarkistaisin ensimmäisenä:
- miten sijaiset haetaan nykyisin ja millä kanavalla asiakkaille ilmoitetaan muutoksista
- missä avaimia säilytetään (toimistolla vai vakiosiivoojan mukana)
- työpäivän pituus (oletus klo 17) ja kuinka paljon siivous saa myöhästyä (oletus enintään 120 min)
- että yrityksen perumasta siivouksesta ei veloiteta asiakasta.

Kaikki demon tiedot ovat keksittyjä.
