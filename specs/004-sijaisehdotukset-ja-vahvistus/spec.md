---
id: 004
nimi: Sijaisehdotukset ja vahvistus, viestit, tapahtumaloki, oven avauksen varmistus (P2)
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
suunnitelman_luvut: [3, 4, 7, 8]
---

# 004 – Sijaisehdotukset ja vahvistus, viestit, tapahtumaloki, oven avauksen varmistus (P2)

## Ongelma ja tavoite
Kun poissaolon keikat ovat työjonossa (spec 003), työnjohtajan pitää löytää jokaiselle keikalle sijainen, varmistaa sopimusehtojen mukaiset asiat ja ilmoittaa asiakkaalle ja sijaiselle. Käsin tämä tarkoittaa siivoojien päivien läpikäyntiä, 30 minuutin oven avaussäännön muistamista kiireessä ja viestien kirjoittamista tyhjästä.

Tämä spec kattaa pääpolun vaiheet 4–8 (suunnitelman luku 3):
4. **Sijaisehdotukset:** jonosta avataan keikka, ja paneeli näyttää parhaat sijaiset pisteineen ja perusteluineen sekä karsitut syineen. Ehdotukset tulevat specin 002 logiikasta.
5. **Vahvistus:** työnjohtaja valitsee sijaisen. Palvelin tarkistaa aikataulun uudelleen, ja keikka siirtyy sijaiselle.
6. **Viestit:** järjestelmä tekee viestiluonnokset asiakkaalle ja sijaiselle, ja "Lähetä" vie ne viestilokiin.
7. **Seuraava keikka:** ehdotukset lasketaan uudelleen, koska edellinen valinta muutti sijaisen päivää.
8. **Tapahtumaloki:** kaikki toimenpiteet kirjataan (kuka, mitä, milloin).

Lisäksi tässä toteutetaan poikkeus P2: kun asiakas avaa oven ja sijainen ehtii yli 30 min myöhässä, vahvistus vaatii kuittauksen siitä, että oven avaus on varmistettu asiakkaalta (sopimusehdot, kohta 3).

**Tavoite on saavutettu, kun:**
- työnjohtaja vahvistaa Lauttasaaren keikalle Sari T.:n ja Leppävaaran keikalle parhaan ehdokkaan oven avauksen kuittauksella, lähettää viestit ja näkee ne viestilokissa
- vahvistus ilman vaadittua kuittausta estetään sekä käyttöliittymässä että rajapinnassa (`422 DOOR_CONFIRMATION_REQUIRED`)
- tapahtumalokista näkee jokaisen toimenpiteen ajan, tekijän ja sisällön.

## Käyttäjä ja tilanne
- **Työnjohtaja tai työvuorosuunnittelija** tietokoneen selaimessa (suunnitelman luku 2). Poissaolo on kirjattu, ja keikat ovat työjonossa. Hän käy keikat läpi kiireellisimmästä alkaen, ja ensimmäinen siivous alkaa noin kahden tunnin päästä. Hän tuntee siivoojat ja asiakkaat, mutta ei muista jokaisen päivän aikataulua tai sopimusehtojen yksityiskohtia.
- **Arvioija** kokeilee skenaarion "Laura K. sairastuu": pääpolun Lauttasaaren keikalla ja P2:n Leppävaaran keikalla. Keravan (P3) ja Nurmijärven (P1) keikoilla hän näkee tässä vaiheessa syyn, miksi vahvistus ei onnistu. Ratkaisut tulevat speceissä 005 ja 006.

