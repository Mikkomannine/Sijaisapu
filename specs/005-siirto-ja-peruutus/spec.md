---
id: 005
nimi: Siirto ja peruutus, kun sijaista ei ole (P1)
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
suunnitelman_luvut: [4, 7]
---

# 005 – Siirto ja peruutus, kun sijaista ei ole (P1)

## Ongelma ja tavoite
Kaikille keikoille ei löydy sijaista. Kaikilla voi olla täyttä, matka voi olla liian pitkä tai työaika ylittyisi (suunnitelman luku 4, P1). Silloin työnjohtajan pitää sopia asiakkaan kanssa uusi aika tai perua siivous. Käsin tämä tarkoittaa vakiosiivoojan kalenterin selaamista paluun jälkeen, sopivan välin etsimistä ja asiakkaan viestin kirjoittamista tyhjästä. Peruutuksessa on lisäksi muistettava, ettei yrityksen syystä perutusta siivouksesta veloiteta. **(oletus)**

Tämä spec täydentää specin 004 sijaispaneelin painikkeilla *Siirrä* ja *Peru* (suunnitelman luku 8 kohta 4) sekä rajapinnoilla `GET /api/jobs/{id}/reschedule-options`, `POST /api/jobs/{id}/reschedule` ja `POST /api/jobs/{id}/cancel` (suunnitelman luku 7).

**Tavoite on saavutettu, kun:**
- työnjohtaja avaa Nurmijärven keikan (ke 13.00), näkee, ettei sopivaa sijaista ole, ja saa kolme siirtoaikaa, joista ensimmäinen on Laura K.:n paluupäivänä to 10.12.
- hän siirtää tai peruu keikan, lähettää asiakkaalle viestin ja näkee toimenpiteen viesti- ja tapahtumalokissa
- siirretty keikka näkyy päivänäkymässä uutena päivänä ja aikana, ja peruttu keikka näkyy alkuperäisenä päivänä perutuksi merkittynä.

## Käyttäjä ja tilanne
- **Työnjohtaja tai työvuorosuunnittelija** tietokoneen selaimessa (suunnitelman luku 2). Poissaolo on kirjattu, ja keikka on työjonossa. Sijaispaneelissa näkyy "Sopivaa sijaista ei löytynyt" ja karsitut syineen (spec 004 AC-26). Hän tietää, että vakiosiivooja palaa arviolta loppupäivän jälkeen. Hän ei muista vakiosiivoojan tulevien päivien aikataulua eikä peruutusehtoja.
- **Arvioija** kokeilee skenaarion "Laura K. sairastuu" P1-keikkaa (Nurmijärvi ke 13.00) README:n ohjeella.

## Rajaus
**Mukana:**
- Siirtoehdotusten laskenta puhtaana domain-funktiona (suunnitelman luku 5: logiikka ilman tietokantaa tai HTTP:tä) ja rajapinta `GET /api/jobs/{id}/reschedule-options` (3 siirtoehdotusta, suunnitelman luku 7).
- Siirto `POST /api/jobs/{id}/reschedule`: ehdotuksen uudelleentarkistus, keikan uusi päivä, aika ja tekijä sekä tila `RESCHEDULED`.
- Peruutus `POST /api/jobs/{id}/cancel`: tila `CANCELLED_COMPANY`, ei veloitusta. **(oletus)**
- Viestiluonnokset ja lähetys siirron ja peruutuksen jälkeen samalla mallilla kuin specissä 004: ensin luonnokset ja sitten erillinen *Lähetä*.
- Siirron ja peruutuksen kirjaus tapahtumalokiin specin 004 tapahtumamallilla (P-026).
- Sijaispaneelin painikkeet *Siirrä* ja *Peru* kaikille työjonon keikoille. Kun sopivia sijaisia ei ole, painikkeet korostetaan.
- Skenaariodatan säätö niin, että Nurmijärven keikalle löytyy kolme siirtoaikaa (ks. säännöt).

