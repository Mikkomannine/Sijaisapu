# 005 – Muutosehdotukset

## M-1 Siirretty keikka varaa siivoojan ajan (spec 002, design, 2026-12-03)

**Havainto:** specin 002 säännön mukaan "ehdokkaan päivän keikoiksi lasketaan hänelle merkityt keikat, jotka ovat tilassa `SCHEDULED` tai `REASSIGNED`" **(oletus)**. Koodissa sääntö on `_BUSY_STATUSES` (`domain/feasibility.py`). Spec 005 tuo tilan `RESCHEDULED`. Ilman muutosta siirretty keikka ei varaisi tekijänsä aikaa:
- sama aika voitaisiin ehdottaa toiselle siirrolle (esim. Keravan ja Nurmijärven keikat molemmat Lauralle to 10.12. päällekkäin)
- sijaisehdotukset (spec 004) pitäisivät siivoojaa vapaana
- specin 005 AC-15:n uudelleentarkistus ei huomaisi varattua aikaa.

**Ehdotus:** specin 002 sääntöön lisätään tila `RESCHEDULED`: "… tilassa `SCHEDULED`, `REASSIGNED` tai `RESCHEDULED` …". Koodissa `_BUSY_STATUSES` saa saman arvon, ja testi `test_rescheduled_job_is_busy` lisätään.

**Vaikutus:** yksi sääntörivi specissä 002 ja yksi rivi koodissa. Nykyiset tulokset eivät muutu, koska ennen specin 005 toteutusta `RESCHEDULED`-keikkoja ei ole.

**Päätös:** Hyväksytty. Specin 002 sääntö ja `_BUSY_STATUSES` päivitetään, ja testi lisätään (kehittäjän päätös 2026-12-03, M-1).

## M-2 Viestien virhekoodi siirretyille ja perutuille keikoille (spec 004 AC-17, design, 2026-12-03)

**Havainto:** specin 004 AC-17 hylkää viestiluonnosten haun ja lähetyksen koodilla `JOB_NOT_REASSIGNED`, kun keikka ei ole tilassa `REASSIGNED`. Specin 005 AC-24 laajentaa viestit tiloihin `RESCHEDULED` ja `CANCELLED_COMPANY` ja jättää koodin designiin (specin 005 avoin kysymys).

**Vaihtoehdot:**
1. **Uusi koodi `JOB_HAS_NO_MESSAGES`** (409, "Keikalla ei ole lähetettäviä viestejä.") korvaa koodin `JOB_NOT_REASSIGNED`. Specin 004 AC-17 päivitetään: "Kun keikka ei ole tilassa `REASSIGNED`, `RESCHEDULED` tai `CANCELLED_COMPANY`, … (409, `JOB_HAS_NO_MESSAGES`)". Specin 004 testi `test_ac17_messages_need_reassigned_job` päivitetään.
2. **Koodi `JOB_NOT_REASSIGNED` pidetään.** Specin 004 kriteeri ei muutu, mutta koodin nimi on harhaanjohtava, kun myös siirretyllä keikalla on viestit.

**Suositus:** vaihtoehto 1. Koodi kertoo syyn kaikissa tiloissa, ja frontend ei käytä koodia mihinkään (se näyttää `detail`-tekstin). Designissa on käytetty tätä vaihtoehtoa.

**Vaikutus:** specin 004 AC-17:n teksti, `JobErrorCode`-enumin yksi arvo vaihtuu, generoidut tyypit ja yksi testi.

**Päätös:** Hyväksytty. Specin 004 AC-17:n teksti ja koodi päivitetään, ja testi tarkistaa uuden koodin (kehittäjän päätös 2026-12-03, M-2).

## M-3 Poissaolo siirtää myös siirretyn keikan jonoon (spec 003 AC-2, design, 2026-12-03)

**Havainto:** specin 003 AC-2:n mukaan poissaolo siirtää jonoon vain tiloissa `SCHEDULED` ja `REASSIGNED` olevat keikat. Jos siirretyn keikan (`RESCHEDULED`) tekijä kirjataan myöhemmin poissaolevaksi, keikka jää hänelle, eikä kukaan huomaa sitä. Esimerkki: Nurmijärven keikka siirretään Lauralle to 10.12., ja Lauran poissaolo jatkuu myöhemmin torstaihin (uutena poissaolona to 10.12.). Tämä oli specin 005 avoin kysymys.

**Vaihtoehdot:**
1. **Laajennetaan sääntöä:** specin 003 AC-2:een ja sääntöihin lisätään tila `RESCHEDULED`. Koodissa `AFFECTED_STATUSES` (`domain/absences.py`) saa saman arvon. Testit `test_absence_affects_rescheduled_job` (domain) ja `test_api_absence_moves_rescheduled_job_to_queue` (API) lisätään.
2. **Jätetään havainnoksi:** demon skenaariossa tilanne ei synny, ja se kirjataan jatkokehitykseksi.

