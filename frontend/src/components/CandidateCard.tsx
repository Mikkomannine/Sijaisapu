import type { CandidateOut } from '../api/hooks'
import { formatClock, formatPoints } from '../format'

// One suitable candidate: total points as a bar, estimated start, the reasons behind each
// factor and the markers for door confirmation and key. Nothing is selected by default:
// the supervisor decides (P-006).
export function CandidateCard({
  candidate,
  selected,
  onSelect,
}: {
  candidate: CandidateOut
  selected: boolean
  onSelect: () => void
}) {
  const width = Math.min(100, Math.max(0, candidate.total))
  return (
    <article
      className={`space-y-2 rounded-md border p-3 text-sm ${
        selected ? 'border-slate-800 bg-slate-50 ring-1 ring-slate-800' : 'border-slate-200'
      }`}
    >
      <div className="flex items-baseline justify-between gap-2">
        <h4 className="font-semibold text-slate-900">{candidate.name}</h4>
        <span className="font-medium text-slate-800">{formatPoints(candidate.total)} p</span>
      </div>
      <div
        className="h-2 overflow-hidden rounded-full bg-slate-100"
        role="meter"
        aria-label="Kokonaispisteet"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(candidate.total)}
      >
        <div className="h-full rounded-full bg-slate-700" style={{ width: `${width}%` }} />
      </div>
      <p className="text-slate-800">Alkaa klo {formatClock(candidate.start_time)}</p>
      <ul className="space-y-0.5 text-slate-600">
        {candidate.factors.map((factor) => (
          <li key={factor.key}>
            {factor.label} {formatPoints(factor.points)}/{formatPoints(factor.max_points)} ·{' '}
            {factor.reason}
          </li>
        ))}
      </ul>
      {(candidate.door_confirmation_required || !candidate.key_available) && (
        <div className="flex flex-wrap gap-2">
          {candidate.door_confirmation_required && (
            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-xs font-medium text-amber-900">
              Oven avauksen varmistus tarvitaan
            </span>
          )}
          {!candidate.key_available && (
            <span className="rounded bg-red-100 px-1.5 py-0.5 text-xs font-medium text-red-900">
              Avain ei saatavilla
            </span>
          )}
        </div>
      )}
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
