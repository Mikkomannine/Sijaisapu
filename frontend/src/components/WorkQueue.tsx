import { type JobSummary, useQueue } from '../api/hooks'
import { formatClock, formatShortDay } from '../format'
import { ACCESS_TYPE_LABELS, STATUS_COLORS, STATUS_LABELS } from '../labels'

// The card is a button, so its content uses spans only (phrasing content).
function QueueCard({ job, onOpen }: { job: JobSummary; onOpen: () => void }) {
  return (
    <li>
      <button
        type="button"
        onClick={onOpen}
        aria-label={`Avaa keikka ${job.customer_name} ${formatShortDay(job.date)} klo ${formatClock(job.start_time)}`}
        className="block w-full space-y-1 rounded-md border border-slate-200 p-3 text-left text-sm hover:border-slate-400 hover:bg-slate-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400"
      >
        <span className="flex items-start justify-between gap-2">
          <span className="font-semibold text-slate-900">{job.customer_name}</span>
          <span
            className={`shrink-0 rounded border-l-4 px-1.5 py-0.5 text-xs font-medium ${STATUS_COLORS[job.status]}`}
          >
            {STATUS_LABELS[job.status]}
          </span>
        </span>
        <span className="block text-slate-800">
          {formatShortDay(job.date)} klo {formatClock(job.start_time)}–{formatClock(job.end_time)}
        </span>
        <span className="block text-slate-600">
          {job.area}, {job.municipality} · {ACCESS_TYPE_LABELS[job.access_type]}
        </span>
        {job.assigned_cleaner_name && (
          <span className="block text-slate-600">Poissa: {job.assigned_cleaner_name}</span>
        )}
      </button>
    </li>
  )
}

// Jobs that need action, earliest first as the API returns them. A card opens the substitute
// panel of the job.
export function WorkQueue({ onOpenJob }: { onOpenJob: (jobId: number) => void }) {
  const queue = useQueue()

  let body
  if (queue.isError) {
    body = (
      <div role="alert" className="space-y-2">
        <p className="text-red-800">Työjonoa ei saatu haettua.</p>
        <button
          type="button"
          onClick={() => void queue.refetch()}
          disabled={queue.isFetching}
          className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
        >
          Yritä uudelleen
        </button>
      </div>
    )
  } else if (queue.isPending) {
    body = <p className="text-slate-600">Ladataan työjonoa…</p>
  } else if (queue.data.length === 0) {
    body = <p className="text-slate-600">Ei toimenpiteitä vaativia keikkoja.</p>
  } else {
    body = (
      <ul className="space-y-2">
        {queue.data.map((job) => (
          <QueueCard key={job.id} job={job} onOpen={() => onOpenJob(job.id)} />
        ))}
      </ul>
    )
  }

  return (
    <section className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
        Työjono
        {queue.data && (
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-sm font-medium text-slate-700">
            {queue.data.length}
          </span>
        )}
      </h2>
      {body}
    </section>
  )
}
