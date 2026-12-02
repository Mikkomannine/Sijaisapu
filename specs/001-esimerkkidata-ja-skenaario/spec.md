---
id: 001
nimi: Esimerkkidata ja skenaario "Laura K. sairastuu", demon nollaus
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
suunnitelman_luvut: [6, 8, 9]
---

# 001 – Esimerkkidata ja skenaario "Laura K. sairastuu", demon nollaus

## Ongelma ja tavoite
Myöhemmät ominaisuudet (valintalogiikka, päivänäkymä, työjono, sijaisehdotukset ja poikkeukset) tarvitsevat tietomallin ja uskottavan, keksityn datan. Arvioijan pitää pystyä kokeilemaan pääpolku ja kolme poikkeusta valmiilla skenaariolla "Laura K. sairastuu" ilman omaa valmistelua. Arvioijan pitää myös pystyä aloittamaan alusta milloin tahansa.

Demopäivä on kiinteä (ti 8.12.2026, P-007), ja data on joka kerta täsmälleen sama. Näin skenaariot ja testit ovat deterministisiä.

**Tavoite on saavutettu, kun:**
- sovellus käynnistyy aina samalla esimerkkidatalla, jossa skenaarion lähtötiedot ovat valmiina
- "Nollaa demo" palauttaa datan täsmälleen alkutilaan
- myöhemmät specit voivat lukea siivoojat, asiakkaat, keikat ja käyntihistorian tietokannasta.

## Käyttäjä ja tilanne
- **Arvioija:** avaa demon, kokeilee skenaariota ja haluaa aloittaa alusta. Hän ei tiedä datan rakenteesta mitään, eikä hänen tarvitse.
- **Kehittäjä ja Claude Code:** käyttävät samaa esimerkkidataa myöhempien specien testeissä (esim. spec 002 testaa skenaarion lopputulokset tätä dataa vasten).

## Rajaus
**Mukana:**
- Tietomallin kaikki kuusi taulua (suunnitelman luku 6): `cleaner`, `customer`, `job`, `absence`, `notification` ja `audit_event`. Kolme viimeistä jäävät esimerkkidatassa tyhjiksi. **(oletus)**
- Keikan tilat `SCHEDULED`, `NEEDS_ACTION`, `REASSIGNED`, `RESCHEDULED`, `CANCELLED_COMPANY` ja `DONE` tietomallissa. Esimerkkidata käyttää vain tiloja `DONE` ja `SCHEDULED`.
- Deterministinen esimerkkidata: 12 siivoojaa, noin 180 asiakasta viidessä kunnassa, 8 viikon käyntihistoria ja keikat ajalle ti 8.12.–pe 18.12.2026.
- Skenaarion "Laura K. sairastuu" lähtötiedot (suunnitelman luku 9).
- Datan luonti jokaisessa käynnistyksessä.
- Rajapinta `POST /api/demo/reset`.
- Bannerin painike "Nollaa demo" vahvistuskysymyksineen (suunnitelman luku 8).

**Ei mukana** (ja mihin specin se kuuluu, jos tiedossa):
- Skenaarion lopputulosten testaus (Sari T. paras sijainen, P2:n +45 min, P1:n tyhjä ehdotuslista) → 002. Jos 002:ssa käy ilmi, että dataa pitää säätää, muutos kirjataan 002:n muutosehdotuksena (kehittäjän päätös 2026-12-02).
- Matka-ajan laskenta ja aikataulun sopivuus (siirtymä ja 30 min tauko keikkojen välissä) → 002
- Datan lukurajapinnat (`/api/day`, `/api/queue` ym.) ja päivänäkymä → 003
- Poissaolojen, viestien ja tapahtumien kirjoittaminen → 003 ja 004
- Nollauksen kirjaaminen tapahtumalokiin → 004 (tapahtumaloki). Nollaus kirjataan lokiin (kehittäjän päätös 2026-12-02), mutta tapahtumaloki toteutetaan vasta specissä 004. Siihen asti nollaus jättää lokin tyhjäksi.
- Tietokantamigraatiot. Taulut luodaan uudelleen jokaisessa käynnistyksessä. **(oletus)**

