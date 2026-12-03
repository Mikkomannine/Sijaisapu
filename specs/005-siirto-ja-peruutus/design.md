---
spec: 005
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 005 – Design

## Yhteenveto
Backendiin tulee kolme rajapintaa (suunnitelman luku 7):
- `GET /api/jobs/{id}/reschedule-options`
- `POST /api/jobs/{id}/reschedule`
- `POST /api/jobs/{id}/cancel`

Lisäksi specin 004 viestirajapinnat (`GET` ja `POST /api/jobs/{id}/messages`) laajenevat siirrettyihin ja peruttuihin keikkoihin.

Tiedostot jaetaan samalla tavalla kuin speceissä 002–004:
- **Siirtoehdotukset** lasketaan puhtaalla funktiolla `suggest_reschedule` (`domain/rescheduling.py`). Se käyttää specin 002 funktioita `candidate_day`, `plan_insertion`, `exclusion_reasons` ja `score_factors`. Siirtymä- ja myöhästymisrajan karsintasyyt jätetään pois (spec AC-3), joten aikataulusääntöjä ei kirjoiteta toiseen kertaan (P-031).
- **Tietokannan luku ja kirjoitus** tapahtuu palvelukerroksessa `services/rescheduling.py` (P-021). Siirto laskee ehdotukset uudelleen samalla funktiolla, kuten vahvistus specissä 004.
- **Viestit ja tapahtumat** käyttävät specin 004 mallia (P-025, P-026). Uudet tekstit tulevat moduuleihin `domain/messages.py` ja `domain/events.py`.

Keikalle tulee yksi uusi kenttä, `original_date`. Se on päivä ennen ensimmäistä siirtoa, ja asiakkaan viesti tarvitsee sitä (spec AC-21) (P-030).

Hyväksytyt muutosehdotukset (`muutokset.md`, kehittäjän päätös 2026-12-03):
- **M-1:** specin 002 sääntö "ehdokkaan päivän keikat ovat tiloissa `SCHEDULED` ja `REASSIGNED`" laajenee tilaan `RESCHEDULED`. Muuten siirretty keikka ei varaisi siivoojan aikaa.
- **M-2:** viestien virhekoodiksi tulee `JOB_HAS_NO_MESSAGES`.
- **M-3:** poissaolo siirtää myös `RESCHEDULED`-keikan jonoon.
- **M-4:** specin 004 käsin tehtävän tarkistuslistan kohdat 1 ja 8 päivitetään M-5-dataan.
- **M-5:** generaattori käyttää omaa satunnaisvirtaa jokaiselle siivoojalle ja asiakkaalle, ja kiertomallin vaihe lasketaan paikan järjestysnumerosta (P-032).

Skenaariodataa säädetään kahdella lukitulla rivillä: Laura K.:n torstai- ja perjantai-iltapäivät ovat vapaita. Perjantain lukitus varmistaa AC-12:n kolmannen ehdotuksen, jotta se ei riipu satunnaisesta perjantaista (M-5:n lisähavainto).

M-5 toteutetaan ennen datasäätöä. Silloin data muuttuu kerran generaattorin vaihdon takia, ja lukitukset muuttavat sen jälkeen vain omia paikkojaan. Kaikki tämän designin data-arvot on tarkistettu M-5-prototyypillä molempien lukitusten kanssa.

Frontendissä sijaispaneeliin tulee komponentti `RescheduleCancelActions`, jossa ovat *Siirrä* (ehdotuslista ja vahvistus) ja *Peru* (vahvistusmodaali). Siirron tai peruutuksen jälkeen paneeli näyttää viestiluonnokset specin 004 komponentilla `JobMessages`.

## Tiedostot
| Polku | Uusi / muutos | Mitä |
|---|---|---|
| `backend/app/models/tables.py` | muutos | `Job.original_date: date \| None` (P-030) |
| `backend/app/domain/feasibility.py` | muutos | `_BUSY_STATUSES` saa arvon `RESCHEDULED` (M-1) |
| `backend/app/domain/rescheduling.py` | uusi | `RescheduleConfig`, `RescheduleInput`, `DateWindow`, `RescheduleOption`, `RescheduleResult`, `reschedule_window`, `suggest_reschedule` |
| `backend/app/domain/assignment.py` | muutos | `JobErrorCode`: uudet `RESCHEDULE_OPTION_NOT_AVAILABLE` ja `JOB_HAS_NO_MESSAGES`, poistuu `JOB_NOT_REASSIGNED` (M-2) |
| `backend/app/domain/messages.py` | muutos | `VisitInfo.original_date` (oletus `None`), `rescheduled_customer_message`, `cancelled_customer_message` |
| `backend/app/domain/events.py` | muutos | `AuditAction.JOB_RESCHEDULED` ja `JOB_CANCELLED` kuvauksineen |
| `backend/app/domain/absences.py` | muutos | `AFFECTED_STATUSES` saa arvon `RESCHEDULED` (M-3, hyväksytty) |
| `backend/app/services/rescheduling.py` | uusi | `evaluate_reschedule_options`, `get_reschedule_options`, `reschedule_job`, `cancel_job` |
| `backend/app/services/messages.py` | muutos | Viestit tiloille `REASSIGNED`, `RESCHEDULED` ja `CANCELLED_COMPANY`. Luonnosten määrä on 1–2. |
| `backend/app/services/assignment.py` | muutos | `_visit_info` täyttää kentän `original_date` |
| `backend/app/services/views.py` | muutos | `JobView.original_date`, uudet lukumallit `RescheduleOptionView` ja `RescheduleOptionsView` |
| `backend/app/services/schedule.py` | muutos | `_job_views` täyttää kentän `original_date` |
| `backend/app/schemas/jobs.py` | muutos | `JobDetail.original_date: date \| None` |
| `backend/app/schemas/rescheduling.py` | uusi | `DateWindowOut`, `RescheduleOptionOut`, `RescheduleOptionsResponse`, `RescheduleRequest` |
| `backend/app/api/jobs.py` | muutos | Kolme uutta reittiä, `_STATUS_BY_CODE` ja viestireittien virhekuvaukset |
| `backend/app/seed/scenario.py` | muutos | `FRIDAY = 4` sekä `LOCKED_PATTERNS[(LAURA_NAME, THURSDAY, SLOT_B)] = "____"` ja `LOCKED_PATTERNS[(LAURA_NAME, FRIDAY, SLOT_B)] = "____"` |
| `backend/app/seed/generator.py` | muutos | M-5: virrat siivoojittain ja asiakkaittain, vaihe paikan järjestysnumerosta (ks. `muutokset.md`, M-5) |
| `frontend/openapi.json`, `frontend/src/api/schema.d.ts` | muutos | Generoidaan (`npm run types`), ei käsin |
| `frontend/src/api/hooks.ts` | muutos | Tyypit sekä `useRescheduleOptions`, `useRescheduleJob` ja `useCancelJob` |
| `frontend/src/components/RescheduleCancelActions.tsx` | uusi | *Siirrä*, ehdotuslista, *Peru* ja vahvistusmodaali |
| `frontend/src/components/SubstitutePanel.tsx` | muutos | Toiminnot `NEEDS_ACTION`-keikalle, ilmoitus ja viestit tiloille `RESCHEDULED` ja `CANCELLED_COMPANY` sekä tekijä otsikossa |
| `frontend/src/components/Timeline.tsx` | muutos | Peruttu keikka yliviivattuna |
| `backend/tests/domain_builders.py` | muutos | `reschedule_input(...)` |
| `backend/tests/test_rescheduling.py` | uusi | Domain-testit AC-1–AC-9 |
| `backend/tests/test_api_reschedule.py` | uusi | API-testit AC-1 (palvelu), AC-10–AC-27 |
| `backend/tests/test_feasibility.py` | muutos | M-1: `RESCHEDULED` varaa ajan |
| `backend/tests/test_messages.py`, `backend/tests/test_events.py` | muutos | Uudet tekstit ja kuvaukset |
| `backend/tests/test_api_messages.py` | muutos | AC-17-testi koodiin `JOB_HAS_NO_MESSAGES` (M-2) |
| `backend/tests/test_api_assign.py` | muutos | `test_ac13_assigned_job_adds_to_substitute_workload` lukee Sarin päivän keikkojen keston kannasta (ks. riskit) |
| `backend/tests/test_absence_rules.py`, `backend/tests/test_api_absences.py` | muutos | M-3: poissaolo siirtää `RESCHEDULED`-keikan jonoon |
| `backend/tests/test_seed.py` | muutos | Lauran torstai- ja perjantai-iltapäivät ovat vapaita, lukitus on paikallinen ja virrat ovat vakaita (M-5) |
| `specs/004-sijaisehdotukset-ja-vahvistus/design.md` | muutos | Käsin tehtävän tarkistuslistan kohdat 1 ja 8 lopulliseen dataan (M-4) |

