import { useQuery } from '@tanstack/react-query'
import { getJson } from './client'
import type { components } from './schema'

export type HealthResponse = components['schemas']['HealthResponse']
export type MetaResponse = components['schemas']['MetaResponse']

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