## Rajaus
**Mukana:**
- Rajapinta `GET /api/jobs/{id}/candidates`: specin 002 ehdokaslaskennan tulos (suunnitelman luku 7).
- Rajapinta `POST /api/jobs/{id}/assign`: vahvistus, aikataulun uudelleentarkistus, oven avauksen kuittauksen valvonta (P2) ja vahvistuksen esto, kun avain ei ole saatavilla (P3, ks. säännöt).
- Keikan alkamisajan siirto sijaisen arvioituun alkuun vahvistuksessa.
- Viestiluonnokset asiakkaalle ja sijaiselle vahvistuksen jälkeen. Lisäksi P2:ssa kysymysluonnos asiakkaalle ennen vahvistusta.
- Viestien lähetys `NotificationSender`-rajapinnan kautta ja sen demototeutus `DemoOutbox`, joka tallentaa viestit viestilokiin (suunnitelman luku 7).
- Rajapinnat `GET /api/notifications` ja `GET /api/events` (suunnitelman luku 7).
- Tapahtumaloki: vahvistus, viestien lähetys, poissaolon kirjaus (spec 003) ja demon nollaus (spec 001).
- Käyttöliittymä: keikan avaus työjonosta, sijaispaneeli (suunnitelman luku 8 kohta 4: ehdokkaat, karsitut, oven avauksen kuittaus, avainvaroitus ja *Vahvista*), viestiluonnokset ja *Lähetä* sekä viesti- ja tapahtumaloki (luku 8 kohta 5).

**Ei mukana** (ja mihin specin se kuuluu, jos tiedossa):
- Siirtoehdotukset, siirto ja peruutus sekä paneelin painikkeet *Siirrä* ja *Peru* (P1) → 005. Tässä specissä P1:stä näkyy vain tyhjä ehdotuslista ja karsintasyyt.
- P3:n vaihtoehdot ("pyydä asiakasta avaamaan ovi tällä kertaa" tai siirto) → 006. Tässä specissä avainvaroitus näkyy, ja vahvistus estetään.
- Versionumeron tarkistus (`expected_version`) ja versioristiriidan `409` (P4) → 007. Tässä specissä versionumero kasvaa vahvistuksessa, ja aikataulun uudelleentarkistus hylkää ehdokkaan, joka ei enää sovi.
- Sijaisuuden peruminen, kun sijainen perääntyy (P6) → 009.
- Siirron, peruutuksen ja perääntymisen kirjaaminen tapahtumalokiin. Ne kirjataan omissa speceissään (005, 009) samalla tapahtumamallilla (kehittäjän päätös 2026-12-02).
- Viestiluonnosten muokkaus (kehittäjän päätös 2026-12-02).
- Oikea tekstiviesti- tai sähköpostilähetys (suunnitelman luku 2).
- Viesti poissa olevalle vakiosiivoojalle. **(oletus)**
- Lisäpalvelut sijaisen viestissä. Datamallissa ei ole lisäpalveluja (suunnitelman luku 6). **(oletus)**
- Keikan avaaminen päivänäkymän aikajanalta. Paneeli avataan työjonosta (suunnitelman luku 3 kohta 4). **(oletus)**
- Lokien suodatus, haku ja sivutus.
- Playwright-testi → 008.

## Hyväksymiskriteerit
AC-1–AC-24 testataan pytestillä ja TestClientillä muistinvaraista SQLite-kantaa ja specin 001 esimerkkidataa vasten. Viestien muodostus testataan myös yksikkötesteinä ilman tietokantaa. AC-25–AC-30 ovat käyttöliittymän kriteereitä. Ne tarkistetaan käsin, koska frontendille ei ole yksikkötestejä (spec 000), ja tsc tarkistaa, että kutsut käyttävät generoituja tyyppejä.

Skenaariokriteereissä Laura K.:n poissaolo ti 8.12.–ke 9.12. on kirjattu rajapinnan kautta, ellei kriteeri toisin sano.

**Ehdotukset (`GET /api/jobs/{id}/candidates`)**
- **AC-1:** Kun keikan ehdokkaat haetaan, niin vastauksessa on keikan perustiedot (tunniste, asiakas, kunta ja alue, päivä, alkuaika, kesto, sisäänpääsytapa, tila ja versio) sekä specin 002 tulos: sopivat ehdokkaat järjestyksessä ja karsitut. Jokaisesta sopivasta ehdokkaasta on nimi, kokonaispisteet, jokaisen tekijän pisteet, maksimi ja perustelu, arvioitu alkamisaika, myöhästyminen, siirtymä sekä merkinnät "oven avauksen varmistus tarvitaan" ja "avain ei saatavilla". Jokaisesta karsitusta on nimi ja kaikki karsintasyyt. Järjestys, pisteet, perustelut ja syyt ovat samat kuin specin 002 palvelufunktion tulos samoilla tiedoilla. Haku ei muuta tietokantaa. **(oletus: keikan perustiedot vastauksessa)**
- **AC-2:** Kun keikkaa ei ole, niin vastaus on 404 ja koodi `JOB_NOT_FOUND`. Olemassa olevan keikan ehdokkaat lasketaan keikan tilasta riippumatta. **(oletus)**
- **AC-3 (skenaario):** Kun Lauttasaaren keikan (ti 9.00) ehdokkaat haetaan rajapinnan kautta, niin paras ehdokas on Sari T., hänen perusteluissaan on "Käynyt kohteessa 3 kertaa", ja hän alkaa ajallaan (spec 002 AC-24).

