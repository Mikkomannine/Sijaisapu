---
spec: 003
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 003 – Design

## Yhteenveto
Backendiin tulee neljä rajapintaa: `POST /api/absences`, `POST /api/absences/preview`, `GET /api/day` ja `GET /api/queue`. Tiedostot jaetaan näin:
- **Säännöt** puhtaina funktioina tiedostoissa `app/domain/absences.py` (päivien tarkistus, päällekkäisyys, vaikuttuvat tilat) ja `app/domain/calendar.py` (edellinen ja seuraava arkipäivä).
- **Tietokannan luku ja kirjoitus** palvelukerroksessa P-021:n mukaisesti: `app/services/absences.py` ja `app/services/schedule.py`.
- **Esikatselu ja kirjaus** käyttävät samaa funktiota `plan_absence`, joten ne palauttavat aina samat keikat ja samat virheet (AC-11). Kirjaus tallentaa poissaolon ja päivittää keikat yhdessä transaktiossa.

Frontendissä etusivusta tulee työnjohtajan näkymä, jossa päivänäkymä ja työjono ovat rinnakkain samalla sivulla. Reititintä ei tarvita, joten uutta riippuvuutta ei tule. Kirjausmodaali ja nollauksen vahvistus jakavat uuden `Modal`-komponentin (`<dialog>`, P-020). Kaikki kyselyt päivitetään kirjauksen jälkeen, kuten nollauksessa.

## Tiedostot
| Polku | Uusi / muutos | Mitä |
|---|---|---|
| `backend/app/config.py` | muutos | `PLAN_END_DATE = date(2026, 12, 18)` (siirretty generaattorista) ja `DEFAULT_ACTOR = "Työnjohtaja"` |
| `backend/app/seed/generator.py` | muutos | `PLAN_END` luetaan configista (`PLAN_END = PLAN_END_DATE`). Data ei muutu. |
| `backend/app/domain/absences.py` | uusi | `AbsenceErrorCode`, `AFFECTED_STATUSES`, `validate_absence_dates`, `periods_overlap`, `is_affected_by_absence` |
| `backend/app/domain/calendar.py` | uusi | `adjacent_workdays` |
| `backend/app/domain/texts.py` | muutos | `format_date_fi` ("ti 8.12.2026") ja `format_date_range_fi` |
| `backend/app/services/views.py` | uusi | Jäädytetyt lukumallit `JobView`, `DayCleanerView`, `DayView`, `AbsenceImpact`, `RecordedAbsence` |
| `backend/app/services/schedule.py` | uusi | `get_day(session, day)`, `get_queue(session)` ja yhteinen `_job_views`-kysely |
| `backend/app/services/absences.py` | uusi | `AbsenceError`, `plan_absence`, `record_absence` |
| `backend/app/schemas/jobs.py` | uusi | `JobSummary`, `DayCleaner`, `DayResponse` |
| `backend/app/schemas/absences.py` | uusi | `AbsenceRequest`, `AbsenceOut`, `AbsenceImpactResponse`, `AbsenceCreatedResponse`, `AbsenceErrorResponse` |
| `backend/app/api/absences.py` | uusi | `POST /absences`, `POST /absences/preview` |
| `backend/app/api/schedule.py` | uusi | `GET /day`, `GET /queue` |
| `backend/app/api/__init__.py` | muutos | Uudet reitittimet mukaan |
| `frontend/openapi.json`, `frontend/src/api/schema.d.ts` | generoitu | `npm run types` (ei käsin) |
| `frontend/src/api/client.ts` | muutos | `ApiError` lukee virhevastauksen kentät `code` ja `detail` |
| `frontend/src/api/hooks.ts` | muutos | Tyypit sekä `useDay`, `useQueue`, `useAbsencePreview` ja `useRecordAbsence` |
| `frontend/src/format.ts` | muutos | `formatShortDay`, `formatClock`, `formatJobCount`, `formatAffectedSummary` ja `toMinutes` |
| `frontend/src/labels.ts` | uusi | Tilojen ja sisäänpääsytapojen suomenkieliset tekstit sekä tilojen värit |
| `frontend/src/components/Modal.tsx` | uusi | `<dialog>`-kuori: `showModal`, Esc ja taustan klikkaus (siirretty ConfirmDialogista) |
| `frontend/src/components/ConfirmDialog.tsx` | muutos | Käyttää `Modal`-komponenttia. Ulkoinen käytös ei muutu. |
| `frontend/src/components/DayView.tsx` | uusi | Otsikko, päivän vaihto, laskuri, "Ilmoita poissaolo", värien selitys ja aikajana |
| `frontend/src/components/Timeline.tsx` | uusi | CSS-grid-aikajana |
| `frontend/src/components/AbsenceDialog.tsx` | uusi | Kirjausmodaali ja esikatselu |
| `frontend/src/components/WorkQueue.tsx` | uusi | Työjonon kortit |
| `frontend/src/App.tsx` | muutos | Asettelu: banneri, päivänäkymä ja työjono. Valitun päivän tila. Palvelimen tila -kortti siirtyy alas. |
| `backend/tests/test_absence_rules.py` | uusi | Domainin yksikkötestit (AC-5, AC-7, AC-2) ja `adjacent_workdays` |
| `backend/tests/test_api_absences.py` | uusi | AC-1–AC-11 |
| `backend/tests/test_api_day.py` | uusi | AC-12–AC-15 |
| `backend/tests/test_api_queue.py` | uusi | AC-16–AC-17 |
| `docs/paatokset.md` | muutos | P-023 ja P-024 (EHDOTUS) |