**Suositus:** vaihtoehto 1. Muutos on yksi rivi ja kaksi testiä, ja se estää hiljaisen virheen. Siirretty keikka on tekijänsä tavallinen keikka samalla tavalla kuin vahvistettu sijaisuus, joka on jo mukana (spec 003, oletus).

**Vaikutus:** specin 003 AC-2:n ja säännön teksti, yksi rivi koodissa ja kaksi testiä. Jos ehdotus hylätään, designin rivit, joissa on maininta "vain jos M-3 hyväksytään", jätetään pois.

**Päätös:** Hyväksytty. Specin 003 AC-2 ja säännöt päivitetään, `AFFECTED_STATUSES` saa arvon `RESCHEDULED`, ja testit lisätään (kehittäjän päätös 2026-12-03, M-3).

## M-4 Specin 004 käsin tehtävän tarkistuslistan kohdat 1 ja 8 (design 004, design, 2026-12-03)

**Havainto:** specin 005 datasäätö (Laura K.:n torstai- ja perjantai-iltapäivät vapaiksi, `seed/scenario.py`) ja M-5:n generaattori muuttavat esimerkkidataa. Skenaarion tulokset ja testit pysyvät (ks. designin riskit ja M-5), mutta specin 004 designin käsin tehtävän tarkistuslistan kaksi kohtaa eivät enää täsmää:
- **Kohta 8:** esimerkissä on Olli S.:n poissaolo ke 9.12. ja keikka Koti Vainio klo 8.30, jolla on 4 sopivaa. Uudessa datassa tätä keikkaa ei ole.
- **Kohta 1:** Sari T. on kohdan mukaan Lauttasaaren ainoa sopiva, ja karsittuja on 10. Uudessa datassa sopivia on kaksi.

**Ehdotus** (M-5-data ja specin 005 molemmat lukitukset, tarkistettu prototyypillä):
- **Kohta 8:** "Kirjaa Anna M.:n poissaolo to 10.12. ja avaa Koti Tuominen (to 10.12. klo 13.00) → kolme parasta korttina ja 'Näytä kaikki sopivat (4)', jossa neljäs (Hanna J.)." Keikalla on 4 sopivaa: Ville E., Tiina P., Jussi R. ja Hanna J.
- **Kohta 1:** "Sari näkyy parhaana palkkeineen ('Käynyt kohteessa 3 kertaa'), Hanna J. toisena, ja 'Näytä karsitut (9)' avautuu."

Esimerkit tarkistetaan vielä toteutetulla generaattorilla ennen kuin tarkistuslista päivitetään. Muutos tehdään samassa tehtävässä kuin datasäätö.

**Vaikutus:** kaksi riviä specin 004 designissa. Ei koodia.

**Päätös:** Hyväksytty M-5-datan versiona 2026-12-03. Arvot tarkistetaan toteutetulla generaattorilla.

## M-5 Generaattorin satunnaisvirrat siivoojittain ja asiakkaittain (spec 001 ja P-018, design, 2026-12-03)

**Havainto:** generaattori (`seed/generator.py`) käyttää yhtä satunnaislukuvirtaa `random.Random(SEED)` kiinteässä kutsujärjestyksessä (P-018). Siksi mikä tahansa skenaarion lukitus muuttaa koko datan. Prototyypissä Lauran torstai-iltapäivän lukitus muutti 135 asiakasta 170:stä ja noin 800 keikkaa noin 950:stä, ja yksi specin 004 testi kaatui (oletti keikan keston 150 min). Jokainen tuleva säätö (esim. specit 006 ja 009) aiheuttaisi saman. (Kehittäjän pyyntö 2026-12-03.)

**Ehdotus:** jokainen satunnainen arvo tulee omasta virrastaan, joka johdetaan siemenestä ja pysyvästä avaimesta: `random.Random(f"{SEED}:{avain}")`. Merkkijonosiemen tiivistetään SHA-512:lla, joten virta on sama jokaisella ajokerralla, eikä se riipu Pythonin hash-satunnaistuksesta.
1. **Siivoojan virta** `("cleaner", nimi, "patterns")`: arpoo siivoojan 10 keikkapaikan kiertomallin kiinteässä järjestyksessä (viikonpäivä, paikka) painotettuna nykyisillä määrillä (`PATTERN_COUNTS`). Malli arvotaan myös lukitulle paikalle, ja lukitus vain korvaa tuloksen, joten muiden paikkojen arvonnat eivät siirry.
2. **Asiakkaan virta** `("customer", siivooja, viikonpäivä, paikka, indeksi)`: asiakkaan tiedot, alkamisaika ja kesto.
3. **Asiakkaan sijaisvirta** `(… asiakkaan avain …, "substitutes")`: historian sijaiskeikkojen arvonta. Virta on erillinen, jotta tietojen muutos ei siirrä sijaisarvontoja.
4. **Kiertomallin vaihe** lasketaan paikan järjestysnumerosta (`slot_index % 4`), ei laskurista, joka riippuu muiden paikkojen malleista. Ilman tätä yksi lukitus siirsi noin 190 keikkaa.