## Tietomalli
**`job`**
| Kenttä | Tyyppi | Selitys |
|---|---|---|
| `original_date` | `Date`, nullable | Päivä ennen ensimmäistä siirtoa. `None`, jos päivää ei ole siirretty. Siirto asettaa sen vain, kun kenttä on tyhjä (P-030). |

Kentät muuttuvat näin:
- **Siirto:** `date`, `start_time`, `assigned_cleaner_id`, `status = RESCHEDULED` ja `version + 1`. Lisäksi `original_date` saa arvon, jos se on tyhjä. `original_start_time` saa arvon, jos aika muuttuu ja kenttä on tyhjä. `door_confirmed_at = None`, koska kuittaus koski vanhaa aikaa, ja `messages_sent_at = None` (AC-25).
- **Peruutus:** `status = CANCELLED_COMPANY`, `version + 1` ja `messages_sent_at = None`. Päivä, aika ja tekijät eivät muutu (AC-18).

Taulut luodaan uudelleen jokaisessa käynnistyksessä (P-018), joten migraatiota ei tarvita.

## API
| Metodi | Polku | Pyyntö | Vastaus | Virheet |
|---|---|---|---|---|
| GET | `/api/jobs/{id}/reschedule-options` | – | 200 `RescheduleOptionsResponse` | 404 `JOB_NOT_FOUND` |
| POST | `/api/jobs/{id}/reschedule` | `RescheduleRequest` | 200 `JobDetail` | 404 `JOB_NOT_FOUND`, 409 `JOB_NOT_ACTIONABLE`, 409 `RESCHEDULE_OPTION_NOT_AVAILABLE`, 422 FastAPI:n validointivirhe |
| POST | `/api/jobs/{id}/cancel` | – | 200 `JobDetail` | 404 `JOB_NOT_FOUND`, 409 `JOB_NOT_ACTIONABLE` |
| GET | `/api/jobs/{id}/messages` | – | 200 `JobMessagesResponse` (1–2 luonnosta) | 404, 409 `JOB_HAS_NO_MESSAGES` (M-2) |
| POST | `/api/jobs/{id}/messages` | – | 201 `MessagesSentResponse` | 404, 409 `JOB_HAS_NO_MESSAGES`, 409 `MESSAGES_ALREADY_SENT` |

**Skeemat** (`schemas/rescheduling.py`)
```
DateWindowOut:            first_date: date, last_date: date
RescheduleOptionOut:      date: date, start_time: time, end_time: time,
                          cleaner_id: int, cleaner_name: str,
                          is_regular_cleaner: bool, travel_min: int, reason: str
RescheduleOptionsResponse: job: JobDetail,
                          window: DateWindowOut | None   # None = hakuväli on tyhjä
                          options: list[RescheduleOptionOut]  # 0–3, AC-5:n järjestyksessä
RescheduleRequest (extra="forbid"): date: date, start_time: time, cleaner_id: int
```
`JobDetail` saa kentän `original_date: date | None`.

**Tarkistusjärjestys**
- **Siirto:** keikka on olemassa (404) → tila on `NEEDS_ACTION` (409 `JOB_NOT_ACTIONABLE`, "Keikka ei ole työjonossa. Päivitä näkymä.") → ehdotukset lasketaan uudelleen, ja pyynnön `(date, start_time, cleaner_id)` on täsmälleen yksi niistä (409 `RESCHEDULE_OPTION_NOT_AVAILABLE`, "Valittu siirtoaika ei ole enää saatavilla. Valitse uusi aika päivitetyistä ehdotuksista."). Tuntematon tai ei-aktiivinen siivooja ei ole ehdotus, joten se saa saman 409-virheen. Erillistä `CLEANER_*`-koodia ei tarvita. **(oletus)**
- **Peruutus:** keikka on olemassa (404) → tila on `NEEDS_ACTION` (409).
- **Viestit:** keikka on olemassa (404) → tila on `REASSIGNED`, `RESCHEDULED` tai `CANCELLED_COMPANY` (409 `JOB_HAS_NO_MESSAGES`, "Keikalla ei ole lähetettäviä viestejä.") → POSTissa lähetystieto on tyhjä (409 `MESSAGES_ALREADY_SENT`).

