/** Thin fetch wrapper. Types come from the generated OpenAPI contract (src/types/api.d.ts, `npm run gen:api`). */
import type { components } from '@/types/api'

type S = components['schemas']
export type ReadyResponse = S['Ready']
export type Me = S['MeOut']
export type Membership = S['MembershipOut']
export type ProductOut = S['ProductOut']
export type ProductPage = S['ProductPage']
export type ProductCreate = S['ProductCreate']
export type ProductUpdate = S['ProductUpdate']
export type MaterialIn = S['MaterialIn']
export type TranslationIn = S['TranslationIn']
export type Readiness = S['Readiness']
export type DashboardSummary = S['DashboardSummary']
export type Language = 'en' | 'sq'
export type PublicationJob = S['PublicationJobOut']
export type PublicationState = S['PublicationState']
export type LifecycleEvent = S['LifecycleEventOut']
export type LifecycleEventIn = S['LifecycleEventIn']
export type PublicPassport = S['PublicPassport']
export type Verification = S['VerificationOut']
export type Evidence = S['EvidenceOut']
export type EvidenceIn = S['EvidenceIn']
export type PassportListItem = S['PassportListItem']
export type EvidenceOverviewItem = S['EvidenceOverviewItem']
export type AuditPage = S['AuditPage']
export type OrganizationOut = S['OrganizationOut']

/** RFC 9457 problem details as produced by the backend (app/core/errors.py). */
export interface Problem {
  type: string
  title: string
  status: number
  detail?: string
  code?: string
  requestId?: string | null
  errors?: { loc: (string | number)[]; msg: string; type: string }[]
  currentRevision?: number
}

export class ApiError extends Error {
  readonly problem: Problem

  constructor(problem: Problem) {
    super(problem.detail || problem.title)
    this.problem = problem
  }
}

let organizationId: string | null = null
let onUnauthorized: (() => void) | null = null

/** Only needed when the user belongs to several organisations (ADR-007); the backend picks the single one otherwise. */
export function setOrganization(id: string | null): void {
  organizationId = id
}

/** Called when an authenticated request gets 401 (session expired), so the app can return to sign-in. */
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  onUnauthorized = fn
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    credentials: 'include', // HttpOnly session cookie (ADR-007); no token in JS storage
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      ...(organizationId ? { 'X-Organization-Id': organizationId } : {}),
      ...init.headers,
    },
  })
  const isJson = (res.headers.get('content-type') ?? '').includes('json')
  const body: unknown = isJson ? await res.json() : null
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith('/auth/')) onUnauthorized?.()
    throw new ApiError(toProblem(body, res.status))
  }
  return body as T
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  ...(body === undefined ? {} : { body: JSON.stringify(body) }),
})

export interface ProductQuery {
  page?: number
  pageSize?: number
  q?: string
  status?: 'DRAFT' | 'ARCHIVED' | ''
}

