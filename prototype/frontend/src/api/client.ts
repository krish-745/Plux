/**
 * Integration first draft (wbs/3.14-integration): one tiny client for every screen.
 * Same origin: next.config.ts rewrites /api/* to the backend (PLUX_API, default 127.0.0.1:8000). No outside calls.
 */

import { DEMO_STUDENTS, demoLocked, isDemoStudent } from './demoStudents'

/** Seeded dev student (matches /api/admin/students default). 'demo' is not a student and 404s. The demo build
 *  (demoStudents.ts) starts on the first demo student instead. */
export const DEFAULT_SID = 'S028'
const fallbackSid = () => (demoLocked() ? DEMO_STUDENTS[0] : DEFAULT_SID)

/** The student id: ?sid=… in the URL, else the last one used, else the dev default. GAP: no real sign-in yet.
 *  Demo build: a ?sid= outside the demo students is not remembered, so dropping it from the URL comes back. */
export function sid(): string {
  if (typeof window === 'undefined') return fallbackSid()
  const fromUrl = new URLSearchParams(window.location.search).get('sid')
  try {
    if (fromUrl && (!demoLocked() || isDemoStudent(fromUrl))) localStorage.setItem('plux.sid', fromUrl)
    return fromUrl ?? localStorage.getItem('plux.sid') ?? fallbackSid()
  } catch {
    return fromUrl ?? fallbackSid()
  }
}

/** The student someone chose (?sid=… or the one onboarding or the dev tools saved), or null. No dev default: callers
 *  that can follow a demo persona instead (the Board) use this to tell a real student from "nobody picked".
 *  Demo build: nobody picked means the first demo student, never a sample persona. */
export function chosenSid(): string | null {
  if (typeof window === 'undefined') return null
  const fromUrl = new URLSearchParams(window.location.search).get('sid')
  let picked: string | null
  try { picked = fromUrl ?? localStorage.getItem('plux.sid') } catch { picked = fromUrl }
  return picked ?? (demoLocked() ? DEMO_STUDENTS[0] : null)
}

const isJsonBody = (t: string) => { try { JSON.parse(t); return true } catch { return false } }
export class ApiError extends Error {
  constructor(public status: number, public path: string, public body: string) {
    super(`${status} ${path}`)
  }
}

export async function api<T>(path: string, init?: RequestInit & { json?: unknown }): Promise<T> {
  const { json, ...rest } = init ?? {}
  const go = () => fetch(path, {
    ...rest,
    headers: { ...(json !== undefined ? { 'content-type': 'application/json' } : {}), ...(rest.headers ?? {}) },
    body: json !== undefined ? JSON.stringify(json) : rest.body
  })
  let res = await go()
  // A read the proxy dropped is tried once more: the /api rewrite reuses a kept-alive socket the backend has just
  // closed (uvicorn drops idle ones after 5 s), the proxy answers 500 ECONNRESET in plain text (or 502), and a whole page
  // fell to "Could not load". A 500 with a JSON body is the backend's own answer, so it stands.
  if ((rest.method ?? 'GET').toUpperCase() === 'GET' && (res.status === 502 || (res.status === 500 && !isJsonBody(await res.clone().text())))) res = await go()
  if (!res.ok) {
    const body = await res.text()
    if (res.status === 404) forgetUnknownStudent(body)
    throw new ApiError(res.status, path, body)
  }
  return (await res.json()) as T
}

/** The student app's own routes (each place, Cards and onboarding); /mvp (Board, Admin) is separate. */
export const STUDENT_ROUTE = /^\/(today|plan|arena|notebook|you|cards|onboarding)(\/|$)/

/** Where a student with no record starts: the wired onboarding. */
export const ONBOARDING_HREF = '/onboarding'

/* The remembered student (plux.sid) can outlive its record: a fresh database, a reset, or an id from another server.
   Every call then 404s "unknown student <id>" and each page shows a load error. When the backend says the student we are
   showing doesn't exist, forget the id and start onboarding instead. Not on onboarding, the admin console, the lab or the
   Studio, which pick students on purpose. Exported for tests. */