**Miksi siirron väärä siivooja on 409 eikä 422 (`CLEANER_*`) kuten vahvistuksessa:**
- **Pyynnön kohde on ehdotus, ei siivooja.** Siirtopyyntö valitsee yhden `reschedule-options`-vastauksen ehdotuksista: päivä, aika ja siivooja yhdessä. Pyyntö on oikein, jos se vastaa jotain nykyistä ehdotusta. Vahvistuksessa (spec 004) työnjohtaja valitsee siivoojan, ja siivoojan kelpoisuus on pyynnön oma ominaisuus. Siksi siellä on 422-koodit.
- **Kelpoisuus riippuu tilasta, ei pyynnön muodosta.** Sama `(date, start_time, cleaner_id)` on kelvollinen ennen kuin siivooja saa toisen keikan ja vanhentunut sen jälkeen. P-024:n jaossa ristiriita nykyisen tilan kanssa on 409. Tuntematon tai ei-aktiivinen siivooja on erikoistapaus samasta asiasta: sellaista ehdotusta ei ole nyt olemassa.
- **Käyttöliittymä toimii samoin kaikissa tapauksissa.** Se näyttää `detail`-tekstin ja hakee ehdotukset uudelleen (AC-31). Erilliset koodit eivät muuttaisi mitään, ja ne paljastaisivat vain käsin tehdyn tai vanhentuneen pyynnön erot.
- **Validointi on yhdessä paikassa.** Kelpoisuus tarkistetaan yhdellä vertailulla uudelleen lasketuista ehdotuksista eikä erillisillä siivoojatarkistuksilla, jotka voisivat ajautua erilleen ehdotuslaskennasta.

Muodoltaan virheellinen pyyntö (puuttuva kenttä, väärä tyyppi, ylimääräinen kenttä) saa edelleen FastAPI:n 422-validointivirheen.

HTTP-statukset lisätään sanakirjaan `_STATUS_BY_CODE`. Nykyinen testi `test_every_error_code_has_http_status` kattaa uudet koodit.

## Logiikka

### Domainin syötteet ja tulos (`domain/rescheduling.py`)
```python
@dataclass(frozen=True)
class RescheduleConfig:
    max_options: int = 3
    step_min: int = 30      # :00 and :30
    horizon_days: int = 10  # window ends at the latest on today + horizon_days (8.12. -> 18.12.)

@dataclass(frozen=True)
class RescheduleInput:
    job: TargetJob                  # current date and time, site, duration
    preferred_start: time           # job.original_start_time or job.start_time
    regular_cleaner_id: int         # customer.regular_cleaner_id
    cleaners: tuple[CleanerInfo, ...]
    jobs_by_date: Mapping[date, tuple[DayJob, ...]]  # every job of the days after the job
    past_visits: tuple[PastVisit, ...]                # the customer's jobs
    absences: tuple[AbsencePeriod, ...]
    next_visit_date: date | None    # the customer's next job, the service filters it
    today: date                     # config.DEMO_DATE, like the absence rules of spec 003
    data_end: date                  # config.PLAN_END_DATE: last day with planned jobs
    office: Point

@dataclass(frozen=True)
class DateWindow:
    first: date
    last: date

@dataclass(frozen=True)
class RescheduleOption:
    date: date
    start_time: time
    cleaner_id: int
    cleaner_name: str
    is_regular: bool
    travel_min: int
    reason: str

@dataclass(frozen=True)
class RescheduleResult:
    job_id: int
    window: DateWindow | None
    options: tuple[RescheduleOption, ...]
```

### Hakuväli: `reschedule_window(job_date, regular_cleaner_id, absences, next_visit_date, today, data_end, config) -> DateWindow | None`
1. Etsitään vakiosiivoojan poissaolo, joka kattaa keikan päivän (`is_absent_on`). Poissaolot eivät mene päällekkäin (spec 003), joten niitä on enintään yksi.
   - Jos poissaolo löytyy ja sen loppupäivä on `None`, palautetaan `None` (AC-9).
   - Jos poissaolo löytyy, alku on loppupäivää seuraava arkipäivä (AC-1).
   - Jos poissaoloa ei ole, alku on keikan päivää seuraava arkipäivä (AC-2).
2. Loppu on pienin seuraavista:
   - `today + horizon_days` eli suunnitteluhorisontti suhteessa demopäivään. Oletus on 10 päivää: 8.12. + 10 = pe 18.12.
   - `data_end`. Suunniteltua dataa on vain tähän päivään asti, ja sen jälkeen jokainen siivooja näyttäisi vapaalta, joten ehdotukset olisivat harhaanjohtavia.
   - `next_visit_date − 1 päivä`, jos seuraava käynti on tiedossa.
3. Loppu siirretään taaksepäin arkipäivään. Jos alku > loppu, palautetaan `None`.

Oletusarvoilla horisontti ja `data_end` osuvat samaan päivään (pe 18.12.2026), joten tulos vastaa specin AC-1:n tekstiä "viimeistään demon viimeisenä suunnittelupäivänä". Horisonttia voi lyhentää konfiguraatiolla (P-022). Pidempi horisontti ei laajenna ikkunaa datan yli. Jos kehittäjä myöhemmin pidentää datajaksoa, horisontti seuraa demopäivää eikä kiinteää päivämäärää.

Esimerkki: Nurmijärvi ke 9.12., Lauran poissaolo 8.–9.12. ja seuraava käynti ke 16.12. → to 10.12.–ti 15.12.

### Sopivuus yhtenä päivänä: `_fit(cleaner, day, ...) -> (RescheduleOption-ehdokas, pisteet) | None`
1. Siivooja ei ole aktiivinen → `None`.
2. Siivooja on poissa päivänä `day` (`is_absent_on`) → `None`.
3. `key_access(site, cleaner.id).available` on epätosi → `None` (AC-7). Datassa avaimen haltija on aina vakiosiivooja (spec 001 AC-7), joten tämä yleistää säännön "vain vakiosiivoojan aikoja, kun avain on hänellä".
4. `day_jobs = candidate_day(jobs_by_date.get(day, ()), cleaner.id, job.id)`. Varattuja tiloja ovat `SCHEDULED`, `REASSIGNED` ja `RESCHEDULED` (M-1).
5. Kokeiltavat ajat järjestyksessä:
   1. `preferred_start`
   2. ensimmäinen :00- tai :30-aika, joka on vähintään `workday_start`, ja siitä 30 minuutin välein niin kauan kuin `t + duration ≤ workday_end`.
   
   Kaksoiskappaleet poistetaan.
6. Ensimmäinen aika `t` hyväksytään, kun seuraavat ehdot täyttyvät. Muodostetaan `target = replace(job, date=day, start_time=t, assigned_cleaner_id=None)` ja `ins = plan_insertion(target, cleaner, day_jobs, office, estimator, config)`.
   - `ins.lateness_min == 0`, eli siivooja ehtii aloittaa täsmälleen ajalla `t` (AC-3).
   - `exclusion_reasons(target, cleaner, ins, ins.next, config)` ei sisällä muita syitä kuin `TRAVEL` ja `LATENESS`. Jäljelle jäävät syyt ovat `NEXT_JOB`, `WORKDAY_END`, `WORK_HOURS` ja `PETS`.
