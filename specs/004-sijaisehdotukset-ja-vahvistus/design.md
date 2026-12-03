---
spec: 004
tila: HYVÄKSYTTY  # Kehittäjä vaihtaa itse arvoon HYVÄKSYTTY
---

# 004 – Design

## Yhteenveto
Backendiin tulee seitsemän rajapintaa:
- `GET /api/jobs/{id}/candidates`
- `POST /api/jobs/{id}/assign`
- `POST /api/jobs/{id}/door-question`
- `GET /api/jobs/{id}/messages` ja `POST /api/jobs/{id}/messages`
- `GET /api/notifications` ja `GET /api/events`.

Tiedostot jaetaan samalla tavalla kuin specissä 003:
- **Säännöt ja tekstit** ovat puhtaita funktioita: `domain/assignment.py` (vahvistuksen esteet ja virhekoodit), `domain/messages.py` (viestien tekstit) ja `domain/events.py` (tapahtumien toiminnot ja suomenkieliset kuvaukset).
- **Tietokannan luku ja kirjoitus** tapahtuu palvelukerroksessa (P-021): `services/assignment.py`, `services/messages.py` ja `services/audit.py`. Vahvistus kutsuu specin 002 funktiota `evaluate_job_candidates` uudelleen, joten ehdotukset ja uudelleentarkistus käyttävät samaa laskentaa.
- **Viestit** kulkevat `NotificationSender`-protokollan kautta. Demototeutus `DemoOutbox` lisää viestirivin pyynnön sessioon, joten viesti, keikan muutos ja tapahtuma tallentuvat samassa transaktiossa (P-025).
- **Tapahtumaloki:** jokainen onnistunut toimenpide lisää yhden `audit_event`-rivin ennen committia. Suomenkielinen kuvaus muodostetaan lukuhetkellä tapahtuman lisätiedoista (P-026). Specien 001 ja 003 nollaus ja poissaolon kirjaus alkavat kirjoittaa lokiin.

Keikalle tulee kaksi uutta kenttää: `original_start_time` (alkamisaika ennen siirtoa, viestiä varten) ja `messages_sent_at` (viestit lähetetty, AC-19) (P-027).

Frontendissä työjonon kortit avaavat sijaispaneelin oikeaan sarakkeeseen työjonon tilalle. Sarake levenee, ja "‹ Työjono" palaa takaisin (kehittäjän valinta 2026-12-02). Viestiloki ja tapahtumaloki ovat välilehtinä päivänäkymän alla (kehittäjän valinta 2026-12-02). Kaikki kyselyt päivitetään jokaisen toimenpiteen jälkeen, kuten specissä 003.

## Tiedostot
| Polku | Uusi / muutos | Mitä |
|---|---|---|
| `backend/app/models/tables.py` | muutos | `Job.original_start_time: time \| None` ja `Job.messages_sent_at: datetime \| None` |
| `backend/app/domain/assignment.py` | uusi | `JobErrorCode`, `RuleViolation`, `assignment_violation` |
| `backend/app/domain/messages.py` | uusi | `VisitInfo`, `customer_message`, `cleaner_message`, `door_question_message` |
| `backend/app/domain/events.py` | uusi | `AuditAction`, `describe_event` |
| `backend/app/domain/texts.py` | muutos | `format_time_fi(time)` → "9.00" ja `format_job_count_fi(n)` → "1 keikka" tai "4 keikkaa" |
| `backend/app/notifications/__init__.py`, `backend/app/notifications/sender.py` | uusi | `OutgoingMessage`, `NotificationSender` (Protocol), `DemoOutbox`, `DEMO_CHANNEL` |
| `backend/app/services/errors.py` | uusi | `JobError(code, message)` |
| `backend/app/services/audit.py` | uusi | `add_event`, `list_events` |
| `backend/app/services/assignment.py` | uusi | `get_candidates`, `assign_substitute`, `send_door_question` |
| `backend/app/services/messages.py` | uusi | `get_job_messages`, `send_job_messages`, `list_notifications` |
| `backend/app/services/views.py` | muutos | `JobView`-malliin uudet kentät. Uudet lukumallit `CandidateView`, `CandidatesView`, `MessageDraft`, `JobMessagesView`, `SentMessages`, `NotificationView` ja `EventView` |
| `backend/app/services/schedule.py` | muutos | `_job_views` täyttää `JobView`-mallin uudet kentät. Muuten ennallaan. |
| `backend/app/services/absences.py` | muutos | `record_absence` lisää tapahtuman `ABSENCE_RECORDED` ennen committia. |
| `backend/app/seed/loader.py` | muutos | `reset_demo_data(session, *, reset_at=None)`: kun `reset_at` on annettu, lisätään tapahtuma `DEMO_RESET` samassa transaktiossa. |
| `backend/app/api/demo.py` | muutos | Antaa nollaukselle `reset_at = now`. Käynnistys (`main.py`) ei anna, joten loki on tyhjä. |
| `backend/app/schemas/common.py` | uusi | `UtcDatetime` (naiivi UTC-aika → aikavyöhykkeellinen) ja `JobErrorResponse` |
| `backend/app/schemas/jobs.py` | muutos | `JobDetail(JobSummary)` |
| `backend/app/schemas/candidates.py` | uusi | `ScoreFactorOut`, `CandidateOut`, `ExclusionReasonOut`, `ExclusionOut`, `CandidatesResponse` |
| `backend/app/schemas/assignment.py` | uusi | `AssignRequest`, `DoorQuestionRequest` |
| `backend/app/schemas/messages.py` | uusi | `MessageDraftOut`, `JobMessagesResponse`, `MessagesSentResponse`, `NotificationOut` |
| `backend/app/schemas/events.py` | uusi | `AuditEventOut` |
| `backend/app/api/jobs.py` | uusi | Keikkakohtaiset reitit ja riippuvuus `get_notification_sender` |
| `backend/app/api/logs.py` | uusi | `GET /notifications`, `GET /events` |
| `backend/app/api/__init__.py` | muutos | Uudet reitittimet mukaan |
| `frontend/openapi.json`, `frontend/src/api/schema.d.ts` | generoitu | `npm run types` (ei käsin) |
| `frontend/src/api/hooks.ts` | muutos | Uudet tyypit ja hookit (ks. käyttöliittymä) |
| `frontend/src/format.ts` | muutos | `formatPoints`, `formatTimestamp` |
| `frontend/src/labels.ts` | muutos | `RECIPIENT_TYPE_LABELS` |
| `frontend/src/components/WorkQueue.tsx` | muutos | Kortit ovat painikkeita (`onOpenJob`). |
| `frontend/src/components/SubstitutePanel.tsx` | uusi | Sijaispaneeli: keikka, ehdokkaat, karsitut, P2, P3 ja vahvistus |
| `frontend/src/components/CandidateCard.tsx` | uusi | Yhden ehdokkaan kortti: pistepalkki, perustelut ja merkinnät |
| `frontend/src/components/JobMessages.tsx` | uusi | Vahvistetun keikan viestiluonnokset ja *Lähetä* |
| `frontend/src/components/LogTabs.tsx` | uusi | Välilehdet "Viestiloki" ja "Tapahtumaloki" |
| `frontend/src/App.tsx` | muutos | Valitun keikan tila, oikean sarakkeen sisältö ja leveys sekä `LogTabs` |
| `backend/tests/helpers.py` | muutos | `app_session`, `job_by_customer`, `cleaner_by_name`, `record_laura_absence` ja `RecordingSender` |
| `backend/tests/test_assignment_rules.py` | uusi | Yksikkötestit `assignment_violation` |
| `backend/tests/test_messages.py` | uusi | Yksikkötestit viestien teksteille |
| `backend/tests/test_events.py` | uusi | Yksikkötestit `describe_event` |
| `backend/tests/test_api_candidates.py` | uusi | AC-1–AC-3 |
| `backend/tests/test_api_assign.py` | uusi | AC-4–AC-15 |
| `backend/tests/test_api_messages.py` | uusi | AC-16–AC-20 |
| `backend/tests/test_api_logs.py` | uusi | AC-21–AC-24 |
| `backend/tests/test_api_demo.py` | muutos | Specin 001 AC-10:n testi odottaa nollauksen jälkeen yhtä nollaustapahtumaa (M-1, hyväksytty). |
| `docs/paatokset.md` | muutos | P-025–P-028 (EHDOTUS) |