**Ei mukana** (ja mihin specin se kuuluu, jos tiedossa):
- P3:n vaihtoehto "pyydä asiakasta avaamaan ovi tällä kertaa" → 006. Siirto on tämän specin myötä käytettävissä myös avainpoikkeuksen keikoilla.
- Versionumeron tarkistus (`expected_version`) ja versioristiriidan `409` (P4) → 007. Tässä specissä versionumero kasvaa siirrossa ja peruutuksessa, ja siirron uudelleentarkistus hylkää ehdotuksen, joka ei enää sovi.
- Sijaisuuden peruminen (P6) ja avoin loppupäivä (P5) → 009.
- Työnjohtajan itse syöttämä vapaa siirtoaika. Siirto tehdään vain ehdotetuista ajoista. **(oletus)**
- Siirretyn tai perutun keikan palautus työjonoon tai peruutuksen peruminen. Virhe korjataan nollaamalla demo, kuten poissaolossa (spec 003). **(oletus)**
- Peruutuksen syyn tai muun vapaan tekstin tallennus. **(oletus)**
- Viesti poissa olevalle vakiosiivoojalle (kehittäjän päätös 2026-12-03, kuten spec 004).
- Viestiluonnosten muokkaus (spec 004, kehittäjän päätös 2026-12-02).
- Laskutus ja veloitusmerkinnät (suunnitelman luku 2). Maininta "ei veloitusta" näkyy vain viestissä ja tapahtumassa.
- Siirtoehdotukset usean viikon päähän tai kokonaisoptimointi (suunnitelman luku 2).
- Playwright-testi → 008.

## Hyväksymiskriteerit
AC-1–AC-9 testataan yksikkötesteinä domain-funktiota vasten ilman tietokantaa. AC-10–AC-27 testataan pytestillä ja TestClientillä muistinvaraista SQLite-kantaa ja specin 001 esimerkkidataa vasten. AC-28–AC-32 ovat käyttöliittymän kriteereitä, ja ne tarkistetaan käsin (spec 000). tsc tarkistaa, että kutsut käyttävät generoituja tyyppejä.

Skenaariokriteereissä Laura K.:n poissaolo ti 8.12.–ke 9.12. on kirjattu rajapinnan kautta, ellei kriteeri toisin sano.

**Siirtoehdotusten laskenta (domain)**
- **AC-1:** Kun siirtoehdotukset lasketaan, niin hakuväli alkaa vakiosiivoojan paluupäivästä, joka on poissaolon loppupäivää seuraava arkipäivä. Hakuväli päättyy asiakkaan seuraavaa tulevaa keikkaa edeltävään päivään, kuitenkin viimeistään demon viimeisenä suunnittelupäivänä (pe 18.12.2026). Seuraavaksi keikaksi ei lasketa peruttuja keikkoja. Vain arkipäivät ovat mukana. (kehittäjän päätös 2026-12-03. Seuraavan keikan raja ja suunnittelujakson loppu: **(oletus)**)
- **AC-2:** Kun vakiosiivooja ei ole poissa keikan päivänä, niin hakuväli alkaa keikan päivää seuraavasta arkipäivästä. **(oletus)**
- **AC-3:** Kun siivoojan sopivuus tiettynä päivänä ja aikana tarkistetaan, niin käytetään specin 002 kovia ehtoja (poissaolo, tauko ja siirtymä edelliseltä ja seuraavalle keikalle, työpäivän loppu, päivän enimmäistyöaika ja lemmikit) sekä avaimen noutoreittiä toimiston kautta. Siirtymän enimmäisraja (45 min) ja myöhästymisraja eivät koske siirtoa, koska siirto sovitaan etukäteen. Siivooja sopii aikaan vain, jos hän ehtii aloittaa täsmälleen sinä aikana (myöhästyminen 0 min). (kehittäjän päätös 2026-12-03)
- **AC-4:** Kun siivoojalle etsitään aikaa tietylle päivälle, niin ensisijainen aika on keikan alkuperäinen alkamisaika. Jos se ei sovi, aika on aikaisin sopiva tasa- tai puolitunti (:00 tai :30) siivoojan työpäivän sisällä. Samalle päivälle tulee enintään yksi ehdotus. (kehittäjän päätös 2026-12-03. Puolen tunnin välit alkavat työpäivän alusta: **(oletus)**)
- **AC-5:** Kun ehdotukset muodostetaan, niin ensin tulevat vakiosiivoojan sopivat päivät aikajärjestyksessä. Jos niitä on alle kolme, niin loput täydennetään hakuvälin muilta päiviltä muiden aktiivisten siivoojien sopivilla ajoilla aikajärjestyksessä. Täydennyksessä samalta päivältä valitaan siivooja, jolla on specin 002 pisteytyksessä eniten pisteitä kyseiseen aikaan. Ehdotuksia on enintään kolme, ja jokainen on eri päivänä. (kehittäjän päätös 2026-12-03. Täydennyksen järjestys ja valinta: **(oletus)**)
- **AC-6:** Kun ehdotus palautetaan, niin siinä on päivä, alkamisaika, siivoojan tunniste ja nimi, tieto siitä, onko siivooja vakiosiivooja, ja suomenkielinen perustelu, esimerkiksi "Vakiosiivooja, sama kellonaika" tai "Siirtymä 25 min, alkaa klo 14.00". **(oletus: perustelun muoto)**
- **AC-7:** Kun sisäänpääsytapa on "avain siivoojalla" (`KEY_WITH_CLEANER`) ja avaimen haltija on vakiosiivooja, niin muiden siivoojien aikoja ei ehdoteta, koska avain ei ole heidän saatavillaan (vrt. spec 002 AC-23). **(oletus)**
- **AC-8:** Kun vakiosiivooja ei ole aktiivinen, niin hänen aikojaan ei ehdoteta, ja kaikki ehdotukset tulevat muilta siivoojilta. **(oletus)**
- **AC-9:** Kun sopivia aikoja ei löydy, tai hakuväli on tyhjä (esim. poissaolo jatkuu suunnittelujakson loppuun), niin ehdotuslista on tyhjä. Samoilla syötteillä tulos on aina sama (deterministinen).