## Tietomalli
Ei muutoksia tauluihin. Taulussa `absence` on jo kentät `cleaner_id`, `start_date`, `end_date` (nullable), `recorded_at` ja `recorded_by` (spec 001). Keikan `status` ja `version` ovat valmiina.

`PLAN_END_DATE` siirtyy generaattorista configiin, jotta päivänäkymän navigointi ja esimerkkidata käyttävät samaa rajaa. Generaattorin tulos ei muutu, ja specin 001 testit varmistavat tämän.

## API
Kaikki polut ovat `/api`-etuliitteen alla. Päivät ovat ISO-muodossa (`2026-12-08`) ja kellonajat muodossa `09:00:00`.

| Metodi | Polku | Pyyntö | Vastaus | Virheet |
|---|---|---|---|---|
| POST | `/absences/preview` | `AbsenceRequest` | 200 `AbsenceImpactResponse` | 422 `AbsenceErrorResponse` (päivät, siivooja), 409 `AbsenceErrorResponse` (päällekkäinen), 422 FastAPI-validointi (tyyppivirhe, ylimääräinen kenttä) |
| POST | `/absences` | `AbsenceRequest` | 201 `AbsenceCreatedResponse` | Samat kuin esikatselussa |
| GET | `/day?date=YYYY-MM-DD` | `date` valinnainen, oletus demopäivä | 200 `DayResponse` | 422 FastAPI-validointi (virheellinen päivä) |
| GET | `/queue` | – | 200 `list[JobSummary]` | – |

**Skeemat** (`schemas/`, Pydantic, `from_attributes=True` lukumalleille):
- `AbsenceRequest`: `cleaner_id: int`, `start_date: date`, `end_date: date | None = None`. `model_config = ConfigDict(extra="forbid")`, joten esimerkiksi kenttä `reason` hylätään 422:lla (AC-1). `end_date` on skeemassa valinnainen, jotta puuttuva loppupäivä saa suomenkielisen virheen `ABSENCE_END_REQUIRED` (AC-5). Kentän kuvaus kertoo, että se on pakollinen ja että avoin loppupäivä tulee specissä 009.
- `AbsenceOut`: `id`, `cleaner_id`, `start_date`, `end_date: date | None`, `recorded_at: datetime`, `recorded_by: str`. Syykenttää ei ole.
- `JobSummary`: `id`, `date`, `start_time`, `end_time`, `duration_min`, `status: JobStatus`, `version`, `customer_id`, `customer_name`, `municipality`, `area`, `access_type: AccessType`, `assigned_cleaner_id: int | None`, `assigned_cleaner_name: str | None`. Spec 004 tarvitsee kentän `version` vahvistukseen (`expected_version`).
- `AbsenceImpactResponse`: `cleaner_id`, `cleaner_name`, `start_date`, `end_date`, `affected_count: int`, `affected_jobs: list[JobSummary]`.
- `AbsenceCreatedResponse`: kuten `AbsenceImpactResponse`, ja lisäksi `absence: AbsenceOut`. Keikkojen tila on vastauksessa jo `NEEDS_ACTION`, ja versio on kasvanut.
- `AbsenceErrorResponse`: `code: AbsenceErrorCode`, `detail: str` (suomeksi, näytetään käyttäjälle sellaisenaan).
- `DayCleaner`: `id`, `name`, `workday_start`, `workday_end`, `absent: bool`, `jobs: list[JobSummary]`.
- `DayResponse`: `date`, `previous_date: date | None`, `next_date: date | None`, `cleaners: list[DayCleaner]`.

**Virhekoodit** (`AbsenceErrorCode`, StrEnum):

| Koodi | HTTP | Viesti (`detail`) |
|---|---|---|
| `ABSENCE_END_REQUIRED` | 422 | Loppupäivä puuttuu. |
| `ABSENCE_END_BEFORE_START` | 422 | Loppupäivä on ennen alkupäivää. |
| `ABSENCE_START_IN_PAST` | 422 | Alkupäivä ei voi olla ennen demopäivää ti 8.12.2026. |
| `CLEANER_NOT_FOUND` | 422 | Siivoojaa ei löydy. |
| `CLEANER_INACTIVE` | 422 | Siivooja Laura K. ei ole aktiivinen. |
| `ABSENCE_OVERLAP` | 409 | Siivoojalla Laura K. on jo poissaolo ti 8.12.2026–ke 9.12.2026. |