## Tietomalli
Taulu `job` saa kaksi uutta saraketta (P-027):

| Kenttä | Tyyppi | Merkitys |
|---|---|---|
| `original_start_time` | `Time`, nullable | Alkamisaika ennen ensimmäistä siirtoa. `None`, jos aikaa ei ole siirretty. Asetetaan vahvistuksessa vain, kun aika muuttuu ja kenttä on vielä tyhjä. |
| `messages_sent_at` | `DateTime`, nullable | Milloin vahvistuksen viestit lähetettiin (UTC). Vahvistus nollaa kentän, joten spec 009 voi lähettää uudet viestit uudelle sijaiselle. |

Kenttä `door_confirmed_at` on jo olemassa (spec 001). Muihin tauluihin ei tule muutoksia:
- `notification.channel` saa arvon `DEMO_CHANNEL = "Demo"`.
- `audit_event.action` saa arvon `AuditAction`-enumista merkkijonona.
- `audit_event.details` on JSON.

Taulut luodaan joka käynnistyksessä uudelleen (P-018), joten migraatiota ei tarvita. Esimerkkidata ei muutu: uudet kentät ovat siinä `None`.

## API
Kaikki polut ovat `/api`-etuliitteen alla. Päivät ovat ISO-muodossa ja kellonajat muodossa `09:00:00`. Uusissa skeemoissa ajanhetket ovat `UtcDatetime`-tyyppiä: kannan naiivi UTC-aika saa vastauksessa aikavyöhykkeen (`2026-12-02T05:42:10Z`), jotta selain voi näyttää sen paikallisessa ajassa (P-028).

| Metodi | Polku | Pyyntö | Vastaus | Virheet |
|---|---|---|---|---|
| GET | `/jobs/{job_id}/candidates` | – | 200 `CandidatesResponse` | 404 |
| POST | `/jobs/{job_id}/assign` | `AssignRequest` | 200 `JobDetail` | 404, 409, 422 (ks. taulukko) |
| POST | `/jobs/{job_id}/door-question` | `DoorQuestionRequest` | 201 `MessagesSentResponse` | 404, 409, 422 |
| GET | `/jobs/{job_id}/messages` | – | 200 `JobMessagesResponse` | 404, 409 `JOB_NOT_REASSIGNED` |
| POST | `/jobs/{job_id}/messages` | – | 201 `MessagesSentResponse` | 404, 409 `JOB_NOT_REASSIGNED`, 409 `MESSAGES_ALREADY_SENT` |
| GET | `/notifications` | – | 200 `list[NotificationOut]` | – |
| GET | `/events` | – | 200 `list[AuditEventOut]` | – |

Kaikki 404-, 409- ja 422-liiketoimintavirheet ovat muotoa `JobErrorResponse {code: JobErrorCode, detail: str}` (P-024). FastAPI:n omat validointivirheet (tyyppivirhe, ylimääräinen kenttä) säilyvät ennallaan, kuten specissä 003 (spec 003, M-1).

**Skeemat:**
- `AssignRequest`: `cleaner_id: int` ja `door_confirmed: bool = False`. `extra="forbid"`. Kenttä `expected_version` lisätään specissä 007.
- `DoorQuestionRequest`: `cleaner_id: int`. `extra="forbid"`.
- `JobDetail(JobSummary)`: lisäksi `original_cleaner_id: int`, `original_start_time: time | None`, `door_confirmed_at: UtcDatetime | None` ja `messages_sent_at: UtcDatetime | None`.
- `ScoreFactorOut`: `key: FactorKey`, `label`, `points: float`, `max_points: float` ja `reason`.
- `CandidateOut`:
  - `cleaner_id`, `name`, `total: float`, `factors: list[ScoreFactorOut]`
  - `start_time`, `lateness_min`, `travel_min`
  - `door_confirmation_required: bool`, `key_available: bool`
  - `door_question: str | None` (kysymysluonnos, vain kun varmistus tarvitaan, AC-20).
- `ExclusionReasonOut`: `code: ExclusionCode` ja `text`. `ExclusionOut`: `cleaner_id`, `name` ja `reasons: list[ExclusionReasonOut]`.
- `CandidatesResponse`: `job: JobSummary`, `key_holder_name: str | None` (P3-varoitusta varten), `candidates: list[CandidateOut]` ja `excluded: list[ExclusionOut]`.
- `MessageDraftOut`: `recipient_type: RecipientType`, `recipient_id`, `recipient_name` ja `text`.
- `JobMessagesResponse`: `job: JobDetail`, `sent_at: UtcDatetime | None` ja `messages: list[MessageDraftOut]` (asiakas ensin, sitten sijainen).
- `MessagesSentResponse`: `sent_at: UtcDatetime` ja `messages: list[MessageDraftOut]` (lähetetyt viestit samassa järjestyksessä kuin luonnokset).
- `NotificationOut`:
  - `id`, `created_at: UtcDatetime`, `channel`, `message`
  - `job_id`, `customer_name`, `job_date`, `job_start_time`
  - `recipient_type`, `recipient_id`, `recipient_name`.
- `AuditEventOut`:
  - `id`, `occurred_at: UtcDatetime`, `actor`, `action: AuditAction`, `description: str`
  - `job_id: int | None`, `customer_name: str | None`
  - `details: dict[str, Any]`.

**Virhekoodit** (`JobErrorCode`, StrEnum, `domain/assignment.py`):

