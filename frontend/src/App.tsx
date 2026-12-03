import { useState } from 'react'
import { ApiError } from './api/client'
import { useHealth, useMeta } from './api/hooks'
import { DayView } from './components/DayView'
import { LogTabs } from './components/LogTabs'
import { ResetDemoButton } from './components/ResetDemoButton'
import { SubstitutePanel } from './components/SubstitutePanel'
import { WorkQueue } from './components/WorkQueue'
import { formatDemoDate } from './format'

function DemoDateBanner() {
  const meta = useMeta()
  const label = meta.data ? formatDemoDate(meta.data.demo_date) : '–'
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-md bg-amber-100 px-4 py-2">
      <span className="text-sm font-medium text-amber-900">Demopäivä: {label}</span>
      <ResetDemoButton />
    </div>
  )
}

function StatusDot({ className }: { className: string }) {
  return <span aria-hidden="true" className={`inline-block h-3 w-3 rounded-full ${className}`} />
}

function ServerStatusCard() {
  const health = useHealth()

  let content
  if (health.isPending) {
    content = (
      <p className="text-slate-700">
        Yhdistetään palvelimeen… Ensimmäinen lataus voi kestää noin minuutin.
      </p>
    )
  } else if (health.isError) {
    if (health.error instanceof ApiError && health.error.status === 503) {
      content = (
        <p className="flex items-center gap-2 text-orange-800">
          <StatusDot className="bg-orange-500" />
          Palvelin toimii, mutta tietokanta ei vastaa.
        </p>
      )
    } else {
      content = (
        <div className="flex flex-wrap items-center gap-3">
          <p className="flex items-center gap-2 text-red-800">
            <StatusDot className="bg-red-600" />
            Palvelimeen ei saada yhteyttä.
          </p>
          <button
            type="button"
            onClick={() => void health.refetch()}
            disabled={health.isFetching}
            className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
          >
            Yritä uudelleen
          </button>
        </div>
      )
    }
  } else {
    content = (
      <p className="flex items-center gap-2 text-green-800">
        <StatusDot className="bg-green-600" />
        Palvelin toimii · Tietokanta OK
      </p>
    )
  }

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-2 text-sm font-semibold text-slate-500">Palvelimen tila</h2>
      {content}
    </section>
  )
}

function App() {
  // null shows the demo date; the day view's buttons then set the previous or next workday.
  const [selectedDate, setSelectedDate] = useState<string | null>(null)
  // Job whose substitute panel replaces the work queue; null shows the queue.
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null)

  return (
    <main className="mx-auto max-w-7xl space-y-4 p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Sijaisapu</h1>
      <DemoDateBanner />
      {/* Wide screens: day view and queue side by side; the queue keeps a fixed width so that
          the timeline gets as much room as possible, and widens for the substitute panel.
          Narrow screens: queue or panel below. */}
      <div
        className={`grid items-start gap-4 ${
          selectedJobId === null
            ? 'lg:grid-cols-[minmax(0,1fr)_20rem]'
            : 'lg:grid-cols-[minmax(0,1fr)_28rem]'
        }`}
      >
        <DayView date={selectedDate} onDateChange={setSelectedDate} />
        {selectedJobId === null ? (
          <WorkQueue onOpenJob={setSelectedJobId} />
        ) : (
          // The key clears the panel's state when another job is opened.
          <SubstitutePanel
            key={selectedJobId}
            jobId={selectedJobId}
            onClose={() => setSelectedJobId(null)}
          />
        )}
      </div>
      <LogTabs />
      <ServerStatusCard />
    </main>
  )
}

export default App
