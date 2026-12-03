import { ApiError } from '../api/client'
import { type CandidatesResponse, type ExclusionOut, type JobSummary, useCandidates } from '../api/hooks'
import { formatClock, formatShortDay } from '../format'
import { ACCESS_TYPE_LABELS, STATUS_COLORS, STATUS_LABELS } from '../labels'
import { CandidateCard } from './CandidateCard'

// Candidates shown before "Näytä kaikki sopivat (n)" (AC-25).
const TOP_COUNT = 3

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
      {job.status === 'NEEDS_ACTION' && job.assigned_cleaner_name && (
        <p className="text-slate-600">Poissa: {job.assigned_cleaner_name}</p>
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

// Suggestions of a job that needs action: the three best, the rest of the suitable ones and
// the excluded with their reasons. With no suitable candidate the excluded are open (AC-26).
function Suggestions({ data }: { data: CandidatesResponse }) {
  const { candidates, excluded } = data
  const top = candidates.slice(0, TOP_COUNT)
  const rest = candidates.slice(TOP_COUNT)
  const noneSuitable = candidates.length === 0

  return (
    <div className="space-y-3">
      {noneSuitable ? (
        <p className="font-medium text-red-800">Sopivaa sijaista ei löytynyt.</p>
      ) : (
        <div className="space-y-2">
          {top.map((candidate) => (
            <CandidateCard key={candidate.cleaner_id} candidate={candidate} />
          ))}
        </div>
      )}
      {rest.length > 0 && (
        <details>
          <summary className={SUMMARY_CLASS}>
            Näytä kaikki sopivat ({candidates.length})
          </summary>
          <div className="mt-2 space-y-2">
            {rest.map((candidate) => (
              <CandidateCard key={candidate.cleaner_id} candidate={candidate} />
            ))}
          </div>
        </details>
      )}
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

  let body
  if (candidates.isError) {
    const error = candidates.error
    body = (
      <div role="alert" className="space-y-2">
        <p className="text-red-800">
          {error instanceof ApiError && error.detail
            ? error.detail
            : 'Ehdotuksia ei saatu haettua.'}
        </p>
        <button
          type="button"
          onClick={() => void candidates.refetch()}
          disabled={candidates.isFetching}
          className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
        >
          Yritä uudelleen
        </button>
      </div>
    )
  } else if (candidates.isPending) {
    body = <p className="text-slate-600">Haetaan ehdotuksia…</p>
  } else {
    const { job } = candidates.data
    body = (
      <div className="space-y-4">
        <JobHeader job={job} />
        {/* Other statuses, e.g. after a reset: the back button at the top leads out. */}
        {job.status === 'NEEDS_ACTION' ? (
          <Suggestions data={candidates.data} />
        ) : (
          <p className="text-slate-700">Keikka ei ole työjonossa.</p>
        )}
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