7. Pisteet: `sum(score_factors(target, cleaner, ins, count_recent_visits(past_visits, cleaner.id, day, window), key, config))`. Niitä käytetään vain täydennyksen järjestykseen (AC-5).

### Ehdotukset: `suggest_reschedule(input, estimator, config=DEFAULT_CONFIG, reschedule=RescheduleConfig()) -> RescheduleResult`
1. `window = reschedule_window(...)`. Jos tulos on `None`, palautetaan tyhjä lista (AC-9).
2. `days` ovat ikkunan arkipäivät aikajärjestyksessä.
3. **Vakiosiivooja** (jos hän on aktiivinen, AC-8): jokaiselle päivälle `_fit`. Sopivat päivät otetaan aikajärjestyksessä, enintään `max_options`.
4. **Täydennys** (jos ehdotuksia on alle `max_options`): käydään läpi päivät, joilla vakiosiivoojalla ei ole ehdotusta, aikajärjestyksessä. Jokaiselle päivälle lasketaan `_fit` muille aktiivisille siivoojille ja valitaan paras järjestyksessä `(-pisteet, travel_min, cleaner_id)`. Päivä ilman sopivaa jätetään väliin. Täydennys lopetetaan, kun ehdotuksia on `max_options`.
5. Tuloksessa ovat ensin vakiosiivoojan ehdotukset ja sitten täydennykset, kumpikin aikajärjestyksessä (AC-5). Jokainen ehdotus on eri päivänä.
6. **Perustelu** (AC-6):
   - Ensimmäinen osa on "Vakiosiivooja", kun ehdotus on vakiosiivoojan, ja muuten `f"Siirtymä {travel_min} min"`.
   - Toinen osa on "sama kellonaika", kun `t == preferred_start`, ja muuten `f"alkaa klo {format_time_fi(t)}"`.
   - Osat yhdistetään merkkijonolla ", ". Esimerkkejä: "Vakiosiivooja, alkaa klo 14.00" ja "Siirtymä 115 min, sama kellonaika".

Funktio on puhdas: ei kelloa, satunnaisuutta eikä tietokantaa. Siivoojat käydään läpi tunnisteen mukaan, joten sama syöte antaa saman tuloksen (AC-9).

**Odotettu tulos skenaariodatalla** (M-5-prototyyppi, M-1 ja molemmat lukitukset, ei lukita testeihin tarkkoina arvoina):
- **Nurmijärvi** (ikkuna to 10.12.–ti 15.12.):
  1. Laura K. to 10.12. klo 14.00 (siirtymä 145 min)
  2. Laura K. pe 11.12. klo 13.30
  3. Ville E. ma 14.12. klo 13.00 (täydennys)
- **Kerava** (ikkuna to 10.12.–ti 15.12.): Laura K. to 10.12. klo 12.00 ja pe 11.12. klo 11.30. Muut siivoojat eivät saa ehdotuksia, koska avain on Lauralla.

AC-12 toteutuu (3 ehdotusta, ensimmäinen Laura to 10.12., kaikki ikkunassa) ja AC-13 toteutuu (vain Lauran ehdotuksia, vähintään yksi).

**AC-25:n datatarkistus** (M-5-prototyyppi API:n kautta): Lauran poissaolo → Sari vahvistetaan Lauttasaareen → viestit lähetetään → Sarin poissaolo ti 8.12. (2 keikkaa jonoon). Lauttasaaren keikka on tilassa `NEEDS_ACTION`, ja `messages_sent_at` on yhä asetettu. Siirtoehdotuksia on kolme (ikkuna to 10.12.–ma 14.12.): Laura K. to 10.12. klo 13.00, Laura K. pe 11.12. klo 12.30 ja Sari T. ma 14.12. klo 9.00. Testin siirtohaara voi siis käyttää ensimmäistä ehdotusta.

### Palvelu (`services/rescheduling.py`)
- **`evaluate_reschedule_options(session, job_id, *, estimator=None, config=DEFAULT_CONFIG) -> RescheduleResult`:** lukee seuraavat tiedot ja kutsuu funktiota `suggest_reschedule`. Jos keikkaa ei ole, nostaa `LookupError`.
  - keikka ja asiakas
  - kaikki siivoojat
  - kaikki poissaolot
  - asiakkaan keikat (`past_visits`, domain rajaa ne käyntipäivää edeltäviin `DONE`-keikkoihin)
  - `today = DEMO_DATE` ja `data_end = PLAN_END_DATE`
  - `next_visit_date`: pienin `Job.date`, jolle `customer_id` on sama, `date > job.date`, `id != job.id` ja `status ∉ {CANCELLED_COMPANY, DONE}`. Peruttu keikka ei rajaa (AC-1).
  - päivien `job.date + 1 … PLAN_END_DATE` keikat ryhmiteltyinä päivittäin (`DayJob`, kuten specin 002 palvelussa).
- **`get_reschedule_options(session, job_id) -> RescheduleOptionsView`:** keikan `JobView`, ikkuna ja ehdotukset. `end_time` lasketaan funktiolla `_end_time`. Ei kirjoita mitään (AC-10, AC-11).
- **`reschedule_job(session, job_id, day, start_time, cleaner_id, *, now, estimator=None, config=DEFAULT_CONFIG) -> JobView`:** tarkistusjärjestys API-luvun mukaan. Sitten muutokset tietomallin mukaan ja tapahtuma `JOB_RESCHEDULED`, `commit()`. Poikkeuksessa `rollback()` (AC-20).
- **`cancel_job(session, job_id, *, now) -> JobView`:** tarkistukset, muutokset ja tapahtuma `JOB_CANCELLED`, `commit()` ja poikkeuksessa `rollback()`.

### Tapahtumat (`domain/events.py`)
| Toiminto | Lisätiedot | Kuvaus |
|---|---|---|
| `JOB_RESCHEDULED` | `customer_name`, `area`, `previous_date`, `previous_start_time`, `date`, `start_time`, `cleaner_id`, `cleaner_name`, `is_regular_cleaner`, `previous_cleaner_id`, `previous_cleaner_name`, `original_cleaner_id` | "Siivous siirretty: Koti Nurminen (Rajamäki) ke 9.12.2026 klo 13.00 → to 10.12.2026 klo 14.00, Laura K." |
| `JOB_CANCELLED` | `customer_name`, `area`, `date`, `start_time`, `cleaner_id`, `cleaner_name`, `charged: false` | "Siivous peruttu yrityksen syystä: Koti Nurminen (Rajamäki) ke 9.12.2026 klo 13.00. Ei veloitusta." |

