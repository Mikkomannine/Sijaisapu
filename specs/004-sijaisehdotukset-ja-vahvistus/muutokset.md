# 004 – Muutosehdotukset

## M-1 Specin 001 AC-10 ja nollauksen kirjaus tapahtumalokiin (design, 2026-12-02)

**Havainto:** specin 001 AC-10:n mukaan nollauksen jälkeen "poissaolot, viestit ja tapahtumat ovat tyhjiä", ja testi `test_ac10_reset_restores_initial_data` tarkistaa, että `audit_event` on tyhjä. Specin 004 AC-22 (kehittäjän päätös 2026-12-02) vaatii, että nollaus kirjataan ja että lokissa on nollauksen jälkeen vain nollaustapahtuma. Specissä 001 tätä on jo ennakoitu ("Nollaus kirjataan tapahtumalokiin, kun loki toteutetaan specissä 004"), mutta AC-10:n tekstiä ei ole päivitetty.

**Ehdotus:**
1. Specin 001 AC-10:n loppuun tulee: "Poissaolot ja viestit ovat tyhjiä, ja tapahtumalokissa on vain nollaustapahtuma (spec 004)."
2. Testi `test_ac10_reset_restores_initial_data` vertaa snapshotia ilman `audit_event`-taulua ja tarkistaa, että lokissa on täsmälleen yksi tapahtuma `DEMO_RESET` (specin 004 design, testisuunnitelma).

Specin 001 AC-1 (loki on tyhjä käynnistyksen jälkeen) ei muutu, koska käynnistys ei kirjaa lokiin.

**Vaikutus:** muuttuu yksi kriteeri specissä 001 ja yksi testi. Toteutus kuuluu specin 004 tehtävään, joka lisää nollauksen kirjauksen.

**Päätös:** Hyväksytty. Specin 001 AC-10:n teksti päivitetään ja testi tarkistaa, että lokissa on nollaustapahtuma (kehittäjän päätös 2026-12-02, M-1).

## M-2 Ei-aktiivisen siivoojan virhekoodi (AC-7) (design, 2026-12-02)

**Havainto:** specin AC-7 mukaan tuntematon ja ei-aktiivinen siivooja hylätään koodilla `CLEANER_NOT_FOUND`, "sama koodi kuin specissä 003". Specissä 003 ei-aktiivisella siivoojalla on kuitenkin oma koodinsa `CLEANER_INACTIVE` (spec 003 design, virhekoodit). Kriteerin teksti on siis ristiriidassa perustelunsa kanssa.

**Vaihtoehdot:**
1. **Specin mukaan** (designin nykyinen ratkaisu): molemmat tapaukset saavat koodin `CLEANER_NOT_FOUND`. Viesti erottaa ne ("Siivoojaa ei löydy." / "Siivooja X ei ole aktiivinen.").
2. **Yhtenäinen specin 003 kanssa:** ei-aktiivinen siivooja saa koodin `CLEANER_INACTIVE` (422) samalla viestillä kuin specissä 003. AC-7:n teksti päivitetään.

**Suositus:** vaihtoehto 2. Samasta tilanteesta tulee sama koodi kaikissa rajapinnoissa. Muutos on designissa ja testissä yhden rivin kokoinen.

**Vaikutus:** AC-7:n teksti, `JobErrorCode`-enumiin uusi arvo ja testin `test_ac7_unknown_or_inactive_cleaner_rejected` parametrit.

**Päätös:** Hyväksytty. Ei-aktiivinen siivooja saa koodin `CLEANER_INACTIVE` (422) ja AC-7:n teksti päivitetään (kehittäjän päätös 2026-12-02, M-2).
## M-3 Toimiston alue sijaisen viestissä ja domainin puhtaus (T2, 2026-12-02)

**Havainto:** designin mukaan `cleaner_message` (`domain/messages.py`) ottaa toimiston alueen configista (`OFFICE_AREA`). Specin 002 testi `test_domain_has_no_db_or_http_imports` kuitenkin kieltää `app.config`-importin kaikissa `domain/`-moduuleissa, ja CLAUDE.md:n mukaan domain koostuu puhtaista funktioista. Designin mukainen toteutus kaataisi olemassa olevan testin.

**Vaihtoehdot:**
1. **Parametri:** `cleaner_message(visit, *, office_area: str)`. Palvelu (`services/messages.py`, T8) antaa arvon `config.OFFICE_AREA`. Sama malli kuin `assignment_violation`-funktion `door_threshold_min` (T1).
2. **`VisitInfo`-kenttä:** `office_area: str`. Palvelu täyttää sen koostaessaan `VisitInfo`n. Kenttä ei kuitenkaan ole käynnin tieto.
3. **Puhtaustestin lievennys:** sallitaan `app.config` domainissa. Ei suositella, koska se rikkoo specin 002 päätöksen.

**Suositus:** vaihtoehto 1.

**Vaikutus:** designin kohta "Domain: viestit" (`cleaner_message`-funktion allekirjoitus) ja T8:n palvelu, joka välittää arvon. Muut tiedostot eivät muutu.

**Päätös:** Hyväksytty vaihtoehto 1: `cleaner_message(visit, *, office_area: str)`, ja palvelu antaa arvon `config.OFFICE_AREA` (kehittäjän päätös 2026-12-02, M-3).

## M-4 Specin 003 testi olettaa, ettei poissaolon kirjaus muuta muita tauluja (T4, 2026-12-02)

**Havainto:** T4:ssä `record_absence` alkaa lisätä `ABSENCE_RECORDED`-tapahtuman (AC-22). Specin 003 testi `test_ac3_other_jobs_unchanged` (`backend/tests/test_api_absences.py`) tarkistaa lopuksi, että kaikki taulut paitsi `job` ja `absence` pysyvät kirjauksessa ennallaan. `audit_event`-tauluun tulee nyt rivi, joten testi kaatuu. Tiedosto ei kuulu T4:n tiedostolistaan, eikä designissa mainita tätä testiä (vain specin 001 testi, M-1). Specin 003 AC-3 koskee pelkkiä keikkoja ("muiden siivoojien keikat … eivät muutu"), joten kriteeri ei muutu. Muuttuu vain testin lisätarkistus.

**Ehdotus:** testissä `test_ac3_other_jobs_unchanged` sallitaan muutos myös taulussa `audit_event` (`{"job", "absence", "audit_event"}`). Tapahtuman sisällön tarkistaa specin 004 testi `test_ac22_absence_event_without_reason`. Muut taulut (`cleaner`, `customer`, `notification`) tarkistetaan edelleen.

**Vaikutus:** yksi rivi testissä `backend/tests/test_api_absences.py`. Tiedosto lisätään T4:n muutettaviin tiedostoihin. Specin 003 kriteerit ja tuotantokoodi eivät muutu.

**Päätös:** Hyväksytty. Testi sallii muutoksen myös taulussa `audit_event`, ja `test_api_absences.py` muutetaan T4:ssä (kehittäjän päätös 2026-12-02, M-4).