**Siirtoehdotukset (`GET /api/jobs/{id}/reschedule-options`)**
- **AC-10:** Kun keikan siirtoehdotukset haetaan, niin vastauksessa on hakuväli (ensimmäinen ja viimeinen päivä) ja enintään kolme ehdotusta AC-5:n järjestyksessä. Ehdotukset ovat samat kuin domain-funktion tulos samoilla tiedoilla. Haku ei muuta tietokantaa.
- **AC-11:** Kun keikkaa ei ole, niin vastaus on 404 ja koodi `JOB_NOT_FOUND`. Olemassa olevan keikan ehdotukset lasketaan keikan tilasta riippumatta, kuten ehdokkaat (spec 004 AC-2). **(oletus)**
- **AC-12 (skenaario, P1):** Kun Nurmijärven keikan (ke 13.00) siirtoehdotukset haetaan, niin ehdotuksia on kolme. Ensimmäinen on Laura K.:n to 10.12.2026, ja kaikki ehdotukset ovat välillä to 10.12.–ti 15.12.2026 (asiakkaan seuraava keikka on ke 16.12.).
- **AC-13 (skenaario, P3):** Kun Keravan keikan (ke 9.00) siirtoehdotukset haetaan, niin jokainen ehdotus on Laura K.:n, koska avain on hänellä (AC-7).

**Siirto (`POST /api/jobs/{id}/reschedule`)**
- **AC-14:** Kun tilassa `NEEDS_ACTION` olevalle keikalle valitaan jokin ehdotus (pyynnössä päivä, alkamisaika ja siivooja), niin keikan päiväksi ja alkamisajaksi tulee ehdotuksen päivä ja aika, tekijäksi ehdotuksen siivooja ja tilaksi `RESCHEDULED`. Kesto ja alkuperäinen tekijä eivät muutu, ja versionumero kasvaa yhdellä. Vastaus palauttaa päivitetyn keikan. Keikka poistuu työjonosta ja näkyy päivänäkymässä uutena päivänä tekijän rivillä.
- **AC-15:** Kun siirto tehdään, niin palvelin laskee ehdotukset uudelleen siirtohetken tiedoilla. Jos pyynnön päivä, aika ja siivooja eivät ole yksi nykyisistä ehdotuksista (esim. siivooja on ehtinyt saada toisen keikan samalle ajalle), niin siirto hylätään (409, `RESCHEDULE_OPTION_NOT_AVAILABLE`). **(oletus: koodi)**
- **AC-16:** Kun keikka ei ole tilassa `NEEDS_ACTION`, niin siirto hylätään (409, `JOB_NOT_ACTIONABLE`). Kun keikkaa ei ole, niin vastaus on 404 (`JOB_NOT_FOUND`). Koodit ovat samat kuin specissä 004.
- **AC-17:** Kun keikka siirretään, niin alkuperäinen päivä ja alkamisaika tallentuvat siirron tapahtumaan, ja asiakkaan viesti voi kertoa ne (AC-21).