Virhe palautetaan `JSONResponse`-vastauksena kuten specin 001 nollauksessa. Virhekoodit ja skeemat ilmoitetaan reitin `responses`-parametrissa, jotta ne näkyvät OpenAPI-skeemassa ja generoiduissa tyypeissä.

## Logiikka

### Domain: poissaolon säännöt (`domain/absences.py`)
- `AFFECTED_STATUSES = frozenset({JobStatus.SCHEDULED, JobStatus.REASSIGNED})` (AC-2, oletus `REASSIGNED`).
- `is_affected_by_absence(status, job_date, start, end) -> bool`: tila kuuluu joukkoon `AFFECTED_STATUSES`, ja `start <= job_date <= end`.
- `validate_absence_dates(start, end, today) -> AbsenceErrorCode | None` tarkistaa järjestyksessä:
  1. `end is None` → `ABSENCE_END_REQUIRED`
  2. `end < start` → `ABSENCE_END_BEFORE_START`
  3. `start < today` → `ABSENCE_START_IN_PAST`.

  `start == end` on sallittu (yhden päivän poissaolo). `start == today` on sallittu.
- `periods_overlap(a_start, a_end, b_start, b_end) -> bool`: `a_start <= b_end` ja `b_start <= a_end`, kun avoin loppu (`None`) tulkitaan äärettömäksi. Yhteinen päivä riittää päällekkäisyyteen, mutta peräkkäiset jaksot (9.12. ja 10.12.) eivät ole päällekkäin (AC-7). Avoin loppu tulee vasta specissä 009, mutta funktio käsittelee sen jo nyt, koska kenttä voi olla tyhjä.

### Domain: arkipäivänavigointi (`domain/calendar.py`)
- `adjacent_workdays(day, first, last) -> tuple[date | None, date | None]`:
  - `previous`: suurin arkipäivä `d`, jolle `first <= d < day`, tai `None`
  - `next`: pienin arkipäivä `d`, jolle `day < d <= last`, tai `None`.

  Arkipäivä on ma–pe. Toimii myös, kun `day` on välin ulkopuolella tai viikonloppuna. Esimerkiksi la 12.12. → (pe 11.12., ma 14.12.).
- Päivänäkymä kutsuu funktiota arvoilla `first = DEMO_DATE` ja `last = PLAN_END_DATE` (AC-19).

### Palvelu: suunnitelma ja kirjaus (`services/absences.py`)
`class AbsenceError(Exception)`: `code: AbsenceErrorCode` ja `message: str`.

`plan_absence(session, request, *, today=DEMO_DATE) -> AbsenceImpact` ei kirjoita mitään. Se tarkistaa järjestyksessä ja nostaa ensimmäisestä virheestä `AbsenceError`in:
1. `validate_absence_dates(request.start_date, request.end_date, today)`
2. `session.get(Cleaner, cleaner_id)`: jos riviä ei ole → `CLEANER_NOT_FOUND`, ja jos `active` on epätosi → `CLEANER_INACTIVE`
3. Siivoojan olemassa olevat poissaolot: ensimmäinen päällekkäinen (`id`-järjestyksessä) → `ABSENCE_OVERLAP`, ja viestiin tulevat sen päivät (`format_date_range_fi`).
4. Vaikuttuvat keikat: `Job.assigned_cleaner_id == cleaner_id`, `start_date <= Job.date <= end_date`, `Job.status IN AFFECTED_STATUSES`. Järjestys on päivä, alkuaika ja `id`. Rivit muunnetaan `JobView`-olioiksi yhteisellä kyselyllä (ks. alla).

`record_absence(session, request, *, today=DEMO_DATE, now: datetime) -> RecordedAbsence`:
1. `impact = plan_absence(...)`. Virhe välitetään eteenpäin, eikä mitään ole kirjoitettu.
2. Lisätään `Absence(cleaner_id, start_date, end_date, recorded_at=now, recorded_by=DEFAULT_ACTOR)`.
3. Jokaiselle `impact.affected_jobs`-keikalle: `status = NEEDS_ACTION` ja `version += 1`. `assigned_cleaner_id` ja `original_cleaner_id` eivät muutu (AC-4).
4. `commit`. Jos tulee poikkeus, tehdään `rollback` ja poikkeus nostetaan uudelleen, eli kaikki tai ei mitään.
5. Keikat luetaan uudelleen samalla kyselyllä, ja palautetaan tallennettu poissaolo ja päivitetyt keikat.

