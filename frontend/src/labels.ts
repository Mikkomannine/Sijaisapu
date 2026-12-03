import type { AccessType, JobStatus, RecipientType } from './api/hooks'

// "Vaatii toimenpiteen" and "Sijainen vahvistettu" come from the plan; the rest are defaults.
export const STATUS_LABELS: Record<JobStatus, string> = {
  SCHEDULED: 'Suunniteltu',
  NEEDS_ACTION: 'Vaatii toimenpiteen',
  REASSIGNED: 'Sijainen vahvistettu',
  RESCHEDULED: 'Siirretty',
  CANCELLED_COMPANY: 'Peruttu',
  DONE: 'Tehty',
}

// Full class names so that Tailwind finds them in the source.
export const STATUS_COLORS: Record<JobStatus, string> = {
  SCHEDULED: 'border-blue-400 bg-blue-100 text-blue-950',
  NEEDS_ACTION: 'border-red-500 bg-red-100 text-red-950',
  REASSIGNED: 'border-green-500 bg-green-100 text-green-950',
  RESCHEDULED: 'border-violet-400 bg-violet-100 text-violet-950',
  CANCELLED_COMPANY: 'border-slate-400 bg-slate-200 text-slate-700',
  DONE: 'border-slate-200 bg-slate-100 text-slate-500',
}

// Statuses of upcoming jobs, shown in the colour legend (DONE is left out).
export const LEGEND_STATUSES: JobStatus[] = [
  'SCHEDULED',
  'NEEDS_ACTION',
  'REASSIGNED',
  'RESCHEDULED',
  'CANCELLED_COMPANY',
]

export const ACCESS_TYPE_LABELS: Record<AccessType, string> = {
  CUSTOMER_OPENS: 'Asiakas avaa',
  KEY_OFFICE: 'Avain toimistolla',
  KEY_WITH_CLEANER: 'Avain siivoojalla',
  KEYBOX: 'Avainboksi',
}

export const RECIPIENT_TYPE_LABELS: Record<RecipientType, string> = {
  CUSTOMER: 'Asiakas',
  CLEANER: 'Siivooja',
}
