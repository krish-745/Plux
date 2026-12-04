/**
 * Where each of /mvp's places lives now, and which place a URL is. A place with a riff lives at its latest riff (the
 * last version of its flow in versions.ts); one with no riff yet (the Board, Arena) stays on /mvp by its hash.
 * Kept free of React and icons so the router hook in the root layout can read it cheaply.
 */
import { versions } from '@/riffs/versions'

/** The places in the nav's order (§3.14): changing place slides the page the way the nav reads. */
export const PLACES = ['today', 'map', 'board', 'arena', 'notebook', 'you'] as const

/* place id → its riff flow, and back */
const FLOW: Record<string, string> = { today: 'today', map: 'plan', arena: 'arena', notebook: 'notebook', you: 'you' }
const PLACE_OF_FLOW = Object.fromEntries(Object.entries(FLOW).map(([id, flow]) => [flow, id]))
const LATEST: Record<string, string> = {}
for (const v of versions) {
  const flow = v.url.split('/')[2]
  if (flow) LATEST[flow] = v.url
}

/** where a place lives now: its latest riff, or /mvp#<id> */
export const placeHref = (id: string) => LATEST[FLOW[id] ?? ''] ?? `/mvp#${id}`

/** The place a URL opens, or null when it isn't one (the prototype at /, onboarding, the Studio, the lab). */
export function placeOf(url: URL): string | null {
  const path = url.pathname.replace(/\/$/, '')
  if (path === '/mvp') {
    const id = url.hash.slice(1).split('/')[0] || ''
    const place = id === 'lessons' ? 'board' : id
    return (PLACES as readonly string[]).includes(place) ? place : null
  }
  const riff = /^\/riffs\/([a-z]+)\/v\d+$/.exec(path)
  return (riff && PLACE_OF_FLOW[riff[1]!]) ?? null
}