| Koodi | HTTP | Viesti (`detail`), esimerkki | Missä |
|---|---|---|---|
| `JOB_NOT_FOUND` | 404 | Keikkaa ei löydy. | kaikki `/jobs/{id}/…` |
| `JOB_NOT_ACTIONABLE` | 409 | Keikka ei ole työjonossa. Päivitä näkymä. | assign, door-question |
| `CLEANER_NOT_FOUND` | 422 | Siivoojaa ei löydy. | assign, door-question |
| `CLEANER_INACTIVE` | 422 | Siivooja Laura K. ei ole aktiivinen. | assign, door-question |
| `CLEANER_ALREADY_ASSIGNED` | 422 | Laura K. on jo keikan tekijä. | assign, door-question |
| `CANDIDATE_NOT_AVAILABLE` | 409 | Sari T. ei enää sovi keikalle: Seuraava keikka klo 13.00 ei ehdi (…). | assign, door-question |
| `KEY_NOT_AVAILABLE` | 422 | Avain on siivoojalla Laura K., joten Ville E. ei pääse kohteeseen. Sijaista ei voi vahvistaa. | assign |
| `DOOR_CONFIRMATION_REQUIRED` | 422 | Marko N. ehtii perille 45 min myöhässä (klo 13.15). Kun myöhästyminen on yli 30 min, oven avaus on varmistettava asiakkaalta ennen vahvistusta. | assign |
| `DOOR_CONFIRMATION_NOT_REQUIRED` | 422 | Oven avauksen varmistusta ei tarvita tälle ehdokkaalle. | door-question |
| `JOB_NOT_REASSIGNED` | 409 | Keikalle ei ole vahvistettu sijaista. | messages GET ja POST |
| `MESSAGES_ALREADY_SENT` | 409 | Keikan viestit on jo lähetetty. | messages POST |

Specin 002 karsintasyiden tekstit ovat jo valmiita (AC-14), joten `CANDIDATE_NOT_AVAILABLE`-viesti liittää ne yhteen puolipisteellä. Koodi `DOOR_CONFIRMATION_NOT_REQUIRED` on uusi. Spec jätti koodien nimet designin päätettäviksi (spec: säännöt, oletus).

## Logiikka

### Domain: vahvistuksen esteet (`domain/assignment.py`)
`RuleViolation(code: JobErrorCode, message: str)` on jäädytetty dataclass.

`assignment_violation(result: CandidateResult, cleaner_id, cleaner_name, *, door_confirmed: bool, key_holder_name: str | None, door_threshold_min: int) -> tuple[Candidate | None, RuleViolation | None]` tarkistaa järjestyksessä ja palauttaa ensimmäisen esteen:
1. Siivooja on `result.excluded`-listassa → `CANDIDATE_NOT_AVAILABLE`. Viesti on "{nimi} ei enää sovi keikalle: {syy1}; {syy2}." (AC-6).
2. Siivooja ei ole kummassakaan listassa (esim. domain jätti hänet pois, spec 002 E3 ja E4) → `CANDIDATE_NOT_AVAILABLE` ja viesti "{nimi} ei ole keikan ehdokas."
3. `candidate.key_available` on epätosi → `KEY_NOT_AVAILABLE` (AC-11). Jos haltijaa ei tiedetä, viestissä lukee "toisella siivoojalla".
4. `candidate.door_confirmation_required` on tosi eikä `door_confirmed` ole tosi → `DOOR_CONFIRMATION_REQUIRED` (AC-9). Viestissä ovat myöhästyminen, alkamisaika ja raja (`SelectionConfig.door_confirmation_threshold_min`).
5. Muuten palautetaan `(candidate, None)`.

Funktio ei tee P2-rajan vertailua itse. Merkintä tulee specin 002 laskennasta (rajat 29, 30 ja 31 min on testattu siellä). P3 ja P2 eivät voi osua samaan ehdokkaaseen, koska ne koskevat eri sisäänpääsytapoja.

### Domain: viestit (`domain/messages.py`)
`VisitInfo` on jäädytetty dataclass, jonka palvelu kokoaa keikasta ja asiakkaasta:
- `customer_name`, `street_address`, `postal_code`, `municipality`, `area`
- `access_type`, `pets: str | None`, `has_alarm`, `instructions`
- `date`, `start_time`, `duration_min`, `original_start_time: time | None`, `door_confirmed: bool`.

Funktiot palauttavat rivit `\n`-merkillä yhdistettyinä. Tekstit ovat **(oletus)**, ja yksikkötestit lukitsevat ne. Poissaolon syytä ei mainita missään (P-009).

- `customer_message(visit, substitute_name)`:
  ```
  Hei! Siivoojasi ei pääse siivoukseen ti 8.12.2026.
  Sijaisena tulee Sari T., ja siivous alkaa suunnitellusti klo 9.00.
  Terveisin työnjohto
  ```
  Jos `original_start_time` on annettu ja eri kuin `start_time`, toinen rivi on muotoa "Sijaisena tulee Marko N. Siivouksen alkamisaika muuttuu: klo 12.30 → klo 13.15." (AC-16).
- `cleaner_message(visit)`:
  ```
  Sijaiskeikka ti 8.12.2026 klo 9.00–12.00 (3 h)
  Asiakas: Koti Saarela
  Osoite: Kanervakuja 7 B, 00200 Helsinki
  Sisäänpääsy: Avain toimistolla. Nouda avain toimistolta (Pitäjänmäki) ennen keikkaa.
  Lemmikit: kissa
  Hälytys: kohteessa on hälytysjärjestelmä.
  Ohjeet: …
  ```
  Rivit "Lemmikit", "Hälytys" ja "Ohjeet" tulevat vain, jos tieto on olemassa. Kesto muotoillaan funktiolla `format_duration`. Sisäänpääsyn rivi tulee sisäänpääsytavan mukaan:
  - `CUSTOMER_OPENS`: "Asiakas avaa oven." Jos `door_confirmed` on tosi, perään tulee "Asiakas on vahvistanut avaavansa oven klo 13.15."
  - `KEY_OFFICE`: kuten yllä. Toimiston alue tulee configista (`OFFICE_AREA`).
  - `KEY_WITH_CLEANER`: "Avain on sinulla." P3:n esto takaa, että sijainen on avaimen haltija.
  - `KEYBOX`: "Avainboksi kohteessa."
- `door_question_message(visit, substitute_name, arrival)`:
  ```
  Hei! Siivoojasi ei pääse siivoukseen ti 8.12.2026 klo 12.30.
  Sijaisena voisi tulla Marko N., joka ehtii perille klo 13.15.
  Voitko avata oven hänelle silloin? Vastaa tähän viestiin.
  Terveisin työnjohto
  ```

### Domain: tapahtumat (`domain/events.py`)
`AuditAction` (StrEnum) saa arvot `ABSENCE_RECORDED`, `JOB_ASSIGNED`, `MESSAGES_SENT`, `DOOR_QUESTION_SENT` ja `DEMO_RESET`. Specit 005 ja 009 lisäävät omansa.

`describe_event(action: str, details: dict) -> str` muodostaa suomenkielisen kuvauksen pelkistä lisätiedoista. Tuntematon toiminto palauttaa toiminnon nimen sellaisenaan, joten vanha rivi ei kaada lokia.