export const api = {
  me: () => apiFetch<Me>('/auth/me'),
  login: (email: string, password: string) => apiFetch<Me>('/auth/login', json('POST', { email, password })),
  logout: () => apiFetch<null>('/auth/logout', json('POST')),
  dashboard: () => apiFetch<DashboardSummary>('/dashboard/summary'),
  listProducts: (q: ProductQuery) => {
    const params = new URLSearchParams()
    for (const [k, v] of Object.entries(q)) if (v !== undefined && v !== '') params.set(k, String(v))
    return apiFetch<ProductPage>(`/products?${params}`)
  },
  getProduct: (id: string) => apiFetch<ProductOut>(`/products/${encodeURIComponent(id)}`),
  readiness: (id: string) => apiFetch<Readiness>(`/products/${encodeURIComponent(id)}/readiness`),
  createProduct: (body: ProductCreate) => apiFetch<ProductOut>('/products', json('POST', body)),
  updateProduct: (id: string, body: ProductUpdate) =>
    apiFetch<ProductOut>(`/products/${encodeURIComponent(id)}`, json('PATCH', body)),
  putMaterials: (id: string, expectedRevision: number, materials: MaterialIn[]) =>
    apiFetch<ProductOut>(`/products/${encodeURIComponent(id)}/materials`, json('PUT', { expectedRevision, materials })),
  putTranslation: (id: string, lang: Language, expectedRevision: number, t: TranslationIn) =>
    apiFetch<ProductOut>(`/products/${encodeURIComponent(id)}/translations/${lang}`, json('PUT', { ...t, expectedRevision })),
  archiveProduct: (id: string) => apiFetch<null>(`/products/${encodeURIComponent(id)}`, json('DELETE')),
  // workspace (sidebar pages)
  passports: (status?: 'ACTIVE' | 'REVOKED') => apiFetch<PassportListItem[]>(`/passports${status ? `?status=${status}` : ''}`),
  evidenceOverview: () => apiFetch<EvidenceOverviewItem[]>('/evidence'),
  auditLog: (page: number, pageSize = 25) => apiFetch<AuditPage>(`/audit-log?page=${page}&pageSize=${pageSize}`),
  organization: () => apiFetch<OrganizationOut>('/organization'),
  // publication (Phase 3)
  publication: (id: string) => apiFetch<PublicationState>(`/products/${encodeURIComponent(id)}/publication`),
  publish: (id: string, expectedRevision: number) =>
    apiFetch<PublicationJob>(`/products/${encodeURIComponent(id)}/publish`, json('POST', { expectedRevision })),
  reconcile: (jobId: string) => apiFetch<PublicationJob>(`/publication-jobs/${encodeURIComponent(jobId)}/reconcile`, json('POST')),
  events: (id: string) => apiFetch<LifecycleEvent[]>(`/products/${encodeURIComponent(id)}/lifecycle-events`),
  addEvent: (id: string, body: LifecycleEventIn) =>
    apiFetch<LifecycleEvent>(`/products/${encodeURIComponent(id)}/lifecycle-events`, json('POST', body)),
  revoke: (id: string, reason: string) =>
    apiFetch<PublicationJob>(`/products/${encodeURIComponent(id)}/revoke`, json('POST', { reason })),
  evidence: (id: string) => apiFetch<Evidence[]>(`/products/${encodeURIComponent(id)}/evidence`),
  addEvidence: (id: string, body: EvidenceIn) =>
    apiFetch<Evidence>(`/products/${encodeURIComponent(id)}/evidence`, json('POST', body)),
  deleteEvidence: (id: string, evidenceId: string, expectedRevision: number) =>
    apiFetch<null>(
      `/products/${encodeURIComponent(id)}/evidence/${encodeURIComponent(evidenceId)}?expectedRevision=${expectedRevision}`,
      json('DELETE'),
    ),
  evidenceFileUrl: (id: string, evidenceId: string) =>
    `/api/v1/products/${encodeURIComponent(id)}/evidence/${encodeURIComponent(evidenceId)}/file`,
  deleteEvent: (id: string, eventId: string, expectedRevision: number) =>
    apiFetch<null>(
      `/products/${encodeURIComponent(id)}/lifecycle-events/${encodeURIComponent(eventId)}?expectedRevision=${expectedRevision}`,
      json('DELETE'),
    ),
}

/** Public, unauthenticated endpoints (only published, anchored versions). */
export const publicApi = {
  passport: (publicId: string, version?: number) =>
    apiFetch<PublicPassport>(`/public/passports/${encodeURIComponent(publicId)}${version ? `?version=${version}` : ''}`),
  verify: (publicId: string, version: number) =>
    apiFetch<Verification>(`/public/passports/${encodeURIComponent(publicId)}/verify?version=${version}`),
  verifyPayload: (publicId: string, version: number, payload: unknown) =>
    apiFetch<Verification>(`/public/passports/${encodeURIComponent(publicId)}/verify-payload`, json('POST', { version, payload })),
  evidenceUrl: (publicId: string, sha256: string) =>
    `/api/v1/public/passports/${encodeURIComponent(publicId)}/evidence/${encodeURIComponent(sha256)}`,
  qrUrl: (publicId: string, kind: 'svg' | 'png') => `/api/v1/public/passports/${encodeURIComponent(publicId)}/qr.${kind}`,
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
