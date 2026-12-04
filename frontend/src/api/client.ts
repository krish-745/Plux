/**
 * Integration first draft (wbs/3.14-integration): one tiny client for every screen.
 * Same origin: next.config.ts rewrites /api/* to the backend (FUNDA_API, default 127.0.0.1:8000). No outside calls.
 */

/** Seeded dev student (matches /api/admin/students default). 'demo' is not a student and 404s. */
export const DEFAULT_SID = 'S028'

/** The student id: ?sid=… in the URL, else the last one used, else the dev default. GAP: no real sign-in yet. */
export function sid(): string {
  if (typeof window === 'undefined') return DEFAULT_SID
  const fromUrl = new URLSearchParams(window.location.search).get('sid')
  try {
    if (fromUrl) localStorage.setItem('funda.sid', fromUrl)
    return fromUrl ?? localStorage.getItem('funda.sid') ?? DEFAULT_SID
  } catch {
    return fromUrl ?? DEFAULT_SID
  }
}

export class ApiError extends Error {
  constructor(public status: number, public path: string, public body: string) {
    super(`${status} ${path}`)
  }
}

export async function api<T>(path: string, init?: RequestInit & { json?: unknown }): Promise<T> {
  const { json, ...rest } = init ?? {}
  const res = await fetch(path, {
    ...rest,
    headers: { ...(json !== undefined ? { 'content-type': 'application/json' } : {}), ...(rest.headers ?? {}) },
    body: json !== undefined ? JSON.stringify(json) : rest.body
  })
  if (!res.ok) throw new ApiError(res.status, path, await res.text())
  return (await res.json()) as T
}

export const get = <T>(path: string) => api<T>(path)
export const post = <T>(path: string, json?: unknown) => api<T>(path, { method: 'POST', json: json ?? {} })

/** Live data when the backend answers, the screen's sample data when it doesn't. Logs the miss so gaps show. */
export async function liveOr<T>(load: () => Promise<T>, sample: T, label: string): Promise<{ data: T; live: boolean }> {
  try {
    return { data: await load(), live: true }
  } catch (e) {
    console.warn(`[funda] ${label}: using sample data`, e)
    return { data: sample, live: false }
  }
}