**Vahvistus (`POST /api/jobs/{id}/assign`)**
- **AC-4:** Kun tilassa `NEEDS_ACTION` olevalle keikalle vahvistetaan sopiva ehdokas, niin keikan tekijäksi tulee sijainen, alkuperäinen tekijä ei muutu, tilaksi tulee `REASSIGNED`, ja versionumero kasvaa yhdellä. Vastaus palauttaa päivitetyn keikan. Keikka poistuu työjonosta ja näkyy päivänäkymässä sijaisen rivillä.
- **AC-5:** Kun vahvistetun ehdokkaan arvioitu alkamisaika on myöhemmin kuin keikan suunniteltu alku, niin keikan alkamisaika muuttuu arvioituun alkuun, ja kesto pysyy samana. Kun myöhästyminen on 0 min, alkamisaika ei muutu. Alkuperäinen alkamisaika tallentuu vahvistuksen tapahtumaan. (kehittäjän päätös 2026-12-02)
- **AC-6:** Kun vahvistus tehdään, niin palvelin laskee ehdokkaat uudelleen vahvistushetken tiedoilla. Jos valittu siivooja on karsittu (esim. hän on ehtinyt saada toisen keikan tai on poissa), niin vahvistus hylätään (409, `CANDIDATE_NOT_AVAILABLE`), ja suomenkielinen virheviesti kertoo karsintasyyt. **(oletus: koodi ja statuskoodi P-024:n mukaan)**
- **AC-7:** Kun valittua siivoojaa ei ole, niin vahvistus hylätään (422, `CLEANER_NOT_FOUND`). Kun valittu siivooja ei ole aktiivinen, niin vahvistus hylätään (422, `CLEANER_INACTIVE`). Koodit ovat samat kuin specissä 003 (kehittäjän päätös 2026-12-02, M-2). Kun valittu siivooja on keikan nykyinen tekijä, niin vahvistus hylätään (422, `CLEANER_ALREADY_ASSIGNED`). **(oletus: viimeisen tapauksen koodi)**
- **AC-8:** Kun keikka ei ole tilassa `NEEDS_ACTION` (esim. se on jo vahvistettu), niin vahvistus hylätään (409, `JOB_NOT_ACTIONABLE`). Kun keikkaa ei ole, niin vastaus on 404 (`JOB_NOT_FOUND`). **(oletus: koodit)**
- **AC-9 (P2):** Kun valitulla ehdokkaalla on merkintä "oven avauksen varmistus tarvitaan" eikä pyynnössä ole kuittausta (kuittaus puuttuu tai on epätosi), niin vahvistus hylätään (422, `DOOR_CONFIRMATION_REQUIRED`), ja suomenkielinen virheviesti kertoo myöhästymisen ja 30 minuutin rajan (suunnitelman luku 4 P2). Rajatapaukset 29, 30 ja 31 min on testattu specissä 002 (AC-22). Tässä testataan skenaarion Leppävaaran keikalla ja keikalla, jolla myöhästyminen on 0 min.
- **AC-10 (P2):** Kun kuittaus annetaan ja sitä tarvitaan, niin vahvistus onnistuu, keikan oven avauksen varmistusaika (`door_confirmed_at`) on vahvistushetki, ja vahvistuksen tapahtumassa on tieto kuittauksesta ja kuittausaika (kehittäjän päätös 2026-12-02). Kun kuittaus annetaan mutta sitä ei tarvita, niin vahvistus onnistuu, eikä varmistusaikaa tallenneta. **(oletus)**
- **AC-11 (P3):** Kun valitulla ehdokkaalla on merkintä "avain ei saatavilla", niin vahvistus hylätään (422, `KEY_NOT_AVAILABLE`), ja virheviesti kertoo, että avain on toisella siivoojalla. (kehittäjän päätös 2026-12-02: esto, kunnes spec 006 lisää vaihtoehdot)
- **AC-12:** Kun vahvistus hylätään millä tahansa syyllä (AC-6–AC-11), niin tietokanta ei muutu: keikka, viestit ja tapahtumaloki pysyvät ennallaan.
- **AC-13:** Kun keikka on vahvistettu sijaiselle, niin saman päivän muiden keikkojen ehdotukset käsittelevät vahvistettua keikkaa sijaisen keikkana sen uudessa alkamisajassa. Esimerkki: kun Sari T. on vahvistettu Lauttasaaren keikalle, niin hänen kuormituksensa muissa ehdotuksissa kasvaa keikan kestolla, ja aikatauluehdot tarkistetaan tätä keikkaa vasten (suunnitelman luku 3 kohta 7).
- **AC-14 (skenaario, P2):** Kun Sari T. on vahvistettu Lauttasaaren keikalle ja Leppävaaran keikan (ti 12.30) ehdokkaat haetaan, niin paras ehdokas alkaa klo 13.15 (+45 min), ja hänellä on merkintä "oven avauksen varmistus tarvitaan" (spec 002 AC-25). Vahvistus ilman kuittausta palauttaa `422 DOOR_CONFIRMATION_REQUIRED`. Kuittauksella vahvistus onnistuu, ja keikan alkamisaika on 13.15.
- **AC-15 (skenaario, P3):** Kun Keravan keikalle (ke 9.00) vahvistetaan mikä tahansa sopiva ehdokas, niin vastaus on `422 KEY_NOT_AVAILABLE`, ja keikka pysyy työjonossa.

