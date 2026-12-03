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

**P-012 Kehityskomentojen ajotapa (Make vai npm-skriptit)** · HYVÄKSYTTY · 2026-12-01
- Kysymys: suunnitelmassa mainitaan `make dev` ja `make types`, mutta Windowsissa ei ole Makea oletuksena.
- Ehdotus: juureen `package.json`, jonka skriptit ajavat backendin ja frontendin komennot (`npm run dev`, `npm run types`, `npm run check`), koska Node on joka tapauksessa asennettu. Päätetään specissä 000.

**P-013 Python-ympäristö: uv ja Python 3.12** · HYVÄKSYTTY · 2026-12-02
- Päätös: backendin Python-ympäristöä ja riippuvuuksia hallitaan uv:llä. Python-versio on 3.12 kaikkialla: paikallisesti, CI:ssä, Docker-imagessa ja Renderissä. Versio kirjataan tiedostoon `backend/.python-version`, riippuvuudet tiedostoon `backend/pyproject.toml` ja koko riippuvuuspuu lukitaan tiedostoon `backend/uv.lock`. Python-komennot ajetaan muodossa `uv run --directory backend …`.
- Perustelu:
  - uv hakee Python 3.12:n itse, joten sitä ei tarvitse asentaa käsin
  - lukkotiedosto tekee asennuksista toistettavia, myös transitiivisten riippuvuuksien osalta
  - `uv run` toimii samalla tavalla Windowsissa ja Linuxissa, joten npm-skriptit eivät tarvitse venvin polkuja käsitteleviä apuskriptejä
  - sama versio kaikkialla poistaa versioeroista johtuvat virheet.
- Vaihtoehdot: pip ja venv Python 3.11:llä (kehittäjän aiempi valinta 2026-12-01, peruttu 2026-12-02). Siinä ei olisi lukkotiedostoa, ja venvin polut olisi pitänyt erotella käyttöjärjestelmän mukaan.

**P-014 Uudet riippuvuudet specissä 000** · HYVÄKSYTTY · 2026-12-01
- Päätös: teknologialistan lisäksi otetaan käyttöön `uvicorn[standard]` (FastAPI:n ajopalvelin), `httpx2` (FastAPI:n TestClient vaatii sen, vain testeissä. Alun perin `httpx`, mutta se vaihdettiin 2026-12-02, koska Starlette on merkinnyt sen vanhentuneeksi TestClientin kanssa), `concurrently` (backend ja frontend samalla `npm run dev` -komennolla, vain kehityksessä) ja `@tailwindcss/vite` (Tailwindin virallinen Vite-plugin).
- Perustelu: kaikki ovat valitun pinon tavanomaisia tukiosia, eivätkä ne vaikuta arkkitehtuuriin.
- Vaihtoehdot: oma Node-skripti `concurrently`:n tilalle (enemmän koodia, sama lopputulos).

**P-015 OpenAPI-skeema ja generoidut tyypit commitoidaan** · HYVÄKSYTTY · 2026-12-01
- Päätös: `frontend/openapi.json` viedään suoraan `app.openapi()`:sta ilman käynnissä olevaa palvelinta, ja `frontend/src/api/schema.d.ts` generoidaan siitä. Molemmat commitoidaan. `npm run types:check` generoi ne uudelleen väliaikaishakemistoon ja vertaa commitoituihin.
- Perustelu: API-muutokset näkyvät diffissä. Tarkistus on nopea ja deterministinen, eikä se vaadi palvelinta CI:ssä. Docker-build ei tarvitse Pythonia frontendin kääntämiseen.
- Vaihtoehdot: tyypit generoidaan käynnissä olevan palvelimen `/openapi.json`-osoitteesta (hitaampi ja vaatii palvelimen), tai tyyppejä ei commitoida (diff ei näytä API-muutoksia).

**P-016 Render-julkaisu Blueprintilla** · HYVÄKSYTTY · 2026-12-01
- Päätös: Render-palvelu määritellään repoon tiedostolla `render.yaml` (Docker, ilmaisversio, Frankfurt, `autoDeployTrigger: commit` main-haarasta, `healthCheckPath: /api/health`). Renderin vanhentunut kenttä `autoDeploy` korvattiin kentällä `autoDeployTrigger` (spec 000, M-3).
- Perustelu: asetukset ovat versionhallinnassa ja toistettavissa, kuten spec edellyttää.
- Vaihtoehdot: palvelun määrittely käsin Renderin hallintapaneelissa (asetukset eivät näy repossa).