Rajapinta antaa `now = datetime.now(UTC).replace(tzinfo=None)`, eli kirjausaika tallennetaan UTC-aikana ilman aikavyöhykettä samaan `DateTime`-sarakkeeseen kuin muut ajat. Testit voivat antaa kiinteän ajan.

Esikatselu ja kirjaus kutsuvat samaa `plan_absence`-funktiota, joten ne palauttavat samat keikat ja samat virheet (AC-11). Toinen samanlainen kirjaus osuu päällekkäisyystarkistukseen ennen yhtään kirjoitusta (AC-10).

### Palvelu: päivänäkymä ja työjono (`services/schedule.py`)
- `_job_views(session, *conditions) -> list[JobView]`: `select(Job, Customer, Cleaner.name)`, liitokset `Job.customer_id → Customer` ja ulkoliitos `Job.assigned_cleaner_id → Cleaner`. Järjestys on `Job.date`, `Job.start_time` ja `Job.id`. Loppuaika lasketaan näin: `end_time = start_time + duration_min` (keikat eivät ylitä keskiyötä, spec 002).
- `get_day(session, day) -> DayView`:
  1. Aktiiviset siivoojat `ORDER BY name, id` (AC-12).
  2. `_job_views(Job.date == day, Job.assigned_cleaner_id IN aktiiviset)` ryhmiteltynä siivoojittain. Siivooja ilman keikkoja saa tyhjän listan (AC-12, AC-14).
  3. `absent`: siivoojalla on poissaolo, jolle `start_date <= day` ja (`end_date IS NULL` tai `end_date >= day`). Ehto on sama kuin specin 002 palvelussa.
  4. `previous_date` ja `next_date` saadaan funktiolla `adjacent_workdays(day, DEMO_DATE, PLAN_END_DATE)`.

  Keikat näytetään kaikissa tiloissa tekijän rivillä (AC-13). Tekijättömät keikat (`assigned_cleaner_id IS NULL`, esim. peruttu keikka specissä 005) eivät näy päivänäkymässä. Esimerkkidatassa niitä ei ole.
- `get_queue(session) -> list[JobView]`: `_job_views(Job.status == NEEDS_ACTION)` kaikilta päiviltä. Järjestys on päivä, alkuaika ja `id` (AC-16). `assigned_cleaner_name` on poissa olevan tekijän nimi.

### Rajapinnat (`api/absences.py`, `api/schedule.py`)
Rajapinnat ovat ohuita: ne kutsuvat palvelua, muuntavat lukumallit skeemoiksi (`model_validate`) ja muuntavat `AbsenceError`in vastaukseksi `JSONResponse(status, AbsenceErrorResponse)`. HTTP-koodi määräytyy virhekoodin mukaan: `ABSENCE_OVERLAP` → 409, muut → 422. `GET /day` käyttää parametrina `date: dt.date | None = Query(None)`, ja `None` tarkoittaa demopäivää (AC-14).

### Päivämäärätekstit (`domain/texts.py`)
- `format_date_fi(d)` → "ti 8.12.2026". Viikonpäivät ovat kiinteänä taulukkona (`ma ti ke to pe la su`), joten tulos ei riipu järjestelmän lokaalista.
- `format_date_range_fi(start, end)` → "ti 8.12.2026–ke 9.12.2026". Kun päivät ovat samat, tulos on vain yksi päivä. Avoin loppu: "ti 8.12.2026 alkaen".

## Käyttöliittymä
Kaikki tekstit ovat suomeksi. Tyypit tulevat generoidusta skeemasta (`components['schemas'][...]`).

### Asettelu (`App.tsx`)
- Ylhäällä otsikko "Sijaisapu" ja banneri (demopäivä ja "Nollaa demo", ennallaan).
- Leveällä näytöllä (`lg`) kaksi saraketta: päivänäkymä vasemmalla (noin 2/3) ja työjono oikealla. Kapealla näytöllä työjono on päivänäkymän alla.
- Palvelimen tila -kortti (spec 000) siirtyy sivun alaosaan sellaisenaan.
- Sivun leveys kasvaa (`max-w-3xl` → `max-w-7xl`).
- `selectedDate` on `useState`. Alkuarvo on `null`, jolloin `useDay(null)` hakee demopäivän ilman parametria (AC-14). Sen jälkeen arvoksi asetetaan vastauksen `previous_date` tai `next_date`.

### Hookit (`api/hooks.ts`)
- `useDay(date: string | null)`: `queryKey ['day', date]`, `GET /api/day` (`?date=` vain, jos arvo on annettu). `placeholderData: keepPreviousData`, jotta aikajana ei välähdä tyhjänä päivää vaihdettaessa.
- `useQueue()`: `queryKey ['queue']`, `GET /api/queue`.
- `useAbsencePreview(request | null)`: `queryKey ['absence-preview', request]`, `POST /api/absences/preview`, `enabled: request !== null`, `retry: false` (4xx-vastauksia ei yritetä uudelleen). Esikatselu on sivuvaikutukseton, joten se on kysely eikä mutaatio.
- `useRecordAbsence()`: mutaatio `POST /api/absences`. Onnistuessa kutsutaan `queryClient.invalidateQueries()`, jolloin päivä, jono ja esikatselut päivittyvät (AC-21).

