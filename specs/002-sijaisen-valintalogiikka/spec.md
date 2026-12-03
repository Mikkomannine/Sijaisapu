---
id: 002
nimi: Sijaisen valintalogiikka – karsinta, pisteytys, matka-aika
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
suunnitelman_luvut: [5]
---

# 002 – Sijaisen valintalogiikka – karsinta, pisteytys, matka-aika

## Ongelma ja tavoite
Kun vakiosiivooja on poissa, työnjohtajan pitää löytää jokaiselle keikalle sijainen, jolla on aikaa ja jolle matka ja tauot sopivat. Käsin tämä tarkoittaa jokaisen siivoojan päivän läpikäyntiä, siirtymien arviointia ja sopimusehtojen muistamista kiireessä.

Tämä spec tuottaa järjestelmän ytimen: säännöt, jotka karsivat sopimattomat ehdokkaat syineen ja järjestävät sopivat painotetulla pisteytyksellä. Jokaisella pisteellä on selkokielinen perustelu (P-006: järjestelmä perustelee, ihminen päättää). Logiikka on puhtaita funktioita ilman tietokantaa tai HTTP:tä, jotta sen voi testata kattavasti yksikkötesteillä (suunnitelman luku 5).

**Tavoite on saavutettu, kun:**
- yhdelle keikalle saadaan sopivat ehdokkaat pisteineen ja perusteluineen sekä karsitut ehdokkaat syineen
- säännöt ja rajatapaukset on katettu yksikkötesteillä
- skenaarion "Laura K. sairastuu" lopputulokset (pääpolku, P1, P2 ja P3) toteutuvat esimerkkidatalla, ja niille on testit.

## Käyttäjä ja tilanne
- **Työnjohtaja** (välillisesti): näkee ehdotukset ja karsinnat specistä 004 alkaen. Hänen pitää ymmärtää jokainen perustelu ja karsintasyy ilman laskukaavoja.
- **Kehittäjä ja Claude Code:** käyttävät logiikkaa myöhemmissä speceissä (004 ehdotukset ja vahvistus, 005 siirto, 006 avainpoikkeus) ja säätävät painoja ja rajoja konfiguraatiosta.

## Rajaus
**Mukana:**
- Matka-aika-arvio rajapinnan `TravelEstimator` takana ja sen demototeutus (suunnitelman luku 5.3).
- Kovat ehdot eli karsinta, ja jokaiselle karsitulle syy (suunnitelman luku 5.1).
- Pisteytys 0–100 viidellä tekijällä ja jokaisesta tekijästä selkokielinen perustelu (suunnitelman luku 5.2).
- Ehdokkaan tiedot, joita myöhemmät specit tarvitsevat: arvioitu saapumis- ja alkamisaika, myöhästyminen, tieto oven avauksen varmistuksen tarpeesta (P2) ja tieto avaimen saatavuudesta (P3).
- Konfiguroitavat rajat ja painot.
- Skenaarion "Laura K. sairastuu" lopputulosten testit esimerkkidataa vasten (siirretty specistä 001).
- Esimerkkidatan säätö, jos skenaarion lopputulokset eivät toteudu (kirjataan muutosehdotuksena, spec 001:n päätös).

**Ei mukana** (ja mihin specin se kuuluu, jos tiedossa):
- Rajapinta `GET /api/jobs/{id}/candidates` ja sijaispaneeli käyttöliittymässä → 004 (kehittäjän päätös 2026-12-02)
- Poissaolon kirjaus, keikkojen tilamuutokset ja työjono → 003
- Sijaisen vahvistus, aikataulun uudelleentarkistus vahvistuksessa ja oven avauksen kuittauksen valvonta (`422 DOOR_CONFIRMATION_REQUIRED`) → 004. Tämä spec vain kertoo, tarvitaanko kuittaus.
- Siirtoehdotukset ja peruutus, kun sijaista ei ole (P1) → 005. Tämä spec tuottaa tyhjän ehdotuslistan ja karsintasyyt.
- Avainpoikkeuksen vaihtoehdot (asiakas avaa tai siirto, P3) → 006. Tämä spec vain merkitsee avaimen saatavuuden.
- Versionumero ja rinnakkaiset muutokset (P4) → 007
- Monipäiväisen poissaolon kooste (P5) ja sijaisen perääntyminen (P6) → 009
- Kokonaisoptimointi useamman keikan yli ja "täytä kaikki automaattisesti" (suunnitelman luku 5.4, jatkokehitys)
- Oikea reitityspalvelu tai karttapalvelu (suunnitelman luku 2)

