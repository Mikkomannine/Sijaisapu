---
id: 003
nimi: Poissaolon kirjaus, päivänäkymä ja työjono
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
suunnitelman_luvut: [3, 7, 8]
---

# 003 – Poissaolon kirjaus, päivänäkymä ja työjono

## Ongelma ja tavoite
Kun vakiosiivooja ilmoittaa aamulla sairastuneensa, työnjohtajan pitää ensin selvittää, mihin keikkoihin poissaolo vaikuttaa. Käsin tämä tarkoittaa siivoojan kalenterin läpikäyntiä päivä kerrallaan, ja keikkoja jää helposti huomaamatta.

Tämä spec kattaa pääpolun kolme ensimmäistä vaihetta (suunnitelman luku 3, kohdat 1–3):
1. **Päivänäkymä:** siivoojat riveinä ja keikat aikajanalla, jotta työnjohtaja näkee päivän tilanteen yhdellä silmäyksellä.
2. **Poissaolon kirjaus:** valitaan siivooja ja päivät, ja ennen vahvistusta nähdään, mihin keikkoihin poissaolo vaikuttaa.
3. **Työjono:** vahvistuksen jälkeen keikat ovat tilassa *Vaatii toimenpiteen* ja näkyvät jonossa aikajärjestyksessä, kiireellisin ensin.

Työjono on lähtökohta sijaisehdotuksille (spec 004) sekä siirrolle ja peruutukselle (spec 005).

**Tavoite on saavutettu, kun:**
- työnjohtaja kirjaa Laura K.:n poissaolon ti 8.12.–ke 9.12. ja näkee ennen vahvistusta, että se vaikuttaa neljään keikkaan
- vahvistuksen jälkeen neljä keikkaa ovat työjonossa aikajärjestyksessä, ja päivänäkymä ja laskuri "4 keikkaa vaatii toimenpiteen" ovat ajan tasalla ilman sivun uudelleenlatausta
- poissaolosta on tallennettu vain siivooja ja päivämäärät (P-009).

## Käyttäjä ja tilanne
- **Työnjohtaja tai työvuorosuunnittelija** tietokoneen selaimessa (suunnitelman luku 2). Kello on noin 6.45, ja siivooja on juuri ilmoittanut sairastuneensa. Työnjohtaja tietää siivoojan nimen ja arvion poissaolon kestosta, mutta ei poissaolon syytä, eikä sitä kysytä.
- **Arvioija** kokeilee skenaarion "Laura K. sairastuu" alusta. Hän aloittaa päivänäkymästä ja kirjaa poissaolon ilman ohjeita datan rakenteesta.

## Rajaus
**Mukana:**
- Rajapinta `GET /api/day?date=`: päivän siivoojat ja heidän keikkansa (suunnitelman luku 7).
- Rajapinta `POST /api/absences`: poissaolon kirjaus. Palauttaa keikat, joihin poissaolo vaikuttaa (suunnitelman luku 7).
- Poissaolon vaikutusten esikatselu ennen vahvistusta ilman muutoksia tietokantaan (suunnitelman luku 3 kohta 2, luku 8 kohta 2). Esikatselun rajapinnan muoto päätetään designissa.
- Rajapinta `GET /api/queue`: keikat, jotka vaativat toimenpiteen (suunnitelman luku 7).
- Päivänäkymä: aikajana CSS-gridillä, tilat väreinä, laskuri "n keikkaa vaatii toimenpiteen", painike "Ilmoita poissaolo" ja päivän vaihto (suunnitelman luku 8 kohta 1, P-004).
- Poissaolon kirjausmodaali esikatseluineen (suunnitelman luku 8 kohta 2, P-020).
- Työjono: keikkakortit, joissa näkyvät asiakas, aika, kunta, sisäänpääsytapa ja tila (suunnitelman luku 8 kohta 3).

**Ei mukana** (ja mihin specin se kuuluu, jos tiedossa):
- Keikan avaaminen jonosta, sijaispaneeli, ehdotukset ja vahvistus → 004
- Tapahtumaloki ja poissaolon kirjaaminen siihen → 004 **(oletus)**, ks. avoimet kysymykset
- Viestit asiakkaalle ja sijaiselle → 004
- Siirto ja peruutus → 005
- Versionumeron tarkistus ja `409`-vastaus rinnakkaisissa muutoksissa (P4) → 007
- Avoin loppupäivä ja myöhempien keikkojen kooste "+6 keikkaa ensi viikolla" (P5) → 009 (kehittäjän päätös 2026-12-02)
- Sijaisen perääntyminen (P6) → 009
- Poissaolon peruminen ja muokkaus. Virheellinen kirjaus korjataan nollaamalla demo (kehittäjän päätös 2026-12-02). Kirjataan jatkokehitykseksi.
- Poissaolon syy tai diagnoosi. Niitä ei kysytä eikä tallenneta missään vaiheessa (P-009).
- Kellonajan simulointi. Kaikki demopäivän keikat ovat vielä edessä (spec 001).

