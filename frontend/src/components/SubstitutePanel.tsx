import { useState } from 'react'
import { ApiError } from '../api/client'
import {
  type CandidateOut,
  type CandidatesResponse,
  type ExclusionOut,
  type JobSummary,
  useAssignSubstitute,
  useCancelJob,
  useCandidates,
  useRescheduleJob,
  useSendDoorQuestion,
  useSingleFlight,
} from '../api/hooks'
import { formatClock, formatShortDay } from '../format'
import { ACCESS_TYPE_LABELS, STATUS_COLORS, STATUS_LABELS } from '../labels'
import { CandidateCard } from './CandidateCard'
import { JobMessages } from './JobMessages'
import { RescheduleCancelActions } from './RescheduleCancelActions'

// Candidates shown before "Näytä kaikki sopivat (n)" (AC-25).
const TOP_COUNT = 3

// The server's Finnish `detail` when there is one, otherwise a general message.
function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError && error.detail ? error.detail : fallback
}

// Ends a sentence with a period unless it already ends with one ("Laura K." → no "..").
function sentence(text: string): string {
  return text.endsWith('.') ? text : `${text}.`
}

function BackButton({ onClose }: { onClose: () => void }) {
  return (
    <button
      type="button"
      onClick={onClose}
      className="rounded-md px-2 py-1 text-sm font-medium text-slate-700 hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400"
    >
      ‹ Työjono
    </button>
  )
}

function JobHeader({ job }: { job: JobSummary }) {
  return (
    <div className="space-y-1 text-sm">
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-lg font-semibold text-slate-900">{job.customer_name}</h2>
        <span
          className={`shrink-0 rounded border-l-4 px-1.5 py-0.5 text-xs font-medium ${STATUS_COLORS[job.status]}`}
        >
          {STATUS_LABELS[job.status]}
        </span>
      </div>
      <p className="text-slate-800">
        {formatShortDay(job.date)} klo {formatClock(job.start_time)}–{formatClock(job.end_time)}
      </p>
      <p className="text-slate-600">
        {job.area}, {job.municipality} · {ACCESS_TYPE_LABELS[job.access_type]}
      </p>
      {job.assigned_cleaner_name && (
        <p className="text-slate-600">
          {job.status === 'NEEDS_ACTION' ? 'Poissa' : 'Tekijä'}: {job.assigned_cleaner_name}
        </p>
      )}
    </div>
  )
}