### Virheet (`api/client.ts`)
`ApiError` saa kentät `code?: string` ja `detail?: string`. Kun vastaus ei ole 2xx, runko yritetään lukea JSON-muodossa. Jos `detail` on merkkijono, se tallennetaan kenttään `detail` ja `code` kenttään `code`. FastAPI:n validointivirheiden `detail` on lista, joten sitä ei käytetä. Käyttöliittymä näyttää kentän `detail`, jos se on annettu, ja muuten yleisen virheviestin.

### Päivänäkymä (`DayView.tsx`, `Timeline.tsx`)
- **Otsikkorivi:**
  - painike "‹ Edellinen" (poissa käytöstä, kun `previous_date` puuttuu)
  - päivä muodossa "ke 9.12.2026" (`formatDemoDate`)
  - painike "Seuraava ›" (poissa käytöstä, kun `next_date` puuttuu)
  - laskuri ja painike "Ilmoita poissaolo".
- **Laskuri:** työjonon pituus `useQueue`-kyselystä, esimerkiksi "4 keikkaa vaatii toimenpiteen" tai "1 keikka vaatii toimenpiteen". Kun jono on tyhjä, laskuri on harmaa ("0 keikkaa vaatii toimenpiteen"). Kun keikkoja on, laskuri on korostettu (punertava) (AC-22).
- **Aikajana:**
  - CSS-grid. Ensimmäinen sarake on siivoojan nimi (`12rem`), ja aikasarakkeita on yksi viittä minuuttia kohden.
  - Alku on aikaisin `workday_start` tai keikan alku pyöristettynä alas tasatuntiin, ja loppu on myöhäisin `workday_end` tai keikan loppu pyöristettynä ylös. Esimerkkidatalla väli on 8–17 eli 108 saraketta.
  - Ylimpänä on tuntiasteikko ("8", "9", … "17").
  - Keikkalohko: `gridColumn = 2 + (alku − aikajanan alku) / 5` ja `span = kesto / 5`. Minuutit pyöristetään alas viiteen. Lohkon väri määräytyy tilan mukaan.
  - Lohkossa on asiakkaan nimi ja alue sekä aika "9.00–12.00" (katkaistaan, jos tila ei riitä). `title`-attribuutissa on asiakas, aika, kunta ja alue, sisäänpääsytapa ja tila.
  - Poissa olevan siivoojan rivillä on merkintä "Poissa", ja rivin tausta on vaalea raidoitus (AC-18).
  - Kapealla näytöllä aikajana vierii vaakasuunnassa (`overflow-x-auto`, vähimmäisleveys).
- **Värien selitys** (`labels.ts`) aikajanan alla:

  | Tila | Teksti | Väri |
  |---|---|---|
  | `SCHEDULED` | Suunniteltu | sininen |
  | `NEEDS_ACTION` | Vaatii toimenpiteen | punainen |
  | `REASSIGNED` | Sijainen vahvistettu | vihreä |
  | `RESCHEDULED` | Siirretty | violetti |
  | `CANCELLED_COMPANY` | Peruttu | harmaa |
  | `DONE` | Tehty | vaaleanharmaa |

  Selityksessä näytetään tulevien keikkojen tilat (ei `DONE`). Tekstit ovat oletuksia, joista "Vaatii toimenpiteen" ja "Sijainen vahvistettu" tulevat suunnitelmasta.
- **Tilat:**
  - lataus: "Ladataan päivän keikkoja…"
  - virhe: "Päivän keikkoja ei saatu haettua." ja painike "Yritä uudelleen" (E6, ei tyhjää aikajanaa).

### Kirjausmodaali (`AbsenceDialog.tsx`)
- **Rakenne:** `Modal`-pohja, otsikko "Ilmoita poissaolo". Kentät:
  - "Siivooja": `<select>`, aktiiviset siivoojat päivänäkymän vastauksesta, ensimmäisenä vaihtoehto "Valitse siivooja"
  - "Alkupäivä": `<input type="date">`, oletuksena demopäivä, `min` = demopäivä
  - "Loppupäivä": `<input type="date">`, oletuksena alkupäivä, `min` = alkupäivä.

  Jos alkupäivä siirtyy loppupäivän yli, loppupäivä siirtyy samaksi. Syykenttää ei ole (AC-20).
