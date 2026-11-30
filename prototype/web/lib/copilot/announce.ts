// Announce, then move (2026-11-30). Every screen move the Professor makes, tapped, spoken or automatic, first shows
// "Opening Plan history…" on a pill at the top of the page, waits, and only then moves. The wait is 450 ms for a
// tap or a spoken "open it" (enough to read what is about to happen, the ~400 ms Doherty threshold) and the 3 s
// countdown for an automatic move. Cancel or Esc stops it. A tiny store, no React: the pill (move-pill.tsx)
// subscribes, and actions.ts awaits announce().

export const ANNOUNCE_MS = 450

export type Announcement = { id: number; label: string; type: string; ms: number; auto: boolean }

let current: Announcement | null = null
let settle: ((go: boolean) => void) | null = null
let timer: ReturnType<typeof setTimeout> | null = null
let seq = 0
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())

export function subscribe(f: () => void): () => void {
  subs.add(f)
  return () => void subs.delete(f)
}

export function currentAnnouncement(): Announcement | null {
  return current
}

function finish(go: boolean) {
  if (timer) clearTimeout(timer)
  timer = null
  const s = settle
  settle = null
  current = null
  emit()
  s?.(go)
}

/** Show the pill for `ms`; true if the move should run, false if it was cancelled or replaced by a newer one. */
export function announce(a: { label: string; type: string }, ms = ANNOUNCE_MS, auto = false): Promise<boolean> {
  if (settle) finish(false) // one move at a time: the newer one wins
  current = { id: ++seq, label: a.label, type: a.type, ms, auto }
  emit()
  return new Promise((resolve) => {
    settle = resolve
    timer = setTimeout(() => finish(true), ms)
  })
}

export function cancelAnnouncement() {
  if (settle) finish(false)
}
