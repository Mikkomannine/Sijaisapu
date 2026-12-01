---
name: sdd-review
description: SDD-vaihe 5. Teettää riippumattoman katselmoinnin, joka vertaa toteutusta hyväksyttyyn speciin. Ei muuta tiedostoja.
argument-hint: "[specin numero, esim. 002]"
disable-model-invocation: true
---

# SDD-vaihe 5: katselmointi

Spec: $ARGUMENTS

1. Delegoi katselmointi **spec-reviewer**-aliagentille. Se toimii omassa kontekstissaan eikä näe tämän keskustelun toteutusvaiheita.
   - Anna sille specin kansion polku.
   - Pyydä raportti agentin ohjeen muodossa.
2. Näytä raportti kehittäjälle sellaisenaan. Lisää loppuun oma lyhyt yhteenveto: mitkä löydökset ovat mielestäsi tärkeimmät.
3. **Älä korjaa mitään.** Kehittäjä päättää, mitkä löydökset korjataan ja millä tavalla:
   - pikakorjauksena
   - uutena tehtävänä tasks.md:hen muutosehdotuksen kautta
   - tai jatkokehityksenä.
4. Jos kaikki kriteerit ovat OK, ehdota, että kehittäjä merkitsee tiekartan rivin tilaan *Valmis*.