## Hyväksymiskriteerit
AC-1–AC-17 testataan pytestillä ja TestClientillä muistinvaraista SQLite-kantaa ja specin 001 esimerkkidataa vasten. AC-18–AC-22 ovat käyttöliittymän kriteereitä. Ne tarkistetaan käsin, koska frontendille ei ole yksikkötestejä (spec 000), ja tsc tarkistaa, että kutsut käyttävät generoituja tyyppejä.

**Poissaolon kirjaus (`POST /api/absences`)**
- **AC-1:** Kun siivoojalle kirjataan poissaolo alku- ja loppupäivällä, niin tietokantaan tallentuu poissaolo, jossa on vain siivooja, alkupäivä, loppupäivä, kirjausaika ja kirjaaja. Pyyntö ei hyväksy kenttää poissaolon syylle, eikä vastaus sisällä sellaista (P-009).
- **AC-2:** Kun poissaolo kirjataan, niin jokainen keikka, jonka tekijä on kyseinen siivooja, jonka päivä on alku- ja loppupäivän välillä (molemmat päivät mukaan lukien) ja jonka tila on `SCHEDULED`, `REASSIGNED` tai `RESCHEDULED`, siirtyy tilaan `NEEDS_ACTION`. Vastaus palauttaa nämä keikat ja niiden määrän. **(oletus: myös `REASSIGNED`, eli sijaiseksi vahvistettu siivooja, joka itse sairastuu. `RESCHEDULED`: spec 005, M-3)**
- **AC-3:** Kun poissaolo kirjataan, niin muiden siivoojien keikat, saman siivoojan välin ulkopuoliset keikat ja muissa tiloissa olevat keikat (esim. `DONE`) eivät muutu.
- **AC-4:** Kun keikka siirtyy tilaan `NEEDS_ACTION`, niin sen tekijä ja alkuperäinen tekijä pysyvät ennallaan, ja versionumero kasvaa yhdellä. **(oletus: versionumero kasvaa jokaisessa tilamuutoksessa, jotta spec 007 voi tunnistaa vanhentuneet muutokset)**
- **AC-5:** Kun loppupäivä on ennen alkupäivää, alkupäivä on ennen demopäivää tai loppupäivä puuttuu, niin kirjaus hylätään virheellä, jonka suomenkielinen viesti kertoo syyn, eikä tietokanta muutu. (Loppupäivä pakollinen: kehittäjän päätös 2026-12-02. Alkupäivä ei voi olla menneisyydessä: **(oletus)**.)
- **AC-6:** Kun siivoojaa ei ole tai hän ei ole aktiivinen, niin kirjaus hylätään virheellä, eikä tietokanta muutu.
- **AC-7:** Kun siivoojalla on jo poissaolo, jonka kanssa uusi poissaolo on päällekkäin vähintään yhden päivän, niin kirjaus hylätään virheellä, jonka viesti kertoo päällekkäisen poissaolon päivät, eikä tietokanta muutu. Peräkkäiset poissaolot (esim. 8.–9.12. ja 10.–11.12.) sallitaan. (kehittäjän päätös 2026-12-02)
- **AC-8:** Kun poissaolon välillä ei ole siivoojan keikkoja (esim. pelkkä viikonloppu), niin poissaolo tallennetaan silti, ja vastaus kertoo, että keikkoja on 0. **(oletus: poissaolo tarvitaan myös sijaisen valinnassa, spec 002 AC-5)**
- **AC-9:** Kun poissaolo on kirjattu rajapinnan kautta, niin specin 002 ehdokaslaskenta käsittelee siivoojaa poissa olevana välin jokaisena päivänä. Esimerkki: kun Sari T.:lle kirjataan poissaolo ti 8.12., niin Lauttasaaren keikan ehdokkaissa Sari T. on karsittu syyllä "Poissa".
- **AC-10:** Kun sama kirjaus tehdään kahdesti peräkkäin, niin toinen hylätään AC-7:n mukaisesti, eikä yksikään keikka muutu toisella kerralla.