**Peruutus (`POST /api/jobs/{id}/cancel`)**
- **AC-18:** Kun tilassa `NEEDS_ACTION` oleva keikka perutaan, niin tilaksi tulee `CANCELLED_COMPANY`, ja versionumero kasvaa yhdellä. Päivä, aika, tekijä ja alkuperäinen tekijä eivät muutu. Vastaus palauttaa päivitetyn keikan. Keikka poistuu työjonosta ja näkyy päivänäkymässä alkuperäisenä päivänä perutuksi merkittynä. (suunnitelman luvut 4 ja 6)
- **AC-19:** Kun keikka ei ole tilassa `NEEDS_ACTION`, niin peruutus hylätään (409, `JOB_NOT_ACTIONABLE`). Kun keikkaa ei ole, niin vastaus on 404 (`JOB_NOT_FOUND`).
- **AC-20:** Kun siirto tai peruutus hylätään millä tahansa syyllä (AC-15, AC-16, AC-19), niin tietokanta ei muutu: keikka, viestit ja tapahtumaloki pysyvät ennallaan.

**Viestit**
- **AC-21:** Kun keikka on siirretty, niin sille on saatavilla viestiluonnokset:
  - **asiakkaalle:** alkuperäinen päivä ja aika, uusi päivä ja aika sekä tekijän nimi. Jos tekijä ei ole vakiosiivooja, viesti kertoo, että siivouksen tekee sijainen.
  - **tekijälle**, vain jos tekijä ei ole vakiosiivooja: sama sisältö kuin specin 004 sijaisen viestissä (AC-16) uudella päivällä ja ajalla.

  (kehittäjän päätös 2026-12-03. Tarkka sisältö: **(oletus)**)
- **AC-22:** Kun keikka on peruttu, niin sille on saatavilla yksi viestiluonnos asiakkaalle: päivä ja aika, tieto siitä, että siivous perutaan yrityksen syystä, ja tieto, ettei peruutuksesta veloiteta. Poissaolon syytä ei mainita (P-009). (suunnitelman luku 4 P1. Ei veloitusta: **(oletus)**)
- **AC-23:** Kun siirretyn tai perutun keikan viestit lähetetään, niin luonnokset kulkevat `NotificationSender`-rajapinnan kautta viestilokiin samalla tavalla kuin specin 004 AC-18:ssa, ja viestin teksti on sama kuin luonnoksessa. Uusi lähetys hylätään (409, `MESSAGES_ALREADY_SENT`), eikä viestilokiin tule uusia rivejä (spec 004 AC-19).
- **AC-24:** Kun keikka ei ole tilassa `REASSIGNED`, `RESCHEDULED` tai `CANCELLED_COMPANY`, niin viestiluonnoksia ei ole, ja haku tai lähetys hylätään (409). Specin 004 vahvistuksen viestit toimivat ennallaan. **(oletus: virhekoodi päätetään designissa, ks. avoimet kysymykset)**
- **AC-25:** Kun keikka siirretään tai perutaan, niin keikan viestien lähetystieto nollataan, joten uuden tilanteen viestit voi lähettää kerran. **(oletus)**

**Tapahtumaloki**
- **AC-26:** Kun siirto tai peruutus onnistuu, niin tapahtumalokiin tallentuu yksi tapahtuma samassa transaktiossa kuin toimenpide (P-026):
  - **siirto:** asiakas, alkuperäinen päivä ja aika, uusi päivä ja aika, uusi tekijä ja alkuperäinen tekijä. Kuvaus on esimerkiksi "Siivous siirretty: Koti Nurminen (Rajamäki) ke 9.12. klo 13.00 → to 10.12. klo 13.00, Laura K."
  - **peruutus:** asiakas, päivä ja aika sekä tieto, ettei peruutuksesta veloiteta. Kuvaus on esimerkiksi "Siivous peruttu yrityksen syystä: Koti Nurminen (Rajamäki) ke 9.12. klo 13.00. Ei veloitusta."
  - **viestien lähetys:** vastaanottajat (sama toiminto kuin specissä 004).

  Jos toimenpide hylätään, tapahtumaa ei tallennu. **(oletus: kuvausten muoto)**
