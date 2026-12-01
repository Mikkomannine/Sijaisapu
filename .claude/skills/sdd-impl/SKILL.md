---
name: sdd-impl
description: SDD-vaihe 4. Toteuttaa hyväksytystä tehtävälistasta yhden tehtävän testit ensin, ajaa tarkistukset ja pysähtyy raportoimaan.
argument-hint: "[specin numero] [tehtävä, esim. T3 — tyhjä = seuraava avoin]"
disable-model-invocation: true
---

# SDD-vaihe 4: yhden tehtävän toteutus

Argumentit: $ARGUMENTS

## Esiehto

`specs/<NNN>-*/tasks.md` on tilassa `tila: HYVÄKSYTTY`. Muuten pysähdy.

## Toimi näin

1. **Valitse tehtävä.** Jos tehtävätunnusta ei annettu, ota ensimmäinen ruksimaton tehtävä. Lue tehtävän rivi sekä siihen liittyvät AC:t `spec.md`:stä ja kohdat `design.md`:stä.
2. **Esitä toteutussuunnitelma ja odota.** Kerro 3–6 rivillä:
   - mitkä testit kirjoitat
   - mitä tiedostoja muutat
   - miten tarkistat.

   **Odota kehittäjän vahvistusta ennen kuin muokkaat tiedostoja.**
3. **Testit ensin.** Kirjoita tehtävän AC:ille testit. Testin nimessä on AC-tunnus. Aja ne ja varmista, että ne epäonnistuvat oikeasta syystä.
4. **Toteuta** pienin ratkaisu, joka saa testit läpi. Muokkaa vain designissa ja tehtävässä mainittuja tiedostoja.
5. **Aja kaikki tarkistukset**, jotka projektissa on (ks. `CLAUDE.md` → Komennot): kaikki testit, lintit ja tyyppitarkistukset, ei vain uusia.
   - Jos jokin epäonnistuu eikä vika ole tämän tehtävän rajauksessa, älä korjaa sitä, vaan raportoi.
6. **Jos spec tai design osoittautuu vääräksi tai puutteelliseksi**, pysähdy. Kirjaa ehdotus tiedostoon `specs/<NNN>-*/muutokset.md` ja kysy kehittäjältä. Älä tee toteutusta oman tulkintasi varaan.
7. **Päivitä kirjanpito:**
   - ruksi tehtävä `tasks.md`:ssä ja lisää sen alle merkintä: päivä, muutetut tiedostot, testit
   - lisää rivi tiedostoon `docs/tekoalyloki.md`: mitä tehtiin ja miten varmistettiin. Jätä sarake "Kehittäjän muutokset" kehittäjälle.
   - päivitä tiekartan rivi: *Toteutuksessa (x/y)*.
8. **Raportoi ja pysähdy:**
   - muutetut tiedostot
   - testien ja tarkistusten tulokset (luvut)
   - havainnot rajauksen ulkopuolelta
   - commit-viestiehdotus muodossa `feat(<NNN>): T<n> …`

   Älä commitoi. Älä aloita seuraavaa tehtävää.