| Toiminto | `details` (JSON, päivät ja ajat ISO-muodossa) | Kuvaus |
|---|---|---|
| `ABSENCE_RECORDED` | `cleaner_id`, `cleaner_name`, `start_date`, `end_date`, `affected_count`, `job_ids` | Poissaolo kirjattu: Laura K. ti 8.12.2026–ke 9.12.2026. 4 keikkaa työjonoon. |
| `JOB_ASSIGNED` | `cleaner_id`, `cleaner_name`, `previous_cleaner_id`, `previous_cleaner_name`, `original_cleaner_id`, `customer_name`, `area`, `date`, `planned_start_time`, `start_time`, `lateness_min`, `door_confirmed`, `door_confirmed_at` | Sari T. vahvistettu sijaiseksi: Koti Saarela (Lauttasaari) ti 8.12.2026 klo 9.00. Jos aika muuttui, perään tulee "Alkamisaika siirtyi (suunniteltu klo 12.30)." ja kuittauksen kanssa "Oven avaus varmistettu asiakkaalta." |
| `MESSAGES_SENT` | `customer_name`, `recipients: [{type, id, name}]` | Viestit lähetetty: Koti Saarela (asiakas) ja Sari T. (sijainen). |
| `DOOR_QUESTION_SENT` | `cleaner_id`, `cleaner_name`, `customer_name`, `recipients` | Kysymys oven avauksesta lähetetty asiakkaalle Koti Lehtimäki (sijaisehdokas Marko N.). |
| `DEMO_RESET` | `{}` | Demo nollattu alkutilaan. |

Nimet tallennetaan lisätietoihin tapahtumahetkellä, joten kuvaus ei tarvitse kantahakuja (P-026). Specin AC-23:n esimerkissä alueena on "Lauttasaari". Kuvauksessa on asiakkaan nimi, ja alue on suluissa, koska nimi yksilöi keikan paremmin.

### Viestien lähetys (`notifications/sender.py`)
- `OutgoingMessage` (jäädytetty dataclass): `job_id`, `recipient_type: RecipientType`, `recipient_id` ja `text`.
- `class NotificationSender(Protocol)`: `def send(self, message: OutgoingMessage, *, now: datetime) -> None`. Lähetysvirhe nostaa poikkeuksen.
- `DemoOutbox(session)`: `send` lisää sessioon `Notification(job_id, recipient_type, recipient_id, channel=DEMO_CHANNEL, message=text, created_at=now)`. Se ei tee committia, koska kutsuva palvelu tekee sen (P-025).
- Rajapinnan riippuvuus on `get_notification_sender(db: Session = Depends(get_db)) -> NotificationSender`, ja se palauttaa `DemoOutbox(db)`. FastAPI antaa saman pyynnön sisällä saman session sekä palvelulle että lähettäjälle. Testit korvaavat lähettäjän `app.dependency_overrides`-sanakirjalla (AC-18).

### Palvelu: tapahtumaloki (`services/audit.py`)
- `add_event(session, action, *, now, job_id=None, details=None) -> None`: `session.add(AuditEvent(occurred_at=now, actor=DEFAULT_ACTOR, action=action, job_id=job_id, details=details or {}))`. Ei committia.
- `list_events(session) -> list[EventView]`: `audit_event` ulkoliitoksella `job` → `customer` (asiakkaan nimi). Järjestys on `occurred_at DESC, id DESC` (AC-23). `id` ratkaisee järjestyksen, kun ajat ovat samat. `description = describe_event(action, details)`.

### Palvelu: ehdotukset ja vahvistus (`services/assignment.py`)
`JobError(code, message)` (`services/errors.py`) on poikkeus, jonka rajapinta muuntaa vastaukseksi.

**Yhteinen tarkistus** `_check_target(session, job_id, cleaner_id) -> tuple[Job, Customer, Cleaner]` tekee järjestyksessä:
1. `session.get(Job)`: jos riviä ei ole → `JOB_NOT_FOUND`
2. `job.status != NEEDS_ACTION` → `JOB_NOT_ACTIONABLE`
3. `session.get(Cleaner)`: jos riviä ei ole → `CLEANER_NOT_FOUND` "Siivoojaa ei löydy.", ja jos siivooja ei ole aktiivinen → `CLEANER_INACTIVE` "Siivooja {nimi} ei ole aktiivinen." Koodit ja viestit ovat samat kuin specissä 003 (AC-7, M-2).
4. `cleaner.id == job.assigned_cleaner_id` → `CLEANER_ALREADY_ASSIGNED`.

**`get_candidates(session, job_id) -> CandidatesView`:**
- Ei kirjoita mitään. Jos keikkaa ei ole → `JOB_NOT_FOUND`. Keikan tila ei vaikuta laskentaan (AC-2).
- `result = evaluate_job_candidates(session, job_id)` (spec 002).
- Jokaiselle ehdokkaalle, jolla on `door_confirmation_required`, muodostetaan `door_question = door_question_message(visit, name, candidate.start_time)`. Muilla arvo on `None`.
- `key_holder_name` on asiakkaan `key_holder_id`:tä vastaavan siivoojan nimi tai `None`.
- `job` saadaan funktiosta `_job_views(session, Job.id == job_id)[0]`.

**`assign_substitute(session, job_id, cleaner_id, *, door_confirmed, now, estimator=None, config=DEFAULT_CONFIG) -> JobView`:**
1. `_check_target`.
2. `result = evaluate_job_candidates(session, job_id, estimator=…, config=…)`. Laskenta tehdään vahvistushetken tiedoilla, joten esimerkiksi toinen vahvistus samalle sijaiselle näkyy siinä (AC-6, AC-13).
3. `assignment_violation(...)`. Jos este löytyy → `JobError`.
4. Muutokset:
   - `previous = job.assigned_cleaner_id` ja `planned = job.start_time`
   - `job.assigned_cleaner_id = cleaner_id`, `job.status = REASSIGNED`, `job.version += 1` (AC-4)
   - jos `candidate.start_time != job.start_time`: jos `job.original_start_time` on tyhjä, siihen asetetaan `planned`. Sitten `job.start_time = candidate.start_time` (AC-5).
   - `job.door_confirmed_at = now`, jos `candidate.door_confirmation_required` ja `door_confirmed`. Muuten `None` (AC-10).
   - `job.messages_sent_at = None` (uusi vahvistus, uudet viestit).
5. `add_event(JOB_ASSIGNED, job_id, details)` (AC-22).
6. `commit`. Jos tulee poikkeus, tehdään `rollback` ja poikkeus nostetaan uudelleen. Hylkäys tapahtuu ennen yhtään muutosta (AC-12).
7. Palautetaan `_job_views(session, Job.id == job_id)[0]`.

Seuraava ehdotushaku näkee vahvistetun keikan sijaisen keikkana (`REASSIGNED` ja uusi alkamisaika). Specin 002 laskenta lukee jo tilat `SCHEDULED` ja `REASSIGNED` (AC-13).

