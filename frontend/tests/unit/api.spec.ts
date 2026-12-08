import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiFetch, toProblem } from '@/services/api'

afterEach(() => vi.unstubAllGlobals())

describe('apiFetch', () => {
  it('raises ApiError carrying the RFC 9457 problem body', async () => {
    const problem = { type: 'x', title: 'Not Found', status: 404, requestId: 'abc' }
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(problem), {
      status: 404, headers: { 'content-type': 'application/problem+json' },
    })))
    await expect(apiFetch('/nope')).rejects.toBeInstanceOf(ApiError)
    await expect(apiFetch('/nope')).rejects.toMatchObject({ problem: { status: 404, requestId: 'abc' } })
  })

  it('sends credentials and prefixes /api/v1', async () => {
    const spy = vi.fn(async () => new Response('{"status":"ok"}', { status: 200, headers: { 'content-type': 'application/json' } }))
    vi.stubGlobal('fetch', spy)
    await apiFetch('/health/live')
    expect(spy).toHaveBeenCalledWith('/api/v1/health/live', expect.objectContaining({ credentials: 'include' }))
  })

  it('falls back to a generic problem for non-JSON errors', () => {
    expect(toProblem(null, 502)).toEqual({ type: 'about:blank', title: 'HTTP 502', status: 502 })
  })
})