**Viestit**
- **AC-16:** Kun keikka on vahvistettu, niin sille on saatavilla kaksi viestiluonnosta:
  - **asiakkaalle:** sijaisen nimi, päivä ja alkamisaika. Jos alkamisaika muuttui vahvistuksessa, viesti kertoo sekä alkuperäisen että uuden ajan.
  - **sijaiselle:** asiakkaan nimi, osoite (katuosoite, postinumero ja kunta), päivä, alkamisaika ja kesto, sisäänpääsytapa suomeksi (avaimen noudossa maininta noudosta toimistolta), lemmikit (jos on), maininta hälytysjärjestelmästä (jos on) ja kohteen ohjeet (jos on).

  Luonnokset ovat suomeksi, ja ne muodostetaan keikan ja asiakkaan nykyisistä tiedoista. Luonnoksia ei voi muokata (kehittäjän päätös 2026-12-02). Luonnosten haku ei muuta tietokantaa. **(oletus: tarkka sisältö)**
- **AC-17:** Kun keikka ei ole tilassa `REASSIGNED`, `RESCHEDULED` tai `CANCELLED_COMPANY`, niin viestiluonnoksia ei ole, ja haku tai lähetys hylätään (409, `JOB_HAS_NO_MESSAGES`). **(oletus)** (koodi ja tilat: kehittäjän päätös 2026-12-03, spec 005 M-2)
- **AC-18:** Kun vahvistetun keikan viestit lähetetään, niin molemmat viestit kulkevat `NotificationSender`-rajapinnan kautta. Demototeutus `DemoOutbox` tallentaa jokaisen viestilokiin: keikka, vastaanottajan tyyppi (asiakas tai siivooja), vastaanottaja, kanava, viestin teksti ja aika. Viestin teksti on sama kuin luonnoksessa. Testissä rajapinnan voi korvata toteutuksella, joka kerää viestit muistiin. (suunnitelman luku 7)
- **AC-19:** Kun keikan viestit on jo lähetetty, niin uusi lähetys hylätään (409, `MESSAGES_ALREADY_SENT`), eikä viestilokiin tule uusia rivejä. **(oletus)**
- **AC-20 (P2):** Kun ehdokkaalla on merkintä "oven avauksen varmistus tarvitaan", niin hänelle on saatavilla kysymysluonnos asiakkaalle: sijaisen nimi, arvioitu alkamisaika ja kysymys, voiko asiakas avata oven silloin. Kysymyksen voi lähettää viestilokiin `NotificationSender`-rajapinnan kautta ennen vahvistusta. Kuittaus (AC-10) ei edellytä, että kysymys on lähetetty, koska työnjohtaja voi myös soittaa asiakkaalle. (suunnitelman luku 4 P2. Lähetys viestilokiin ja kuittauksen riippumattomuus lähetyksestä: **(oletus)**)

