import type { CSSProperties } from 'react'
import type { DayCleaner, JobSummary } from '../api/hooks'
import { formatClock, toMinutes } from '../format'
import { ACCESS_TYPE_LABELS, STATUS_COLORS, STATUS_LABELS } from '../labels'

const SLOT_MIN = 5
const NAME_COLUMN = '12rem'

type TimeRange = { start: number; end: number }

// From the earliest workday start or job start, rounded down to the hour, to the latest
// workday end or job end, rounded up. 8-17 with the demo data.
function timeRange(cleaners: DayCleaner[]): TimeRange {
  const starts: number[] = []
  const ends: number[] = []
  for (const cleaner of cleaners) {
    starts.push(toMinutes(cleaner.workday_start))
    ends.push(toMinutes(cleaner.workday_end))
    for (const job of cleaner.jobs) {
      starts.push(toMinutes(job.start_time))
      ends.push(toMinutes(job.end_time))
    }
  }
  if (starts.length === 0) return { start: 8 * 60, end: 17 * 60 }
  return {
    start: Math.floor(Math.min(...starts) / 60) * 60,
    end: Math.ceil(Math.max(...ends) / 60) * 60,
  }
}

function jobTitle(job: JobSummary): string {
  return [
    job.customer_name,
    `${formatClock(job.start_time)}–${formatClock(job.end_time)}`,
    `${job.area}, ${job.municipality}`,
    ACCESS_TYPE_LABELS[job.access_type],
    STATUS_LABELS[job.status],
  ].join('\n')
}

// Faint line at every full hour; absent rows also get light red stripes, paler than the
// red job blocks so that the blocks stand out.
function rowBackground(hours: number, absent: boolean): CSSProperties {
  const hourLines = 'linear-gradient(to right, rgb(226 232 240) 1px, transparent 1px)'
  const stripes =
    'repeating-linear-gradient(135deg, rgb(254 242 242) 0 6px, rgb(255 255 255) 6px 12px)'
  return {
    backgroundImage: absent ? `${hourLines}, ${stripes}` : hourLines,
    backgroundSize: absent ? `calc(100% / ${hours}) 100%, auto` : `calc(100% / ${hours}) 100%`,
  }
}

type TimelineProps = { cleaners: DayCleaner[] }

// One row per cleaner on a CSS grid with a column for every five minutes. Every row uses the
// same column template, so the rows line up.
export function Timeline({ cleaners }: TimelineProps) {
  const range = timeRange(cleaners)
  const slots = (range.end - range.start) / SLOT_MIN
  const hours = (range.end - range.start) / 60
  const gridStyle: CSSProperties = {
    gridTemplateColumns: `${NAME_COLUMN} repeat(${slots}, minmax(0, 1fr))`,
  }
  const hourLabels = Array.from({ length: hours + 1 }, (_, i) => range.start / 60 + i)

  return (
    <div className="overflow-x-auto">
      <div className="min-w-[56rem]">
        <div className="grid" style={gridStyle} aria-hidden="true">
          <div className="relative col-start-2 -col-end-1 h-6 text-xs text-slate-500">
            {hourLabels.map((hour, i) => (
              <span
                key={hour}
                className="absolute top-0"
                style={{
                  left: `${(i / hours) * 100}%`,
                  transform: i === 0 ? undefined : i === hours ? 'translateX(-100%)' : 'translateX(-50%)',
                }}
              >
                {hour}
              </span>
            ))}
          </div>
        </div>

        <ul className="divide-y divide-slate-100 border-y border-slate-100">
          {cleaners.map((cleaner) => (
            <li key={cleaner.id} className="grid min-h-14" style={gridStyle}>
              <div className="col-start-1 row-start-1 flex items-center gap-2 pr-3 text-sm">
                <span className="truncate font-medium text-slate-800">{cleaner.name}</span>
                {cleaner.absent && (
                  <span className="rounded bg-red-100 px-1.5 py-0.5 text-xs font-semibold text-red-800">
                    Poissa
                  </span>
                )}
              </div>
              <div
                className="col-start-2 -col-end-1 row-start-1"
                style={rowBackground(hours, cleaner.absent)}
              />
              {cleaner.jobs.map((job) => {
                const offset = Math.floor((toMinutes(job.start_time) - range.start) / SLOT_MIN)
                const span = Math.max(1, Math.floor(job.duration_min / SLOT_MIN))
                return (
                  <div
                    key={job.id}
                    title={jobTitle(job)}
                    className={`row-start-1 my-1.5 overflow-hidden rounded border-l-4 px-1.5 py-0.5 text-xs leading-tight ${STATUS_COLORS[job.status]}`}
                    style={{ gridColumn: `${2 + offset} / span ${span}` }}
                  >
                    {/* A cancelled job is struck through as well as greyed (spec 005 AC-32). */}
                    <div
                      className={`truncate font-semibold ${
                        job.status === 'CANCELLED_COMPANY' ? 'line-through' : ''
                      }`}
                    >
                      {job.customer_name} · {job.area}
                    </div>
                    <div className="truncate">
                      {formatClock(job.start_time)}–{formatClock(job.end_time)}
                    </div>
                  </div>
                )
              })}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