- **AC-27 (skenaario, P1):** Kun alkutilan demossa kirjataan Laura K.:n poissaolo, siirretään Nurmijärven keikka ensimmäiseen ehdotukseen ja lähetetään sen viestit, niin:
  - työjonossa ovat jäljellä Lauttasaaren, Leppävaaran ja Keravan keikat
  - keikka näkyy päivänäkymässä to 10.12. Laura K.:n rivillä tilassa `RESCHEDULED`, eikä ke 9.12. päivänäkymässä
  - viestilokissa on yksi viesti asiakkaalle
  - tapahtumalokissa ovat poissaolo, siirto ja lähetys (uusin ensin).

  Vastaavasti peruutuksen jälkeen keikka näkyy ke 9.12. päivänäkymässä tilassa `CANCELLED_COMPANY`, ja tapahtumalokissa ovat poissaolo, peruutus ja lähetys.

**Käyttöliittymä** *(käsin)*
- **AC-28:** Kun työjonon keikan sijaispaneeli avataan, niin paneelissa ovat painikkeet *Siirrä* ja *Peru*. Kun sopivia sijaisia ei ole, painikkeet korostetaan tekstin "Sopivaa sijaista ei löytynyt" yhteydessä. (suunnitelman luku 8 kohta 4. Korostus: kehittäjän päätös 2026-12-03)
- **AC-29:** Kun *Siirrä* painetaan, niin paneeli hakee siirtoehdotukset ja näyttää ne valittavina: päivä, aika, siivooja, merkintä "vakiosiivooja" ja perustelu. Siirto vahvistetaan erillisellä painikkeella, joka on poissa käytöstä, kunnes ehdotus on valittu, sekä pyynnön ajan. Jos ehdotuksia ei ole, näkyy teksti "Siirtoaikoja ei löytynyt hakuvälillä" ja hakuväli. **(oletus: tekstit)**
- **AC-30:** Kun *Peru* painetaan, niin sovelluksen oma modaali (P-020) kysyy vahvistuksen ja kertoo, että siivous perutaan yrityksen syystä eikä asiakasta veloiteta. Jos käyttäjä peruu, mitään ei tapahdu. **(oletus)**
- **AC-31:** Kun siirto tai peruutus onnistuu, niin käyttäjä saa ilmoituksen (esim. "Siivous siirretty to 10.12. klo 13.00." tai "Siivous peruttu."), ja työjono, laskuri ja päivänäkymä päivittyvät ilman sivun uudelleenlatausta. Paneeli näyttää viestiluonnokset ja painikkeen *Lähetä* kuten specissä 004. Jos siirto hylätään (`RESCHEDULE_OPTION_NOT_AVAILABLE`), niin virheviesti näkyy paneelissa, ja ehdotukset haetaan uudelleen.
- **AC-32:** Kun peruttu keikka näkyy päivänäkymässä, niin se erottuu muista tiloista (esim. väri tai yliviivaus ja teksti "Peruttu"). Siirretty keikka näkyy uutena päivänä tilan *Siirretty* merkinnällä. **(oletus: esitystapa päätetään designissa)**

## Poikkeustilanteet
Tähän speciin kuuluu suunnitelman P1 kokonaan. Lisäksi P3:sta ja P4:stä on tässä osa (ks. taulukko ja rajaus). P2, P5 ja P6 eivät kuulu tähän speciin.

