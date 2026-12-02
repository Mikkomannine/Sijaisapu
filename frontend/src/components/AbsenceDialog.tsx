import { useState } from 'react'
import { ApiError } from '../api/client'
import {
  type AbsenceCreatedResponse,
  type AbsenceRequest,
  type DayCleaner,
  useAbsencePreview,
  useRecordAbsence,
} from '../api/hooks'
import { formatAffectedSummary, formatClock, formatShortDay } from '../format'
import { Modal } from './Modal'

const inputClass =
  'mt-1 block w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm text-slate-900'

// The server's Finnish message when it gave one, otherwise the fallback.
function errorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError && error.detail ? error.detail : fallback
}

type AbsenceDialogProps = {
  // Active cleaners, from the day view response.
  cleaners: DayCleaner[]
  // ISO demo date: the default and earliest start date.
  demoDate: string
  onCancel: () => void
  onRecorded: (result: AbsenceCreatedResponse) => void
}

// "Ilmoita poissaolo": cleaner and dates only, never a reason (P-009). The impact is previewed
// with the same checks as recording, and recording is possible only after a successful preview.
// Rendered only while open, so the form starts empty every time.
export function AbsenceDialog({ cleaners, demoDate, onCancel, onRecorded }: AbsenceDialogProps) {
  const [cleanerId, setCleanerId] = useState('')
  const [startDate, setStartDate] = useState(demoDate)
  const [endDate, setEndDate] = useState(demoDate)
  const record = useRecordAbsence()

  const request: AbsenceRequest | null =
    cleanerId && startDate && endDate
      ? { cleaner_id: Number(cleanerId), start_date: startDate, end_date: endDate }
      : null
  const preview = useAbsencePreview(request)

  function changeStart(value: string) {
    setStartDate(value)
    // ISO dates compare as strings.
    if (value && endDate && endDate < value) setEndDate(value)
  }

  // Once the request is sent it will be saved, so cancelling is not offered while it runs (AC-21).
  function cancel() {
    if (!record.isPending) onCancel()
  }

  function submit() {
    if (!request) return
    record.mutate(request, { onSuccess: onRecorded })
  }

  let impact
  if (!request) {
    impact = <p className="text-slate-600">Valitse siivooja ja päivät.</p>
  } else if (preview.isError) {
    impact = (
      <p role="alert" className="text-red-800">
        {errorMessage(preview.error, 'Vaikutusta ei saatu laskettua.')}
      </p>
    )
  } else if (preview.isPending) {
    impact = <p className="text-slate-600">Lasketaan vaikutusta…</p>
  } else {
    impact = (
      <div className="space-y-2">
        <p className="font-medium text-slate-900">
          {formatAffectedSummary(preview.data.affected_jobs)}
        </p>
        {preview.data.affected_jobs.length > 0 && (
          <ul className="space-y-1 text-sm text-slate-700">
            {preview.data.affected_jobs.map((job) => (
              <li key={job.id}>
                {formatShortDay(job.date)} {formatClock(job.start_time)}–{formatClock(job.end_time)}{' '}
                · {job.customer_name} · {job.area}, {job.municipality}
              </li>
            ))}
          </ul>
        )}
      </div>
    )
  }

  const canRecord = request !== null && preview.isSuccess && !record.isPending

  return (
    <Modal open labelledBy="absence-dialog-title" onCancel={cancel} widthClass="max-w-lg">
      <form
        className="space-y-4 p-6"
        onSubmit={(event) => {
          event.preventDefault()
          if (canRecord) submit()
        }}
      >
        <h2 id="absence-dialog-title" className="text-lg font-semibold text-slate-900">
          Ilmoita poissaolo
        </h2>

        <label className="block text-sm font-medium text-slate-700">
          Siivooja
          <select
            className={inputClass}
            value={cleanerId}
            onChange={(event) => setCleanerId(event.target.value)}
          >
            <option value="">Valitse siivooja</option>
            {cleaners.map((cleaner) => (
              <option key={cleaner.id} value={cleaner.id}>
                {cleaner.name}
              </option>
            ))}
          </select>
        </label>

        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm font-medium text-slate-700">
            Alkupäivä
            <input
              type="date"
              className={inputClass}
              value={startDate}
              min={demoDate}
              onChange={(event) => changeStart(event.target.value)}
            />
          </label>
          <label className="block text-sm font-medium text-slate-700">
            Loppupäivä
            <input
              type="date"
              className={inputClass}
              value={endDate}
              min={startDate || demoDate}
              onChange={(event) => setEndDate(event.target.value)}
            />
          </label>
        </div>

        <div className="rounded-md bg-slate-50 p-3 text-sm">{impact}</div>

        {record.isError && (
          <p role="alert" className="text-sm text-red-800">
            {errorMessage(record.error, 'Poissaolon kirjaus epäonnistui.')}
          </p>
        )}

        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={cancel}
            disabled={record.isPending}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Peruuta
          </button>
          <button
            type="submit"
            disabled={!canRecord}
            className="rounded-md bg-red-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-600 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {record.isPending ? 'Kirjataan…' : 'Kirjaa poissaolo'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
