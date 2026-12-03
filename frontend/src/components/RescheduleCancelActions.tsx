import { useState } from 'react'
import { ApiError } from '../api/client'
import {
  type DateWindowOut,
  type JobSummary,
  type RescheduleOptionOut,
  useCancelJob,
  useRescheduleJob,
  useRescheduleOptions,
  useSingleFlight,
} from '../api/hooks'
import { formatClock, formatShortDay } from '../format'
import { ConfirmDialog } from './ConfirmDialog'

const PRIMARY_BUTTON_CLASS =
  'rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50'

const SECONDARY_BUTTON_CLASS =
  'rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50'

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError && error.detail ? error.detail : fallback
}

// An option is identified by its day, time and cleaner, as the reschedule request is.
function optionKey(option: Pick<RescheduleOptionOut, 'date' | 'start_time' | 'cleaner_id'>) {
  return `${option.date}|${option.start_time}|${option.cleaner_id}`
}

// "to 10.12.–ti 15.12."
function formatWindow(window: DateWindowOut): string {
  return `${formatShortDay(window.first_date)}–${formatShortDay(window.last_date)}`
}

function OptionCard({
  option,
  selected,
  onSelect,
}: {
  option: RescheduleOptionOut
  selected: boolean
  onSelect: () => void
}) {
  return (
    <article
      className={`space-y-2 rounded-md border p-3 text-sm ${
        selected ? 'border-slate-800 bg-slate-50 ring-1 ring-slate-800' : 'border-slate-200'
      }`}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="font-semibold text-slate-900">
          {formatShortDay(option.date)} klo {formatClock(option.start_time)}–
          {formatClock(option.end_time)} · {option.cleaner_name}
        </h4>
        {option.is_regular_cleaner && (
          <span className="rounded bg-green-100 px-1.5 py-0.5 text-xs font-medium text-green-900">
            Vakiosiivooja
          </span>
        )}
      </div>
      <p className="text-slate-600">{option.reason}</p>
      <button
        type="button"
        onClick={onSelect}
        aria-pressed={selected}
        className={`rounded-md px-3 py-1.5 text-sm font-medium focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400 ${
          selected
            ? 'bg-slate-800 text-white'
            : 'border border-slate-300 text-slate-800 hover:bg-slate-100'
        }`}
      >
        {selected ? 'Valittu' : 'Valitse'}
      </button>
    </article>
  )
}