**Esikatselu**
- **AC-11:** Kun poissaolon vaikutukset esikatsellaan, niin tulos sisältää samat keikat ja saman määrän kuin kirjaus samoilla tiedoilla palauttaisi, eikä tietokanta muutu (ei poissaoloa, ei tilamuutoksia). Esikatselu tekee samat tarkistukset kuin kirjaus (AC-5–AC-7) ja palauttaa samat virheet.

**Päivänäkymä (`GET /api/day?date=`)**
- **AC-12:** Kun päivänäkymä haetaan päivälle, niin vastauksessa ovat kaikki aktiiviset siivoojat nimen mukaan aakkosjärjestyksessä **(oletus: järjestys)**, myös ne, joilla ei ole sinä päivänä keikkoja. Jokaisella siivoojalla on tieto, onko hän poissa sinä päivänä.
- **AC-13:** Kun päivänäkymä haetaan, niin jokaisen siivoojan alla ovat hänen sen päivän keikkansa alkuajan mukaan järjestettynä. Jokaisesta keikasta on tunniste, asiakkaan nimi, kunta ja alue, alkuaika, kesto, loppuaika, sisäänpääsytapa ja tila. Keikka näkyy sen tekijän rivillä myös tilassa `NEEDS_ACTION`.
- **AC-14:** Kun päivä puuttuu pyynnöstä, niin palautetaan demopäivä (ti 8.12.2026, P-007). Kun päivä on virheellinen (esim. "2026-13-40"), niin vastaus on validointivirhe. Kun päivällä ei ole keikkoja (esim. viikonloppu), niin siivoojat palautetaan ilman keikkoja. **(oletus)**
- **AC-15:** Kun Laura K.:n poissaolo ti 8.12.–ke 9.12. on kirjattu ja tiistain päivänäkymä haetaan, niin Laura K. on merkitty poissa olevaksi, ja hänen kaksi tiistain keikkaansa (Lauttasaari 9.00 ja Leppävaara 12.30) ovat hänen rivillään tilassa `NEEDS_ACTION`.

**Työjono (`GET /api/queue`)**
- **AC-16:** Kun työjono haetaan, niin siinä ovat kaikki tilassa `NEEDS_ACTION` olevat keikat kaikilta päiviltä järjestettynä päivän ja alkuajan mukaan, aikaisin ensin. Tasatilanteessa järjestys ratkeaa keikan tunnisteen mukaan. **(oletus: kiireellisin = aikaisin alkava, tasatilanteen järjestys)** Jokaisesta keikasta on tunniste, päivä, alkuaika, kesto, asiakkaan nimi, kunta ja alue, sisäänpääsytapa, tila ja poissa olevan tekijän nimi. Kun jonossa ei ole keikkoja, niin vastaus on tyhjä lista.
- **AC-17 (skenaario):** Kun alkutilan demoon kirjataan Laura K.:n poissaolo ti 8.12.–ke 9.12., niin kirjaus palauttaa täsmälleen neljä keikkaa, ja työjono sisältää ne tässä järjestyksessä: ti 9.00 Lauttasaari, ti 12.30 Leppävaara, ke 9.00 Kerava, ke 13.00 Nurmijärvi (suunnitelman luku 9).

