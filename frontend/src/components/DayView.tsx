import { useEffect, useState } from 'react'
import { type AbsenceCreatedResponse, useDay, useMeta, useQueue } from '../api/hooks'
import { formatDemoDate, formatJobCount } from '../format'
import { LEGEND_STATUSES, STATUS_COLORS, STATUS_LABELS } from '../labels'
import { AbsenceDialog } from './AbsenceDialog'
import { Timeline } from './Timeline'

const SUCCESS_MESSAGE_MS = 5000

const navButton =
  'rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40'

function QueueCounter() {
  const queue = useQueue()
  if (!queue.data) return null
  const count = queue.data.length
  const tone = count === 0 ? 'bg-slate-100 text-slate-600' : 'bg-red-100 text-red-800'
  return (
    <span className={`rounded-full px-3 py-1 text-sm font-medium ${tone}`}>
      {formatJobCount(count)}
    </span>
  )
}

function Legend() {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600" aria-label="Värien selitys">
      {LEGEND_STATUSES.map((status) => (
        <li key={status} className="flex items-center gap-1.5">
          <span aria-hidden="true" className={`inline-block h-3 w-4 rounded-sm border-l-4 ${STATUS_COLORS[status]}`} />
          {STATUS_LABELS[status]}
        </li>
      ))}
    </ul>
  )
}

function recordedMessage(result: AbsenceCreatedResponse): string {
  const count = result.affected_count
  if (count === 0) return 'Poissaolo kirjattu. Keikkoja ei siirtynyt työjonoon.'
  return `Poissaolo kirjattu. ${count} ${count === 1 ? 'keikka' : 'keikkaa'} siirtyi työjonoon.`
}

type DayViewProps = {
  // ISO date, or null for the demo date.
  date: string | null
  onDateChange: (date: string) => void
}

// Day view: day navigation, queue counter, timeline of all active cleaners and colour legend.
export function DayView({ date, onDateChange }: DayViewProps) {
  const day = useDay(date)
  const meta = useMeta()
  const [dialogOpen, setDialogOpen] = useState(false)
  // Success message of the last recorded absence while it is shown, otherwise null.
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (notice === null) return
    const timer = window.setTimeout(() => setNotice(null), SUCCESS_MESSAGE_MS)
    return () => window.clearTimeout(timer)
  }, [notice])
  const previous = day.data?.previous_date ?? null
  const next = day.data?.next_date ?? null

  let body
  if (day.isError) {
    // A failed fetch never shows an empty timeline (E6).
    body = (
      <div role="alert" className="flex flex-wrap items-center gap-3 py-6">
        <p className="text-red-800">Päivän keikkoja ei saatu haettua.</p>
        <button
          type="button"
          onClick={() => void day.refetch()}
          disabled={day.isFetching}
          className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
        >
          Yritä uudelleen
        </button>
      </div>
    )
  } else if (day.isPending) {
    body = <p className="py-6 text-slate-600">Ladataan päivän keikkoja…</p>
  } else {
    body = (
      <div className={day.isPlaceholderData ? 'opacity-60' : undefined}>
        <Timeline cleaners={day.data.cleaners} />
      </div>
    )
  }

  return (
    <section className="space-y-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            type="button"
            className={navButton}
            disabled={previous === null}
            onClick={() => previous && onDateChange(previous)}
          >
            ‹ Edellinen
          </button>
          <h2 className="min-w-36 text-center text-lg font-semibold text-slate-900">
            {day.data ? formatDemoDate(day.data.date) : '–'}
          </h2>
          <button
            type="button"
            className={navButton}
            disabled={next === null}
            onClick={() => next && onDateChange(next)}
          >
            Seuraava ›
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <QueueCounter />
          <button
            type="button"
            onClick={() => {
              setNotice(null)
              setDialogOpen(true)
            }}
            disabled={!day.data || !meta.data}
            className="rounded-md bg-red-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-600 disabled:opacity-50"
          >
            Ilmoita poissaolo
          </button>
        </div>
      </div>
      {notice !== null && (
        <p role="status" className="rounded-md bg-green-50 px-3 py-2 text-sm text-green-800">
          {notice}
        </p>
      )}
      {body}
      <Legend />
      {dialogOpen && day.data && meta.data && (
        <AbsenceDialog
          cleaners={day.data.cleaners}
          demoDate={meta.data.demo_date}
          onCancel={() => setDialogOpen(false)}
          onRecorded={(result) => {
            setDialogOpen(false)
            setNotice(recordedMessage(result))
          }}
        />
      )}
    </section>
  )
}