**`send_door_question(session, job_id, cleaner_id, sender, *, now) -> SentMessages`:**
1. `_check_target`, sitten `evaluate_job_candidates`.
2. Jos siivooja on karsittu tai ei ole ehdokas → `CANDIDATE_NOT_AVAILABLE` (sama viesti kuin vahvistuksessa). Jos `door_confirmation_required` on epätosi → `DOOR_CONFIRMATION_NOT_REQUIRED`.
3. Teksti on sama `door_question_message` kuin ehdotuksissa. Kutsutaan `sender.send(OutgoingMessage(job_id, CUSTOMER, customer.id, text), now=now)`.
4. `add_event(DOOR_QUESTION_SENT, …)` ja `commit` (rollback kuten yllä).

Kysymyksen voi lähettää uudelleen ja eri ehdokkaista. Keikka ei muutu, eikä versio kasva. Kuittaus ei edellytä kysymystä (AC-20).

### Palvelu: viestit (`services/messages.py`)
- `_drafts(session, job) -> tuple[MessageDraft, MessageDraft]`: asiakkaan viesti (`CUSTOMER`, asiakkaan tunniste ja nimi, `customer_message`) ja sijaisen viesti (`CLEANER`, `assigned_cleaner_id` ja nimi, `cleaner_message`). `VisitInfo` kootaan keikan nykyisistä tiedoista, ja `door_confirmed = job.door_confirmed_at is not None`.
- `get_job_messages(session, job_id) -> JobMessagesView`: `JOB_NOT_FOUND` ja `job.status != REASSIGNED` → `JOB_NOT_REASSIGNED` (AC-17). Palauttaa keikan, `sent_at = job.messages_sent_at` ja luonnokset. Ei kirjoita mitään.
- `send_job_messages(session, job_id, sender, *, now) -> SentMessages`:
  1. Tarkistukset järjestyksessä: `JOB_NOT_FOUND`, `JOB_NOT_REASSIGNED`, `job.messages_sent_at` on asetettu → `MESSAGES_ALREADY_SENT` (AC-19).
  2. Luonnokset lähetetään järjestyksessä asiakas ja sijainen: `sender.send(OutgoingMessage(...), now=now)`. Teksti on sama kuin luonnoksessa (AC-18).
  3. `job.messages_sent_at = now`. Versio ei kasva, koska keikan tila ei muutu.
  4. `add_event(MESSAGES_SENT, …)` ja `commit`. Jos lähettäjä tai commit nostaa poikkeuksen, tehdään `rollback`, joten viestejä, aikaleimaa tai tapahtumaa ei tallennu (E6).
- `list_notifications(session) -> list[NotificationView]`: `notification` liitoksella `job` → `customer`. Vastaanottajan nimi saadaan ulkoliitoksilla `customer` (alias, kun `recipient_type == CUSTOMER`) ja `cleaner` (kun `recipient_type == CLEANER`). Järjestys on `created_at DESC, id DESC` (AC-21).

### Muutokset specien 001 ja 003 koodiin
- `record_absence` lisää tapahtuman `ABSENCE_RECORDED` samassa `try`-lohkossa ennen committia. Lisätiedoissa ovat nimi, päivät, määrä ja keikkojen tunnisteet, mutta ei syytä (P-009). Esikatselu ei kirjoita mitään, joten se ei lisää tapahtumaa.
- `reset_demo_data(session, *, reset_at: datetime | None = None)`: tyhjennyksen ja datan lisäyksen jälkeen lisätään `DEMO_RESET`, jos `reset_at` on annettu. Kaikki tapahtuu yhdessä transaktiossa, joten epäonnistunut nollaus ei jätä lokiin riviä (spec 001 E1). Käynnistys kutsuu funktiota ilman aikaa, joten loki on käynnistyksen jälkeen tyhjä (spec 001 AC-1, AC-23).

### Rajapinnat (`api/jobs.py`, `api/logs.py`)
Rajapinnat ovat ohuita, kuten specissä 003. `now = datetime.now(UTC).replace(tzinfo=None)`. `JobError` muuntuu vastaukseksi `JSONResponse(status, JobErrorResponse)`. HTTP-koodi tulee taulukosta `_STATUS_BY_CODE: dict[JobErrorCode, int]`, ja yksikkötesti varmistaa, että jokaisella koodilla on koodi. Virhekoodit ja skeemat ilmoitetaan reitin `responses`-parametrissa.

## Käyttöliittymä
Kaikki tekstit ovat suomeksi. Tyypit tulevat generoidusta skeemasta.

### Asettelu (`App.tsx`)
- Uusi tila `selectedJobId: number | null`.
- Kun arvo on `null`, oikeassa sarakkeessa on `WorkQueue onOpenJob={setSelectedJobId}`, ja sarakkeen leveys on 20rem kuten ennenkin.
- Kun arvo on annettu, sarakkeessa on `<SubstitutePanel key={selectedJobId} jobId={…} onClose={() => setSelectedJobId(null)} />`, ja sarake levenee: `lg:grid-cols-[minmax(0,1fr)_28rem]`. `key` tyhjentää paneelin tilan keikan vaihtuessa.
- Ruudukon alla on `LogTabs`, ja sen alla palvelimen tila -kortti.

### Hookit (`api/hooks.ts`)
- `useCandidates(jobId)`: `['candidates', jobId]`, `GET /api/jobs/{id}/candidates`, `refetchOnMount: 'always'` (ehdotukset haetaan aina uudelleen, kun paneeli avataan, AC-25).
- `useAssignSubstitute(jobId)`: mutaatio `POST …/assign`. Kutsutaan `invalidateQueries()` sekä onnistuessa että virheessä, koska 409 tarkoittaa, että tiedot ovat vanhentuneet (AC-29).
- `useSendDoorQuestion(jobId)`: mutaatio `POST …/door-question`. Onnistuessa kutsutaan `invalidateQueries()`.
- `useJobMessages(jobId, enabled)`: `['job-messages', jobId]`, `GET …/messages`, `retry: false`.
- `useSendJobMessages(jobId)`: mutaatio `POST …/messages`. Onnistuessa kutsutaan `invalidateQueries()`.
- `useNotifications()`: `['notifications']`. `useEvents()`: `['events']`.

Nollaus ja poissaolon kirjaus päivittävät jo kaikki kyselyt, joten myös lokit päivittyvät.

### Työjono (`WorkQueue.tsx`)
Kortti on `<button>`, ja sisältö pysyy ennallaan. `onClick` kutsuu `onOpenJob(job.id)`. Kortissa on hover- ja fokustyyli, ja `aria-label` on "Avaa keikka Koti Saarela ti 8.12. klo 9.00".

### Sijaispaneeli (`SubstitutePanel.tsx`)
- **Yläosa:**
  - painike "‹ Työjono" (`onClose`)
  - asiakas, "ti 8.12. klo 9.00–12.00", "Lauttasaari, Helsinki", sisäänpääsytapa ja tilamerkki
  - "Poissa: Laura K.", kun tila on `NEEDS_ACTION`.
- **Tilat:**
  - lataus: "Haetaan ehdotuksia…"
  - virhe: palvelimen `detail` tai "Ehdotuksia ei saatu haettua." ja painike "Yritä uudelleen".