**P-017 TypeScript 5.9 ja ESLint, vaikka Viten pohja käyttää TypeScript 7:ää ja oxlintiä** · HYVÄKSYTTY · 2026-12-02
- Päätös: frontendissa TypeScript lukitaan versioon `~5.9.3`, ja lintterinä käytetään ESLintiä (typescript-eslint, react-hooks ja react-refresh) P-010:n mukaisesti. `create-vite@9`:n `react-ts`-pohjan oletukset (TypeScript 7 ja oxlint) korvataan. Molempiin tsconfigeihin lisätään `"strict": true`, koska se ei ole TS 5.9:ssä oletus.
- Perustelu: TypeScript 7 ei käy kahden keskeisen työkalun kanssa. typescript-eslint 8.74 vaatii `typescript >=4.8.4 <6.1.0`, ja openapi-typescript 7.13 (P-005, tyyppiputki) vaatii `typescript ^5.x`. P-010:ssä on jo päätetty ESLintistä.
- Vaihtoehdot: TypeScript 7 ja oxlint (pohjan oletus). Tällöin P-010 ja P-005 pitäisi avata uudelleen, ja tyyppigeneroinnille pitäisi etsiä TS 7:ää tukeva työkalu. Voidaan harkita uudelleen, kun openapi-typescript ja typescript-eslint tukevat TS 7:ää.

**P-018 Esimerkkidata generoidaan koodissa kiinteällä siemenellä, ei migraatioita** · HYVÄKSYTTY · 2026-12-02
- Päätös: esimerkkidata luodaan puhtaalla funktiolla `build_seed_data()`, joka käyttää kiinteää siementä (`random.Random(20261208)`) ja viikkopohjaa. Jokaisella siivoojalla on kaksi keikkapaikkaa arkipäivässä, ja jokaisella paikalla on neljän viikon kiertomalli. Skenaarion tiedot lukitaan käsin (`app/seed/scenario.py`). Käynnistyksessä taulut pudotetaan ja luodaan uudelleen (`drop_all` ja `create_all`) ilman migraatioita. Nollaus tyhjentää taulut ja lisää datan yhdessä transaktiossa. (spec 001)
- Perustelu: data on joka kerta sama (P-007), ja skenaariota voi säätää yhdestä paikasta. Viikkopohja takaa rakenteen avulla, että keikat eivät mene päällekkäin ja että tiheydet täsmäävät. Data luodaan uudelleen joka käynnistyksessä, joten migraatioista ei olisi hyötyä.
- Vaihtoehdot: data commitoituna JSON- tai CSV-tiedostona (noin 1 000 keikkaa on hankala tarkistaa ja säätää käsin) tai Alembic-migraatiot (uusi riippuvuus ilman hyötyä demossa).

**P-019 SQLiten viiteavainten valvonta päälle** · HYVÄKSYTTY · 2026-12-02
- Päätös: `make_engine` asettaa SQLite-yhteyksille `PRAGMA foreign_keys=ON`. (spec 001)
- Perustelu: SQLite ei oletuksena valvo viiteavaimia, jolloin virheellinen viittaus (esim. keikka olemattomalle siivoojalle) menisi läpi huomaamatta. PostgreSQL valvoo ne aina, joten käytös on yhtenäinen (P-002).
- Vaihtoehdot: oletus (ei valvontaa). Virheet näkyisivät vasta käyttöliittymässä.

**P-020 Modaalit natiivilla `<dialog>`-elementillä** · HYVÄKSYTTY · 2026-12-02
- Päätös: vahvistus- ja lomakemodaalit tehdään HTML:n `<dialog>`-elementillä (`showModal()`) ja Tailwindilla. Ensimmäinen on nollauksen vahvistus (spec 001), ja sama komponentti käy poissaolon kirjaukseen (spec 003).
- Perustelu: selain hoitaa fokuksen, taustan estämisen ja Esc-näppäimen, eikä uutta riippuvuutta tarvita.
- Vaihtoehdot: UI-kirjasto (Radix, Headless UI), joka olisi uusi riippuvuus, tai selaimen `confirm()`, jonka kehittäjä hylkäsi specissä 001.

