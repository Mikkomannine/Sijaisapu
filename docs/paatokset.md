# Päätökset

Kevyt päätösloki. Uudet päätökset lisää Claude tilassa **EHDOTUS**, ja kehittäjä muuttaa tilan arvoon **HYVÄKSYTTY** tai **HYLÄTTY**.

Muoto: **P-nnn Otsikko** · Tila · Päivä
- Päätös: …
- Perustelu: …
- Vaihtoehdot: …

---

**P-001 Backend: Python, FastAPI ja Pydantic** · HYVÄKSYTTY · 2026-12-01
- Päätös: backend tehdään FastAPI:lla, ja validointi hoidetaan Pydanticilla.
- Perustelu:
  - kehittäjän vahvin osaaminen, joten koodin pystyy perustelemaan
  - validointi ja OpenAPI-dokumentaatio (`/docs`) tulevat valmiina
  - pytestin parametrisoidut testit sopivat sääntöpohjaiseen valintalogiikkaan.
- Vaihtoehdot: Express tai Fastify (TypeScript). Hylätty, koska validointi ja OpenAPI pitäisi rakentaa itse, eikä yhteisestä kielestä olisi demossa merkittävää hyötyä. Domain-logiikka on kehyksestä riippumatonta, joten siirto on mahdollinen.

**P-002 ORM: SQLAlchemy 2.0, ei SQLModel** · HYVÄKSYTTY · 2026-12-01
- Päätös: tietokantamallit tehdään SQLAlchemy 2.0:lla ja API-skeemat erikseen Pydanticilla.
- Perustelu: kerrokset pysyvät erillään, kirjasto on alalla yleinen, ja PostgreSQL:ään vaihtaminen on vain `DATABASE_URL`-muuttujan muutos.
- Vaihtoehdot: SQLModel on nopeampi kirjoittaa, mutta siinä sama luokka on sekä taulu että API-skeema.

**P-003 Tietokanta: SQLite** · HYVÄKSYTTY · 2026-12-01
- Päätös: SQLite-tiedosto kontin sisällä. Esimerkkidata luodaan käynnistyksessä ja nollauksessa.
- Perustelu: arvioija voi käynnistää demon ilman asennuksia, ja demo nollautuu helposti. Renderin väliaikainen tiedostojärjestelmä ei haittaa, koska data nollautuu joka tapauksessa.
- Vaihtoehdot: PostgreSQL. Liikkuvia osia olisi enemmän, ja Renderissä tarvittaisiin erillinen tietokantapalvelu.

**P-004 Frontend: React, TypeScript, Vite, TanStack Query ja Tailwind** · HYVÄKSYTTY · 2026-12-01
- Päätös: kuten otsikossa. Aikajana tehdään CSS-gridillä ilman kalenterikirjastoa.
- Perustelu: tutut työkalut. TanStack Query päivittää jonon, aikajanan ja ehdotukset jokaisen muutoksen jälkeen.

**P-005 API-tyypit generoidaan: openapi-typescript** · HYVÄKSYTTY · 2026-12-01
- Päätös: frontendin tyypit generoidaan FastAPI:n OpenAPI-skeemasta, ja CI tarkistaa, että ne ovat ajan tasalla.
- Perustelu: frontend ja backend eivät voi ajautua epäsynkkaan.

**P-006 Sijaisen valinta on sääntöpohjainen, ihminen päättää** · HYVÄKSYTTY · 2026-12-01
- Päätös: kovat ehdot karsivat, painotettu pisteytys järjestää, ja jokaisella pisteellä on näkyvä perustelu. Työnjohtaja vahvistaa valinnan.
- Perustelu: läpinäkyvä, testattava ja deterministinen.
- Vaihtoehdot: kokonaisoptimointi (OR-Tools) tai tekoälyn tekemä valinta. Ne ovat jatkokehitystä.

**P-007 Kiinteä demopäivä (ti 8.12.2026)** · HYVÄKSYTTY · 2026-12-01
- Perustelu: skenaariot ja testit ovat deterministisiä riippumatta siitä, milloin demoa kokeillaan.

**P-008 Ei kirjautumista** · HYVÄKSYTTY · 2026-12-01
- Perustelu: data on keksittyä ja demo nollautuu. Tarvittaessa jaettu demosalasana ympäristömuuttujalla.

**P-009 Poissaolosta ei tallenneta syytä** · HYVÄKSYTTY · 2026-12-01
- Perustelu: tietojen minimointi. Työnjohto tarvitsee vain tiedon poissaolosta ja sen keston.

**P-010 Laatutyökalut: ruff, ESLint ja tsc. mypy karsittu** · HYVÄKSYTTY · 2026-12-01
- Perustelu: tyyppivihjeet, Pydantic ja ruff riittävät demon kokoon. mypy voidaan lisätä myöhemmin domain-kansioon.

**P-011 Julkaisu: Docker ja Render** · HYVÄKSYTTY · 2026-12-01
- Päätös: yksi monivaiheinen Docker-image, jossa FastAPI tarjoilee myös frontendin. Julkaisu tehdään Renderiin heti specissä 000.
- Huomio: ilmaisversio sammuu 15 minuutin käyttämättömyyden jälkeen, ja herääminen kestää noin minuutin. Tästä kerrotaan README:ssä ja palautuksessa.

**P-012 Kehityskomentojen ajotapa (Make vai npm-skriptit)** · EHDOTUS · 2026-12-01
- Kysymys: suunnitelmassa mainitaan `make dev` ja `make types`, mutta Windowsissa ei ole Makea oletuksena.
- Ehdotus: juureen `package.json`, jonka skriptit ajavat backendin ja frontendin komennot (`npm run dev`, `npm run types`, `npm run check`), koska Node on joka tapauksessa asennettu. Päätetään specissä 000.
