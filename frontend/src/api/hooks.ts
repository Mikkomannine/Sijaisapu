import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getJson, postJson } from './client'
import type { components } from './schema'

type Schemas = components['schemas']

export type HealthResponse = Schemas['HealthResponse']
export type MetaResponse = Schemas['MetaResponse']
export type DemoResetResponse = Schemas['DemoResetResponse']
export type JobStatus = Schemas['JobStatus']
export type AccessType = Schemas['AccessType']
export type JobSummary = Schemas['JobSummary']
export type DayCleaner = Schemas['DayCleaner']
export type DayResponse = Schemas['DayResponse']
export type AbsenceRequest = Schemas['AbsenceRequest']
export type AbsenceImpactResponse = Schemas['AbsenceImpactResponse']
export type AbsenceCreatedResponse = Schemas['AbsenceCreatedResponse']

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: () => getJson<HealthResponse>('/api/health'),
  })
}

export function useMeta() {
  return useQuery({
    queryKey: ['meta'],
    queryFn: () => getJson<MetaResponse>('/api/meta'),
  })
}

// Restores the demo data. On success every query is refetched, so all visible data is fresh.
export function useResetDemo() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => postJson<DemoResetResponse>('/api/demo/reset'),
    onSuccess: () => queryClient.invalidateQueries(),
  })
}

// Day view of an ISO date, or of the demo date when `date` is null. The previous day stays
// on screen while the next one loads, so the timeline does not flash empty.
export function useDay(date: string | null) {
  return useQuery({
    queryKey: ['day', date],
    queryFn: () =>
      getJson<DayResponse>(date ? `/api/day?date=${encodeURIComponent(date)}` : '/api/day'),
    placeholderData: keepPreviousData,
  })
}

export function useQueue() {
  return useQuery({
    queryKey: ['queue'],
    queryFn: () => getJson<JobSummary[]>('/api/queue'),
  })
}

// Impact of an absence before recording it. A query, not a mutation: the preview writes
// nothing. Rule errors (4xx) are answers, so they are not retried.
export function useAbsencePreview(request: AbsenceRequest | null) {
  return useQuery({
    queryKey: ['absence-preview', request],
    queryFn: () => postJson<AbsenceImpactResponse>('/api/absences/preview', request),
    enabled: request !== null,
    retry: false,
  })
}

// Records an absence. On success every query is refetched: day view, queue and previews (AC-21).
export function useRecordAbsence() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (request: AbsenceRequest) =>
      postJson<AbsenceCreatedResponse>('/api/absences', request),
    onSuccess: () => queryClient.invalidateQueries(),
  })
}