**P-021 Palvelukerros `app/services/` kokoaa domainin syötteet tietokannasta** · HYVÄKSYTTY · 2026-12-02
- Päätös: uusi paketti `backend/app/services/`. Sen funktiot lukevat tietokannasta domain-logiikan tarvitsemat tiedot, muuntavat ne domainin dataclasseiksi ja kutsuvat puhtaita funktioita. Ensimmäinen on `evaluate_job_candidates` (spec 002), ja spec 004:n rajapinta kutsuu sitä. Rajapinnat (`api/`) eivät rakenna domainin syötteitä itse.
- Perustelu: domain pysyy ilman tietokantaa ja HTTP:tä (CLAUDE.md), ja sama tietokantaluku testataan kerran skenaariotesteillä ja käytetään useasta rajapinnasta.
- Vaihtoehdot: syötteiden kokoaminen suoraan rajapintafunktiossa (logiikka hajoaisi rajapintoihin, eikä sitä voisi testata ilman HTTP:tä) tai domain, joka lukee kantaa (rikkoo puhtaiden funktioiden säännön).

**P-022 Valintalogiikan konfiguraatio koodissa** · HYVÄKSYTTY · 2026-12-02
- Päätös: rajat ja painot (tauko, myöhästymis- ja siirtymäraja, oven avauksen kynnys ja pisteytyksen painot) ovat jäädytetyssä dataclassissa `SelectionConfig` (`app/domain/rules.py`) oletusarvoineen. Ympäristömuuttujia ei käytetä. Testit ja myöhemmät specit voivat antaa oman konfiguraation. (spec 002)
- Perustelu: suunnitelma vaatii säädettävät rajat ja painot, mutta demossa niitä säädetään vain koodissa ja testeissä. Yksi paikka ja tyypitetyt oletukset riittävät.
- Vaihtoehdot: ympäristömuuttujat tai asetustiedosto (validointia ja dokumentointia ilman hyötyä demossa).

**P-023 Poissaolon esikatselu erillisellä rajapinnalla** · HYVÄKSYTTY · 2026-12-02
- Päätös: vaikutukset esikatsellaan kutsulla `POST /api/absences/preview`, jonka pyyntö on sama kuin kirjauksessa (`POST /api/absences`). Molemmat käyttävät samaa palvelufunktiota `plan_absence`. Esikatselu ei kirjoita mitään. (spec 003)
- Perustelu: esikatselu ja kirjaus palauttavat aina samat keikat ja samat virheet (spec 003 AC-11). Vastausmuodot ovat selkeät OpenAPI-skeemassa ja generoiduissa tyypeissä.
- Vaihtoehdot: parametri `?dry_run=true` samassa polussa (kaksi vastausmuotoa ja statuskoodia samalle polulle) tai vaikutusten laskenta frontendissä (säännöt kahdessa paikassa, eikä frontendillä ole kaikkien päivien dataa).

**P-024 Liiketoimintavirheet muodossa `{code, detail}`** · HYVÄKSYTTY · 2026-12-02
- Päätös: kun pyyntö rikkoo liiketoimintasääntöä, rajapinta palauttaa rungon `{"code": "...", "detail": "..."}`. `code` on koneluettava (StrEnum, näkyy OpenAPI-skeemassa), ja `detail` on suomenkielinen viesti, jonka käyttöliittymä näyttää sellaisenaan. Säännön rikkominen palauttaa 422:n ja ristiriita olemassa olevan tilan kanssa (esim. päällekkäinen poissaolo) 409:n. FastAPI:n omat validointivirheet (tyyppivirheet ja ylimääräiset kentät) säilyvät ennallaan. Frontendin `ApiError` lukee kentät `code` ja `detail`. (spec 003)
- Perustelu: käyttäjä näkee virheen syyn suomeksi, ja testit ja frontend voivat tunnistaa virheen koodista. Sama muoto käy specin 004 virheeseen `422 DOOR_CONFIRMATION_REQUIRED` ja specin 007 versioristiriitaan (`409`).
- Vaihtoehdot: FastAPI:n `HTTPException`, jonka `detail` on pelkkä teksti (ei koodia, ja frontend joutuisi tunnistamaan virheen tekstistä), tai oma `RequestValidationError`-käsittelijä kaikille virheille (muuttaisi myös olemassa olevien rajapintojen validointivirheiden muodon).

