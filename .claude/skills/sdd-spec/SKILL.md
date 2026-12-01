---
name: sdd-spec
description: SDD-vaihe 1. Kirjoittaa ominaisuuden spesifikaation (spec.md) tilaan LUONNOS. Ei kirjoita koodia.
argument-hint: "[numero ja nimi, esim. 002 sijaisen valintalogiikka]"
disable-model-invocation: true
---

# SDD-vaihe 1: spesifikaatio

Ominaisuus: $ARGUMENTS

Kirjoita ominaisuudesta spesifikaatio: **mitä** tehdään ja **miksi**, ei **miten**. Älä kirjoita koodia, designia tai tehtävälistaa.

## Toimi näin

1. Lue nämä tiedostot:
   - `specs/README.md` (tiekartta)
   - `docs/suunnitelma.md` (erityisesti tiekartassa mainitut luvut)
   - `docs/paatokset.md`
   - pohja `specs/_pohjat/spec.md`
   - aiempien specien `spec.md`-tiedostot, jotta rajaukset eivät mene päällekkäin.
2. Etsi ominaisuus tiekartasta. Jos sitä ei löydy tai argumentti on epäselvä, kysy ennen kuin jatkat.
3. Jos jokin olennainen asia on epäselvä (rajaus, liiketoimintasääntö, poikkeuksen käsittely), kysy **enintään viisi** tarkentavaa kysymystä kerralla ja odota vastauksia.
   - Älä keksi sääntöjä.
   - Jos sääntö ei tule suunnitelmasta tai kehittäjän vastauksista, merkitse se **(oletus)** ja lisää se avoimiin kysymyksiin.
4. Kirjoita `specs/<NNN>-<lyhytnimi>/spec.md` pohjan mukaan. Lyhytnimi kirjoitetaan pienillä kirjaimilla, väliviivoin ja ilman ääkkösiä. Aseta `tila: LUONNOS`.
   - Hyväksymiskriteerit muodossa **AC-n: Kun …, niin …**. Jokaisen kriteerin pitää olla testattavissa yhdellä tai useammalla automaattitestillä.
   - Jos kriteeri liittyy suunnitelman poikkeukseen, mainitse sen tunnus (P1–P6).
   - Kirjaa rajaus selvästi: mitä tämä spec **ei** sisällä.
5. Päivitä tiekartan rivi: tila *Spec luonnos*.
6. Pysähdy ja raportoi kehittäjälle lyhyesti:
   - specin sisältö muutamalla rivillä
   - oletukset ja avoimet kysymykset
   - kohdat, jotka kehittäjän kannattaa tarkistaa erityisesti.

   Muistuta, että kehittäjä hyväksyy specin muuttamalla itse rivin `tila: LUONNOS` muotoon `tila: HYVÄKSYTTY`.

Älä koskaan aseta tilaa HYVÄKSYTTY itse.