- **Kun tila on `NEEDS_ACTION`:**
  - **Ehdokkaat:** kolme ensimmäistä `CandidateCard`-korttina. Jos sopivia on enemmän, `<details>` "Näytä kaikki sopivat (n)" sisältää loput (n on kaikkien sopivien määrä, AC-25).
  - **P1:** jos sopivia ei ole, näkyy teksti "Sopivaa sijaista ei löytynyt." Karsittujen `<details>` on silloin auki (AC-26).
  - **Karsitut:** `<details>` "Näytä karsitut (n)", ja siinä rivi jokaisesta: nimi ja syyt luettelona.
  - **Valinta:** kortissa on painike "Valitse". Valittu kortti korostuu. Valintaa ei ole oletuksena, koska ihminen päättää (P-006).
  - **Valitun ehdokkaan toimintoalue:**
    - **P3** (`key_available` on epätosi): punainen varoitus "Avain on poissa olevalla siivoojalla {key_holder_name}. Sijaista ei voi vahvistaa, koska hän ei pääse kohteeseen." *Vahvista* on poissa käytöstä (AC-28).
    - **P2** (`door_confirmation_required`): keltainen laatikko, jossa lukee "{nimi} ehtii perille klo 13.15 (45 min myöhässä). Asiakas avaa oven, joten oven avaus on varmistettava asiakkaalta." Alla on kysymysluonnos (`door_question`, `whitespace-pre-line`) ja painike "Lähetä kysymys". Lähetyksen jälkeen näkyy "Kysymys lähetetty viestilokiin.", ja painikkeen teksti on "Lähetä uudelleen". Lisäksi on valintaruutu "Oven avaus varmistettu asiakkaalta". *Vahvista* on käytössä vasta, kun ruutu on valittu (AC-27). Valintaruutu nollautuu, kun valittu ehdokas vaihtuu.
    - Painike "Vahvista sijaiseksi". Pyynnön ajan teksti on "Vahvistetaan…", ja painike on poissa käytöstä (AC-29, E4).
  - **Virhe** (`role="alert"`) näytetään toimintoalueella palvelimen `detail`-viestinä, esimerkiksi `CANDIDATE_NOT_AVAILABLE` tai `DOOR_CONFIRMATION_REQUIRED`. Ehdotukset haetaan uudelleen, ja valinta poistuu, jos valittu ei ole enää sopivien joukossa.
- **Kun tila on `REASSIGNED`:**
  - Vihreä ilmoitus (`role="status"`) "Sari T. vahvistettu sijaiseksi." näkyy, kun vahvistus tehtiin tässä paneelissa.
  - Sen alla on `JobMessages`.
- **Muut tilat** (esim. nollauksen jälkeen): "Keikka ei ole työjonossa." ja painike "‹ Työjono".

### Ehdokaskortti (`CandidateCard.tsx`)
- Nimi ja kokonaispisteet ("71 p", `formatPoints`).
- Palkki, jonka leveys on `total %` (0–100).
- Arvioitu alku: "Alkaa klo 13.15".
- Tekijät luettelona: "{label} {points}/{max_points} · {reason}", esimerkiksi "Tuttu kohde 30/30 · Käynyt kohteessa 3 kertaa".
- Merkinnät: keltainen "Oven avauksen varmistus tarvitaan" ja punainen "Avain ei saatavilla".
- Painike "Valitse" tai "Valittu".

### Viestit (`JobMessages.tsx`)
- `useJobMessages(jobId, true)`.
- Kaksi laatikkoa: "Asiakkaalle: Koti Saarela" ja "Sijaiselle: Sari T.". Teksti näytetään `whitespace-pre-line`-tyylillä, eikä sitä voi muokata.
- Jos `sent_at` puuttuu, näkyy painike "Lähetä viestit". Pyynnön ajan teksti on "Lähetetään…".
- Onnistuessa näkyy ilmoitus "Viestit lähetetty viestilokiin." Kun `sent_at` on annettu, painikkeen tilalla on "Viestit lähetetty {formatTimestamp(sent_at)}".
- Virheessä näkyy `detail`.

### Lokit (`LogTabs.tsx`)
- `<section>`, jossa on välilehtipainikkeet (`role="tablist"`, `aria-selected`) "Viestiloki (n)" ja "Tapahtumaloki (n)". Oletuksena auki on viestiloki.
- **Viestiloki:** rivit API:n järjestyksessä (uusin ensin). Jokaisella rivillä on:
  - aika (`formatTimestamp`)
  - "Asiakas: Koti Saarela" tai "Siivooja: Sari T." (`RECIPIENT_TYPE_LABELS`)
  - keikka "Koti Saarela · ti 8.12. klo 9.00"
  - kanava (merkki "Demo")
  - teksti (`whitespace-pre-line`).

  Tyhjänä näkyy "Ei lähetettyjä viestejä."
- **Tapahtumaloki:** aika, tekijä ja kuvaus. Tyhjänä näkyy "Ei tapahtumia."
- Lataus- ja virhetilat ovat kuten työjonossa.

### Muotoilu (`format.ts`, `labels.ts`)
- `formatPoints(70.875)` → "71". Kokonaispisteet ja tekijät pyöristetään kokonaisluvuiksi näytössä, ja tarkat arvot ovat API:ssa.
- `formatTimestamp(iso)` → "2.12.2026 klo 7.42" Helsingin ajassa: `Intl.DateTimeFormat('fi-FI', { timeZone: 'Europe/Helsinki', … })` ja `formatToParts`, joista muoto kootaan itse.
- `RECIPIENT_TYPE_LABELS`: `CUSTOMER` → "Asiakas", `CLEANER` → "Siivooja".

## Testisuunnitelma
API-testit käyttävät `client`-fixturea (oma muistinvarainen kanta ja esimerkkidata jokaiselle testille). Keikat ja siivoojat haetaan skenaarion nimillä (`app.seed.scenario`) uusilla apufunktioilla `job_by_customer` ja `cleaner_by_name`. Skenaariotestit kirjaavat ensin Lauran poissaolon API:n kautta (`record_laura_absence`). Muuttumattomuus tarkistetaan funktiolla `tests.helpers.snapshot`. `RecordingSender` kerää viestit listaan, ja sen voi asettaa nostamaan poikkeuksen.