## Hyväksymiskriteerit
Kriteerit testataan pytestillä. AC-1–AC-23 ovat domain-logiikan yksikkötestejä ilman tietokantaa, ja AC-24–AC-27 ovat skenaariotestejä esimerkkidataa vasten.

**Matka-aika (suunnitelman luku 5.3)**
- **AC-1:** Kun matka-aika arvioidaan kahden koordinaattipisteen välille, niin se on linnuntie (km) × 1,3 / 35 km/h × 60 min + 5 min pysäköinti, pyöristettynä ylöspäin seuraavaan viiteen minuuttiin.
- **AC-2:** Kun lähtö- ja kohdepiste ovat samat, niin matka-aika on 5 min (pelkkä pysäköinti). **(oletus)**
- **AC-3:** Kun kohteen sisäänpääsytapa on "avain toimistolla" (`KEY_OFFICE`), niin ehdokkaan siirtymä lasketaan reittinä edellinen kohde tai koti → toimisto (Pitäjänmäki) → kohde. Kumpikin osuus arvioidaan erikseen AC-1:n kaavalla, ja siirtymä on osuuksien summa. **(oletus: kummallekin osuudelle oma pysäköinti)**
- **AC-4:** Kun logiikka tarvitsee matka-ajan, niin se saadaan `TravelEstimator`-rajapinnan kautta. Testissä rajapinnan voi korvata toteutuksella, joka palauttaa kiinteät matka-ajat, ja karsinta ja pisteytys käyttävät niitä.

**Karsinta (suunnitelman luku 5.1)**
- **AC-5:** Kun ehdokas on poissa keikan päivänä, niin hänet karsitaan syyllä "Poissa". Muita syitä ei tällöin listata. **(oletus)**
- **AC-6:** Kun ehdokkaalla ei ole keikkoja ennen tätä keikkaa samana päivänä, niin hän lähtee kotoa aikaisintaan oman työpäivänsä alussa, ja aikaisin mahdollinen alku on max(suunniteltu alku, työpäivän alku + siirtymä kotoa). **(oletus: lähtö kotoa työpäivän alussa)**
- **AC-7:** Kun ehdokkaalla on keikka ennen tätä keikkaa samana päivänä, niin aikaisin mahdollinen alku on max(suunniteltu alku, edellisen keikan loppu + siirtymä + 30 min tauko). Rajatapaus: jos edellinen keikka loppuu niin, että alku osuu täsmälleen suunniteltuun alkuun, myöhästyminen on 0 min.
- **AC-8:** Kun ehdokkaalla on keikka tämän keikan jälkeen samana päivänä, niin keikan loppu (aikaisin mahdollinen alku + kesto) + siirtymä seuraavaan kohteeseen + 30 min tauko saa olla enintään seuraavan keikan alku. Muuten ehdokas karsitaan. Testataan rajatapauksilla: täsmälleen yhtä suuri hyväksytään, ja minuutin ylitys karsitaan.
- **AC-9:** Kun keikka päättyisi myöhemmin kuin ehdokkaan työpäivän loppu (esimerkkidatassa klo 17), niin ehdokas karsitaan. Täsmälleen työpäivän loppuun päättyvä keikka hyväksytään.
- **AC-10:** Kun myöhästyminen (aikaisin mahdollinen alku − suunniteltu alku) olisi yli 120 min, niin ehdokas karsitaan. Täsmälleen 120 min hyväksytään. Raja on konfiguroitava. **(oletus: 120 min)**
- **AC-11:** Kun ehdokkaan päivän keikkojen kestojen summa tämän keikan kanssa olisi yli hänen päivän enimmäistyöaikansa (esimerkkidatassa 8 h), niin ehdokas karsitaan. Täsmälleen enimmäismäärä hyväksytään. Siirtymiä ja taukoja ei lasketa työaikaan. **(oletus)**
- **AC-12:** Kun siirtymä edellisestä kohteesta tai kotoa tähän kohteeseen on yli 45 min, niin ehdokas karsitaan. Täsmälleen 45 min hyväksytään. Avaimen noudossa raja koskee koko reittiä toimiston kautta (AC-3). Raja on konfiguroitava. **(oletus: raja koskee koko reittiä)**
- **AC-13:** Kun kohteessa on lemmikki ja ehdokkaalla on merkintä "ei lemmikkikohteisiin", niin ehdokas karsitaan syyllä "Ei lemmikkikohteisiin". Merkinnän taustasyytä ei tallenneta eikä näytetä (kehittäjän päätös 2026-12-02). Ilman lemmikkiä sama ehdokas ei karsiudu tämän säännön takia.
- **AC-14:** Kun ehdokas rikkoo useampaa ehtoa (poissaoloa lukuun ottamatta), niin kaikki rikotut ehdot listataan syiksi. Jokainen syy on suomenkielinen ja kertoo luvut, esimerkiksi "Siirtymä 55 min (enintään 45 min)" tai "Myöhästyisi 150 min (enintään 120 min)". **(oletus)**