**Käyttöliittymä** *(käsin)*
- **AC-18:** Kun sovellus avataan, niin päivänäkymä näyttää demopäivän: jokainen aktiivinen siivooja on omalla rivillään, ja keikat ovat aikajanalla alku- ja loppuaikansa kohdalla. Keikan lohkossa näkyy vähintään asiakkaan nimi ja alue, ja tilat erottuvat väreinä. Värien selitys näkyy näkymässä. Poissa oleva siivooja on merkitty rivillään tekstillä "Poissa". Bannerin demopäivä ja "Nollaa demo" säilyvät (spec 001).
- **AC-19:** Kun päivänäkymässä painetaan edellinen- tai seuraava-painiketta, niin näkymä vaihtuu edelliseen tai seuraavaan arkipäivään välillä ti 8.12.–pe 18.12.2026, ja valittu päivä näkyy muodossa "ke 9.12.2026". Välin ensimmäisenä päivänä edellinen-painike ja viimeisenä päivänä seuraava-painike ovat poissa käytöstä. (Päivän vaihto: kehittäjän päätös 2026-12-02. Rajaus arkipäiviin ja keikkojen aikaväliin: **(oletus)**.)
- **AC-20:** Kun painetaan "Ilmoita poissaolo", niin sovelluksen oma modaali (P-020) kysyy siivoojan (aktiivisten siivoojien lista), alkupäivän (oletuksena demopäivä) ja loppupäivän (oletuksena sama kuin alkupäivä). Modaalissa ei ole kenttää syylle. Kun kaikki tiedot on valittu, niin modaali näyttää vaikutuksen ennen vahvistusta: keikkojen määrän ja päivät (esim. "4 keikkaa: ti 8.12. ja ke 9.12.") sekä listan keikoista. Jos tarkistus epäonnistuu (AC-5–AC-7), niin virheen syy näkyy modaalissa, ja vahvistus on estetty.
- **AC-21:** Kun poissaolo vahvistetaan, niin modaali sulkeutuu, käyttäjä saa ilmoituksen (esim. "Poissaolo kirjattu. 4 keikkaa siirtyi työjonoon."), ja päivänäkymä, laskuri ja työjono päivittyvät ilman sivun uudelleenlatausta. Vahvistuspainike on poissa käytöstä kirjauksen ajan. Jos käyttäjä peruu, mitään ei tallenneta.
- **AC-22:** Kun työjonossa on keikkoja, niin jokainen näkyy korttina, jossa ovat asiakas, päivä ja aika, kunta, sisäänpääsytapa suomeksi (esim. "Avain toimistolla") ja tila "Vaatii toimenpiteen", kiireellisin ensin. Päivänäkymän ylälaidan laskuri näyttää "n keikkaa vaatii toimenpiteen", jossa n on työjonon kaikkien keikkojen määrä kaikilta päiviltä. Kun jono on tyhjä, niin näkyy teksti "Ei toimenpiteitä vaativia keikkoja". **(oletus: laskuri kattaa kaikki päivät, tyhjän jonon teksti)**

## Poikkeustilanteet
Suunnitelman poikkeuksista P1–P4 ja P6 eivät kuulu tähän speciin (ks. rajaus). P5:stä tässä specissä on vain se osa, että monipäiväinen poissaolo siirtää kaikki välin keikat jonoon. Muut ovat tämän specin omia poikkeuksia.

| Tunnus | Tilanne | Odotettu käytös | Liittyvät AC:t |
|---|---|---|---|
| P5 (osittain) | Monipäiväinen poissaolo | Loppupäivä on pakollinen, ja kaikki välin keikat siirtyvät jonoon. Kooste ja avoin loppupäivä → 009. | AC-2, AC-5, AC-16 |
| E1 | Päällekkäinen poissaolo samalle siivoojalle | Kirjaus hylätään, ja syy näytetään. Mitään ei muuteta. | AC-7, AC-10, AC-20 |
| E2 | Virheelliset päivät (loppu ennen alkua, alku menneisyydessä, loppu puuttuu) | Kirjaus hylätään, ja syy näytetään. | AC-5, AC-20 |
| E3 | Tuntematon tai ei-aktiivinen siivooja | Kirjaus hylätään. | AC-6 |
| E4 | Poissaolo ilman keikkoja välillä | Poissaolo tallennetaan, ja vaikutus on "0 keikkaa". | AC-8, AC-20 |
| E5 | Käyttäjä vahvistaa kahdesti nopeasti (tuplaklikkaus) | Painike on poissa käytöstä kirjauksen ajan. Rajapinta hylkää toisen kirjauksen päällekkäisenä. | AC-10, AC-21 |
| E6 | Rajapinta ei vastaa tai palauttaa odottamattoman virheen | Modaali pysyy auki, ja käyttäjä näkee virheilmoituksen "Poissaolon kirjaus epäonnistui". Päivänäkymä näyttää virheilmoituksen eikä tyhjää aikajanaa. **(oletus)** | AC-20, AC-21 |
| E7 | Vahvistetulla sijaisella on keikka (`REASSIGNED`), ja hän sairastuu | Keikka palaa jonoon tilaan `NEEDS_ACTION`. Esimerkkidatassa tilannetta ei ole ennen specia 004. **(oletus)** | AC-2 |