- **Esikatselu:** kun siivooja on valittu ja molemmat päivät on annettu, `useAbsencePreview` hakee vaikutuksen.
  - Ladatessa: "Lasketaan vaikutusta…".
  - Onnistuessa: yhteenveto `formatAffectedSummary`-funktiolla, esimerkiksi "4 keikkaa: ti 8.12. ja ke 9.12.", "1 keikka: ti 8.12." tai "Ei keikkoja valitulla välillä." Sen alla lista keikoista: "ti 8.12. 9.00–12.00 · Koti Saarela · Lauttasaari, Helsinki". Päivät luetellaan pilkuin, ja kaksi viimeistä yhdistetään sanalla "ja".
  - Virheellä: palvelimen `detail` punaisella (`role="alert"`), esimerkiksi päällekkäisen poissaolon viesti.
- **Painikkeet:** "Peruuta" ja "Kirjaa poissaolo". Kirjauspainike on käytössä vain, kun esikatselu on onnistunut eikä kirjaus ole kesken. Kirjauksen ajan teksti on "Kirjataan…" (AC-21, E5).
- **Onnistuminen:** modaali sulkeutuu, ja lomake tyhjenee. `DayView` näyttää 5 sekunnin ajan ilmoituksen (`role="status"`), esimerkiksi "Poissaolo kirjattu. 4 keikkaa siirtyi työjonoon." tai "Poissaolo kirjattu. Keikkoja ei siirtynyt työjonoon."
- **Virhe:** modaali pysyy auki ja näyttää palvelimen `detail`-viestin tai viestin "Poissaolon kirjaus epäonnistui." (E6).
- **Peruutus:** "Peruuta", Esc ja taustan klikkaus sulkevat modaalin tallentamatta mitään.

### Työjono (`WorkQueue.tsx`)
- Otsikko "Työjono" ja lukumäärä.
- **Kortti jokaisesta keikasta API:n järjestyksessä:**
  - asiakkaan nimi
  - "ti 8.12. klo 9.00–12.00"
  - "Lauttasaari, Helsinki"
  - sisäänpääsytapa ("Asiakas avaa", "Avain toimistolla", "Avain siivoojalla" tai "Avainboksi")
  - tilamerkki "Vaatii toimenpiteen"
  - "Poissa: Laura K."

  Kortit eivät ole vielä painettavia. Keikan avaaminen kuuluu speciin 004.
- **Tyhjä jono:** "Ei toimenpiteitä vaativia keikkoja." Lataus- ja virhetilat kuten päivänäkymässä.

### `Modal.tsx` ja `ConfirmDialog.tsx`
`Modal` kokoaa `<dialog>`-logiikan, joka on nyt `ConfirmDialog`issa:
- `showModal()` ja `close()` `open`-propin mukaan
- `onCancel` Esc-näppäimelle ja taustan klikkaukselle
- `aria-labelledby`
- `children`.

`ConfirmDialog` käyttää sitä, ja nollauksen vahvistuksen ulkoasu ja käytös pysyvät samoina. Tarkistetaan käsin osana AC-18:aa (spec 001 AC-11 toimii edelleen).

## Testisuunnitelma
API-testit käyttävät `client`-fixturea, jossa on muistinvarainen kanta ja esimerkkidata, ja jokainen testi saa oman kannan (spec 000 AC-8). Keikat haetaan asiakkaan nimen ja päivän perusteella, kuten specin 002 skenaariotesteissä, ei tunnisteella. Tietokannan muuttumattomuus tarkistetaan funktiolla `tests.helpers.snapshot`.

