const demoDateFormat = new Intl.DateTimeFormat('fi-FI', {
  weekday: 'short',
  day: 'numeric',
  month: 'numeric',
  year: 'numeric',
})

// Formats an ISO date ("2026-12-08") as "ti 8.12.2026". The date is built in
// local time so that a UTC offset cannot shift it to the previous day.
export function formatDemoDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  return demoDateFormat.format(new Date(year, month - 1, day))
}