export function forgetUnknownStudent(body: string, loc: Pick<Location, 'pathname' | 'search' | 'hash' | 'assign'> | null =
  typeof window === 'undefined' ? null : window.location): boolean {
  if (!loc) return false
  const m = /unknown student ([A-Za-z0-9_-]+)/.exec(body)
  if (!m) return false
  let current = new URLSearchParams(loc.search).get('sid')
  if (!current) { try { current = localStorage.getItem('plux.sid') } catch { current = null } }
  if (!current || m[1] !== current) return false
  if (/^\/(onboarding|lab|studio)/.test(loc.pathname) || loc.hash.startsWith('#admin')) return false
  try { localStorage.removeItem('plux.sid') } catch { /* storage blocked: the redirect alone starts over */ }
  loc.assign(ONBOARDING_HREF)
  return true
}

/* 6 Dec (audit): a student page opened with nobody chosen (no ?sid=…, nothing saved) used to load the dev student
   S028's plan. Such a page goes to onboarding instead. Not onboarding itself, the admin console, the lab or the Studio,
   which pick students on purpose. Exported for tests. */
export function startsWithoutStudent(loc: Pick<Location, 'pathname' | 'hash'>, who: string | null): boolean {
  if (who || !STUDENT_ROUTE.test(loc.pathname)) return false
  return !/^\/onboarding/.test(loc.pathname) && !loc.hash.startsWith('#admin')
}

export const get = <T>(path: string) => api<T>(path)
export const post = <T>(path: string, json?: unknown) => api<T>(path, { method: 'POST', json: json ?? {} })

/* Which calls fell back to sample data, by label. OfflineNotice (api/OfflineNotice.tsx) reads this so a miss is
   never silent: the screen says it is showing a sample. A later success under the same label clears it. */
const misses = new Set<string>()
const listeners = new Set<() => void>()
let snapshot: readonly string[] = []
const publish = () => { snapshot = [...misses]; listeners.forEach((l) => l()) }
export const missed = { get: () => snapshot, subscribe: (l: () => void) => (listeners.add(l), () => void listeners.delete(l)), clear: () => { misses.clear(); publish() } }

/* NEXT_PUBLIC_STRICT_LIVE=1 (read once, default off): a failed live call never falls back to sample data. liveOr throws
   LiveError instead, the miss is recorded as usual, and each demo-path page shows <LoadError> (api/LoadError.tsx). */
let strict = process.env.NEXT_PUBLIC_STRICT_LIVE === '1'
export const strictLive = () => strict
/** For tests only: flip strict mode without a rebuild. */
export const setStrictLive = (on: boolean) => { strict = on }

/* Strict mode: callers that used `void liveOr(...)` were written for a sample that now never comes; their rejection is
   already recorded in `missed` and shown by <LoadError>, so it is not also an "Uncaught (in promise)". */
if (typeof window !== 'undefined') {
  window.addEventListener('unhandledrejection', (e) => { if (e.reason instanceof LiveError) e.preventDefault() })
}

export class LiveError extends Error {
  constructor(public label: string, public cause?: unknown) {
    super(`live call failed: ${label}`)
  }
}

/** Record a fallback (or failed live call) that does not go through liveOr, so the notice, the load error and the dev badge see it. */
export function noteMiss(label: string) {
  if (!misses.has(label)) { misses.add(label); publish() }
}
/** The page-local call under this label answered after all. */
export function noteHit(label: string) {
  if (misses.delete(label)) publish()
}

/** The server switched this feature off (a P1_* flag): 403 with detail.reason "disabled" (prototype/api/challenges.py). */
export function featureOff(e: unknown): boolean {
  if (!(e instanceof ApiError) || e.status !== 403) return false
  try { return (JSON.parse(e.body) as { detail?: { reason?: string } })?.detail?.reason === 'disabled' } catch { return false }
}

/** A switched-off feature is an answer (nothing to show), not a failed call: it resolves to `off` instead of throwing,
 *  so strict mode doesn't fail the whole page over it. Any other error still throws. */
export async function offAs<T>(load: () => Promise<T>, off: T): Promise<T> {
  try {
    return await load()
  } catch (e) {
    if (featureOff(e)) return off
    throw e
  }
}

/** Live data when the backend answers, the screen's sample data when it doesn't (strict mode: throws LiveError instead). Logs the miss and records it for the notice. */
export async function liveOr<T>(load: () => Promise<T>, sample: T, label: string): Promise<{ data: T; live: boolean }> {
  try {
    const data = await load()
    noteHit(label)
    return { data, live: true }
  } catch (e) {
    noteMiss(label)
    if (strict) {
      console.warn(`[plux] ${label}: live call failed (strict)`, e)
      throw new LiveError(label, e)
    }
    console.warn(`[plux] ${label}: using sample data`, e)
    return { data: sample, live: false }
  }
}