**Lokit**
- **AC-21:** Kun viestiloki haetaan (`GET /api/notifications`), niin vastauksessa ovat kaikki lähetetyt viestit uusimmasta vanhimpaan. Jokaisesta viestistä on aika, keikka (asiakas, päivä ja alkamisaika), vastaanottajan tyyppi ja nimi, kanava ja teksti. Kun viestejä ei ole, niin vastaus on tyhjä lista. **(oletus: järjestys)**
- **AC-22:** Kun jokin seuraavista toimenpiteistä onnistuu, niin tapahtumalokiin tallentuu yksi tapahtuma samassa transaktiossa kuin toimenpide. Tapahtumassa on aika, tekijä, toiminto, keikka (jos toimenpide koskee keikkaa) ja lisätiedot:
  - **vahvistus:** sijainen, alkuperäinen tekijä, alkuperäinen ja uusi alkamisaika sekä oven avauksen kuittaus ja kuittausaika (jos annettu)
  - **viestien lähetys** (myös P2-kysymys): vastaanottajat
  - **poissaolon kirjaus** (spec 003): siivooja, alku- ja loppupäivä sekä keikkojen määrä. Syytä ei ole (P-009).
  - **demon nollaus** (spec 001). Nollauksen jälkeen viestiloki on tyhjä, ja tapahtumalokissa on vain nollaustapahtuma.

  Jos toimenpide hylätään tai epäonnistuu, niin tapahtumaa ei tallennu. (kehittäjän päätös 2026-12-02: kirjattavat toiminnot)
- **AC-23:** Kun tapahtumaloki haetaan (`GET /api/events`), niin vastauksessa ovat kaikki tapahtumat uusimmasta vanhimpaan. Jokaisesta on aika, tekijä, koneluettava toiminto, suomenkielinen kuvaus (esim. "Sari T. vahvistettu sijaiseksi: Lauttasaari ti 8.12. klo 9.00"), keikan tunniste ja asiakas (jos on) sekä lisätiedot. Kun sovellus on käynnistynyt, niin loki on tyhjä (spec 001 AC-1). **(oletus: järjestys ja kuvauksen muoto)**
- **AC-24 (skenaario, pääpolku):** Kun alkutilan demossa kirjataan Laura K.:n poissaolo, vahvistetaan Sari T. Lauttasaaren keikalle, lähetetään sen viestit, vahvistetaan Leppävaaran keikalle paras ehdokas kuittauksella ja lähetetään sen viestit, niin:
  - työjonossa ovat jäljellä Keravan ja Nurmijärven keikat
  - viestilokissa on neljä viestiä
  - tapahtumalokissa on viisi tapahtumaa: poissaolo, vahvistus, lähetys, vahvistus ja lähetys (uusin ensin)
  - Leppävaaran keikka on päivänäkymässä sijaisen rivillä klo 13.15.

