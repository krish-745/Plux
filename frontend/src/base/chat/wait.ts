/*
 * The chat's scroll and wait rules, as numbers and pure functions (after Chloé Maillot, "Designing the scroll" and
 * "Designing the wait"). Chat.tsx and runtime.tsx read them; chat.test.ts locks them.
 */

/** A loader shows only after this long (ms): below it, its flash costs more than the wait. */
export const LOADER_AFTER = 400
/** After this long (ms), "still writing" alone stops reassuring: the wait shows its time and names its step. */
export const ELAPSED_AFTER = 4000
/** One word every this many ms: about four times reading speed (238 wpm), so the words keep a lead on the eye. */
export const STREAM_CADENCE = 60
/** A stream that adapts to how fast words arrive stays between these (ms a word). */
export const CADENCE_MIN = 40
export const CADENCE_MAX = 120
/** "The bottom" is one line of the chat's text (`.cht-text`, 22px), not 0px and not five lines. */
export const BOTTOM_BAND = 22

export type WaitStage = 'none' | 'loader' | 'elapsed'

/** What a wait shows `ms` after it began: nothing, the dots, then the dots with the time and the step. */
export function waitStage(ms: number): WaitStage {
  if (ms < LOADER_AFTER) return 'none'
  if (ms < ELAPSED_AFTER) return 'loader'
  return 'elapsed'
}

/** Elapsed time in plain words: "5 s", "1 min 5 s". Whole seconds; the clock is `performance.now()`, never a tick count. */
export function elapsedWords(ms: number): string {
  const s = Math.max(0, Math.floor(ms / 1000))
  if (s < 60) return `${s} s`
  return `${Math.floor(s / 60)} min ${s % 60} s`
}

/** The stream's pace for a source whose words arrive `meanMs` apart on average; a scripted line streams at the default. */
export function cadenceFor(meanMs?: number): number {
  if (meanMs === undefined || !Number.isFinite(meanMs)) return STREAM_CADENCE
  return Math.min(CADENCE_MAX, Math.max(CADENCE_MIN, meanMs))
}

/** The reader's last scroll gesture: wheel, touch, keys or the scrollbar. A `scroll` event is a measurement, never this. */
export type Gesture = 'up' | 'down' | null

/** A key's scroll direction, or null if it doesn't scroll. Space scrolls down, Shift+Space up. */
export function keyGesture(key: string, shift = false): Gesture {
  if (key === 'ArrowUp' || key === 'PageUp' || key === 'Home' || (key === ' ' && shift)) return 'up'
  if (key === 'ArrowDown' || key === 'PageDown' || key === 'End' || key === ' ') return 'down'
  return null
}

/**
 * Following comes back by position, never by distance alone: only a reader scrolling down who comes within one line
 * of the end is caught. An upward gesture leaves, however close to the end it lands.
 */
export function shouldReattach(distance: number, gesture: Gesture, band = BOTTOM_BAND): boolean {
  return gesture === 'down' && distance <= band
}

/** What is in the thread: how many messages, and how long the last one is. */
export type Seen = { count: number; last: number }

/** What arrived below the reader since they left the end, in words for the jump pill; null if nothing did. */
export function arrivedWords(before: Seen, now: Seen & { writing: boolean }): string | null {
  const added = now.count - before.count
  if (added > 1) return `${added} new messages`
  if (added === 1) return now.writing ? 'Plux is replying' : 'New message'
  if (now.last > before.last) return now.writing ? 'Plux is still writing' : 'More from Plux'
  return null
}