// Reschedule options of the job: loading, error, the selectable options and the confirm
// button (AC-29, AC-31). Nothing is selected by default: the supervisor decides.
function RescheduleOptions({
  jobId,
  reschedule,
}: {
  jobId: number
  reschedule: ReturnType<typeof useRescheduleJob>
}) {
  const options = useRescheduleOptions(jobId, true)
  const rescheduleOnce = useSingleFlight()
  const [selectedKey, setSelectedKey] = useState<string | null>(null)

  if (options.isError) {
    return (
      <div role="alert" className="space-y-2 text-sm">
        <p className="text-red-800">{errorText(options.error, 'Siirtoaikoja ei saatu haettua.')}</p>
        <button
          type="button"
          onClick={() => void options.refetch()}
          disabled={options.isFetching}
          className={PRIMARY_BUTTON_CLASS}
        >
          Yritä uudelleen
        </button>
      </div>
    )
  }
  if (options.isPending) {
    return <p className="text-sm text-slate-600">Haetaan siirtoaikoja…</p>
  }

  const { window, options: list } = options.data
  // Derived from fresh data: when the selected option disappears in a refetch, so does the
  // selection (AC-31).
  const selected = list.find((option) => optionKey(option) === selectedKey) ?? null
  // Stays disabled after success until the refetch switches the panel to RESCHEDULED.
  const canConfirm = selected !== null && !reschedule.isPending && !reschedule.isSuccess

  function select(option: RescheduleOptionOut) {
    const key = optionKey(option)
    if (key === selectedKey) return
    setSelectedKey(key)
    reschedule.reset()
  }

  function confirm(option: RescheduleOptionOut) {
    rescheduleOnce((done) =>
      reschedule.mutate(
        { date: option.date, start_time: option.start_time, cleaner_id: option.cleaner_id },
        { onSettled: done },
      ),
    )
  }

  return (
    <div className="space-y-3 text-sm">
      {list.length === 0 ? (
        <p className="text-slate-700">
          {window
            ? `Siirtoaikoja ei löytynyt hakuvälillä ${formatWindow(window)}`
            : 'Siirtoaikoja ei löytynyt: vakiosiivooja ei palaa ennen asiakkaan seuraavaa käyntiä tai suunnittelujakson loppua.'}
        </p>
      ) : (
        <>
          <div className="space-y-2">
            {list.map((option) => (
              <OptionCard
                key={optionKey(option)}
                option={option}
                selected={option === selected}
                onSelect={() => select(option)}
              />
            ))}
          </div>
          <button
            type="button"
            onClick={() => selected && confirm(selected)}
            disabled={!canConfirm}
            className={PRIMARY_BUTTON_CLASS}
          >
            {reschedule.isPending ? 'Siirretään…' : 'Siirrä valittuun aikaan'}
          </button>
        </>
      )}
      {/* Shown even when the rejected option dropped out of the list. */}
      {reschedule.isError && (
        <p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-red-900">
          {errorText(reschedule.error, 'Siirto epäonnistui.')}
        </p>
      )}
    </div>
  )
}

// Rescheduling and cancelling of a job in the work queue (AC-28). Highlighted when no
// substitute is suitable (P1); otherwise shown as other options below the suggestions.
// Cancelling asks for confirmation in the app's own dialog (AC-30, P-020).
export function RescheduleCancelActions({
  job,
  highlighted,
  reschedule,
  cancel,
}: {
  job: JobSummary
  highlighted: boolean
  reschedule: ReturnType<typeof useRescheduleJob>
  cancel: ReturnType<typeof useCancelJob>
}) {
  const [open, setOpen] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const cancelOnce = useSingleFlight()

  function confirmCancel() {
    setConfirming(false)
    cancelOnce((done) => cancel.mutate(undefined, { onSettled: done }))
  }
  const buttonClass = highlighted ? PRIMARY_BUTTON_CLASS : SECONDARY_BUTTON_CLASS

  return (
    <div
      className={`space-y-3 text-sm ${
        highlighted ? 'rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-950' : ''
      }`}
    >
      {highlighted ? (
        <p className="font-medium">Siirrä siivous uuteen aikaan tai peru se.</p>
      ) : (
        <h3 className="font-semibold text-slate-900">Muut vaihtoehdot</h3>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setOpen((value) => !value)}
          aria-expanded={open}
          className={buttonClass}
        >
          Siirrä
        </button>
        <button
          type="button"
          onClick={() => {
            cancel.reset()
            setConfirming(true)
          }}
          // Stays disabled after success until the refetch switches the panel to CANCELLED.
          disabled={cancel.isPending || cancel.isSuccess}
          className={buttonClass}
        >
          {cancel.isPending ? 'Perutaan…' : 'Peru'}
        </button>
      </div>
      {cancel.isError && (
        <p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-red-900">
          {errorText(cancel.error, 'Peruutus epäonnistui.')}
        </p>
      )}
      {open && <RescheduleOptions jobId={job.id} reschedule={reschedule} />}
      <ConfirmDialog
        open={confirming}
        title="Peru siivous?"
        message={`${job.customer_name} ${formatShortDay(job.date)} klo ${formatClock(job.start_time)} perutaan yrityksen syystä. Asiakasta ei veloiteta.`}
        confirmLabel="Peru siivous"
        onConfirm={confirmCancel}
        onCancel={() => setConfirming(false)}
      />
    </div>
  )
}