**Käyttöliittymä** *(käsin)*
- **AC-25:** Kun työjonon keikkakorttia painetaan, niin sijaispaneeli avautuu ja näyttää keikan perustiedot ja kolme parasta ehdokasta. Jokaisesta näkyvät kokonaispisteet palkkina, tekijöiden perustelut, arvioitu alkamisaika ja mahdolliset merkinnät. Jos sopivia on enemmän, niin kohdasta "Näytä kaikki sopivat (n)" näkee loput. Kohdasta "Näytä karsitut (n)" näkee jokaisen karsitun syyt. Ehdotukset haetaan uudelleen aina, kun paneeli avataan. (suunnitelman luvut 3 ja 8. Loput sopivat: **(oletus)**)
- **AC-26 (P1):** Kun sopivia ehdokkaita ei ole, niin paneeli näyttää tekstin "Sopivaa sijaista ei löytynyt", ja karsitut näkyvät suoraan syineen. Siirto ja peruutus tulevat specissä 005. **(oletus: teksti)**
- **AC-27 (P2):** Kun valitulla ehdokkaalla on merkintä "oven avauksen varmistus tarvitaan", niin paneeli näyttää myöhästymisen, kysymysluonnoksen asiakkaalle, painikkeen "Lähetä kysymys" ja valintaruudun "Oven avaus varmistettu asiakkaalta". *Vahvista* on poissa käytöstä, kunnes ruutu on valittu. Jos palvelin silti palauttaa `422 DOOR_CONFIRMATION_REQUIRED`, niin virheviesti näkyy paneelissa.
- **AC-28 (P3):** Kun ehdokkaalla on merkintä "avain ei saatavilla", niin ehdokkaan kohdalla näkyy avainvaroitus, ja *Vahvista* on poissa käytöstä. Varoitus kertoo, että avain on poissa olevalla siivoojalla.
- **AC-29:** Kun sijainen vahvistetaan, niin käyttäjä saa ilmoituksen (esim. "Sari T. vahvistettu sijaiseksi."), ja työjono, laskuri ja päivänäkymä päivittyvät ilman sivun uudelleenlatausta. Paneeli näyttää viestiluonnokset ja painikkeen *Lähetä*. Lähetyksen jälkeen käyttäjä saa ilmoituksen, ja viestiloki päivittyy. *Vahvista* ja *Lähetä* ovat poissa käytöstä pyynnön ajan. Jos vahvistus hylätään (esim. `CANDIDATE_NOT_AVAILABLE`), niin virheviesti näkyy paneelissa, ja ehdotukset haetaan uudelleen.
- **AC-30:** Kun käyttäjä avaa viestilokin tai tapahtumalokin, niin näkymä näyttää rivit uusimmasta vanhimpaan, ja ne päivittyvät toimenpiteiden jälkeen ilman sivun uudelleenlatausta. Tyhjässä lokissa näkyy teksti, esim. "Ei lähetettyjä viestejä". **(oletus: näkymien sijainti päätetään designissa)**

## Poikkeustilanteet
Suunnitelman poikkeuksista tähän speciin kuuluu P2 kokonaan. Lisäksi P1:stä, P3:sta ja P4:stä on tässä osa (ks. taulukko ja rajaus). P5 ja P6 eivät kuulu tähän speciin.

| Tunnus | Tilanne | Odotettu käytös | Liittyvät AC:t |
|---|---|---|---|
| P1 (osittain) | Sopivaa sijaista ei ole | Ehdotuslista on tyhjä, ja karsitut näkyvät syineen. Siirto ja peruutus → 005. | AC-1, AC-26 |
| P2 | Asiakas avaa oven, ja sijainen ehtii yli 30 min myöhässä | Vahvistus vaatii kuittauksen. Ilman sitä rajapinta palauttaa `422 DOOR_CONFIRMATION_REQUIRED`. Asiakkaalle tehdään kysymysluonnos. | AC-9, AC-10, AC-14, AC-20, AC-27 |
| P3 (osittain) | Avain on poissa olevalla siivoojalla | Avainvaroitus näkyy, ja vahvistus estetään (`422 KEY_NOT_AVAILABLE`). Vaihtoehdot → 006. | AC-11, AC-15, AC-28 |
| P4 (osittain) | Valittu sijainen ei enää sovi (esim. hän sai toisen keikan) | Uudelleentarkistus hylkää vahvistuksen (`409 CANDIDATE_NOT_AVAILABLE`), ja ehdotukset haetaan uudelleen. Versionumeron tarkistus → 007. | AC-6, AC-29 |
| E1 | Keikkaa ei ole | 404 `JOB_NOT_FOUND` | AC-2, AC-8 |
| E2 | Keikka on jo vahvistettu tai muussa tilassa kuin `NEEDS_ACTION` | Vahvistus hylätään (`409 JOB_NOT_ACTIONABLE`). | AC-8 |
| E3 | Tuntematon, ei-aktiivinen tai keikan nykyinen siivooja | Vahvistus hylätään (422 `CLEANER_NOT_FOUND`, `CLEANER_INACTIVE` tai `CLEANER_ALREADY_ASSIGNED`). | AC-7 |
| E4 | Käyttäjä vahvistaa kahdesti nopeasti (tuplaklikkaus) | Painike on poissa käytöstä pyynnön ajan. Rajapinta hylkää toisen vahvistuksen (E2). | AC-8, AC-29 |
| E5 | Viestit lähetetään kahdesti | Toinen lähetys hylätään (`409 MESSAGES_ALREADY_SENT`). | AC-19 |
| E6 | Vahvistus tai lähetys hylätään tai epäonnistuu | Tietokanta ei muutu, eikä lokiin tule tapahtumaa. Virheviesti näkyy paneelissa. | AC-12, AC-22, AC-29 |

