# SDD-työnkulku: miten kehitän tätä demoa Claude Coden kanssa

Spec-ohjatussa kehityksessä (Spec-Driven Development) kirjoitetaan ensin, **mitä** tehdään ja miten onnistuminen todetaan, sitten **miten** se tehdään, ja vasta sitten koodi. Claude Code tekee luonnokset ja toteutuksen. Minä hyväksyn jokaisen vaiheen, ja kaikki vaiheet jäävät tiedostoiksi repoon.

## Miksi

- **Hallinta:** tekoäly ei etene seuraavaan vaiheeseen ilman hyväksyntääni, eikä se toteuta kerralla montaa asiaa.
- **Jäljitettävyys:** jokaisella hyväksymiskriteerillä (AC) on tehtävä ja nimetty testi. Katselmoinnissa näkee suoraan, täyttyykö spec.
- **Tekoälyn tuotosten arviointi:** testit ensin, riippumaton katselmoija ja tekoälyloki tekevät näkyväksi, mitä tekoäly teki ja miten se tarkistettiin.

## Kulku yhdelle ominaisuudelle

```
/sdd-spec 002 sijaisen valintalogiikka
   └─ Claude kirjoittaa specs/002-…/spec.md (LUONNOS) ja kysyy epäselvät kohdat
   └─ MINÄ: luen, korjaan tarvittaessa, vaihdan tila: HYVÄKSYTTY
/sdd-design 002
   └─ design.md (LUONNOS): tiedostot, API, logiikka, testisuunnitelma AC → testi
   └─ MINÄ: hyväksyn
/sdd-tasks 002
   └─ tasks.md (LUONNOS): pienet tehtävät, AC-viittaukset, tarkistuskomennot, kattavuustaulukko
   └─ MINÄ: hyväksyn
/sdd-impl 002            (toistetaan, kunnes kaikki tehtävät on tehty)
   └─ Claude esittää toteutussuunnitelman → MINÄ: "jatka"
   └─ testit ensin → toteutus → kaikki tarkistukset → kirjanpito → raportti
   └─ MINÄ: luen diffin ja commitoin itse (Claude ehdottaa viestin)
/sdd-review 002
   └─ spec-reviewer-aliagentti tarkistaa omassa kontekstissaan: AC → toteutus → testi
   └─ MINÄ: päätän korjauksista ja merkitsen tiekartan rivin Valmis-tilaan
```

`/sdd-status` näyttää milloin tahansa kaikkien specien tilan ja seuraavan askeleen.

## Hyväksyminen

Hyväksyn tiedoston muuttamalla sen yläosan rivin `tila: LUONNOS` muotoon `tila: HYVÄKSYTTY`. Teen sen itse editorissa.

## Mikä on pakotettua ja mikä ohjetta

| Asia | Miten varmistettu |
|---|---|
| Claude ei voi hyväksyä tiedostoa itse | **Hook** (`.claude/hooks/suojaa-hyvaksynta.mjs`) estää Edit- ja Write-työkalut |
| Hyväksyttyä specia tai designia ei muokata | **Hook** |
| `git push` | **Estetty** (`.claude/settings.json`) |
| Commitit, git reset/checkout/restore, pakettiasennukset, `rm`, `docker` | **Kysyy aina luvan** |
| Testit, lintit, git status/diff/log | Sallittu ilman kyselyä |
| Yksi tehtävä kerrallaan, testit ensin, rajauksessa pysyminen | Ohje (`CLAUDE.md` ja komennot), tarkistan diffistä |

Hook valvoo vain Clauden tiedostotyökaluja, ei Bash-komentoja. Siksi luen jokaisen tehtävän diffin ennen committia: `git diff` tai `git add -p`.

## Kun spec on väärin kesken toteutuksen

1. Claude pysähtyy ja kirjaa ehdotuksen tiedostoon `specs/<NNN>-*/muutokset.md`.
2. Päätän muutoksesta:
   - **Pieni muutos:** muokkaan specin itse.
   - **Isompi muutos:** vaihdan specin takaisin tilaan `LUONNOS`, pyydän Claudea päivittämään sen ja hyväksyn uudelleen. Sama tehdään designille, jos muutos vaikuttaa siihen.
3. Jatketaan komennolla `/sdd-impl`.

## Pikakorjaukset

Pieniin asioihin (kirjoitusvirhe, tyyli, ilmeinen bugi) ei tarvitse käydä koko kulkua läpi. Aloitan pyynnön sanalla **"pikakorjaus:"**. Claude ajaa silti testit ja lisää rivin tekoälylokiin.

## Kontekstin hallinta

- Tila on tiedostoissa eikä keskustelussa, joten aloitan jokaisen specin uudessa istunnossa ja tyhjennän kontekstin (`/clear`) tehtävien välissä, jos keskustelu venyy.
- Jos haluan tutkia koodia ennen designia ilman muutoksia, käytän plan-tilaa (Plan mode).

## Git-käytäntö

- Commit jokaisen tehtävän jälkeen, esim. `feat(002): T3 add break and travel feasibility rules`.
- Hyväksytyt spec-, design- ja tasks-tiedostot commitoidaan erikseen, esim. `docs(002): approve spec`. Historiasta näkee silloin, milloin mikin hyväksyttiin.

## Palautuskuvaukseen (KUVAUS.md)

- **"Tekoälyn käyttö":** kootaan tiedostosta `docs/tekoalyloki.md`.
- **"Tärkeimmät valinnat":** kootaan tiedostosta `docs/paatokset.md`.
- **"Testaus":** kootaan katselmointiraporteista.