`previous_*` on keikan päivä ja aika juuri ennen tätä siirtoa (AC-17). Päivissä on vuosi kuten specin 004 kuvauksissa (`format_date_fi`). Viestien lähetys käyttää nykyistä toimintoa `MESSAGES_SENT`. Asiakkaan rooli on "asiakas", ja siivoojan rooli "sijainen" on oikea, koska siivooja saa viestin vain, kun hän ei ole vakiosiivooja.

### Viestit (`domain/messages.py`, `services/messages.py`)
`VisitInfo` saa kentän `original_date: date | None = None`. Palvelun `_drafts(session, job)` valitsee luonnokset tilan mukaan:
- **`REASSIGNED`:** ennallaan (spec 004).
- **`RESCHEDULED`:** asiakkaan viesti `rescheduled_customer_message(visit, cleaner_name, is_regular)`. Jos tekijä ei ole asiakkaan vakiosiivooja, lisäksi nykyinen `cleaner_message(visit, office_area=OFFICE_AREA)` tekijälle (AC-21).
- **`CANCELLED_COMPANY`:** vain asiakkaan viesti `cancelled_customer_message(visit)` (AC-22).

Tekstit **(oletus)**, rivit yhdistetään merkillä `\n`. Alkuperäinen päivä ja aika ovat `original_date or date` ja `original_start_time or start_time`:
```
Hei! Siivoojasi ei pääse siivoukseen ke 9.12.2026 klo 13.00.
Siivous siirtyy: to 10.12.2026 klo 14.00. Siivouksen tekee vakiosiivoojasi Laura K.
Jos uusi aika ei sovi, vastaa tähän viestiin.
Terveisin työnjohto
```
Kun tekijä ei ole vakiosiivooja, toisen rivin loppu on "Siivouksen tekee sijaisena Petra L." Lauseen päättävä piste jätetään pois, jos nimi päättyy pisteeseen, kuten specissä 004.
```
Hei! Joudumme perumaan siivouksesi ke 9.12.2026 klo 13.00, koska siivoojasi ei pääse paikalle.
Siivous perutaan yrityksen syystä, eikä peruutuksesta veloiteta.
Pahoittelemme vaivaa.
Terveisin työnjohto
```
Poissaolon syytä ei mainita (P-009). Kertalähetys (`messages_sent_at`) ja `NotificationSender` toimivat kuten specissä 004 (AC-23).

### Skenaariodata (`seed/scenario.py`)
```python
# Laura is free on Thursday and Friday afternoons, so the Nurmijärvi job (P1) can be moved
# to her return days (spec 005 AC-12). Friday is locked too, so that the third option does
# not depend on the random fill.
(LAURA_NAME, THURSDAY, SLOT_B): "____",
(LAURA_NAME, FRIDAY, SLOT_B): "____",
```
Spec 001 AC-9 täyttyy edelleen, koska torstaiaamu (`SLOT_A`) on lukittu viikoittaiseksi. M-5-prototyypillä on tarkistettu, että specien 002–004 skenaariotulokset pysyvät:
- Sari T. on Lauttasaaren paras, "Käynyt kohteessa 3 kertaa", ajallaan. Toisena sopivana on nyt Hanna J.
- Marko N. tulee Leppävaaraan klo 13.15
- Ville E. sopii Keravalle
- Nurmijärvellä ei ole sopivia.

Koko nykyinen testisarja (390 testiä) menee läpi M-5-prototyypillä sekä ilman lukituksia että molempien lukitusten kanssa. Lukitukset muuttavat vain Lauran kaksi iltapäiväpaikkaa (M-5:n mittaus).

## Käyttöliittymä

### Hookit (`api/hooks.ts`)
- **`useRescheduleOptions(jobId, enabled)`:** `queryKey: ['reschedule-options', jobId]`, `refetchOnMount: 'always'`, `retry: false`.
- **`useRescheduleJob(jobId)`:** `POST reschedule`. `onSettled` mitätöi kaikki kyselyt, koska 409 tarkoittaa, että näkymän tiedot ovat vanhentuneita (kuten `useAssignSubstitute`).
- **`useCancelJob(jobId)`:** `POST cancel` ja `onSettled` samoin.
- Uudet tyypit: `RescheduleOptionsResponse`, `RescheduleOptionOut`, `RescheduleRequest` ja `DateWindowOut`.

### `RescheduleCancelActions.tsx`
Props: `job`, `highlighted` (ei sopivia sijaisia), `reschedule` ja `cancel` (mutaatiot paneelista).
- **Korostettu tila (AC-28, P1):** keltainen laatikko, jossa on teksti "Siirrä siivous uuteen aikaan tai peru se." ja ensisijaisen tyylin painikkeet *Siirrä* ja *Peru*.
- **Tavallinen tila:** otsikko "Muut vaihtoehdot" ja toissijaisen tyylin painikkeet.
- ***Siirrä*** avaa ja sulkee ehdotuslistan (`useRescheduleOptions(job.id, open)`).
  - Latauksen aikana näkyy "Haetaan siirtoaikoja…". Virheessä näkyy `detail` ja painike "Yritä uudelleen".
  - Ehdotukset ovat valittavia kortteja: "to 10.12. klo 14.00–17.00 · Laura K.", merkki "Vakiosiivooja" (kun `is_regular_cleaner`) ja `reason`. Valittu kortti korostetaan.
  - Valinta johdetaan tuoreesta datasta (`date`, `start_time` ja `cleaner_id`). Jos ehdotus katoaa uudelleenhaussa, valinta poistuu.
  - Painike "Siirrä valittuun aikaan" on poissa käytöstä ilman valintaa, `isPending`-tilan ajan ja onnistumisen jälkeen (AC-29). Kutsu tehdään `useSingleFlight`-lukon kautta (E5, P-029).
  - Ei ehdotuksia: "Siirtoaikoja ei löytynyt hakuvälillä to 10.12.–ti 15.12." Jos ikkuna on `null`, näkyy "Siirtoaikoja ei löytynyt: vakiosiivooja ei palaa ennen asiakkaan seuraavaa käyntiä tai suunnittelujakson loppua." **(oletus)**
  - Virhe (esim. `RESCHEDULE_OPTION_NOT_AVAILABLE`) näkyy `detail`-tekstinä. Ehdotukset haetaan uudelleen mitätöinnin kautta (AC-31).
- ***Peru*** avaa nykyisen `ConfirmDialog`-komponentin (P-020), ja peruttaessa mitään ei tapahdu (AC-30):
  - otsikko: "Peru siivous?"
  - viesti: "Koti Nurminen ke 9.12. klo 13.00 perutaan yrityksen syystä. Asiakasta ei veloiteta."
  - `confirmLabel`: "Peru siivous".

  Vahvistus kulkee `useSingleFlight`-lukon kautta. Pyynnön aikana painike *Peru* on poissa käytöstä, ja virheessä näkyy `detail`.