Tunnisteet (`id`) jaetaan edelleen järjestyksessä, joten poistettu asiakas siirtää myöhempien tunnisteita. Testit hakevat rivit nimillä, joten tällä ei ole vaikutusta.

**Mitattu paikallisuus** (prototyyppi, Lauran torstai-iltapäivän lukitus):
| | Asiakkaita muuttui | Keikkoja muuttui |
|---|---|---|
| Nykyinen generaattori | 135 / 170 | noin 800 / 956 |
| M-5 | 2 (Lauran torstai-iltapäivän omat asiakkaat poistuvat) | 10 poistuu (heidän käyntinsä), 9 muuttuu (historian sijaiskeikkoja torstai-iltapäivinä) |

Jäljelle jäävät 9 muutosta johtuvat siitä, että sijaisen arvonta valitsee siivoojista, joiden paikka on sinä päivänä vapaa. Kun Lauran paikka vapautuu, valittavien lista muuttuu vain saman päivän saman paikan keikoissa.

**Vaikutus olemassa oleviin testeihin** (koko sarja, 390 testiä, ajettu prototyyppigeneraattorilla):
- **Pelkkä M-5:** 390 läpi, eikä yhtään testiä tarvitse muuttaa. Skenaariotestit (Sari T. paras Lauttasaaressa, Marko N. klo 13.15, Ville E. Keravalla, Nurmijärvellä ei sopivia ja specin 004 AC-24:n koko kulku) pysyvät, koska skenaarion keikat ja niitä tukevat paikat on lukittu.
- **M-5 ja specin 005 lukitukset:** 390 läpi. Specin 004 testi `test_ac13_assigned_job_adds_to_substitute_workload` menee läpi, koska Sarin tiistai-iltapäivän keikka on M-5-datassa 150 min. Testi olettaa silti satunnaisen keston, joten designin korjaus (kesto kannasta) kannattaa tehdä, vaikka se ei ole enää pakollinen.
- **Muuttuvat dokumentit, eivät testit:**
  - specin 004 designin käsin tehtävän tarkistuslistan kohdat 1 ja 8 (M-4)
  - specin 005 designin odotetut esimerkkiarvot
  - specin 001 designin satunnaisdataa kuvaavat luvut, jos sellaisia on.
- **Asiakasmäärä laskee 170:stä noin 155:een** (prototyypissä 157 ilman lukituksia ja 154 specin 005 kahdella lukituksella). Painotettu arvonta ei takaa tarkkoja määriä. Testin raja on 150–200 (spec 001 AC-5, "noin 180"), joten marginaali alarajaan on pieni. Jokainen tuleva "____"-lukitus vähentää asiakkaita.

**Vaihtoehto kiertomalleille:** yksi sekoitettu mallitaulukko kaikille 120 paikalle (oma virta `"patterns"`), ja lukitus korvaa vain oman paikkansa. Paikallisuus on sama (mitattu: 1 asiakas ja 19 / 9 keikkaa), ja asiakkaita oli 160 ilman lukituksia. Tämä ei ole siivoojakohtainen virta, ja lukitut paikat hävittävät arvottunsa mallin, joten määrät eivät tässäkään ole tarkat.

**Lisähavainto specin 005 AC-12:sta:** torstai-iltapäivän lukituksella Nurmijärven kolmas ehdotus riippui satunnaisesti vapaasta perjantai-iltapäivästä. Taulukkovariantilla ehdotuksia tuli vain kaksi, eli AC-12 ei toteutunut. Siksi design lukitsee myös Lauran perjantai-iltapäivän (`(LAURA_NAME, FRIDAY, SLOT_B): "____"`). M-5:n kanssa tämä ei vaikuta muuhun dataan. Tuloksena Nurmijärvelle tulee 3 ehdotusta (Laura to 10.12. ja pe 11.12. sekä täydennys ma 14.12.).

**Suositus:** M-5 siivoojakohtaisilla virroilla, kuten pyydetty. Asiakasmäärän alaraja tarkistetaan toteutuksessa. Jos raja käy ahtaaksi, `PATTERN_COUNTS`-painoja nostetaan tyhjien mallien kustannuksella (erillinen päätös).

**Vaikutus:** `seed/generator.py` (virrat, vaihe), P-018:n tarkennus uutena päätöksenä P-032 (EHDOTUS), specin 001 sääntö "Esimerkkidata on deterministinen" pysyy. Muutos kuuluu speciin 001, mutta se toteutetaan specin 005 ensimmäisenä tehtävänä ennen datasäätöä, jotta datasäätö tehdään kerran ja paikallisena.

**Päätös:** Hyväksytty. Generaattori saa siivoojakohtaiset virrat ja kiertomallin vaiheen laskenta muuttuu (kehittäjän päätös 2026-12-03, M-5).

Asiakasmäärä: hyväksytty 2026-12-03. Specin 001 AC-5 muutetaan muotoon "150–180 asiakasta" (testin alaraja 150 ennallaan). Jos lukitukset vievät määrän alle 150:n, kiertomallien painoista päätetään erikseen.