function ExcludedList({ excluded }: { excluded: ExclusionOut[] }) {
  return (
    <ul className="mt-2 space-y-2 text-sm">
      {excluded.map((exclusion) => (
        <li key={exclusion.cleaner_id}>
          <span className="font-medium text-slate-900">{exclusion.name}</span>
          <ul className="ml-5 list-disc text-slate-600">
            {exclusion.reasons.map((reason) => (
              <li key={reason.code}>{reason.text}</li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  )
}

const SUMMARY_CLASS =
  'cursor-pointer text-sm font-medium text-slate-700 hover:text-slate-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400'

const PRIMARY_BUTTON_CLASS =
  'rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50'

const SECONDARY_BUTTON_CLASS =
  'rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-100 disabled:opacity-50'

// Actions for the selected candidate: key warning (P3), door confirmation (P2) and the
// confirm button. The door checkbox lives in the panel so that it resets with the selection.
function SelectedActions({
  candidate,
  keyHolderName,
  doorConfirmed,
  onDoorConfirmedChange,
  doorQuestion,
  assign,
  onSendQuestion,
  onConfirm,
}: {
  candidate: CandidateOut
  keyHolderName: string | null
  doorConfirmed: boolean
  onDoorConfirmedChange: (value: boolean) => void
  doorQuestion: ReturnType<typeof useSendDoorQuestion>
  assign: ReturnType<typeof useAssignSubstitute>
  onSendQuestion: () => void
  onConfirm: () => void
}) {
  const doorRequired = candidate.door_confirmation_required
  const keyMissing = !candidate.key_available
  // Stays disabled after success until the refetch switches the panel to REASSIGNED.
  const canConfirm =
    !keyMissing && (!doorRequired || doorConfirmed) && !assign.isPending && !assign.isSuccess

  return (
    <div className="space-y-3 rounded-md border border-slate-200 bg-slate-50 p-3 text-sm">
      <p className="font-medium text-slate-900">Valittu: {candidate.name}</p>

      {keyMissing && (
        <p className="rounded-md border border-red-300 bg-red-50 p-3 text-red-900">
          {keyHolderName
            ? sentence(`Avain on poissa olevalla siivoojalla ${keyHolderName}`)
            : 'Avain on poissa olevalla siivoojalla.'}{' '}
          Sijaista ei voi vahvistaa, koska hän ei pääse kohteeseen.
        </p>
      )}

      {doorRequired && (
        <div className="space-y-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-950">
          <p>
            {candidate.name} ehtii perille klo {formatClock(candidate.start_time)} (
            {candidate.lateness_min} min myöhässä). Asiakas avaa oven, joten oven avaus on
            varmistettava asiakkaalta.
          </p>
          {candidate.door_question && (
            <p className="whitespace-pre-line rounded border border-amber-200 bg-white p-2 text-slate-800">
              {candidate.door_question}
            </p>
          )}
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={onSendQuestion}
              disabled={doorQuestion.isPending}
              className={SECONDARY_BUTTON_CLASS}
            >
              {doorQuestion.isPending
                ? 'Lähetetään…'
                : doorQuestion.isSuccess
                  ? 'Lähetä uudelleen'
                  : 'Lähetä kysymys'}
            </button>
            {doorQuestion.isSuccess && (
              <span role="status" className="text-green-800">
                Kysymys lähetetty viestilokiin.
              </span>
            )}
          </div>
          {doorQuestion.isError && (
            <p role="alert" className="text-red-800">
              {errorText(doorQuestion.error, 'Kysymystä ei saatu lähetettyä.')}
            </p>
          )}
          <label className="flex items-center gap-2 font-medium">
            <input
              type="checkbox"
              checked={doorConfirmed}
              onChange={(event) => onDoorConfirmedChange(event.target.checked)}
              className="h-4 w-4"
            />
            Oven avaus varmistettu asiakkaalta
          </label>
        </div>
      )}

      <button
        type="button"
        onClick={onConfirm}
        disabled={!canConfirm}
        className={PRIMARY_BUTTON_CLASS}
      >
        {assign.isPending ? 'Vahvistetaan…' : 'Vahvista sijaiseksi'}
      </button>
    </div>
  )
}

// Suggestions of a job that needs action: the three best, the rest of the suitable ones, the
// selected candidate's actions, rescheduling and cancelling (spec 005) and the excluded with
// their reasons. With no suitable candidate the excluded are open (AC-26) and rescheduling
// and cancelling are highlighted (spec 005 AC-28).
function Suggestions({
  jobId,
  data,
  assign,
  reschedule,
  cancel,
}: {
  jobId: number
  data: CandidatesResponse
  assign: ReturnType<typeof useAssignSubstitute>
  reschedule: ReturnType<typeof useRescheduleJob>
  cancel: ReturnType<typeof useCancelJob>
}) {
  const doorQuestion = useSendDoorQuestion(jobId)
  const assignOnce = useSingleFlight()
  const questionOnce = useSingleFlight()
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [doorConfirmed, setDoorConfirmed] = useState(false)

  const { candidates, excluded } = data
  const top = candidates.slice(0, TOP_COUNT)
  const rest = candidates.slice(TOP_COUNT)
  const noneSuitable = candidates.length === 0
  // Derived from fresh data: when the selected cleaner is no longer suitable after a refetch,
  // the selection disappears (AC-29).
  const selected = candidates.find((candidate) => candidate.cleaner_id === selectedId) ?? null

  function select(cleanerId: number) {
    if (cleanerId === selected?.cleaner_id) return
    setSelectedId(cleanerId)
    setDoorConfirmed(false)
    doorQuestion.reset()
    assign.reset()
  }

  function confirm(candidate: CandidateOut) {
    assignOnce((done) =>
      assign.mutate(
        { cleaner_id: candidate.cleaner_id, door_confirmed: doorConfirmed },
        { onSettled: done },
      ),
    )
  }

  function sendQuestion(candidate: CandidateOut) {
    questionOnce((done) =>
      doorQuestion.mutate({ cleaner_id: candidate.cleaner_id }, { onSettled: done }),
    )
  }

  const card = (candidate: CandidateOut) => (
    <CandidateCard
      key={candidate.cleaner_id}
      candidate={candidate}
      selected={candidate.cleaner_id === selected?.cleaner_id}
      onSelect={() => select(candidate.cleaner_id)}
    />
  )

  return (
    <div className="space-y-3">
      {noneSuitable ? (
        <p className="font-medium text-red-800">Sopivaa sijaista ei löytynyt.</p>
      ) : (
        <div className="space-y-2">{top.map(card)}</div>
      )}
      {rest.length > 0 && (
        <details open={selected !== null && rest.includes(selected)}>
          <summary className={SUMMARY_CLASS}>
            Näytä kaikki sopivat ({candidates.length})
          </summary>
          <div className="mt-2 space-y-2">{rest.map(card)}</div>
        </details>
      )}
      {selected && (
        <SelectedActions
          candidate={selected}
          keyHolderName={data.key_holder_name}
          doorConfirmed={doorConfirmed}
          onDoorConfirmedChange={setDoorConfirmed}
          doorQuestion={doorQuestion}
          assign={assign}
          onSendQuestion={() => sendQuestion(selected)}
          onConfirm={() => confirm(selected)}
        />
      )}
      {/* Shown even when the rejected candidate dropped out of the list. */}
      {assign.isError && (
        <p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-900">
          {errorText(assign.error, 'Vahvistus epäonnistui.')}
        </p>
      )}
      <RescheduleCancelActions
        job={data.job}
        highlighted={noneSuitable}
        reschedule={reschedule}
        cancel={cancel}
      />
      {excluded.length > 0 && (
        <details open={noneSuitable}>
          <summary className={SUMMARY_CLASS}>Näytä karsitut ({excluded.length})</summary>
          <ExcludedList excluded={excluded} />
        </details>
      )}
    </div>
  )
}

// Substitute panel of one job. Replaces the work queue while open; suggestions are fetched
// again every time the panel opens (AC-25).
export function SubstitutePanel({ jobId, onClose }: { jobId: number; onClose: () => void }) {
  const candidates = useCandidates(jobId)
  // Live here so that the notices survive the switch to REASSIGNED, RESCHEDULED or
  // CANCELLED_COMPANY.
  const assign = useAssignSubstitute(jobId)
  const reschedule = useRescheduleJob(jobId)
  const cancel = useCancelJob(jobId)

  let body
  if (candidates.isError) {
    body = (
      <div role="alert" className="space-y-2">
        <p className="text-red-800">
          {errorText(candidates.error, 'Ehdotuksia ei saatu haettua.')}
        </p>
        <button
          type="button"
          onClick={() => void candidates.refetch()}
          disabled={candidates.isFetching}
          className={PRIMARY_BUTTON_CLASS}
        >
          Yritä uudelleen
        </button>
      </div>
    )
  } else if (candidates.isPending) {
    body = <p className="text-slate-600">Haetaan ehdotuksia…</p>
  } else {
    const { job } = candidates.data
    let content
    if (job.status === 'NEEDS_ACTION') {
      content = (
        <Suggestions
          jobId={jobId}
          data={candidates.data}
          assign={assign}
          reschedule={reschedule}
          cancel={cancel}
        />
      )
    } else if (job.status === 'REASSIGNED') {
      content = (
        <div className="space-y-3">
          {assign.isSuccess && (
            <p
              role="status"
              className="rounded-md border border-green-300 bg-green-50 p-3 text-sm font-medium text-green-900"
            >
              {assign.data.assigned_cleaner_name} vahvistettu sijaiseksi.
            </p>
          )}
          <JobMessages jobId={jobId} />
        </div>
      )
    } else if (job.status === 'RESCHEDULED') {
      content = (
        <div className="space-y-3">
          {reschedule.isSuccess && (
            <p
              role="status"
              className="rounded-md border border-green-300 bg-green-50 p-3 text-sm font-medium text-green-900"
            >
              Siivous siirretty {formatShortDay(reschedule.data.date)} klo{' '}
              {formatClock(reschedule.data.start_time)}.
            </p>
          )}
          <JobMessages jobId={jobId} />
        </div>
      )
    } else if (job.status === 'CANCELLED_COMPANY') {
      content = (
        <div className="space-y-3">
          {cancel.isSuccess && (
            <p
              role="status"
              className="rounded-md border border-green-300 bg-green-50 p-3 text-sm font-medium text-green-900"
            >
              Siivous peruttu.
            </p>
          )}
          <JobMessages jobId={jobId} />
        </div>
      )
    } else {
      // Other statuses, e.g. after a reset: the back button at the top leads out.
      content = <p className="text-slate-700">Keikka ei ole työjonossa.</p>
    }
    body = (
      <div className="space-y-4">
        <JobHeader job={job} />
        {/* A rejected reschedule or cancel refetches the job; when it has left the queue (e.g.
            handled in another tab), the actions are gone, so the error is shown here (AC-31, E2). */}
        {job.status !== 'NEEDS_ACTION' && (reschedule.isError || cancel.isError) && (
          <p
            role="alert"
            className="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-900"
          >
            {reschedule.isError
              ? errorText(reschedule.error, 'Siirto epäonnistui.')
              : errorText(cancel.error, 'Peruutus epäonnistui.')}
          </p>
        )}
        {content}
      </div>
    )
  }

  return (
    <section
      aria-label="Sijaispaneeli"
      className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
    >
      <BackButton onClose={onClose} />
      {body}
    </section>
  )
}