**P-025 Viestit `NotificationSender`-protokollan kautta, `DemoOutbox` pyynnön transaktiossa** · HYVÄKSYTTY · 2026-12-02
- Päätös: viestit lähetetään protokollan `NotificationSender.send(message, *, now)` kautta. Demototeutus `DemoOutbox(session)` lisää `notification`-rivin pyynnön sessioon ilman committia, ja kutsuva palvelu tekee commitin yhdessä keikan muutoksen ja tapahtuman kanssa. Rajapinta saa lähettäjän FastAPI:n riippuvuudesta `get_notification_sender`, jonka testit voivat korvata (`dependency_overrides`). (spec 004)
- Perustelu: viesti, keikan aikaleima ja tapahtuma tallentuvat yhdessä tai eivät ollenkaan (spec 004 E6). Oikean viestipalvelun voi myöhemmin kytkeä samaan protokollaan (suunnitelman luku 7).
- Vaihtoehdot: lähettäjä, joka tekee oman committinsa (viesti voisi jäädä lokiin, vaikka keikan muutos epäonnistuu), tai erillinen lähtevien viestien jono, joka käsitellään committin jälkeen (outbox-malli). Jälkimmäinen sopii oikealle viestipalvelulle ja kirjataan jatkokehitykseksi.

**P-026 Tapahtumaloki: tapahtuma samassa transaktiossa, kuvaus lukuhetkellä** · HYVÄKSYTTY · 2026-12-02
- Päätös: palvelufunktio lisää onnistuneesta toimenpiteestä yhden `audit_event`-rivin ennen committia (`services/audit.add_event`). Toiminto on StrEnum `AuditAction`. Lisätiedot (`details`, JSON) sisältävät tunnisteet ja nimet tapahtumahetkellä. Suomenkielinen kuvaus muodostetaan lukuhetkellä puhtaalla funktiolla `describe_event`. Tekijä on `DEFAULT_ACTOR`. (spec 004)
- Perustelu: hylätty tai epäonnistunut toimenpide ei jätä lokiin riviä. Kuvaus pysyy yhdenmukaisena, ja sen voi testata ilman tietokantaa. Specit 005 ja 009 käyttävät samaa mallia.
- Vaihtoehdot: kuvaus tallennettuna riville (sama tieto kahdessa paikassa) tai tapahtumat SQLAlchemyn tapahtumakuuntelijoista (piilotettu logiikka, vaikea testata).

**P-027 Keikan kentät `original_start_time` ja `messages_sent_at`** · HYVÄKSYTTY · 2026-12-02
- Päätös: tauluun `job` lisätään `original_start_time` (alkamisaika ennen ensimmäistä siirtoa, nullable) ja `messages_sent_at` (vahvistuksen viestien lähetysaika, nullable). Vahvistus nollaa kentän `messages_sent_at`. (spec 004)
- Perustelu: asiakkaan viesti tarvitsee alkuperäisen ajan (spec 004 AC-16), ja kertalähetyksen sääntö (AC-19) tarvitsee lähetystiedon. Ne ovat keikan tilaa, eikä niitä johdeta tapahtumalokin JSON-rakenteesta. Spec 009 voi nollata lähetystiedon uudelle sijaiselle.
- Vaihtoehdot: tiedot luetaan tapahtumalokista (sääntö riippuisi lokin rakenteesta) tai lähetys tunnistetaan viestilokin riveistä (ei toimi, kun lähettäjä on korvattu, eikä erota P2-kysymystä).

**P-028 Ajanhetket rajapinnassa UTC-merkinnällä** · HYVÄKSYTTY · 2026-12-02
- Päätös: kanta tallentaa ajanhetket naiivina UTC-aikana (spec 003). Uudet skeemat käyttävät tyyppiä `UtcDatetime`, joka lisää naiiviin arvoon aikavyöhykkeen UTC, joten JSON-arvossa on merkintä `Z`. Frontend näyttää ajat Helsingin ajassa (`Intl.DateTimeFormat`, `timeZone: 'Europe/Helsinki'`). (spec 004)
- Perustelu: ilman merkintää selain tulkitsee ajan paikalliseksi, ja lokin ajat näkyisivät kaksi tuntia väärin.
- Vaihtoehdot: aikavyöhykkeellinen sarake kantaan (SQLite ei tallenna aikavyöhykettä) tai muunnos frontendissä olettaen UTC (sopimus ei näkyisi OpenAPI-skeemassa). Specin 003 `AbsenceOut.recorded_at` jää ennalleen, ja se on kirjattu havaintona.