### `SubstitutePanel.tsx`
- `useRescheduleJob` ja `useCancelJob` luodaan paneelissa kuten `assign`, jotta ilmoitus säilyy, kun tila vaihtuu.
- **`NEEDS_ACTION`:** `Suggestions` näyttää komponentin `RescheduleCancelActions` ehdokkaiden ja valitun ehdokkaan toimintojen jälkeen ja ennen karsittuja. `highlighted = candidates.length === 0`.
- **`REASSIGNED`, `RESCHEDULED` ja `CANCELLED_COMPANY`:** ilmoitus ja `JobMessages`. Ilmoitus näkyy vain, jos mutaatio onnistui tässä paneelissa:
  - vahvistus kuten ennen
  - siirto: "Siivous siirretty {formatShortDay(date)} klo {formatClock(start_time)}."
  - peruutus: "Siivous peruttu."
- **`JobHeader`:** kun tila ei ole `NEEDS_ACTION`, näkyy "Tekijä: {assigned_cleaner_name}".
- Muissa tiloissa tekstinä on edelleen "Keikka ei ole työjonossa."

### `Timeline.tsx`
Perutun keikan (`CANCELLED_COMPANY`) asiakasrivi on yliviivattu (`line-through`). Väri ja `title`-teksti "Peruttu" tulevat nykyisestä `labels.ts`:stä, samoin siirretyn keikan "Siirretty" ja violetti väri (AC-32). `labels.ts` ei muutu.

## Testisuunnitelma
Domain-testit rakentavat syötteet apufunktiolla `reschedule_input(...)` ja käyttävät nykyistä `FixedTravelEstimator`-luokkaa (`tests/domain_builders.py`). API-testit käyttävät `client`-fixturea ja specin 004 apufunktioita (`record_laura_absence`, `job_by_customer`, `cleaner_by_name`, `snapshot`, `RecordingSender`).

