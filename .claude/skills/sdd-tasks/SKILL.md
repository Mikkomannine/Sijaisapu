---
name: sdd-tasks
description: SDD-vaihe 3. Pilkkoo hyväksytyn designin pieniksi, testattaviksi tehtäviksi (tasks.md) tilaan LUONNOS. Ei kirjoita koodia.
argument-hint: "[specin numero, esim. 002]"
disable-model-invocation: true
---

# SDD-vaihe 3: tehtävälista

Spec: $ARGUMENTS

## Esiehto

Sekä `spec.md` että `design.md` ovat tilassa `tila: HYVÄKSYTTY`. Muuten pysähdy ja kerro, mikä puuttuu.

## Toimi näin

1. Lue `spec.md`, `design.md` ja pohja `specs/_pohjat/tasks.md`.
2. Kirjoita `specs/<NNN>-*/tasks.md` tilaan `LUONNOS`. Jokaisella tehtävällä on:
   - tunnus (T1, T2, …) ja lyhyt nimi
   - kriteerit, jotka se kattaa (AC-n)
   - tiedostot, joihin se koskee
   - **tarkistuskomento**, jolla tehtävän valmistuminen todetaan (esim. tietty pytest-tiedosto)
   - koko: S (alle 30 min), M (30–60 min). Jos tehtävä on suurempi, pilko se.
3. Järjestä tehtävät niin, että jokaisen tehtävän jälkeen kaikki testit menevät läpi ja sovellus toimii. Ei puolivalmiita välitiloja.
4. Lisää loppuun **kattavuustaulukko**, jossa jokainen AC on vähintään yhden tehtävän rivillä. Jos jokin AC jää kattamatta, kerro se.
5. Päivitä tiekartan rivi: tila *Tehtävät luonnos*.
6. Pysähdy ja raportoi tehtävien määrä, arvioitu kokonaisaika ja mahdolliset riskit. Muistuta, että kehittäjä hyväksyy listan itse.

Älä koskaan aseta tilaa HYVÄKSYTTY itse.