| AC | Testi | Taso |
|---|---|---|
| AC-1 | `test_ac1_candidates_match_service_result`: vastauksen ehdokkaat (järjestys, pisteet, tekijät, merkinnät) ja karsitut syineen vastaavat funktion `evaluate_job_candidates` tulosta samalla sessiolla. `job`-kentät ovat oikein, ja snapshot on ennallaan. | API |
| AC-1 | `test_ac1_door_question_only_when_confirmation_required`: Leppävaarassa Markolla on `door_question`, ja Lauttasaaressa kaikilla on `None`. | API |
| AC-2 | `test_ac2_unknown_job_is_404`, `test_ac2_candidates_for_job_in_any_status` (`SCHEDULED`-keikka → 200) | API |
| AC-3 | `test_ac3_lauttasaari_best_is_sari_via_api` | API |
| AC-4 | `test_ac4_assign_moves_job_to_substitute`: tila, tekijä, alkuperäinen tekijä ja versio +1. Keikka puuttuu `/api/queue`-vastauksesta, ja `/api/day` näyttää sen Sarin rivillä. | API |
| AC-5 | `test_ac5_late_start_moves_job_start_time` (Leppävaara: 13.15, kesto ennallaan, `original_start_time` 12.30) ja `test_ac5_on_time_start_unchanged` (Lauttasaari: `original_start_time` `None`) | API |
| AC-6 | `test_ac6_excluded_cleaner_rejected_with_reasons`: Sarille kirjataan poissaolo 8.12. API:n kautta → vahvistus Lauttasaareen → 409 `CANDIDATE_NOT_AVAILABLE`, viestissä "Poissa", kanta ei muutu | API |
| AC-6 | `test_ac6_recheck_uses_current_schedule`: testi lisää kantaan apukeikan (Koti Saarela, ti 9.00, 60 min, Lauran nimissä, `NEEDS_ACTION`). Sari vahvistetaan ensin oikealle Lauttasaaren keikalle 9.00–12.00. Sitten vahvistus apukeikalle → 409 `CANDIDATE_NOT_AVAILABLE`. | API |
| AC-7 | `test_ac7_unknown_or_inactive_cleaner_rejected` (parametrisoitu: olematon id → 422 `CLEANER_NOT_FOUND`, testissä passiiviseksi asetettu siivooja → 422 `CLEANER_INACTIVE`). `test_ac7_current_assignee_rejected` (Laura) → 422 `CLEANER_ALREADY_ASSIGNED`. | API |
| AC-8 | `test_ac8_job_not_in_queue_rejected`: kaksi peräkkäistä vahvistusta (toinen 409 `JOB_NOT_ACTIONABLE`, E4) ja `SCHEDULED`-keikka → 409. `test_ac8_unknown_job_is_404`. | API |
| AC-9 | `test_ac9_leppavaara_without_door_confirmation_rejected` (myös `door_confirmed: false`) → 422, viestissä "45 min" ja "30 min". `test_ac9_no_confirmation_needed_when_on_time` (Lauttasaari ilman kuittausta → 200). | API |
| AC-9 | `test_assignment_violation_order` (parametrisoitu: karsittu, ei ehdokas, avain, ovi ilman kuittausta, ovi kuittauksella, kunnossa) | yksikkö |
| AC-10 | `test_ac10_door_confirmation_stored`: `door_confirmed_at` asetettu, ja tapahtuman `details.door_confirmed` on tosi ja aika annettu. `test_ac10_unneeded_confirmation_ignored`: Lauttasaari ja `door_confirmed: true` → 200, `door_confirmed_at` on `None`. | API |
| AC-11 | `test_ac11_key_not_available_rejected`: Keravan sopiva ehdokas → 422 `KEY_NOT_AVAILABLE`, viestissä "Laura K." | API |
| AC-12 | `test_ac12_rejected_assign_changes_nothing` (parametrisoitu AC-6–AC-11:n tapauksilla): snapshot ennen ja jälkeen on sama, myös `notification` ja `audit_event` | API |
| AC-13 | `test_ac13_assigned_job_counts_in_substitute_day`: sama apukeikka kuin AC-6:ssa. Ennen Sarin vahvistusta Lauttasaareen Sari on apukeikan sopivien joukossa. Tämä seuraa specin 002 AC-24:stä: Sarin aamu on vapaa ja hän ehtii klo 9.00 ajallaan, ja apukeikka on samassa kohteessa ja lyhyempi. Vahvistuksen jälkeen hän on karsittujen joukossa, koska vahvistettu keikka (`REASSIGNED`) on nyt hänen päivässään. | API |
| AC-14 | `test_ac14_leppavaara_after_sari_needs_door_confirmation`: Sari Lauttasaareen → Leppävaaran paras on Marko, 13.15, merkintä → ilman kuittausta 422 → kuittauksella 200, alku 13.15 | API |
| AC-15 | `test_ac15_kerava_any_candidate_rejected`: jokainen sopiva ehdokas → 422 `KEY_NOT_AVAILABLE`. Sopivia on vähintään yksi (spec 002 M-2), ja keikka on yhä jonossa. | API |
| AC-16 | `test_customer_message_on_time`, `test_customer_message_time_changed`, `test_cleaner_message_lines` (parametrisoitu: jokainen sisäänpääsytapa, lemmikit, hälytys, ohjeet ja tyhjät tiedot) ja `test_cleaner_message_door_confirmed` | yksikkö |
| AC-16 | `test_ac16_drafts_after_assign`: Lauttasaari → kaksi luonnosta (asiakas Koti Saarela ja sijainen Sari T.). Teksteissä on nimi, päivä, aika ja osoite. Snapshot on ennallaan. Leppävaara: asiakkaan viestissä "12.30 → klo 13.15". | API |
| AC-17 | `test_ac17_messages_need_reassigned_job` (GET ja POST `NEEDS_ACTION`-keikalle → 409 `JOB_NOT_REASSIGNED`), `test_ac17_unknown_job_is_404` | API |
| AC-18 | `test_ac18_send_stores_messages_via_demo_outbox`: 201, viestilokissa 2 riviä, kanava "Demo", tekstit samat kuin luonnoksissa, `messages_sent_at` asetettu | API |
| AC-18 | `test_ac18_sender_can_be_replaced`: `RecordingSender` → 2 viestiä listassa, `notification`-taulu tyhjä | API |
| AC-18 | `test_send_failure_rolls_back` (E6): `RecordingSender` nostaa poikkeuksen → 500. Snapshot on ennallaan (ei viestiä, aikaleimaa tai tapahtumaa). | API |
| AC-19 | `test_ac19_second_send_rejected` → 409 `MESSAGES_ALREADY_SENT`, viestilokissa yhä 2 riviä | API |
| AC-20 | `test_door_question_message` | yksikkö |
| AC-20 | `test_ac20_door_question_sent_to_log`: Leppävaara ja Marko → 201, viestilokissa asiakkaan viesti sama kuin `door_question`, keikka ennallaan. `test_ac20_confirmation_without_question_allowed` (AC-14:n kulku ilman kysymystä onnistuu). `test_ac20_door_question_not_needed` (Lauttasaari ja Sari → 422 `DOOR_CONFIRMATION_NOT_REQUIRED`). | API |
| AC-21 | `test_ac21_notifications_newest_first_with_fields`: kaksi lähetystä → 4 riviä, uusin ensin, ja vastaanottajien nimet oikein. `test_ac21_empty_notifications`. | API |
| AC-22 | `test_ac22_assign_event_details`, `test_ac22_messages_event`, `test_ac22_absence_event_without_reason` (lisätietojen avaimet täsmälleen määritellyt) | API |
| AC-22 | `test_ac22_reset_logs_only_reset_event` (poissaolo + vahvistus + nollaus → loki = [DEMO_RESET], viestiloki tyhjä) ja `test_ac22_failed_reset_logs_nothing` (specin 001 E1:n tapaus) | API |
| AC-22 | `test_ac22_rejected_action_logs_nothing` (katettu myös AC-12:ssa ja E6:ssa) | API |
| AC-23 | `test_ac23_events_newest_first_with_description` (kuvaus "Sari T. vahvistettu sijaiseksi: Koti Saarela (Lauttasaari) ti 8.12.2026 klo 9.00.") ja `test_ac23_log_empty_after_startup` | API |
| AC-23 | `test_describe_event` (parametrisoitu jokaisella toiminnolla ja tuntemattomalla toiminnolla) | yksikkö |
| AC-24 | `test_ac24_laura_main_path_end_to_end`: koko kulku API:n kautta → jono [Keränen, Nurminen], 4 viestiä, tapahtumat [MESSAGES_SENT, JOB_ASSIGNED, MESSAGES_SENT, JOB_ASSIGNED, ABSENCE_RECORDED] ja Leppävaara Markon rivillä klo 13.15 | API |
| – | `test_every_error_code_has_http_status` | yksikkö |
| AC-25–AC-30 | Käsin tarkistuslistalla (alla). `npm run typecheck` ja `npm run types:check`. | käsin |

