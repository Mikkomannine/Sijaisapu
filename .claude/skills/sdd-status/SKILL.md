---
name: sdd-status
description: Näyttää kaikkien specien tilan ja seuraavan askeleen. Vain luku.
disable-model-invocation: true
allowed-tools: Read Glob Grep
---

# SDD-tilannekatsaus

Älä muokkaa mitään tiedostoja.

1. Lue `specs/README.md` ja kaikki tiedostot `specs/*/spec.md`, `design.md`, `tasks.md` ja `muutokset.md`.
2. Tulosta taulukko, jossa jokaisesta specistä näkyvät:
   - spec-, design- ja tasks-tiedostojen `tila`
   - valmiit ja kaikki tehtävät (x/y)
   - avoimet muutosehdotukset.
3. Kerro, jos tiekartan tilat ja tiedostojen todelliset tilat eivät täsmää.
4. Kerro **yksi** seuraava askel. Esimerkiksi "Hyväksy 002/design.md" tai "Aja `/sdd-impl 002` (seuraava: T4)".