**Pisteytys (suunnitelman luku 5.2)**
- **AC-15:** Kun ehdokas on käynyt kohteessa (keikka tilassa `DONE` ja hän on ollut sen tekijä) viimeisen 12 viikon aikana ennen keikan päivää, niin "Tuttu kohde" antaa 10 pistettä käyntiä kohden, enintään 30 pistettä. Perustelu kertoo käyntien määrän, esimerkiksi "Käynyt kohteessa 3 kertaa". Ilman käyntejä pisteet ovat 0. (kehittäjän päätös 2026-12-02: porrastus käyntimäärän mukaan; 10 p/käynti **(oletus)**)
- **AC-16:** Kun ehdokkaan siirtymä kohteeseen (AC-3:n reitti mukaan lukien) on n min, niin "Siirtymä" antaa 25 − n / 2 pistettä, kuitenkin vähintään 0. Perustelu on esimerkiksi "Siirtymä 12 min". (kehittäjän päätös 2026-12-02: lisäsiirtymä = matka edellisestä kohteesta tai kotoa tähän kohteeseen)
- **AC-17:** Kun ehdokkaan myöhästyminen on n min, niin "Täsmällisyys" antaa 25 − n / 4 pistettä, kuitenkin vähintään 0. Perustelu on "Alkaa ajallaan", kun n = 0, ja muuten esimerkiksi "Alkaa 45 min myöhässä (klo 13.15)".
- **AC-18:** Kun sisäänpääsytapa ei vaadi avaimen noutoa (`CUSTOMER_OPENS`, `KEYBOX`, tai `KEY_WITH_CLEANER` ja avaimen haltija on ehdokas itse), niin "Avain" antaa 10 pistettä. Kun avain noudetaan toimistolta (`KEY_OFFICE`), pisteet ovat 4, ja perustelu kertoo noudon viemän lisäajan, esimerkiksi "Avain: nouto toimistolta +15 min". Lisäaika on AC-3:n reitin ja suoran reitin erotus. **(oletus: lisäajan määritelmä)**
- **AC-19:** Kun ehdokkaalla on päivällä jo keikkoja yhteensä m min ja hänen enimmäistyöaikansa on M min, niin "Kuormitus" antaa 10 × (1 − m / M) pistettä. Perustelu on esimerkiksi "Päivällä jo 2 h 30 min keikkoja" tai "Ei muita keikkoja päivällä". **(oletus: kaava)**
- **AC-20:** Kun sopivat ehdokkaat järjestetään, niin järjestys on kokonaispisteiden mukaan laskeva. Kokonaispisteet ovat tekijöiden summa (0–100), ja jokaisen tekijän pisteet ja perustelu ovat tuloksessa erikseen. Tasapisteissä järjestys ratkeaa pienemmän myöhästymisen, sitten lyhyemmän siirtymän ja lopuksi siivoojan tunnisteen mukaan. **(oletus: tasapisteiden järjestys)**
- **AC-21:** Kun samat syötteet annetaan kahdesti, niin tulos on täsmälleen sama (sama järjestys, pisteet, perustelut ja karsintasyyt). Kun konfiguraation rajaa tai painoa muutetaan (esim. siirtymän enimmäisraja 45 → 30 min tai "Tuttu kohde" -tekijän maksimi), niin tulos muuttuu sen mukaisesti.

**Poikkeusten tiedot myöhemmille speceille**
- **AC-22 (P2):** Kun kohteen sisäänpääsytapa on "asiakas avaa" (`CUSTOMER_OPENS`) ja ehdokkaan myöhästyminen on yli 30 min, niin ehdokkaan tiedoissa on merkintä "oven avauksen varmistus tarvitaan". Testataan arvoilla 29, 30 ja 31 min: merkintä tulee vain arvolla 31. Muilla sisäänpääsytavoilla merkintää ei tule myöhästymisestä riippumatta.
- **AC-23 (P3):** Kun sisäänpääsytapa on "avain siivoojalla" (`KEY_WITH_CLEANER`) ja avaimen haltija ei ole ehdokas itse, niin ehdokas ei karsiudu, mutta hänen tiedoissaan on merkintä "avain ei saatavilla", ja "Avain" antaa 0 pistettä perustelulla "Avain ei saatavilla". **(oletus: 0 pistettä ja merkintä myös silloin, kun haltija ei ole poissa)**

