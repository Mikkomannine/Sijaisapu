# 002 – Muutosehdotukset

## M-1 Esimerkkidatan säätö, jotta skenaariokriteerit AC-24 ja AC-25 toteutuvat (design, 2026-12-02)

**Havainto:** designia varten specin säännöt ajettiin väliaikaisella analyysiskriptillä nykyistä esimerkkidataa vasten (Laura K. poissa 8.–9.12.). Skripti ei ole osa repoa.

| AC | Tulos nykyisellä datalla | Syy |
|---|---|---|
| AC-24 Lauttasaari | **Ei toteudu.** Sari T. karsitaan. | Sarin koti on Lauttasaaressa, ja reitti koti → toimisto → Lauttasaari on 25 + 25 = 50 min. Raja koskee koko reittiä (AC-12), joten 50 > 45. |
| AC-25 Leppävaara | **Ei toteudu.** Paras ehdokas Marko N. alkaa ajallaan. | Markolla ei ole tiistaina keikkoja, ja hänen kotinsa on Leppävaarassa. Myös Petra L., Ville E. ja Tiina P. ehtisivät ajallaan tai 10 min myöhässä. |
| AC-26 Kerava | Toteutuu. Ainoa sopiva on Ville E., avain ei saatavilla. | – |
| AC-27 Nurmijärvi | Toteutuu. Kaikki karsitaan, ja kaikilla on syy. | Toimisto → Rajamäki on yli 75 min. |

Pelkällä tiistain aamupaikan keikalla (päättyy viimeistään 11.30) kukaan ei voi myöhästyä 45 min ilman, että siirtymä ylittää 45 min. P2:n +45 min vaatii siksi skenaarioon yhden pitkän aamukeikan.

**Ehdotus** (vain dataa, specin kriteerit eivät muutu):
1. **Sari T.:n koti** Lauttasaaresta Munkkiniemeen (`reference.py`). Munkkiniemi on Sarin palvelualueella. Reitti koti → toimisto → Lauttasaari on 15 + 25 = 40 min. Muutos ei vaikuta satunnaislukujen kulkuun.
2. **Uusi tukiasiakas "Koti Pitkänen"** (Pitäjänmäki, avainboksi, viikoittain, vakiosiivooja Marko N.): tiistaisin klo 9.00–12.30 (210 min). Marko on valmis lähtemään 12.30 + 30 min tauko = 13.00, ja siirtymä Pitäjänmäki → Leppävaara on 15 min, joten hän ehtii aloittaa klo 13.15 (+45 min). Markon tiistai-iltapäivä lukitaan vapaaksi.
3. **Muiden kymmenen siivoojan tiistai-iltapäivän paikka** (kaikki paitsi Laura ja Marko) lukitaan viikoittaiseksi keikaksi. Kaikilla on silloin oma keikka klo 12.30 tai 13.00, joten Leppävaaran keikalle (12.30–15.30) ei ehdi kukaan muu. Marko on ainoa ja siten paras ehdokas myös sen jälkeen, kun Sari on vahvistettu Lauttasaareen.
4. **Ville E.:n keskiviikon molemmat paikat** lukitaan vapaiksi, jotta Keravan keikalla on varmasti vähintään yksi sopiva ehdokas (AC-26 ei jää tyhjäksi totuudeksi).

**Vaikutukset:**
- Lukitut paikat muuttavat satunnaisen poolin sekoitusta, joten kaikki satunnainen data (asiakkaat ja keikat) arvotaan uudelleen. Lauran skenaario ja Sarin kolme käyntiä säilyvät, koska ne on lukittu.
- Analyysiskriptillä säädetty data tuotti: asiakkaita 170 ja keikkoja 956 (ennen 955). Specin 001 testit `test_seed.py` ja `test_api_demo.py` menivät läpi (40 passed). Kaikki neljä skenaariota toteutuivat: Sari 70,9 p ajallaan, Marko alkaa 13.15 (+45 min) kummassakin tilassa, Kerava: Ville E. sopiva ja avain ei saatavilla, Nurmijärvi: ei sopivia.
- Markon tukiasiakkaan keikka päättyy 12.30, eli myöhemmin kuin aamupaikan pohja sallii (11.30). Specin 001 kriteerit eivät rajoita tätä.
- Tiistai-iltapäivät ovat demossa tavallista täydempiä. Tämä on tarkoituksellista ("kaikilla on täyttä").

**Päätös:** Hyväksytty. Esimerkkidataa säädetään yllä kuvatulla tavalla (kehittäjän päätös 2026-12-02, M-1).

## M-2 AC-26:n tarkennus: Keravalla on vähintään yksi sopiva ehdokas (design, 2026-12-02)

**Havainto:** AC-26 ("jokaisella sopivalla ehdokkaalla on merkintä avain ei saatavilla") toteutuu myös silloin, kun sopivia ehdokkaita ei ole lainkaan. Silloin P3 ei näy demossa, koska tilanne näyttäisi P1:ltä.

**Ehdotus:** AC-26:n testi tarkistaa lisäksi, että sopivia ehdokkaita on vähintään yksi. M-1:n kohta 4 takaa tämän datalla. Specin tekstiä ei tarvitse muuttaa, jos kehittäjä hyväksyy tarkennuksen tällä merkinnällä.

**Päätös:** Hyväksytty. AC-26:n testi tarkistaa, että sopivia ehdokkaita on vähintään yksi (kehittäjän päätös 2026-12-02, M-2).