| AC | Testi | Taso |
|---|---|---|
| AC-1 | `test_ac1_records_absence_with_only_dates_and_recorder`: vastaus 201. Kentän `absence` avaimet ovat täsmälleen `id, cleaner_id, start_date, end_date, recorded_at, recorded_by`, `recorded_by == "Työnjohtaja"`, ja `recorded_at` on testin alku- ja loppuajan välissä. Kannassa on yksi rivi. | API |
| AC-1 | `test_ac1_reason_field_is_rejected`: kenttä `reason` → 422, ja kanta ei muutu | API |
| AC-2 | `test_ac2_jobs_in_range_move_to_needs_action`: Laura 8.–9.12. → vastauksen keikat ovat kannassa tilassa `NEEDS_ACTION`, ja `affected_count == len(affected_jobs)` | API |
| AC-2 | `test_ac2_reassigned_job_is_affected`: Sarin tulevan keikan tilaksi asetetaan testissä `REASSIGNED`, ja Sarin poissaolo siirtää sen jonoon | API |
| AC-2 | `test_ac2_is_affected_by_absence` (parametrisoitu: tila × päivä välin alussa, lopussa ja ulkopuolella) | yksikkö |
| AC-3 | `test_ac3_other_jobs_unchanged`: koko `job`-taulun snapshot ennen ja jälkeen, kun vaikuttuneet keikat poistetaan vertailusta. Lauran torstain keikat ja historian `DONE`-keikat ovat ennallaan. | API |
| AC-4 | `test_ac4_assignee_kept_and_version_incremented` | API |
| AC-5 | `test_ac5_invalid_dates_rejected` (parametrisoitu: loppu puuttuu, loppu ennen alkua, alku ennen demopäivää) → 422, oikea `code`, suomenkielinen `detail`, kanta ei muutu | API |
| AC-5 | `test_ac5_validate_absence_dates` (parametrisoitu, myös rajat `start == end` ja `start == today`) | yksikkö |
| AC-6 | `test_ac6_unknown_or_inactive_cleaner_rejected` (parametrisoitu: olematon id ja testissä passiiviseksi asetettu siivooja) → 422 `CLEANER_NOT_FOUND` tai `CLEANER_INACTIVE`, kanta ei muutu | API |
| AC-7 | `test_ac7_overlapping_absence_rejected`: 8.–9.12. ja sitten 9.–10.12. → 409 `ABSENCE_OVERLAP`, viestissä "ti 8.12.2026–ke 9.12.2026", kanta ei muutu | API |
| AC-7 | `test_ac7_consecutive_absences_allowed`: 8.–9.12. ja sitten 10.–11.12. → 201 | API |
| AC-7 | `test_ac7_periods_overlap` (parametrisoitu: sisäkkäiset, yksi yhteinen päivä, peräkkäiset, avoin loppu) | yksikkö |
| AC-8 | `test_ac8_absence_without_jobs_is_recorded`: la 12.12.–su 13.12. → 201, `affected_count == 0`, poissaolo on kannassa | API |
| AC-9 | `test_ac9_recorded_absence_excludes_cleaner_from_candidates`: Sari T. 8.12. API:n kautta, sitten `evaluate_job_candidates` Lauttasaaren keikalle sovelluksen sessiolla → Sari on karsittujen joukossa syyllä "Poissa" | API |
| AC-10 | `test_ac10_same_absence_twice_second_rejected`: toinen kutsu → 409, keikkojen snapshot ei muutu toisella kerralla | API |
| AC-11 | `test_ac11_preview_matches_record_and_writes_nothing`: esikatselu → snapshot ennallaan. Sitten kirjaus samoilla tiedoilla, ja keikkojen tunnisteet ja määrä ovat samat. | API |
| AC-11 | `test_ac11_preview_returns_same_errors` (parametrisoitu AC-5–AC-7:n tapauksilla): sama status ja `code` kuin kirjauksessa | API |
| AC-12 | `test_ac12_day_lists_all_active_cleaners_sorted_with_absence_flag`: 12 siivoojaa aakkosjärjestyksessä, myös ilman keikkoja, `absent` epätosi kaikilla. Passiiviseksi asetettu siivooja puuttuu. | API |
| AC-13 | `test_ac13_day_jobs_sorted_with_fields`: jokaisen siivoojan keikat alkuajan mukaan. Kentät ja `end_time == start_time + duration_min`. Keikat vastaavat kannan saman päivän keikkoja. | API |
| AC-14 | `test_ac14_day_defaults_to_demo_date`, `test_ac14_invalid_date_is_422`, `test_ac14_weekend_returns_cleaners_without_jobs` | API |
| AC-14, AC-19 | `test_day_navigation_dates` (8.12. → edellinen puuttuu, 18.12. → seuraava puuttuu, pe 11.12. → seuraava ma 14.12.) ja `test_adjacent_workdays` (parametrisoitu, myös viikonloppu ja välin ulkopuoli) | API ja yksikkö |
| AC-15 | `test_ac15_laura_absent_on_tuesday_with_needs_action_jobs` | API |
| AC-16 | `test_ac16_queue_sorted_with_fields`: kahden siivoojan poissaolot, joiden keikat lomittuvat → järjestys päivä, alkuaika, id. Kentät ja `assigned_cleaner_name`. | API |
| AC-16 | `test_ac16_empty_queue_is_empty_list` | API |
| AC-17 | `test_ac17_laura_scenario_queue_order`: kirjaus palauttaa 4 keikkaa, ja jono on täsmälleen Saarela ti 9.00, Lehtimäki ti 12.30, Keränen ke 9.00, Nurminen ke 13.00 | API |
| AC-18–AC-22 | Käsin tarkistuslistalla (alla). `npm run typecheck` ja `npm run types:check` varmistavat, että frontend käyttää generoituja tyyppejä. | käsin |

Lisäksi `test_format_date_fi` ja `test_format_date_range_fi` (yksikkö) suomenkielisille virheviesteille.