| AC | Testi | Taso |
|---|---|---|
| AC-1 | `test_ac1_window_starts_on_weekday_after_absence` (poissaolo päättyy pe → ikkuna alkaa ma) | yksikkö |
| AC-1 | `test_ac1_window_end` (parametrisoitu: seuraava käynti ke → ti, ei seuraavaa käyntiä → `today + horizon_days`, seuraava käynti horisontin jälkeen → horisontti, `data_end` ennen horisonttia → `data_end`, loppu viikonloppuna → pe) | yksikkö |
| AC-1 | `test_ac1_horizon_relative_to_today_and_configurable` (sama keikka, `today` siirretty viikolla → ikkunan loppu siirtyy viikolla, `horizon_days=5` → ikkuna lyhenee). `test_ac1_default_horizon_matches_plan_end` (`DEMO_DATE + 10 päivää == PLAN_END_DATE`). | yksikkö |
| AC-1 | `test_ac1_only_weekdays_offered` | yksikkö |
| AC-1 | `test_ac1_cancelled_next_visit_not_window_end`: asiakkaan seuraava keikka asetetaan tilaan `CANCELLED_COMPANY` → ikkunan loppu siirtyy | API |
| AC-2 | `test_ac2_window_after_job_date_when_regular_not_absent` | yksikkö |
| AC-3 | `test_ac3_travel_and_lateness_limits_do_not_apply` (siirtymä 100 min ja aika sopii → ehdotus) | yksikkö |
| AC-3 | `test_ac3_hard_rules_still_apply` (parametrisoitu: poissa sinä päivänä, ei ehdi seuraavalle, työpäivän loppu, enimmäistyöaika ja lemmikki → ei ehdotusta sille päivälle) | yksikkö |
| AC-3 | `test_ac3_office_pickup_route_used` (`KEY_OFFICE`: siirtymä on toimiston kautta) ja `test_ac3_late_arrival_not_offered` (myöhästyminen > 0 → seuraava ruutu) | yksikkö |
| AC-3 / M-1 | `test_rescheduled_job_is_busy` (`candidate_day` sisältää `RESCHEDULED`-keikan) | yksikkö |
| AC-4 | `test_ac4_original_time_preferred`, `test_ac4_earliest_half_hour_when_original_does_not_fit` (esim. 14.00) ja `test_ac4_one_option_per_day` | yksikkö |
| AC-5 | `test_ac5_regular_first_then_filled_by_score`, `test_ac5_fill_tie_break` (sama pistemäärä → lyhyempi siirtymä → pienempi id) ja `test_ac5_at_most_three_on_distinct_days` | yksikkö |
| AC-6 | `test_ac6_option_fields_and_reason` (parametrisoitu: "Vakiosiivooja, sama kellonaika", "Vakiosiivooja, alkaa klo 14.00" ja "Siirtymä 25 min, sama kellonaika") | yksikkö |
| AC-7 | `test_ac7_key_with_regular_cleaner_only_regular_offered` | yksikkö |
| AC-8 | `test_ac8_inactive_regular_cleaner_skipped` | yksikkö |
| AC-9 | `test_ac9_empty_when_nothing_fits`, `test_ac9_open_absence_gives_no_window` ja `test_ac9_same_input_same_result` | yksikkö |
| AC-10 | `test_ac10_options_match_domain_result`: vastaus vastaa funktion `evaluate_reschedule_options` tulosta samassa sessiossa (ikkuna, järjestys, kentät ja `end_time`). Snapshot on ennallaan. | API |
| AC-11 | `test_ac11_unknown_job_is_404` ja `test_ac11_options_for_job_in_any_status` (`SCHEDULED`-keikka → 200) | API |
| AC-12 | `test_ac12_nurmijarvi_three_options_first_laura`: 3 ehdotusta, ensimmäinen Laura K. 10.12., kaikki välillä 10.–15.12. ja ikkuna 10.–15.12. | API |
| AC-13 | `test_ac13_kerava_options_only_laura`: vähintään yksi ehdotus, ja kaikki ovat Lauran | API |
| AC-14 | `test_ac14_reschedule_moves_job`: Nurmijärvi ensimmäiseen ehdotukseen → päivä, aika, tekijä, tila, kesto, alkuperäinen tekijä, versio +1, `original_date` ja `original_start_time`. Keikka puuttuu jonosta ja ke 9.12. päivänäkymästä ja näkyy to 10.12. Lauran rivillä. | API |
| AC-15 | `test_ac15_taken_slot_rejected`: testi lisää Lauralle keikan to 10.12. klo 14.00 (`SCHEDULED`) → 409 `RESCHEDULE_OPTION_NOT_AVAILABLE`, kanta ennallaan | API |
| AC-15 | `test_ac15_rescheduled_job_blocks_slot` (M-1): Kerava siirretään Lauralle to 10.12. klo 13.00 → Nurmijärven siirto Lauralle to 10.12. → 409, eikä uusissa ehdotuksissa ole Lauran 10.12. aikaa | API |
| AC-15 | `test_ac15_not_an_option_rejected` (parametrisoitu: väärä aika, tuntematon siivooja ja ei-aktiivinen siivooja) | API |
| AC-16 | `test_ac16_reschedule_needs_actionable_job` (toinen siirto → 409 `JOB_NOT_ACTIONABLE`, E2, E5, ja `SCHEDULED`-keikka → 409) ja `test_ac16_unknown_job_is_404` | API |
| AC-17 | `test_ac17_reschedule_event_keeps_previous_date_and_time` | API |
| AC-18 | `test_ac18_cancel_marks_job_cancelled`: tila, versio +1, päivä, aika ja tekijä ennallaan. Keikka puuttuu jonosta ja näkyy ke 9.12. Lauran rivillä tilassa `CANCELLED_COMPANY`. | API |
| AC-19 | `test_ac19_cancel_needs_actionable_job` (kahdesti → 409, `SCHEDULED` → 409) ja `test_ac19_unknown_job_is_404` | API |
| AC-20 | `test_ac20_rejected_action_changes_nothing` (parametrisoitu AC-15:n, AC-16:n ja AC-19:n tapauksilla, snapshot myös tauluista `notification` ja `audit_event`) | API |
| AC-21 | `test_rescheduled_customer_message_regular`, `test_rescheduled_customer_message_substitute` ja `test_rescheduled_customer_message_name_ending` | yksikkö |
| AC-21 | `test_ac21_reschedule_to_regular_customer_draft_only` (Laura → 1 luonnos, jossa "ke 9.12.2026 klo 13.00" ja "to 10.12.2026 klo 14.00") ja `test_ac21_reschedule_to_substitute_two_drafts` (Nurmijärven kolmas ehdotus → asiakas ja siivooja, siivoojan viestissä uusi päivä ja osoite) | API |
| AC-22 | `test_cancelled_customer_message` (päivä, aika, "yrityksen syystä", "ei veloiteta", ei poissaolon syytä) | yksikkö |
| AC-22 | `test_ac22_cancel_customer_draft_only` | API |
| AC-23 | `test_ac23_send_rescheduled_and_cancelled_messages` (parametrisoitu: 201, viestiloki = luonnokset, `MESSAGES_SENT`-tapahtuma, toinen lähetys → 409 `MESSAGES_ALREADY_SENT` eikä uusia rivejä) ja `test_ac23_sender_can_be_replaced` (`RecordingSender`) | API |
| AC-24 | `test_ac24_messages_need_message_status` (GET ja POST `NEEDS_ACTION`-keikalle → 409 `JOB_HAS_NO_MESSAGES`) ja specin 004 `test_ac17_messages_need_reassigned_job`, jonka odotettu koodi päivitetään (M-2) | API |
| AC-25 | `test_ac25_reschedule_and_cancel_reset_messages_sent` (parametrisoitu): Sari vahvistetaan Lauttasaareen, ja viestit lähetetään. Sitten Sarin poissaolo ti 8.12. → keikka palaa jonoon, ja `messages_sent_at` on yhä asetettu. Siirto (ensimmäiseen ehdotukseen) tai peruutus → `messages_sent_at` on `None`, ja lähetys onnistuu. Data tarkistettu prototyypillä: Lauttasaarelle löytyy tässä tilanteessa kolme siirtoaikaa M-5-datassa (ks. logiikka). | API |
| AC-26 | `test_describe_event` laajennetaan toiminnoilla `JOB_RESCHEDULED` ja `JOB_CANCELLED`. `test_audit_actions` päivitetään. | yksikkö |
| AC-26 | `test_ac26_reschedule_event_details` ja `test_ac26_cancel_event_details` (avaimet täsmälleen määritellyt, kuvaus) | API |
| AC-27 | `test_ac27_nurmijarvi_reschedule_end_to_end` (jono [Saarela, Lehtimäki, Keränen], to 10.12. Lauran rivillä `RESCHEDULED`, ke 9.12. ei Nurmista, 1 viesti asiakkaalle ja tapahtumat [MESSAGES_SENT, JOB_RESCHEDULED, ABSENCE_RECORDED]) ja `test_ac27_nurmijarvi_cancel_end_to_end` | API |
| – | `test_every_error_code_has_http_status` (nykyinen, kattaa uudet koodit) | yksikkö |
| – | `test_scenario_laura_free_on_thursday_and_friday_afternoons` (spec 001 AC-9 pätee yhä, ja torstaisin ja perjantaisin klo 12 jälkeen ei ole Lauran keikkoja) | yksikkö (seed) |
| M-5 | `test_lock_changes_only_its_slot`: data rakennetaan ilman lukitusta ja lukituksen kanssa. Asiakkaat ja tulevat keikat ovat samat lukittua paikkaa lukuun ottamatta, ja historian keikoista eroavat vain saman viikonpäivän saman paikan sijaiskeikat. `test_streams_are_stable` (kiinteä odotettu arvo yhdelle asiakkaalle, jotta virran avaimen muutos huomataan). | yksikkö (seed) |
| M-3 | `test_absence_affects_rescheduled_job` (domain, parametrisoitu tila) ja `test_api_absence_moves_rescheduled_job_to_queue` | yksikkö, API |
| AC-28–AC-32 | Käsin tarkistuslistalla (alla). `npm run typecheck` ja `npm run types:check`. | käsin |

**Käsin tehtävä tarkistuslista (AC-28–AC-32):**
1. Nollaa demo ja kirjaa Lauran poissaolo ti 8.12.–ke 9.12. Avaa Lauttasaari → "Muut vaihtoehdot", jossa *Siirrä* ja *Peru* tavallisella tyylillä.
2. Avaa Nurmijärvi → "Sopivaa sijaista ei löytynyt." ja keltainen laatikko, jossa *Siirrä* ja *Peru* korostettuina. Karsitut näkyvät auki.
3. *Siirrä* → kolme ehdotusta, ensimmäinen "to 10.12. klo 14.00–17.00 · Laura K." ja merkki "Vakiosiivooja". "Siirrä valittuun aikaan" on poissa käytöstä, kunnes ehdotus on valittu. Valitse ensimmäinen → Siirrä → ilmoitus "Siivous siirretty to 10.12. klo 14.00." Jonon laskuri on 3, ja paneeli näyttää yhden viestiluonnoksen asiakkaalle.
4. Lähetä viesti → viestilokissa 1 rivi, ja tapahtumalokissa siirto ja lähetys. Siirry päivään to 10.12. → Nurmisen keikka violettina Lauran rivillä klo 14.00–17.00.
5. Nollaa demo, kirjaa poissaolo ja avaa Nurmijärvi → *Peru* → modaali, jossa teksti "Asiakasta ei veloiteta". Peruuta → mitään ei tapahdu. *Peru* uudelleen → Peru siivous → ilmoitus "Siivous peruttu." ja asiakkaan luonnos, jossa "ei veloiteta". Ke 9.12. aikajanalla keikka on harmaana ja yliviivattuna Lauran rivillä.
6. Kerava → *Siirrä* → vain Laura K.:n ehdotuksia.
7. Avaa Nurmijärven ehdotukset kahdessa välilehdessä ja siirrä ensimmäisessä. Siirrä toisessa toiseen Lauran aikaan → ensimmäinen siirto on jo tehty, joten virhe "Keikka ei ole työjonossa…" näkyy paneelissa, ja paneeli päivittyy (E2).
8. Tuplaklikkaa "Siirrä valittuun aikaan" → tapahtumalokissa yksi siirto (E5).

