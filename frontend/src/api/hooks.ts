import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'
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

// Spec 004: substitute suggestions, assignment, messages and logs.

export type RecipientType = Schemas['RecipientType']
export type JobErrorCode = Schemas['JobErrorCode']
export type ScoreFactorOut = Schemas['ScoreFactorOut']
export type CandidateOut = Schemas['CandidateOut']
export type ExclusionOut = Schemas['ExclusionOut']
export type CandidatesResponse = Schemas['CandidatesResponse']
export type AssignRequest = Schemas['AssignRequest']
export type DoorQuestionRequest = Schemas['DoorQuestionRequest']
export type JobDetail = Schemas['JobDetail']
export type MessageDraftOut = Schemas['MessageDraftOut']
export type JobMessagesResponse = Schemas['JobMessagesResponse']
export type MessagesSentResponse = Schemas['MessagesSentResponse']
export type NotificationOut = Schemas['NotificationOut']
export type AuditEventOut = Schemas['AuditEventOut']

function jobPath(jobId: number, rest: string): string {
  return `/api/jobs/${jobId}/${rest}`
}

// Candidates and exclusions of a job. Always refetched when the panel opens (AC-25).
export function useCandidates(jobId: number) {
  return useQuery({
    queryKey: ['candidates', jobId],
    queryFn: () => getJson<CandidatesResponse>(jobPath(jobId, 'candidates')),
    refetchOnMount: 'always',
  })
}

// Confirms a substitute. Every query is refetched on success and on error too: a 409 means
// the data on screen is stale (AC-29).
export function useAssignSubstitute(jobId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (request: AssignRequest) =>
      postJson<JobDetail>(jobPath(jobId, 'assign'), request),
    onSettled: () => queryClient.invalidateQueries(),
  })
}

// Sends the door question (P2) to the customer through the demo channel.
export function useSendDoorQuestion(jobId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (request: DoorQuestionRequest) =>
      postJson<MessagesSentResponse>(jobPath(jobId, 'door-question'), request),
    onSuccess: () => queryClient.invalidateQueries(),
  })
}

// Message drafts of a reassigned job. Rule errors (409) are answers, so they are not retried.
export function useJobMessages(jobId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['job-messages', jobId],
    queryFn: () => getJson<JobMessagesResponse>(jobPath(jobId, 'messages')),
    enabled,
    retry: false,
  })
}

// Sends the drafts of a reassigned job.
export function useSendJobMessages(jobId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => postJson<MessagesSentResponse>(jobPath(jobId, 'messages')),
    onSuccess: () => queryClient.invalidateQueries(),
  })
}

// Sent messages, newest first.
export function useNotifications() {
  return useQuery({
    queryKey: ['notifications'],
    queryFn: () => getJson<NotificationOut[]>('/api/notifications'),
  })
}

// Audit events, newest first.
export function useEvents() {
  return useQuery({
    queryKey: ['events'],
    queryFn: () => getJson<AuditEventOut[]>('/api/events'),
  })
}

// Spec 005: rescheduling and cancelling a job that has no substitute.

export type DateWindowOut = Schemas['DateWindowOut']
export type RescheduleOptionOut = Schemas['RescheduleOptionOut']
export type RescheduleOptionsResponse = Schemas['RescheduleOptionsResponse']
export type RescheduleRequest = Schemas['RescheduleRequest']

// Reschedule options of a job, fetched when the list is opened and again every time it opens.
// Rule errors (404, 409) are answers, so they are not retried.
export function useRescheduleOptions(jobId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['reschedule-options', jobId],
    queryFn: () => getJson<RescheduleOptionsResponse>(jobPath(jobId, 'reschedule-options')),
    enabled,
    refetchOnMount: 'always',
    retry: false,
  })
}

// Moves the job to one of its options. Every query is refetched on success and on error too:
// a 409 means the data on screen is stale (AC-31).
export function useRescheduleJob(jobId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (request: RescheduleRequest) =>
      postJson<JobDetail>(jobPath(jobId, 'reschedule'), request),
    onSettled: () => queryClient.invalidateQueries(),
  })
}

// Cancels the job for the company's reason. Refetches like useRescheduleJob.
export function useCancelJob(jobId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => postJson<JobDetail>(jobPath(jobId, 'cancel')),
    onSettled: () => queryClient.invalidateQueries(),
  })
}

// Runs one request at a time. TanStack Query reports `isPending` only after its notify tick,
// so a fast double click could send a second request before the button is disabled (E4, P-029).
// The ref blocks it at once; `done` releases the lock when the request settles.
export function useSingleFlight() {
  const inFlight = useRef(false)
  return (start: (done: () => void) => void) => {
    if (inFlight.current) return
    inFlight.current = true
    start(() => {
      inFlight.current = false
    })
  }
}
