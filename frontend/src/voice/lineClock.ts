/**
 * One clock per spoken line (04b §A.4 and 04b:84-87): the caption's words, the pointer and the voice all read it.
 *
 * - A word shows when the clock reaches its first letter's share of the line: char offset ÷ line length × duration.
 * - A focus cue's time is the same share of the duration, and the pointer leaves LEAD_MS (150 ms) before it.
 * - With voice, the duration is the clip's real one (audio_end, or the samples so far while it streams). With voice
 *   off, the same maths runs on the word timer: the duration is the line's words × WORD_MS (52 ms).
 * - A cue due before the line's first sound fires first, and the line waits the rest of its lead, so the pointer
 *   always lands before the word.
 *
 * Framework-free: LearnBoard's say() hands it a clock and a tick, the tests hand it fakes.
 */
import { LEAD_MS, WORD_MS } from '@/scenes/focus'

export { LEAD_MS, WORD_MS }

/** Where each word of the line starts, in chars. Words are split on single spaces, as the caption splits them. */
export function wordStarts(text: string): number[] {
  const out: number[] = []
  let at = 0
  for (const w of text.split(' ')) {
    out.push(at)
    at += w.length + 1
  }
  return out
}

/** A word index to its char offset (a cue tagged by word, as the stock lessons tag them). */
export const charOfWord = (text: string, word: number) => wordStarts(text)[Math.max(0, Math.min(word, text.split(' ').length - 1))] ?? 0

/** ms into the line when char `char` is spoken: its share of the line times the duration. */
export const atChar = (text: string, char: number, durationMs: number) => (text.length ? (Math.max(0, Math.min(char, text.length)) / text.length) * durationMs : 0)

/** When each word shows, in ms from the line's start. */
export const wordTimes = (text: string, durationMs: number) => wordStarts(text).map((c) => atChar(text, c, durationMs))

/** When the pointer leaves for each cue: its char's time less the lead. Can be below 0 (before the first sound). */
export const cueTimes = (text: string, chars: number[], durationMs: number, leadMs = LEAD_MS) => chars.map((c) => atChar(text, c, durationMs) - leadMs)

/** Voice off: the line's length on the word timer. */
export const timerDuration = (text: string, wordMs = WORD_MS) => text.split(' ').length * wordMs

export interface LineClock {
  /** ms of the line spoken so far (0 before it starts). */
  now(): number
  /** The line's length in ms: real once known, an estimate while audio still streams. */
  duration(): number
  /** True once the line has played to its end, or was stopped. */
  done(): boolean
  /** True when the line was cut short (barge-in): the caption stays where the voice stopped. */
  cut?(): boolean
  /** Starts the line (the clip's first sample, or the timer's zero). */
  start(): void
  /** The timer clock moves only when the board's tick says so (so pause, side questions and speed carry over). */
  advance?(ms: number): void
}

/** Voice off: a clock that moves by the tick, over the word-timer duration (at least `minMs`: a line that draws
 *  gives each stroke time to land). */
export function timerClock(text: string, wordMs = WORD_MS, minMs = 0): LineClock {
  let t = 0
  let on = false
  const d = Math.max(timerDuration(text, wordMs), minMs)
  return {
    now: () => t,
    duration: () => d,
    done: () => on && t >= d,
    start: () => void (on = true),
    advance: (ms) => void (on && (t += ms))
  }
}

export interface Cue {
  char: number
  fn: () => void
  /** ms ahead of its char this cue fires; the line's lead (150 ms, the pointer's) when unset. A drawing stroke that
   *  lands on its word uses 0. */
  lead?: number
}

export interface LineLog {
  (what: 'start' | 'word' | 'cue' | 'end', at: number, extra?: Record<string, number | string | boolean>): void
}

/**
 * Plays one line on one clock. `tick` waits one board tick (and throws when the run went stale) and returns the board
 * ms it covered; `show(n)` puts the first n words up. Resolves when the line ends; reports whether it was cut.
 */
export async function runLine(o: {
  text: string
  cues: Cue[]
  clock: LineClock
  tick: () => Promise<number>
  show: (n: number) => void
  lead?: number
  log?: LineLog
}): Promise<{ cut: boolean }> {
  const { text, clock, tick, show } = o
  const lead = o.lead ?? LEAD_MS
  const starts = wordStarts(text)
  /* In the order given (stable): a part's pointer cue stays before its stroke at the same char. */
  let left = [...o.cues]
  const due = (c: Cue, d: number) => atChar(text, c.char, d) - (c.lead ?? lead)
  const fire = (t: number, d: number) => {
    const now = left.filter((c) => due(c, d) <= t).sort((a, b) => due(a, d) - due(b, d))
    if (!now.length) return
    left = left.filter((c) => !now.includes(c))
    for (const c of now) {
      o.log?.('cue', t, { char: c.char, due: Math.round(due(c, d)), lead: c.lead ?? lead })
      c.fn()
    }
  }
  /* Cues due before the first sound: the pointer goes now, and the line waits out the rest of the lead. */
  const pre = left.length ? -Math.min(...left.map((c) => due(c, clock.duration()))) : 0
  if (pre > 0) {
    fire(0, clock.duration())
    let waited = 0
    while (waited < pre) waited += await tick()
  }
  clock.start()
  o.log?.('start', 0, { duration: Math.round(clock.duration()) })
  let shown = 0
  for (;;) {
    const t = clock.now()
    const d = clock.duration()
    if (clock.cut?.()) {
      o.log?.('end', t, { cut: true })
      return { cut: true }
    }
    fire(t, d)
    let n = shown
    while (n < starts.length && atChar(text, starts[n]!, d) <= t) n++
    if (n > shown) {
      shown = n
      o.log?.('word', t, { n, char: starts[n - 1]!, due: Math.round(atChar(text, starts[n - 1]!, d)) })
      show(n)
    }
    if (clock.done()) break
    /* The tick always runs (`advance?.(await tick())` would skip it for a clip, which has no advance). */
    const dt = await tick()
    clock.advance?.(dt)
  }
  if (clock.cut?.()) {
    o.log?.('end', clock.now(), { cut: true })
    return { cut: true }
  }
  /* The end: anything the clock rounded past shows now. */
  fire(Infinity, clock.duration())
  if (shown < starts.length) show(starts.length)
  o.log?.('end', clock.now(), { cut: false, duration: Math.round(clock.duration()), chars: text.length })
  return { cut: false }
}

/** Voice off, a line that draws: each stroke gets this much of the line (the old pencil's 260 + 320 ms; 200 ms for a
 *  long list such as a table's cells). */
export const STROKE_MS = 580
export const QUICK_STROKE_MS = 200
export const strokeFloor = (parts: number) => parts * (parts > 8 ? QUICK_STROKE_MS : STROKE_MS)

/**
 * When each part of a beat's drawing goes in, by word of the line that draws it (04b:84-87: marks run on the line's
 * clock, never their own timers). A part the line names (a focus tag on it) goes in on that word; the rest spread
 * evenly over the line in drawing order, the first on the first word.
 */
export function drawPlan(line: string, draw: string[], tags: { ref: string; word: number }[] = []): { ref: string; word: number }[] {
  const words = line.split(' ').length
  return draw.map((ref, n) => {
    const tag = tags.find((t) => t.ref === ref)
    return { ref, word: tag ? tag.word : Math.floor((n * words) / draw.length) }
  })
}
