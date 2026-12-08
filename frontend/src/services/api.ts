/** Thin fetch wrapper. Types come from the generated OpenAPI contract (src/types/api.d.ts, `npm run gen:api`). */
import type { components } from '@/types/api'

export type ReadyResponse = components['schemas']['Ready']

/** RFC 9457 problem details as produced by the backend (app/core/errors.py). */
export interface Problem {
  type: string
  title: string
  status: number
  detail?: string
  code?: string
  requestId?: string | null
  errors?: { loc: (string | number)[]; msg: string; type: string }[]
}

export class ApiError extends Error {
  readonly problem: Problem

  constructor(problem: Problem) {
    super(problem.detail || problem.title)
    this.problem = problem
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    credentials: 'include', // HttpOnly session cookie (ADR-007); no token in JS storage
    ...init,
    headers: { Accept: 'application/json', ...(init.body ? { 'Content-Type': 'application/json' } : {}), ...init.headers },
  })
  const isJson = (res.headers.get('content-type') ?? '').includes('json')
  const body: unknown = isJson ? await res.json() : null
  if (!res.ok) {
    throw new ApiError(toProblem(body, res.status))
  }
  return body as T
}

export function toProblem(body: unknown, status: number): Problem {
  if (body && typeof body === 'object' && 'title' in body && 'status' in body) return body as Problem
  return { type: 'about:blank', title: `HTTP ${status}`, status }
}

export async function getReadiness(): Promise<ReadyResponse> {
  const res = await fetch('/api/v1/health/ready', { headers: { Accept: 'application/json' } })
  if (res.status === 200 || res.status === 503) return (await res.json()) as ReadyResponse
  throw new ApiError(toProblem(null, res.status))
}