## Riskit ja hylätyt vaihtoehdot
- **Generaattorin vaihto (M-5) muuttaa datan kerran.** Testit pysyvät, mutta specin 004 testi `test_ac13_assigned_job_adds_to_substitute_workload` olettaa Sarin tiistai-iltapäivän keikan keston (150 min), ja menee M-5-datassa läpi vain siksi, että kesto sattuu olemaan sama. Testi korjataan lukemaan kesto kannasta. Kriteeri ei muutu. Specin 004 käsin tehtävän tarkistuslistan kohdat 1 ja 8 päivitetään (M-4). Jos toteutettu generaattori poikkeaa prototyypistä, kaikki designin data-arvot ja M-4:n esimerkit tarkistetaan uudelleen ennen tarkistuslistan päivitystä.
- **AC-12 ei saa riippua satunnaisesta päivästä.** Torstain lukituksella kolmas ehdotus tuli satunnaisesti vapaasta perjantaista, ja M-5:n taulukkovariantilla ehdotuksia tuli vain kaksi. Siksi myös perjantai lukitaan. AC-12:n testi tarkistaa vain specin vaatimat ominaisuudet (3 ehdotusta, ensimmäinen Laura 10.12. ja kaikki ikkunassa) eikä tarkkoja aikoja tai täydentäjän nimeä.
- **Asiakasmäärän marginaali on pieni.** M-5:n painotettu arvonta ei säilytä kiertomallien tarkkoja määriä, joten asiakasmäärä on satunnainen, vaikka deterministinen. Prototyypissä asiakkaita on 157 ilman lukituksia ja 154 specin 005 molemmilla lukituksilla (nyt 170). Tiedot:
  - specin 001 testin raja on 150–200 (`test_seed.py`), joten marginaali alarajaan on 4 asiakasta
  - specin 001 AC-5 sanoo "noin 180", ja 154 on noin 15 % alle
  - jokainen tuleva "____"-lukitus (esim. specit 006 ja 009) poistaa lukitun paikan asiakkaat, keskimäärin noin 1,4 paikkaa kohden.

  Toimenpiteet:
  - **Toteutuksessa:** tarkka määrä tarkistetaan M-5:n tehtävässä, ja se raportoidaan.
  - **Jos määrä on alle 150 tai raja käy ahtaaksi:** painoja (`PATTERN_COUNTS`) säädetään tyhjien mallien (`"____"`) kustannuksella erillisenä päätöksenä, eikä testin rajaa lasketa ilman kehittäjän lupaa.
  - **Tulevat lukitukset:** specien 006 ja 009 designit tarkistavat määrän uudelleen.
- **Laskennan määrä:** enintään 6 päivää × 12 siivoojaa × noin 18 aikaa. Jokainen kokeilu on muutama matka-aikalaskenta, joten tämä on millisekuntien asia, ja haku tehdään kahdesti (näyttö ja siirto).
- **Rinnakkaiset siirrot:** kuten specissä 004 kaksi samanaikaista pyyntöä voivat ohittaa tilan tarkistuksen. Versionumeron tarkistus kuuluu speciin 007. Painike on poissa käytöstä pyynnön ajan (P-029).
- **Siirto muuttaa sijaisvahvistuksen alkuperäisen ajan merkitystä.** `original_start_time` säilyttää asiakkaan alkuperäisen ajan, myös jos keikka on ensin vahvistettu sijaiselle myöhemmäksi ja palannut jonoon. Siirron asiakasviesti kertoo silloin alkuperäisen sovitun ajan eikä sijaisen arvioitua aikaa. Tämä on harvinaista, ja kirjataan havaintona.
- **Hylätty: siirtoon oma `SelectionConfig`, jossa on suuret rajat** (esim. `max_travel_min=10_000`). Toimisi, mutta piilottaisi säännön: lukija ei näkisi, että rajat eivät koske siirtoa. Syiden suodatus koodeilla kertoo säännön suoraan (P-031).
- **Hylätty: oma aikataulun tarkistus siirrolle.** Tauon, siirtymän ja työajan säännöt olisivat kahdessa paikassa ja voisivat ajautua erilleen.
- **Hylätty: alkuperäinen päivä tapahtumalokista** (kuten P-027:ssä). Viestin sisältö riippuisi lokin JSON-rakenteesta.
- **Hylätty: siirretty keikka uutena rivinä** (vanha peruttaisiin ja uusi luotaisiin). Keikan historia, versio ja viestien kytkentä hajoaisivat kahdelle riville, ja päivänäkymässä näkyisi sekä peruttu että uusi keikka.
- **Hylätty: datasäätö ilman satunnaisjaon muutosta** (esim. Lauran keikkojen poistaminen jälkikäteen tietyiltä päiviltä). Viikoittaiselta asiakkaalta jäisi käynti selittämättä pois, ja säätö olisi piilossa generaattorin jälkikäsittelyssä.

## Uudet päätökset
Lisätty tiedostoon `docs/paatokset.md` tilassa EHDOTUS.
- **P-030 Keikan kenttä `original_date`.** Päivä ennen ensimmäistä siirtoa asiakkaan viestiä varten. Jatkaa P-027:ää.
- **P-031 Siirtoehdotukset specin 002 aikataulufunktioilla, siirtymä- ja myöhästymisrajan syyt suodatetaan.** Ei omaa konfiguraatiota suurilla rajoilla eikä omaa aikataulun tarkistusta.
- **P-032 Esimerkkidatan satunnaisvirrat siivoojittain ja asiakkaittain** (M-5). Tarkentaa P-018:aa.

Muutosehdotukset lukittuihin specceihin ja designeihin: `specs/005-siirto-ja-peruutus/muutokset.md`. M-1–M-5 on hyväksytty.