**P-029 Toimintopainikkeiden ref-lukko (`useSingleFlight`)** · HYVÄKSYTTY · 2026-12-03
- Päätös: paneelin mutaatiot (vahvistus ja P2-kysymys, T15:ssä myös viestien lähetys) käynnistetään ref-lukon `useSingleFlight` kautta. Lukko estää uuden pyynnön, kunnes edellinen on päättynyt (`onSettled`). Painike on lisäksi poissa käytöstä `isPending`-tilan ajan. (spec 004, T14)
- Perustelu: TanStack Query päivittää `isPending`-tilan vasta notify-kierroksella, joten nopea tuplaklikkaus ehti lähettää kaksi vahvistusta ennen kuin painike meni pois käytöstä. Backend hyväksyi molemmat rinnakkaiset pyynnöt (designin riski, versionumeron tarkistus specissä 007), ja lokiin tuli kaksi `JOB_ASSIGNED`-tapahtumaa (T14:n käsitarkistus). E4 vaatii, että tuplaklikkaus tuottaa yhden vahvistuksen.
- Vaihtoehdot: pelkkä `disabled={isPending}` (ei estä tuplaklikkausta, todettu käsin), `useIsMutating` (sama viive) tai backendin lukitus (kuuluu speciin 007, ks. P-024 ja specin 004 riskit).

**P-030 Keikan kenttä `original_date`** · HYVÄKSYTTY · 2026-12-03
- Päätös: tauluun `job` lisätään `original_date` (päivä ennen ensimmäistä siirtoa, nullable). Siirto asettaa sen, kun kenttä on tyhjä, ja `original_start_time` (P-027) saa arvon, kun aika muuttuu. (spec 005)
- Perustelu: siirron asiakasviesti kertoo alkuperäisen päivän ja ajan (spec 005 AC-21). Ne ovat keikan tilaa, eikä niitä johdeta tapahtumalokista (sama periaate kuin P-027).
- Vaihtoehdot: alkuperäinen päivä tapahtumalokin JSON-rakenteesta (viesti riippuisi lokin rakenteesta) tai siirto uutena keikkarivinä (historia, versio ja viestit hajoaisivat kahdelle riville).

**P-031 Siirtoehdotukset specin 002 aikataulufunktioilla** · HYVÄKSYTTY · 2026-12-03
- Päätös: siirtoehdotukset (`domain/rescheduling.py`) käyttävät specin 002 funktioita `candidate_day`, `plan_insertion`, `exclusion_reasons` ja `score_factors`. Karsintasyistä jätetään pois siirtymä- ja myöhästymisrajan syyt (`TRAVEL`, `LATENESS`), ja aika hyväksytään vain, jos myöhästyminen on 0 min. (spec 005 AC-3, kehittäjän päätös 2026-12-03)
- Perustelu: tauon, siirtymän, työpäivän ja työajan säännöt ovat yhdessä paikassa, ja poikkeus näkyy koodissa nimettyinä syykoodeina.
- Vaihtoehdot: siirrolle oma `SelectionConfig` suurilla rajoilla (sääntö piiloutuisi lukuarvoihin) tai oma aikataulun tarkistus (samat säännöt kahdessa paikassa).

**P-032 Esimerkkidatan satunnaisvirrat siivoojittain ja asiakkaittain** · HYVÄKSYTTY · 2026-12-03
- Päätös: generaattori johtaa jokaiselle siivoojalle (kiertomallit) ja asiakkaalle (tiedot, aika ja kesto sekä erikseen historian sijaisarvonta) oman virran `random.Random(f"{SEED}:{avain}")`. Kiertomallin vaihe lasketaan paikan järjestysnumerosta. Lukittu paikka arpoo mallinsa normaalisti, ja lukitus vain korvaa tuloksen. Tarkentaa P-018:aa. (spec 005, M-5)
- Perustelu: skenaarion lukitus muuttaa vain lukittua paikkaa. Prototyypissä yksi lukitus muutti 2 asiakasta ja 19 keikkaa, kun yhteisellä virralla muuttui 135 asiakasta ja noin 800 keikkaa. Tulevat säädöt (specit 006 ja 009) eivät riko muita skenaarioita tai testejä.
- Vaihtoehdot: nykyinen yksi virta (jokainen säätö sekoittaa koko datan) tai yksi sekoitettu mallitaulukko kaikille paikoille (yhtä paikallinen, mutta ei siivoojakohtainen virta).