**Specin 001 testin muutos (M-1):** `test_ac10_reset_restores_initial_data` vertaa snapshotia ilman `audit_event`-taulua. Se tarkistaa, että lokissa on täsmälleen yksi tapahtuma `DEMO_RESET` ja että `absence` ja `notification` ovat tyhjiä. Muut specin 001 testit pysyvät ennallaan, koska käynnistys ei kirjaa lokiin.

**Käsin tehtävä tarkistuslista (AC-25–AC-30):**
1. Nollaa demo ja kirjaa Lauran poissaolo. Avaa Lauttasaari jonosta → paneeli korvaa jonon, ja sarake levenee. Sari näkyy parhaana palkkeineen ("Käynyt kohteessa 3 kertaa"), Hanna J. toisena, ja "Näytä karsitut (9)" avautuu (M-5, spec 005 M-4).
2. Valitse Sari → Vahvista → ilmoitus, ja jonon laskuri on 3. Aikajanalla Saarela on vihreänä Sarin rivillä. Viestiluonnokset näkyvät. Lähetä → ilmoitus, ja viestilokissa on 2 riviä. Tapahtumalokissa on poissaolo, vahvistus ja lähetys.
3. "‹ Työjono" → Leppävaara → Marko ensimmäisenä, "Alkaa klo 13.15" ja keltainen merkintä. Valitse → kysymysluonnos ja "Lähetä kysymys". Vahvista on poissa käytöstä, kunnes ruutu on valittu. Lähetä kysymys → viestilokissa uusi rivi. Valitse ruutu → Vahvista → aikajanalla klo 13.15 Markon rivillä.
4. Kerava → ehdokkailla "Avain ei saatavilla". Valitse → punainen varoitus, jossa Lauran nimi, ja Vahvista on poissa käytöstä.
5. Nurmijärvi → "Sopivaa sijaista ei löytynyt." ja karsitut näkyvät auki syineen.
6. Tuplaklikkaa Vahvista → vain yksi vahvistus, ja tapahtumalokissa on yksi rivi.
7. Nollaa demo paneelin ollessa auki → paneelissa lukee "Keikka ei ole työjonossa.", lokeissa on vain nollaustapahtuma, ja viestiloki on tyhjä.
8. Kirjaa Anna M.:n poissaolo to 10.12. ja avaa Koti Tuominen (to 10.12. klo 13.00) → kolme parasta korttina ja "Näytä kaikki sopivat (4)", jossa neljäs (Hanna J.) (M-5, spec 005 M-4).

## Riskit ja hylätyt vaihtoehdot
- **Rinnakkaiset vahvistukset:** kaksi samanaikaista pyyntöä voivat ohittaa tilan tarkistuksen ennen kumpaakaan committia. Yhden käyttäjän demossa painikkeen esto riittää (E4), ja versionumeron tarkistus kuuluu speciin 007.
- **Ehdokkaat lasketaan kahdesti** (näyttö ja vahvistus). Laskenta on kevyt (12 siivoojaa, noin 30 saman päivän keikkaa), ja kahdesti laskeminen on juuri uudelleentarkistuksen tarkoitus.
- **Siirretty alkamisaika on uusi suunniteltu alku.** Jos sijainen myöhemmin perääntyy (spec 009), seuraavan ehdokkaan myöhästyminen lasketaan siirretystä ajasta. `original_start_time` säilyttää ensimmäisen ajan, jotta spec 009 voi palauttaa sen.
- **Viestin teksti muodostetaan uudelleen lähetyshetkellä,** joten se voi poiketa luonnoksesta vain, jos keikkaa tai asiakasta muutetaan välissä. Demossa niitä ei voi muuttaa.
- **`DemoOutbox` kirjoittaa pyynnön sessioon.** Oikea viestipalvelu ei voi osallistua tietokannan transaktioon. Silloin lähetys pitäisi tehdä committin jälkeen, esimerkiksi lähtevien viestien jonosta (outbox-malli). Tämä kirjataan jatkokehitykseksi.
- **Hylätty: lähetystieto ja alkuperäinen aika tapahtumalokista.** Sääntö (AC-19) ja viestin sisältö riippuisivat lokin JSON-rakenteesta. Loki on kirjanpito eikä keikan tila (P-027).
- **Hylätty: kuvaus tallennettuna tapahtumariville.** Kuvauksen muoto voisi myöhemmin muuttua, ja kahdessa paikassa oleva tieto voisi ajautua erilleen. Kuvaus muodostetaan lukuhetkellä samoista lisätiedoista (P-026).
- **Hylätty: erillinen `GET`-rajapinta P2-kysymykselle.** Kysymysluonnos tulee ehdokkaan mukana (`door_question`), joten paneeli ei tee ylimääräistä hakua.
- **Hylätty: paneeli modaalina tai liukuvana laatikkona** (kehittäjän valinta 2026-12-02). Oikeassa sarakkeessa aikajanan ja laskurin päivitys näkyy heti vahvistuksen jälkeen.
- **Kellonajat:** uudet skeemat palauttavat ajat UTC-merkinnällä. Specin 003 `AbsenceOut.recorded_at` jää naiiviksi (ei tämän specin rajauksessa), ja se kirjataan havaintona.

## Uudet päätökset
Lisätty tiedostoon `docs/paatokset.md` tilassa EHDOTUS.
- **P-025 Viestit `NotificationSender`-protokollan kautta, `DemoOutbox` pyynnön transaktiossa.** Viesti, keikan muutos ja tapahtuma tallentuvat yhdessä tai eivät ollenkaan. Testit korvaavat lähettäjän FastAPI:n riippuvuudella.
- **P-026 Tapahtumaloki:** palvelufunktio lisää tapahtuman samassa transaktiossa. Toiminto on StrEnum, lisätiedot ovat JSON-muodossa nimineen, ja suomenkielinen kuvaus muodostetaan lukuhetkellä puhtaalla funktiolla.
- **P-027 Keikan uudet kentät `original_start_time` ja `messages_sent_at`** eivätkä lokista johdetut tiedot.
- **P-028 Ajanhetket rajapinnassa UTC-merkinnällä (`UtcDatetime`)** uusissa skeemoissa. Frontend näyttää ne Helsingin ajassa.