| Tunnus | Tilanne | Odotettu käytös | Liittyvät AC:t |
|---|---|---|---|
| P1 | Sopivaa sijaista ei ole | Paneeli korostaa painikkeita *Siirrä* ja *Peru*. Siirtoon tarjotaan 3 aikaa, ensisijaisesti vakiosiivoojan paluun jälkeen. Peruutus tehdään yrityksen syystä ilman maksua. Viestiluonnos tehdään valinnan mukaan. | AC-1–AC-27, AC-28–AC-31 |
| P3 (osittain) | Avain on poissa olevalla siivoojalla | Siirto on käytettävissä, ja ehdotukset tulevat vain avaimen haltijalta. Vaihtoehto "asiakas avaa tällä kertaa" → 006. | AC-7, AC-13 |
| P4 (osittain) | Ehdotettu aika ei enää sovi (esim. siivooja sai toisen keikan) | Uudelleentarkistus hylkää siirron (`409 RESCHEDULE_OPTION_NOT_AVAILABLE`), ja ehdotukset haetaan uudelleen. Versionumeron tarkistus → 007. | AC-15, AC-31 |
| E1 | Keikkaa ei ole | 404 `JOB_NOT_FOUND` | AC-11, AC-16, AC-19 |
| E2 | Keikka on jo vahvistettu, siirretty tai peruttu | Siirto ja peruutus hylätään (`409 JOB_NOT_ACTIONABLE`). | AC-16, AC-19 |
| E3 | Hakuväli on tyhjä tai sopivia aikoja ei ole | Ehdotuslista on tyhjä, ja paneeli kertoo hakuvälin. Peruutus on edelleen mahdollinen. | AC-9, AC-29 |
| E4 | Vakiosiivooja ei ole aktiivinen | Ehdotukset tulevat muilta siivoojilta. | AC-8 |
| E5 | Käyttäjä painaa *Siirrä*- tai *Peru*-vahvistusta kahdesti nopeasti | Painike on poissa käytöstä pyynnön ajan (P-029). Rajapinta hylkää toisen pyynnön (E2). | AC-16, AC-19, AC-29, AC-30 |
| E6 | Viestit lähetetään kahdesti | Toinen lähetys hylätään (`409 MESSAGES_ALREADY_SENT`). | AC-23 |
| E7 | Siirto tai peruutus hylätään tai epäonnistuu | Tietokanta ei muutu, eikä lokiin tule tapahtumaa. Virheviesti näkyy paneelissa. | AC-20, AC-26, AC-31 |

## Säännöt ja oletukset
- Järjestelmä ehdottaa, ihminen päättää. Siirto tehdään vain ehdotetuista ajoista (lähde: P-006. Vain ehdotetut ajat: **(oletus)**).
- Siirtoon tarjotaan kolme aikaa, ensisijaisesti vakiosiivoojan paluun jälkeen (lähde: suunnitelman luku 4 P1).
- Ehdotukset haetaan ensin vakiosiivoojalta paluupäivästä alkaen. Jos aikoja on alle kolme, loput täydennetään muiden siivoojien ajoilla samalta väliltä. Siirretty keikka menee ehdotuksen siivoojalle (lähde: kehittäjän päätös 2026-12-03).
- Hakuväli päättyy asiakkaan seuraavaa keikkaa edeltävään päivään, jotta siirretty siivous ei osu seuraavan säännöllisen käynnin päälle, ja viimeistään demon viimeiseen suunnittelupäivään pe 18.12.2026 (lähde: spec 001 tulevien keikkojen jakso. Seuraavan keikan raja: **(oletus)**).
- Kellonaika on ensisijaisesti sama kuin alkuperäisessä keikassa, muuten aikaisin sopiva puolen tunnin välein. Yksi ehdotus per päivä (lähde: kehittäjän päätös 2026-12-03).
- Siirtoon sovelletaan specin 002 kovia ehtoja lukuun ottamatta siirtymän enimmäisrajaa (45 min) ja myöhästymisrajaa, koska siirto sovitaan etukäteen eikä aamun kiireessä (lähde: kehittäjän päätös 2026-12-03).
- Siirtoehdotusten logiikka on puhdas funktio ilman tietokantaa ja HTTP:tä, ja se käyttää specin 002 aikataulu- ja matka-aikalogiikkaa uudelleen. Palvelukerros kokoaa syötteet tietokannasta (lähde: suunnitelman luku 5, CLAUDE.md, P-021).
- *Siirrä* ja *Peru* ovat käytettävissä kaikille työjonon keikoille. Kun sopivia sijaisia ei ole, niitä korostetaan (lähde: kehittäjän päätös 2026-12-03).
- Siirto ja peruutus ovat mahdollisia vain tilassa `NEEDS_ACTION` olevalle keikalle. **(oletus)**, sama kuin vahvistuksessa (spec 004).
- Keikan tilat: siirto → `RESCHEDULED`, peruutus → `CANCELLED_COMPANY`. Versionumero kasvaa jokaisessa tilamuutoksessa (lähde: suunnitelman luku 6, spec 003 AC-4).
- Yrityksen perumasta siivouksesta ei veloiteta asiakasta (lähde: suunnitelman luvut 4 ja 14, **(oletus)**).
- Viestit tehdään luonnoksina toimenpiteen jälkeen, ja erillinen *Lähetä* vie ne viestilokiin `NotificationSender`-rajapinnan kautta. Siirrossa viesti menee asiakkaalle ja, jos tekijä ei ole vakiosiivooja, myös tekijälle. Peruutuksessa viesti menee asiakkaalle. Poissa olevalle vakiosiivoojalle ei lähetetä viestiä (lähde: kehittäjän päätös 2026-12-03, P-025).
- Saman keikan viestit lähetetään kerran kussakin tilanteessa. Siirto ja peruutus nollaavat lähetystiedon (lähde: spec 004 AC-19, P-027. Nollaus: **(oletus)**).
- Siirto ja peruutus kirjataan tapahtumalokiin omina toimintoinaan samassa transaktiossa kuin toimenpide (lähde: spec 004, kehittäjän päätös 2026-12-02, P-026).
- Virheet ovat muotoa `{code, detail}`: säännön rikkominen 422 ja ristiriita nykyisen tilan kanssa 409 (lähde: P-024). Uuden koodin `RESCHEDULE_OPTION_NOT_AVAILABLE` nimi on **(oletus)**.
- Poissaolon syytä ei mainita viesteissä eikä tapahtumalokissa (lähde: P-009).
- **Skenaariodatan säätö:** esimerkkidataa säädetään (`app/seed/scenario.py`) niin, että Laura K.:lla on paluun jälkeen vapaita iltapäiviä, jolloin Nurmijärven keikalle löytyy AC-12:n mukaiset kolme aikaa. Säätö ei saa muuttaa specien 001–004 hyväksymiskriteerien tuloksia: Laura K.:lla on edelleen keikkoja torstaista 10.12. alkaen (spec 001 AC-9), ja Lauttasaaren, Leppävaaran, Keravan ja Nurmijärven ehdokastulokset pysyvät ennallaan. Tarkka muutos päätetään designissa (lähde: kehittäjän päätös 2026-12-03, vrt. specin 002 M-1).
- Käyttöliittymän tekstit ovat suomeksi (lähde: CLAUDE.md).

