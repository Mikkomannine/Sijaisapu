---
name: sdd-design
description: SDD-vaihe 2. Kirjoittaa hyväksytylle spesifikaatiolle teknisen suunnitelman (design.md) tilaan LUONNOS. Ei kirjoita koodia.
argument-hint: "[specin numero, esim. 002]"
disable-model-invocation: true
---

# SDD-vaihe 2: tekninen suunnitelma

Spec: $ARGUMENTS

Kirjoita, **miten** hyväksytty spec toteutetaan. Älä kirjoita tuotantokoodia.

## Esiehto

Avaa `specs/<NNN>-*/spec.md`. Jos rivi ei ole `tila: HYVÄKSYTTY`, pysähdy ja kerro, että spec pitää hyväksyä ensin. Älä jatka.

## Toimi näin

1. Lue nämä:
   - hyväksytty `spec.md`
   - pohja `specs/_pohjat/design.md`
   - `docs/paatokset.md`
   - suunnitelman luvut 5–8 ja 10
   - nykyisen koodin ne osat, joihin muutos kohdistuu.

   Älä oleta rakennetta, vaan tarkista se tiedostoista.
2. Jos jokin toteutustapa on aidosti valinnanvarainen ja vaikuttaa paljon, esitä enintään kolme vaihtoehtoa lyhyesti ja kysy ennen kirjoittamista.
3. Kirjoita `specs/<NNN>-*/design.md` pohjan mukaan, tilaan `LUONNOS`:
   - muutettavat ja uudet tiedostot polkuineen
   - tietomallin ja API:n muutokset (endpointit, pyyntö ja vastaus, virhekoodit)
   - logiikka ja algoritmit niin tarkasti, että ne voi testata
   - **testisuunnitelma**: jokaiselle hyväksymiskriteerille (AC-n) vähintään yksi testi nimeltä ja tasolta (yksikkö, API tai e2e)
   - riskit ja hylätyt vaihtoehdot.
4. Jos design vaatii uuden teknisen päätöksen tai riippuvuuden, lisää se tiedostoon `docs/paatokset.md` tilassa `EHDOTUS` ja mainitse se raportissa.
5. Jos huomaat specissä puutteen tai ristiriidan, älä muuta specia. Kirjaa ehdotus tiedostoon `specs/<NNN>-*/muutokset.md` ja kerro siitä.
6. Päivitä tiekartan rivi: tila *Design luonnos*.
7. Pysähdy ja raportoi:
   - designin pääkohdat
   - uudet päätösehdotukset
   - riskit
   - mitä kehittäjän kannattaa tarkistaa.

   Muistuta, että kehittäjä hyväksyy designin itse.

Älä koskaan aseta tilaa HYVÄKSYTTY itse.
