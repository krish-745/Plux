// Hands-free end of turn (2026-11-30). A pause is not the end of a thought: the voice detector cuts a short segment
// after ~0.6 s of quiet, each segment is appended to one draft, and the draft is sent only after a longer wait that
// depends on how the words end. Production systems do the same with a model (LiveKit's turn detector waits 0.5 to
// 3 s, AssemblyAI's balanced mode up to 1.28 s, OpenAI's semantic VAD); this is the cheap, offline, rule-based
// version. Pure: no React, no DOM. Tested in tests/endpoint.test.mjs.

export type Patience = "quick" | "normal" | "patient"

export const PATIENCE_SCALE: Record<Patience, number> = { quick: 0.7, normal: 1, patient: 1.6 }

export const WAIT_MS = {
  command: 600, // a short command while a card waits for a decision: "confirm", "allow", "stay here"
  finished: 1000, // ends like a full sentence: "What is BFS?"
  base: 1600,
  unfinished: 3000, // trails off: "I want to learn graphs and"
}
/** The longest a draft may run, and the longest quiet before it goes whatever its words. */
export const MAX_DRAFT_MS = 60_000
export const MAX_QUIET_MS = 8000

// Words a sentence doesn't end on, English and Roman Hindi as Whisper Hinglish writes them.
const TRAILING = new Set([
  "and", "but", "because", "so", "or", "like", "um", "umm", "uh", "uhh", "hmm", "the", "a", "an", "to", "of", "with",
  "for", "if", "then", "that", "which", "about", "is", "are", "my", "i", "also", "maybe",
  "matlab", "aur", "ki", "ke", "ka", "toh", "to", "kyunki", "lekin", "par", "ya", "jaise", "phir", "agar",
])

// Mirrors api/voice/grammar.py: the whole utterance, after normalising, decides the turn quickly when a card waits.
// tests/endpoint.test.mjs checks every entry against the server's sets.
export const COMMANDS = new Set([
  "confirm", "yes confirm", "haan confirm", "pakka", "yes", "yeah", "haan", "han", "okay", "ok", "theek hai", "thik hai",
  "no", "nahi", "nahin", "cancel", "ruko", "allow", "allow it", "proceed", "kar do", "haan kar do", "approve",
  "approve it", "don't allow", "dont allow", "don't proceed", "mat karo", "rehne do", "open it", "open", "kholo",
  "stay here", "stay", "yahin raho", "not now", "undo", "repeat", "stop",
])

/** A segment that is only one of these, said after some words, clears the draft unsent: the student changed their
 *  mind. Said on its own, it goes to the server like any command (it cancels a waiting decision). */
export const DISCARD = new Set(["cancel", "cancel that", "ruko", "never mind", "nevermind", "scratch that", "chhodo"])

export function normalise(text: string): string {
  return text
    .toLowerCase()
    .replace(/[’]/g, "'")
    .replace(/[^\p{L}\p{N}\s']/gu, " ")
    .split(/\s+/)
    .filter(Boolean)
    .join(" ")
}

/** Join a new segment onto the draft. Whisper capitalises and punctuates each segment as a sentence; a lower-case
 *  join reads better when the first part plainly wasn't finished. */
export function appendSegment(draft: string, segment: string): string {
  const s = segment.trim()
  if (!s) return draft
  let d = draft.trim()
  if (!d) return s
  const trailed = /(\.\.\.|…)$/.test(d) // Whisper marks a trailing-off segment with an ellipsis: the thought went on
  if (trailed) d = d.replace(/\s*(\.\.\.|…)$/, "")
  const unfinished = trailed || !/[.?!]$/.test(d)
  return `${d} ${unfinished ? s.charAt(0).toLowerCase() + s.slice(1) : s}`
}

export type EndFacts = { decisionWaiting?: boolean; patience?: Patience }

/** How long to wait, after the last segment, before sending the draft. */
export function endWait(draft: string, f: EndFacts = {}): number {
  const scale = PATIENCE_SCALE[f.patience ?? "normal"]
  const t = draft.trim()
  const words = normalise(t).split(" ").filter(Boolean)
  if (!words.length) return Math.round(WAIT_MS.base * scale)
  if (f.decisionWaiting && COMMANDS.has(words.join(" "))) return Math.round(WAIT_MS.command * scale)
  const last = words[words.length - 1]
  const trails = TRAILING.has(last) || /[,;:\-–—]$/.test(t) || /\.\.\.$|…$/.test(t)
  if (trails) return Math.round(WAIT_MS.unfinished * scale)
  if ((/\?$/.test(t) && words.length >= 2) || (/[.!]$/.test(t) && words.length >= 4))
    return Math.round(WAIT_MS.finished * scale)
  if (words.length < 3) return Math.round(WAIT_MS.unfinished * scale) // "I want" is rarely the whole question
  return Math.round(WAIT_MS.base * scale)
}

export function isDiscard(draft: string): boolean {
  return DISCARD.has(normalise(draft))
}

/** The detector said speech began and never said it ended (2026-11-30): after this long the draft is held for the
 *  student to send, so it can't wait forever. Held, never sent: half a sentence must not go by itself. */
export const STUCK_TALKING_MS = 20_000

export function stuckTalking(f: { talkingSince: number | null; now: number }): boolean {
  return f.talkingSince !== null && f.now - f.talkingSince >= STUCK_TALKING_MS
}
