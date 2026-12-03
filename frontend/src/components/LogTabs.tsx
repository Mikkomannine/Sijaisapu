import { type ReactNode, useState } from 'react'
import { type AuditEventOut, type NotificationOut, useEvents, useNotifications } from '../api/hooks'
import { formatClock, formatShortDay, formatTimestamp } from '../format'
import { RECIPIENT_TYPE_LABELS } from '../labels'

type Tab = 'notifications' | 'events'

type LogQuery<T> = {
  data: T[] | undefined
  isPending: boolean
  isError: boolean
  isFetching: boolean
  refetch: () => unknown
}

// Loading, error and empty states shared by both logs, as in the work queue.
function LogBody<T>({
  query,
  loadingText,
  errorText,
  emptyText,
  renderRows,
}: {
  query: LogQuery<T>
  loadingText: string
  errorText: string
  emptyText: string
  renderRows: (rows: T[]) => ReactNode
}) {
  if (query.isError) {
    return (
      <div role="alert" className="space-y-2">
        <p className="text-red-800">{errorText}</p>
        <button
          type="button"
          onClick={() => void query.refetch()}
          disabled={query.isFetching}
          className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
        >
          Yritä uudelleen
        </button>
      </div>
    )
  }
  if (query.isPending || query.data === undefined) {
    return <p className="text-slate-600">{loadingText}</p>
  }
  if (query.data.length === 0) {
    return <p className="text-slate-600">{emptyText}</p>
  }
  return <ul className="divide-y divide-slate-100">{renderRows(query.data)}</ul>
}

function NotificationRow({ notification }: { notification: NotificationOut }) {
  const recipient = notification.recipient_name ?? `#${notification.recipient_id}`
  return (
    <li className="space-y-1 py-3 text-sm">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="text-slate-500">{formatTimestamp(notification.created_at)}</span>
        <span className="font-medium text-slate-900">
          {RECIPIENT_TYPE_LABELS[notification.recipient_type]}: {recipient}
        </span>
        <span className="text-slate-600">
          {notification.customer_name} · {formatShortDay(notification.job_date)} klo{' '}
          {formatClock(notification.job_start_time)}
        </span>
        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-xs font-medium text-slate-700">
          {notification.channel}
        </span>
      </div>
      <p className="whitespace-pre-line text-slate-800">{notification.message}</p>
    </li>
  )
}

function EventRow({ event }: { event: AuditEventOut }) {
  return (
    <li className="flex flex-wrap gap-x-3 gap-y-1 py-2 text-sm">
      <span className="text-slate-500">{formatTimestamp(event.occurred_at)}</span>
      <span className="font-medium text-slate-700">{event.actor}</span>
      <span className="text-slate-900">{event.description}</span>
    </li>
  )
}

// Message log and audit log as tabs below the day view. Both are newest first as the API
// returns them, and refresh with every query invalidation (AC-30).
export function LogTabs() {
  const [tab, setTab] = useState<Tab>('notifications')
  const notifications = useNotifications()
  const events = useEvents()

  const tabs: { id: Tab; label: string; count: number | undefined }[] = [
    { id: 'notifications', label: 'Viestiloki', count: notifications.data?.length },
    { id: 'events', label: 'Tapahtumaloki', count: events.data?.length },
  ]

  return (
    <section className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div role="tablist" aria-label="Lokit" className="flex gap-1 border-b border-slate-200">
        {tabs.map(({ id, label, count }) => {
          const selected = tab === id
          return (
            <button
              key={id}
              type="button"
              role="tab"
              id={`log-tab-${id}`}
              aria-selected={selected}
              aria-controls={`log-panel-${id}`}
              onClick={() => setTab(id)}
              className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400 ${
                selected
                  ? 'border-slate-800 text-slate-900'
                  : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
            >
              {label} ({count ?? '–'})
            </button>
          )
        })}
      </div>
      <div role="tabpanel" id={`log-panel-${tab}`} aria-labelledby={`log-tab-${tab}`}>
        {tab === 'notifications' ? (
          <LogBody
            query={notifications}
            loadingText="Ladataan viestilokia…"
            errorText="Viestilokia ei saatu haettua."
            emptyText="Ei lähetettyjä viestejä."
            renderRows={(rows) =>
              rows.map((row) => <NotificationRow key={row.id} notification={row} />)
            }
          />
        ) : (
          <LogBody
            query={events}
            loadingText="Ladataan tapahtumalokia…"
            errorText="Tapahtumalokia ei saatu haettua."
            emptyText="Ei tapahtumia."
            renderRows={(rows) => rows.map((row) => <EventRow key={row.id} event={row} />)}
          />
        )}
      </div>
    </section>
  )
}