## Säännöt ja oletukset
- Järjestelmä ehdottaa ja perustelee, ihminen päättää (lähde: P-006, suunnitelman luku 1).
- Ehdotukset, karsinta ja merkinnät tulevat specin 002 palvelufunktiosta (`evaluate_job_candidates`). Rajapinta ei laske niitä itse (lähde: P-021).
- Vahvistus on mahdollinen vain tilassa `NEEDS_ACTION` olevalle keikalle. **(oletus)**
- Vahvistuksessa keikan tekijäksi tulee sijainen, tilaksi `REASSIGNED`, ja versionumero kasvaa yhdellä. Alkuperäinen tekijä ei muutu (lähde: suunnitelman luvut 3 ja 6, spec 003 AC-4).
- Palvelin tarkistaa aikataulun uudelleen vahvistuksessa (lähde: suunnitelman luku 3 kohta 5).
- Jos sijainen ehtii vasta suunniteltua alkua myöhemmin, keikan alkamisaika siirtyy sijaisen arvioituun alkuun (lähde: kehittäjän päätös 2026-12-02).
- Oven avauksen kuittaus tarvitaan, kun asiakas avaa oven ja myöhästyminen on yli 30 min. Ilman kuittausta rajapinta palauttaa `422 DOOR_CONFIRMATION_REQUIRED` (lähde: suunnitelman luku 4 P2, sopimusehtojen kohta 3).
- Kuittaus tallennetaan keikalle (`door_confirmed_at`) ja vahvistuksen tapahtuman tietoihin, ei omaksi tapahtumakseen (lähde: kehittäjän päätös 2026-12-02).
- Ehdokasta, jolla on merkintä "avain ei saatavilla", ei voi vahvistaa (`422 KEY_NOT_AVAILABLE`), kunnes spec 006 lisää vaihtoehdon "asiakas avaa tällä kertaa" (lähde: kehittäjän päätös 2026-12-02).
- Virheet ovat muotoa `{code, detail}`. Säännön rikkominen palauttaa 422:n ja ristiriita nykyisen tilan kanssa 409:n (lähde: P-024). Koodien nimet ovat **(oletus)**, paitsi `DOOR_CONFIRMATION_REQUIRED` (lähde: suunnitelman luku 4) ja `KEY_NOT_AVAILABLE` (lähde: kehittäjän päätös 2026-12-02).
- Viestiluonnokset tehdään vahvistuksen jälkeen, ja erillinen *Lähetä* vie ne viestilokiin. Luonnoksia ei voi muokata, ja keikan voi jättää myös ilman lähetystä (lähde: kehittäjän päätös 2026-12-02).
- Viestit kulkevat `NotificationSender`-rajapinnan kautta. Demossa toteutus on `DemoOutbox`, joka tallentaa viestit tietokantaan. Oikeita viestejä ei lähetetä (lähde: suunnitelman luku 7, CLAUDE.md).
- Viestilokin kanavaksi tallennetaan kiinteä arvo, joka kertoo simuloidusta lähetyksestä (esim. "Demo"). **(oletus)**
- Saman keikan viestit lähetetään kerran. **(oletus)** Spec 009 (sijaisen perääntyminen) voi tarkentaa tätä, kun keikka vahvistetaan uudelle sijaiselle.
- Viestien sisältö tulee suunnitelmasta: asiakkaalle sijaisen nimi, aika ja mahdollinen muutos, sijaiselle osoite, sisäänpääsy, lemmikit ja hälytysohje (lähde: suunnitelman luku 3 kohta 6). Hälytysohjeena käytetään asiakkaan hälytystietoa ja ohjeita, koska erillistä hälytysohjetta ei ole datamallissa. Lisäpalvelut jäävät pois, koska niitä ei ole datamallissa. **(oletus)**
- Tapahtumalokin tekijä on kiinteä arvo "Työnjohtaja", koska kirjautumista ei ole (lähde: P-008, spec 003). Ajat tallennetaan UTC-aikana kuten poissaolon kirjausaika (spec 003 design).
- Tapahtumaloki kirjaa vahvistuksen, viestien lähetyksen, poissaolon kirjauksen ja demon nollauksen. Siirto, peruutus ja perääntyminen kirjataan speceissä 005 ja 009 samalla tapahtumamallilla (lähde: kehittäjän päätös 2026-12-02).
- Toimenpide ja sen tapahtuma tallentuvat samassa transaktiossa. **(oletus)**
- Käynnistyksessä tapahtumaloki on tyhjä, eikä käynnistystä kirjata (lähde: spec 001 AC-1). Nollaus kirjataan, ja nollauksen jälkeen lokissa on vain nollaustapahtuma. Specin 001 AC-10 päivitetään vastaavasti (lähde: spec 001, kehittäjän päätös 2026-12-02, M-1).
- Poissaolon syytä ei kirjata tapahtumalokiin eikä viesteihin (lähde: P-009).
- Kellonaikaa ei simuloida: kaikki demopäivän keikat ovat vielä edessä (lähde: spec 001).
- Sijaispaneeli avataan työjonosta (lähde: suunnitelman luku 3 kohta 4). Paneeli näyttää kolme parasta ehdokasta (lähde: suunnitelman luku 3 kohta 4). Muut sopivat näkyvät erikseen avattavina. **(oletus)**
- Käyttöliittymän tekstit ovat suomeksi (lähde: CLAUDE.md).