**Skenaario "Laura K. sairastuu"** (suunnitelman luku 9, esimerkkidata specistä 001)

Skenaariotesteissä Laura K. on poissa ti 8.12. ja ke 9.12.2026, eikä yhtään sijaista ole vielä vahvistettu, ellei kriteeri toisin sano. **(oletus)**
- **AC-24 (pääpolku):** Kun Lauttasaaren keikalle (ti 9.00) haetaan ehdokkaat, niin paras ehdokas on Sari T., hänen perusteluissaan on "Käynyt kohteessa 3 kertaa", ja hän alkaa ajallaan.
- **AC-25 (P2):** Kun Leppävaaran keikalle (ti 12.30) haetaan ehdokkaat, niin paras ehdokas ehtii aloittaa vasta klo 13.15 (myöhästyminen 45 min), ja hänellä on merkintä "oven avauksen varmistus tarvitaan". Sama tulos pätee myös silloin, kun Sari T. on vahvistettu Lauttasaaren keikalle (suunnitelman luku 3, kohta 7: ehdotukset lasketaan uudelleen). **(oletus: tulos pätee kummassakin tilassa)**
- **AC-26 (P3):** Kun Keravan keikalle (ke 9.00) haetaan ehdokkaat, niin jokaisella sopivalla ehdokkaalla on merkintä "avain ei saatavilla".
- **AC-27 (P1):** Kun Nurmijärven keikalle (ke 13.00) haetaan ehdokkaat, niin sopivia ehdokkaita ei ole, ja jokaisella karsitulla siivoojalla on vähintään yksi karsintasyy.

## Poikkeustilanteet
| Tunnus | Tilanne | Odotettu käytös | Liittyvät AC:t |
|---|---|---|---|
| P1 | Sopivaa sijaista ei ole | Ehdokaslista on tyhjä, ja jokaisen karsitun syyt ovat saatavilla. Siirto ja peruutus kuuluvat specciin 005. | AC-14, AC-27 |
| P2 | Asiakas avaa oven, ja sijainen ehtii yli 30 min myöhässä | Ehdokkaalla on merkintä "oven avauksen varmistus tarvitaan". Vahvistuksen esto (422) kuuluu specciin 004. | AC-22, AC-25 |
| P3 | Avain on sairastuneella vakiosiivoojalla | Ehdokkaita ei karsita, mutta jokainen merkitään "avain ei saatavilla". Vaihtoehdot kuuluvat specciin 006. | AC-23, AC-26 |
| E1 | Ehdokkaalla ei ole muita keikkoja päivällä | Siirtymä lasketaan kotoa, eikä seuraavan keikan ehtoa tarkisteta. Kuormitus antaa täydet pisteet. | AC-6, AC-19 |
| E2 | Keikka on ehdokkaan kahden keikan välissä | Tarkistetaan sekä edellinen (alku) että seuraava (loppu) keikka. | AC-7, AC-8 |
| E3 | Keikan nykyinen tekijä (poissa oleva vakiosiivooja) | Hän ei ole ehdokas lainkaan, eikä näy karsituissa. **(oletus)** | AC-5 |
| E4 | Ei-aktiivinen siivooja | Ei ole ehdokas, eikä näy karsituissa. **(oletus)** | – |
| E5 | Pisteet menisivät negatiivisiksi (pitkä siirtymä tai myöhästyminen) | Tekijän pisteet ovat vähintään 0. Käytännössä karsinnan rajat estävät tämän oletusarvoilla. | AC-16, AC-17 |