## Hyväksymiskriteerit
Kriteerit AC-1–AC-10 testataan pytestillä muistinvaraista SQLite-kantaa vasten. AC-11 tarkistetaan käsin, koska frontendille ei ole yksikkötestejä (spec 000).

**Tietomalli ja käynnistys**
- **AC-1:** Kun sovellus käynnistyy, niin tietokannassa ovat taulut `cleaner`, `customer`, `job`, `absence`, `notification` ja `audit_event`, ja niissä on esimerkkidata. Taulut `absence`, `notification` ja `audit_event` ovat tyhjiä.
- **AC-2:** Kun sovellus käynnistetään uudelleen sen jälkeen, kun dataa on muutettu (esim. keikan tila tai poissaolo), niin tietokannassa on taas täsmälleen alkutilan esimerkkidata.
- **AC-3:** Kun esimerkkidata luodaan kaksi kertaa, niin molemmilla kerroilla syntyy sama data: samat tunnisteet, nimet, koordinaatit, ajat ja tilat.
- **AC-4:** Kun tarkastellaan poissaolotaulua, niin siinä ei ole kenttää poissaolon syylle tai diagnoosille. Siinä on vain siivooja, alku- ja loppupäivä (loppu voi olla tyhjä), kirjausaika ja kirjaaja (P-009).

**Esimerkkidata**
- **AC-5:** Kun esimerkkidata on luotu, niin:
  - siivoojia on 12, ja jokaisen nimi on muotoa "Etunimi S." (etunimi ja sukunimen alkukirjain)
  - asiakkaita on noin 180, ja asiakkaita on jokaisessa viidessä kunnassa (Helsinki, Espoo, Vantaa, Kerava ja Nurmijärvi)
  - jokaisen asiakkaan nimi on muotoa "Koti Sukunimi" (keksitty sukunimi)
  - jokaisella asiakkaalla on kunta, keksitty osoite, koordinaatit, sisäänpääsytapa, tiheys (1, 2 tai 4 kertaa kuussa) ja vakiosiivooja
  - jokaisella siivoojalla on kotialueen koordinaatit, työpäivän alku ja loppu sekä päivän enimmäistunnit.
- **AC-6:** Kun esimerkkidata on luotu, niin siinä on vaihtelua, jota myöhemmät specit tarvitsevat:
  - jokaista neljää sisäänpääsytapaa (`CUSTOMER_OPENS`, `KEY_OFFICE`, `KEY_WITH_CLEANER` ja `KEYBOX`) käyttää vähintään yksi asiakas
  - jokaista kolmea tiheyttä käyttää vähintään yksi asiakas
  - vähintään yhdellä asiakkaalla on lemmikki ja vähintään yhdellä hälytysjärjestelmä
  - vähintään yhdellä siivoojalla on merkintä "ei lemmikkikohteisiin".
- **AC-7:** Kun esimerkkidata on luotu, niin keikat ovat johdonmukaisia:
  - keikkoja on vain arkipäivinä
  - demopäivää edeltävät keikat (ti 13.10.–ma 7.12.2026) ovat tilassa `DONE`, ja demopäivän ja sen jälkeiset keikat (ti 8.12.–pe 18.12.2026) ovat tilassa `SCHEDULED`
  - saman siivoojan saman päivän keikat eivät mene päällekkäin, ja ne ovat siivoojan työpäivän sisällä
  - tulevan keikan (`SCHEDULED`) tekijä ja alkuperäinen tekijä ovat asiakkaan vakiosiivooja
  - siivooja, jolla on merkintä "ei lemmikkikohteisiin", ei ole lemmikkikohteen vakiosiivooja eikä esiinny sen keikoilla
  - jos sisäänpääsytapa on `KEY_WITH_CLEANER`, avaimen haltija on asiakkaan vakiosiivooja
  - aikavälillä ti 8.12.–pe 18.12. siivoojilla on keskimäärin 1,5–2,5 keikkaa työpäivässä **(oletus)**.