## Säännöt ja oletukset
- Poissaolosta tallennetaan vain siivooja, alku- ja loppupäivä, kirjausaika ja kirjaaja. Ei syytä tai diagnoosia (lähde: P-009, suunnitelman luku 6, CLAUDE.md).
- Kirjaajana tallennetaan kiinteä arvo "Työnjohtaja", koska kirjautumista ei ole (lähde: P-008). **(oletus: arvo)**
- Kirjausaika on palvelimen todellinen kellonaika, vaikka demopäivä on kiinteä. **(oletus)**
- Loppupäivä on pakollinen. Avoin loppupäivä kuuluu speciin 009 (lähde: kehittäjän päätös 2026-12-02).
- Poissaolo koskee kokonaisia päiviä, ja alku- ja loppupäivä kuuluvat poissaoloon (lähde: suunnitelman luku 6, spec 002 AC-5).
- Alkupäivä ei voi olla ennen demopäivää. **(oletus)** Loppupäivälle ei ole ylärajaa. Jos se on keikkojen aikavälin (pe 18.12.) jälkeen, vaikutus koskee vain olemassa olevia keikkoja. **(oletus)**
- Poissaolo vaikuttaa siivoojan keikkoihin tiloissa `SCHEDULED`, `REASSIGNED` ja `RESCHEDULED`. Keikat siirtyvät tilaan `NEEDS_ACTION` (lähde: suunnitelman luvut 3 ja 6. `REASSIGNED` **(oletus)**. `RESCHEDULED`: kehittäjän päätös 2026-12-03, spec 005 M-3).
- Keikan tekijää ei vaihdeta poissaolon kirjauksessa. Tekijä vaihtuu vasta, kun sijainen vahvistetaan (spec 004) (lähde: suunnitelman luku 3 kohta 5). **(oletus)**
- Päällekkäinen poissaolo samalle siivoojalle estetään (lähde: kehittäjän päätös 2026-12-02).
- Poissaoloa ei voi perua tai muokata. Korjaus tehdään nollaamalla demo (lähde: kehittäjän päätös 2026-12-02).
- Työjono on järjestetty kiireellisimmästä alkaen, eli päivän ja alkuajan mukaan (lähde: suunnitelman luku 3 kohta 3). Tasatilanne tunnisteen mukaan. **(oletus)**
- Päivänäkymässä voi vaihtaa päivää. Oletuksena näytetään demopäivä (lähde: kehittäjän päätös 2026-12-02, P-007). Päivän vaihto rajataan arkipäiviin välillä ti 8.12.–pe 18.12.2026, jolle esimerkkidatassa on tulevia keikkoja (spec 001). **(oletus)**
- Aikajana tehdään CSS-gridillä ilman kalenterikirjastoa (lähde: P-004, suunnitelman luku 8).
- Kirjausmodaali tehdään samalla `<dialog>`-pohjaisella ratkaisulla kuin nollauksen vahvistus (lähde: P-020).
- Käyttöliittymän tekstit ovat suomeksi, ja sisäänpääsytavat näytetään suomeksi: "Asiakas avaa", "Avain toimistolla", "Avain siivoojalla" ja "Avainboksi" (lähde: CLAUDE.md, suunnitelman luku 14). **(oletus: tarkat tekstit)**
- Poissaolon kirjausta ei vielä kirjata tapahtumalokiin, koska loki toteutetaan specissä 004. Sama ratkaisu tehtiin nollauksen kohdalla (spec 001). **(oletus)**
- Viestejä ei lähetetä poissaolon kirjauksessa. Viestiluonnokset tehdään vasta sijaisen vahvistuksessa (lähde: suunnitelman luku 3 kohta 6).

## Avoimet kysymykset
- **Tapahtumaloki:** kirjataanko poissaolo tapahtumalokiin vasta specissä 004 (kuten nollaus specissä 001), vai kirjoitetaanko `audit_event`-rivi jo tässä specissä, jolloin spec 004 tekee vain lokin näkymän ja rajapinnan? Taulu on jo olemassa.
- **`REASSIGNED`-keikat (AC-2, E7):** palaako sijaiselle vahvistettu keikka jonoon, jos sijainen itse sairastuu? Vai jätetäänkö tämä P6:n (spec 009) yhteyteen?
- **Versionumero (AC-4):** kasvaako versionumero jo poissaolon kirjauksessa? Tämä on edellytys sille, että spec 007 tunnistaa vanhentuneen ehdotusnäkymän.
- **Alkupäivä menneisyydessä (AC-5):** estetäänkö jälkikäteen tehty kirjaus (esim. eilinen poissaolo)? Menneet keikat ovat `DONE`-tilassa, joten kirjauksella ei olisi vaikutusta.
- **Laskuri (AC-22):** näyttääkö laskuri kaikkien päivien toimenpidettä vaativat keikat vai vain valitun päivän?
- **Kirjaajan arvo:** riittääkö kiinteä "Työnjohtaja"?
