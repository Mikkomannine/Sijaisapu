import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getJson, postJson } from './client'
import type { components } from './schema'

export type HealthResponse = components['schemas']['HealthResponse']
export type MetaResponse = components['schemas']['MetaResponse']
export type DemoResetResponse = components['schemas']['DemoResetResponse']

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