**Skenaario "Laura K. sairastuu"** (suunnitelman luku 9)
- **AC-8:** Kun esimerkkidata on luotu, niin siivoojalla Laura K. on demopäivänä ja sitä seuraavana päivänä täsmälleen nämä neljä keikkaa, ja hän on jokaisen kohteen vakiosiivooja:

  | Keikka | Kunta tai alue | Sisäänpääsy | Skenaariossa |
  |---|---|---|---|
  | Ti 8.12. klo 9.00 | Lauttasaari (Helsinki) | `KEY_OFFICE` | pääpolku |
  | Ti 8.12. klo 12.30 | Leppävaara (Espoo) | `CUSTOMER_OPENS` | P2 |
  | Ke 9.12. klo 9.00 | Kerava | `KEY_WITH_CLEANER`, avaimen haltija Laura K. | P3 |
  | Ke 9.12. klo 13.00 | Nurmijärvi | `KEY_OFFICE` | P1 |

- **AC-9:** Kun esimerkkidata on luotu, niin:
  - siivooja Sari T. on käynyt Lauttasaaren kohteessa täsmälleen 3 kertaa historiassa (keikat tilassa `DONE`)
  - Laura K.:lla on keikkoja myös torstaista 10.12. eteenpäin, myös viikolla 14.–18.12., jotta monipäiväisellä poissaololla (P5) on vaikutusta.

**Nollaus**
- **AC-10:** Kun dataa on muutettu (esim. keikan tila tai tekijä, uusi poissaolo, viesti tai tapahtuma) ja kutsutaan `POST /api/demo/reset`, niin vastaus on 200, ja tietokannassa on täsmälleen alkutilan esimerkkidata. Poissaolot ja viestit ovat tyhjiä, ja tapahtumalokissa on vain nollaustapahtuma (spec 004).
- **AC-11:** Kun bannerin painiketta "Nollaa demo" painetaan, niin sovelluksen oma modaali (ei selaimen vahvistusikkuna) kysyy vahvistuksen, koska kaikki tehdyt muutokset katoavat. Jos käyttäjä peruu, mitään ei tapahdu. Jos käyttäjä vahvistaa, demo nollataan, käyttäjä saa ilmoituksen onnistumisesta, ja kaikki näkyvä data haetaan uudelleen. *(Käsin. tsc tarkistaa, että kutsu käyttää generoitua tyyppiä.)*

## Poikkeustilanteet
Nämä ovat tämän specin omia poikkeuksia, eivät suunnitelman poikkeuksia P1–P6.

| Tunnus | Tilanne | Odotettu käytös | Liittyvät AC:t |
|---|---|---|---|
| E1 | Nollaus epäonnistuu kesken | Nollaus tehdään yhtenä kokonaisuutena: joko kaikki palautuu alkutilaan tai mikään ei muutu. Rajapinta palauttaa virheen, ja käyttöliittymä näyttää ilmoituksen "Demon nollaus epäonnistui". **(oletus)** | AC-10, AC-11 |
| E2 | Käyttäjä painaa "Nollaa demo" uudelleen, kun nollaus on kesken | Painike on poissa käytöstä nollauksen ajan. Rajapinnan kaksi peräkkäistä kutsua tuottavat saman lopputuloksen. **(oletus)** | AC-10, AC-11 |
| E3 | Tietokantatiedostossa on edellisen version taulut tai data | Käynnistys luo taulut ja datan uudelleen, joten vanha rakenne ei estä käynnistystä. **(oletus)** | AC-1, AC-2 |
| E4 | Render käynnistää palvelun uudelleen tauon jälkeen | Data palautuu alkutilaan. Tämä on tarkoituksellista (suunnitelman luku 10), ja siitä kerrotaan README:ssä specissä 008. | AC-2 |