**Käsin tehtävä tarkistuslista (AC-18–AC-22, E6):**
1. Etusivu näyttää ti 8.12.2026: 12 riviä, keikat oikeilla kohdilla, värien selitys, laskuri "0 keikkaa vaatii toimenpiteen" ja tyhjä jono. "Nollaa demo" toimii kuten ennenkin.
2. Edellinen on poissa käytöstä. Seuraava vie ke 9.12.2026:aan, ja pe 11.12.:sta seuraava vie ma 14.12.:een. Pe 18.12.:na seuraava on poissa käytöstä.
3. "Ilmoita poissaolo" → Laura K., 8.12.–9.12. → "4 keikkaa: ti 8.12. ja ke 9.12." ja neljä riviä. Syykenttää ei ole.
4. Kirjaa → ilmoitus "Poissaolo kirjattu. 4 keikkaa siirtyi työjonoon.", Lauran rivillä "Poissa" ja punaiset lohkot, laskuri 4 ja jonossa neljä korttia oikeassa järjestyksessä.
5. Sama kirjaus uudelleen → modaalissa päällekkäisyysviesti, ja kirjauspainike on poissa käytöstä.
6. Loppupäiväksi alkupäivää aikaisempi päivä kirjoitettuna → virheviesti.
7. Pysäytä backend ja lataa sivu → päivänäkymä ja jono näyttävät virheen eivätkä tyhjää aikajanaa (E6).

## Riskit ja hylätyt vaihtoehdot
- **Rinnakkaiset kirjaukset:** kaksi samanaikaista pyyntöä voivat ohittaa päällekkäisyystarkistuksen ennen kumpaakaan kirjoitusta. Yhden käyttäjän demossa painikkeen esto riittää (E5), ja rinnakkaiset muutokset kuuluvat speciin 007. Hylätty: `BEGIN IMMEDIATE` tai tietokantatason rajoite (SQLite ei tue päällekkäisten välien poissulkevaa rajoitetta).
- **`end_date` valinnaisena skeemassa:** OpenAPI näyttää kentän valinnaisena, vaikka palvelin vaatii sen. Valinta tehtiin, jotta virhe olisi suomeksi ja koodillinen (AC-5). Spec 009 sallii avoimen lopun, jolloin skeema on jo oikea. Hylätty: pakollinen kenttä ja oma `RequestValidationError`-käsittelijä, joka muuttaisi kaikkien rajapintojen validointivirheiden muodon.
- **Esikatselu kyselynä:** jokainen kenttämuutos tekee uuden POST-kutsun. Kutsuja on vähän ja ne ovat kevyitä. TanStack Query tallentaa tulokset avaimen mukaan välimuistiin.
- **Aikajanan leveys:** 108 saraketta ja 12 riviä mahtuvat työpöydän näytölle. Kapealla näytöllä aikajana vierii vaakasuunnassa.
- **Hylätty: erillinen työjonosivu ja reititin** (esim. react-router). Se olisi uusi riippuvuus. Samalla sivulla laskuri, aikajana ja jono päivittyvät yhdessä, mikä tukee AC-21:tä.
- **Hylätty: esikatselu parametrilla** `POST /api/absences?dry_run=true`. Sama polku palauttaisi kahta eri vastausmuotoa (200 ja 201), ja OpenAPI-tyypit monimutkaistuisivat (P-023).
- **Hylätty: vaikutusten laskenta frontendissä** päivänäkymän datasta. Data on vain yhdeltä päivältä, ja säännöt olisivat kahdessa paikassa.
- **Hylätty: oma `GET /api/cleaners`.** Kirjausmodaali saa aktiiviset siivoojat päivänäkymän vastauksesta, joka sisältää aina kaikki aktiiviset siivoojat päivästä riippumatta (AC-12).
- **Navigoinnin rajat palvelimelta:** `previous_date` ja `next_date` tulevat API:sta, joten frontend ei toista päivämäärälaskentaa eikä keikkojen aikavälin loppua. Hylätty: kenttä `/api/meta`-vastaukseen, joka olisi rikkonut specin 000 AC-4:n tarkan vastaustestin.
- **Kellonaika ja aikavyöhyke:** `recorded_at` tallennetaan UTC-aikana ilman aikavyöhykettä. Tapahtumaloki (004) käyttää samaa käytäntöä, jotta ajat ovat vertailukelpoisia.

## Uudet päätökset
Lisätty tiedostoon `docs/paatokset.md` tilassa EHDOTUS.
- **P-023 Poissaolon esikatselu erillisellä rajapinnalla** `POST /api/absences/preview`, joka käyttää samaa palvelufunktiota kuin kirjaus.
- **P-024 Liiketoimintavirheet muodossa `{code, detail}`**: koodi on koneluettava ja `detail` suomenkielinen viesti, joka näytetään käyttäjälle. Säännön rikkominen palauttaa 422:n ja ristiriita olemassa olevan tilan kanssa 409:n. Sama muoto käy specin 004 virheeseen `DOOR_CONFIRMATION_REQUIRED` ja specin 007 versioristiriitaan.