## Avoimet kysymykset
- **Virhekoodit (AC-6–AC-8, AC-17, AC-19):** sopivatko nimet `CANDIDATE_NOT_AVAILABLE`, `CLEANER_ALREADY_ASSIGNED`, `JOB_NOT_ACTIONABLE`, `JOB_NOT_FOUND`, `JOB_NOT_REASSIGNED` ja `MESSAGES_ALREADY_SENT` sekä jako 409 / 422 P-024:n mukaan?
- **P2:n kysymysviesti (AC-20):** lähetetäänkö kysymys viestilokiin samalla tavalla kuin vahvistuksen viestit, vai riittääkö pelkkä luonnos näytöllä? Saako kuittauksen antaa ilman, että kysymys on lähetetty?
- **Kuittaus, jota ei tarvita (AC-10):** jätetäänkö se huomiotta (ei varmistusaikaa), vai hylätäänkö pyyntö?
- **Viestien sisältö (AC-16):** puuttuuko viesteistä jotain olennaista? Jätetäänkö lisäpalvelut pois, koska datamallissa niitä ei ole?
- **Viestien lähetys kerran (AC-19):** riittääkö sääntö "keikan viestit lähetetään kerran" tähän speciin?
- **Muut sopivat ehdokkaat (AC-25):** näytetäänkö kolmen parhaan jälkeen myös muut sopivat ("Näytä kaikki sopivat (n)"), vai vain kolme parasta?
- **Ehdotukset muille kuin `NEEDS_ACTION`-keikoille (AC-2):** lasketaanko ehdokkaat kaikille keikoille (yksinkertaisin), vai hylätäänkö haku muilla tiloilla?