## Säännöt ja oletukset
- Logiikka on puhtaita funktioita ilman tietokantaa tai HTTP:tä (lähde: suunnitelman luku 5, CLAUDE.md).
- Kovat ehdot karsivat, pisteytys järjestää, ja jokaisella pisteellä on näkyvä perustelu. Ihminen tekee valinnan (lähde: P-006).
- Kohteiden väliin varataan aina 30 min tauko (lähde: suunnitelman luku 5.1).
- Keikka saa päättyä viimeistään siivoojan työpäivän lopussa, oletuksena klo 17 (lähde: suunnitelman luku 5.1 **(oletus)**). Raja luetaan siivoojan tiedoista (spec 001).
- Myöhästyminen enintään 120 min, konfiguroitava (lähde: suunnitelman luku 5.1 **(oletus)**).
- Päivän työaika keikkoineen enintään 8 h, luetaan siivoojan tiedoista (lähde: suunnitelman luku 5.1 **(oletus)**). Työaikaan lasketaan vain keikkojen kestot. **(oletus)**
- Siirtymä enintään 45 min, konfiguroitava (lähde: suunnitelman luku 5.1). Raja koskee vain saapumista kohteeseen, ei siirtymää kohteesta seuraavaan. Seuraavan keikan siirtymä vaikuttaa vain aikatauluehtoon (AC-8). **(oletus)**
- Ehdokas lähtee kotoa aikaisintaan työpäivänsä alussa. **(oletus)**
- Ehdokkaan päivän keikoiksi lasketaan hänelle merkityt keikat, jotka ovat tilassa `SCHEDULED`, `REASSIGNED` tai `RESCHEDULED`, tätä keikkaa lukuun ottamatta. **(oletus)** (`RESCHEDULED`: spec 005, M-1)
- Pisteytyksen painot: Tuttu kohde 30, Siirtymä 25, Täsmällisyys 25, Avain 10, Kuormitus 10. Painot ovat konfiguraatiossa (lähde: suunnitelman luku 5.2).
- "Tuttu kohde" lasketaan menneistä keikoista, joiden tila on `DONE`, 12 viikon ajalta (lähde: suunnitelman luvut 5.2 ja 6). Porrastus käyntimäärän mukaan (lähde: kehittäjän päätös 2026-12-02). 10 pistettä käynniltä. **(oletus)**
- Esimerkkidatan historia on 8 viikkoa, joten 12 viikon ikkuna kattaa käytännössä koko historian (spec 001).
- "Siirtymä"-tekijän lisäsiirtymä on matka edellisestä kohteesta tai kotoa tähän kohteeseen avaimen nouto mukaan lukien (lähde: kehittäjän päätös 2026-12-02).
- Lemmikkikarsinnan syy näytetään yleisenä "Ei lemmikkikohteisiin", eikä merkinnän taustasyytä tallenneta (lähde: kehittäjän päätös 2026-12-02, suunnitelman luku 5.1).
- Oven avauksen varmistus tarvitaan, kun asiakas avaa oven ja myöhästyminen on yli 30 min (lähde: suunnitelman luku 4 P2, sopimusehtojen kohta 3).
- Matka-aika: linnuntie × 1,3 / 35 km/h × 60 + 5 min, pyöristys ylös 5 minuuttiin. Koordinaatit ovat postinumeroalueen keskipisteitä. Toimisto on Pitäjänmäellä (lähde: suunnitelman luku 5.3, spec 001).
- Kellonaikaa ei simuloida: kaikki demopäivän keikat ovat vielä edessä (lähde: spec 001).
- Jos skenaariokriteerit AC-24–AC-27 eivät toteudu nykyisellä esimerkkidatalla, dataa säädetään. Säätö kirjataan tiedostoon `specs/002-sijaisen-valintalogiikka/muutokset.md`, ja kehittäjä päättää siitä (lähde: spec 001, kehittäjän päätös 2026-12-02).

## Avoimet kysymykset
- **Oletusarvot:** "Tuttu kohde" 10 p/käynti, kuormituksen kaava 10 × (1 − m / M) ja tasapisteiden järjestys (AC-15, AC-19, AC-20). Sopivatko?
- **Avaimen nouto ja 45 min raja (AC-3, AC-12):** lasketaanko raja koko reitistä toimiston kautta? Tämä karsii käytännössä kaikki kaukaiset `KEY_OFFICE`-kohteet (esim. Nurmijärvi), mikä tukee skenaarion P1:tä. Saako noutoon kulua pysäköinnin lisäksi asiointiaikaa toimistolla?
- **P3 (AC-23):** saako ehdokas "Avain"-tekijästä 0 pistettä, kun avain ei ole saatavilla? Entä jos avaimen haltija ei ole poissa (esim. P6:ssa): onko avain silloin saatavilla noudettuna haltijalta?
- **Skenaarion tila (AC-25):** pitääkö Leppävaaran P2-tuloksen (+45 min) toteutua myös sen jälkeen, kun Sari T. on vahvistettu Lauttasaaren keikalle? Arvioija kokeilee keikat todennäköisesti tässä järjestyksessä.
- **Karsintasyiden määrä (AC-5, AC-14):** listataanko kaikki rikotut ehdot (paitsi poissaolon kohdalla), vai riittääkö ensimmäinen?
- **Ensimmäinen keikka (AC-6):** lähteekö ehdokas kotoa aikaisintaan työpäivän alussa (klo 8), eli voiko klo 8.00 alkava keikka myöhästyä kotimatkan verran?