## Säännöt ja oletukset
- Kaikki data on keksittyä: ei oikeita henkilöitä, osoitteita tai yrityksen aineistoa (lähde: CLAUDE.md, suunnitelman luku 9).
- Siivoojien nimet ovat muotoa etunimi ja sukunimen alkukirjain (lähde: suunnitelman luku 9).
- Asiakkaita on noin 180, jotta asiakkaiden tiheydet (1, 2 tai 4 kertaa kuussa) ja noin 2 keikkaa siivoojaa kohden päivässä täsmäävät (lähde: kehittäjän päätös 2026-12-02. Suunnitelman luku 9 on päivitetty, alun perin 30 asiakasta).
- Tarkka asiakasmäärä päätetään designissa välillä 150–200. **(oletus)**
- Koordinaatit ovat postinumeroalueen keskipisteitä, eivät osoitteen sijainteja (lähde: suunnitelman luku 5.3).
- Toimiston sijainti on Pitäjänmäki (lähde: suunnitelman luku 5.3). Sijainti on tallennettu yhteen paikkaan, josta spec 002 lukee sen. **(oletus)**
- Käyntihistoria kattaa 8 viikkoa ennen demopäivää (lähde: suunnitelman luku 9). Historian keikkojen tila on `DONE`, ja "käynyt aiemmin" lasketaan niistä (lähde: suunnitelman luku 6).
- Tulevat keikat luodaan ajalle ti 8.12.–pe 18.12.2026 (lähde: kehittäjän päätös 2026-12-02).
- Keikkoja on vain arkipäivinä. **(oletus)**
- Historian keikkojen väli noudattaa asiakkaan tiheyttä: 4 kertaa kuussa on viikoittain, 2 kertaa kuussa joka toinen viikko ja kerran kuussa joka neljäs viikko. **(oletus)**
- Historiassa suurimman osan käynneistä tekee vakiosiivooja, ja noin 10–20 % tekee joku toinen. Näin "tuttu kohde" (suunnitelman luku 5.2) erottelee ehdokkaita (lähde: kehittäjän päätös 2026-12-02).
- Asiakkaiden nimet ovat muotoa "Koti Sukunimi", jolloin nimi ei näytä oikealta henkilöltä (lähde: kehittäjän päätös 2026-12-02).
- Nollauksen vahvistus kysytään sovelluksen omalla modaalilla (lähde: kehittäjän päätös 2026-12-02).
- Nollaus kirjataan tapahtumalokiin, kun loki toteutetaan specissä 004 (lähde: kehittäjän päätös 2026-12-02).
- Siivoojan työpäivä on oletuksena klo 8–17, ja päivän enimmäistyöaika on 8 h (lähde: suunnitelman luku 5.1, alku klo 8 **(oletus)**).
- Keikka on demopäivänä tilassa `SCHEDULED`, vaikka se olisi jo alkanut. Kellonaikaa ei simuloida, vaan tilanne alkaa aamulla ennen ensimmäistä keikkaa (lähde: suunnitelman luku 1). **(oletus)**
- Esimerkkidata on deterministinen: sama data joka käynnistyksessä ja nollauksessa (lähde: P-007, suunnitelman luku 9).
- Data luodaan uudelleen jokaisessa käynnistyksessä ja nollauksessa (lähde: suunnitelman luku 9). Tämä koskee myös paikallista kehitystä: palvelimen uudelleenkäynnistys nollaa datan.
- Poissaolosta tallennetaan vain päivämäärät, ei syytä (lähde: P-009).
- Nollausta ei suojata erikseen, koska kirjautumista ei ole (lähde: P-008).

## Avoimet kysymykset
Ei avoimia kysymyksiä. Kehittäjä ratkaisi kysymykset 2026-12-02:
- Suunnitelman luku 9 päivitettiin: noin 180 asiakasta.
- Skenaarion lopputulokset testataan specissä 002 tätä dataa vasten. Jos dataa pitää säätää, säätö tehdään 002:n muutosehdotuksena.
- Historian käynneistä noin 10–20 % on sijaisten tekemiä.
- Nollaus kirjataan tapahtumalokiin specissä 004.
- Vahvistus kysytään omalla modaalilla.
- Asiakkaiden nimet ovat muotoa "Koti Sukunimi".
