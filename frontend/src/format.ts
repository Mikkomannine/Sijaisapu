const demoDateFormat = new Intl.DateTimeFormat('fi-FI', {
  weekday: 'short',
  day: 'numeric',
  month: 'numeric',
  year: 'numeric',
})

const shortDayFormat = new Intl.DateTimeFormat('fi-FI', {
  weekday: 'short',
  day: 'numeric',
  month: 'numeric',
})

// Builds an ISO date ("2026-12-08") in local time so that a UTC offset cannot shift it
// to the previous day.
function localDate(isoDate: string): Date {
  const [year, month, day] = isoDate.split('-').map(Number)
  return new Date(year, month - 1, day)
}

// Formats an ISO date ("2026-12-08") as "ti 8.12.2026".
export function formatDemoDate(isoDate: string): string {
  return demoDateFormat.format(localDate(isoDate))
}

// Formats an ISO date ("2026-12-08") as "ti 8.12.".
export function formatShortDay(isoDate: string): string {
  return shortDayFormat.format(localDate(isoDate))
}

// Minutes from midnight of an API time ("09:30:00" → 570).
export function toMinutes(time: string): number {
  const [hours, minutes] = time.split(':').map(Number)
  return hours * 60 + minutes
}

// Formats an API time ("09:00:00") as "9.00".
export function formatClock(time: string): string {
  const minutes = toMinutes(time)
  return `${Math.floor(minutes / 60)}.${String(minutes % 60).padStart(2, '0')}`
}

function jobCount(count: number): string {
  return `${count} ${count === 1 ? 'keikka' : 'keikkaa'}`
}

// "1 keikka vaatii toimenpiteen", "4 keikkaa vaatii toimenpiteen".
export function formatJobCount(count: number): string {
  return `${jobCount(count)} vaatii toimenpiteen`
}

// "a", "a ja b", "a, b ja c".
function joinFinnish(items: string[]): string {
  if (items.length <= 1) return items.join('')
  return `${items.slice(0, -1).join(', ')} ja ${items[items.length - 1]}`
}

// Impact of an absence: "4 keikkaa: ti 8.12. ja ke 9.12." or "Ei keikkoja valitulla välillä.".
// The API returns the jobs sorted by date.
export function formatAffectedSummary(jobs: { date: string }[]): string {
  if (jobs.length === 0) return 'Ei keikkoja valitulla välillä.'
  const days = [...new Set(jobs.map((job) => job.date))].map(formatShortDay)
  return `${jobCount(jobs.length)}: ${joinFinnish(days)}`
}

// Points rounded for display (70.875 → "71"). Exact values stay in the API.
export function formatPoints(points: number): string {
  return String(Math.round(points))
}

const timestampFormat = new Intl.DateTimeFormat('fi-FI', {
  timeZone: 'Europe/Helsinki',
  day: 'numeric',
  month: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
  hourCycle: 'h23',
})

// Formats an API timestamp ("2026-12-02T05:42:10Z") as "2.12.2026 klo 7.42" in Helsinki time.
// Built from parts so that the result does not depend on the locale's separators.
export function formatTimestamp(iso: string): string {
  const parts: Record<string, string> = {}
  for (const part of timestampFormat.formatToParts(new Date(iso))) {
    parts[part.type] = part.value
  }
  return `${parts.day}.${parts.month}.${parts.year} klo ${Number(parts.hour)}.${parts.minute}`
}