## Avoimet kysymykset
- **Viestien virhekoodi (AC-24):** specin 004 AC-17 hylkää luonnosten haun ja lähetyksen koodilla `JOB_NOT_REASSIGNED`, kun keikka ei ole tilassa `REASSIGNED`. Tämä spec laajentaa viestit tiloihin `RESCHEDULED` ja `CANCELLED_COMPANY`, joten AC-17:n sääntö muuttuu. Pidetäänkö koodi `JOB_NOT_REASSIGNED` muille tiloille (nimi on silloin harhaanjohtava), vai vaihdetaanko se esimerkiksi koodiin `JOB_HAS_NO_MESSAGES`? Jälkimmäinen muuttaa specin 004 kriteeriä, ja se kirjataan designissa muutosehdotuksena specin 004 tiedostoon `muutokset.md`.
- **Siirretyn keikan tekijän uusi poissaolo:** specin 003 AC-2:n mukaan poissaolo siirtää jonoon vain tiloissa `SCHEDULED` ja `REASSIGNED` olevat keikat. Jos siirretyn keikan (`RESCHEDULED`) tekijä myöhemmin kirjataan poissaolevaksi, keikka ei siirry jonoon. Laajennetaanko specin 003 sääntö koskemaan myös tilaa `RESCHEDULED` (muutosehdotus speciin 003), vai jätetäänkö tämä havainnoksi?
- **Hakuvälin loppu (AC-1):** sopiiko raja "asiakkaan seuraavaa keikkaa edeltävä päivä"? Viikoittaisella asiakkaalla väli on lyhyt (Nurmijärvellä to 10.12.–ti 15.12.). Kuukausittaisella asiakkaalla väli rajautuu käytännössä suunnittelujakson loppuun.
- **Täydennys muilla siivoojilla (AC-5):** valitaanko päivän siivooja specin 002 pisteillä (tuttu kohde, siirtymä, kuormitus), vai riittääkö lyhin siirtymä?
- **Peruutuksen veloitus (AC-22):** "ei veloitusta" on suunnitelman oletus. Mainitaanko se asiakkaan viestissä sellaisenaan?
