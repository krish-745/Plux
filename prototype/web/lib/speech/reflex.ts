// The reflex lane (PRD v2 R-101, 03 §3.4): a short fixed line that plays as soon as the student stops talking, while
// speech-to-text and the model work. Each line must be true whatever the answer turns out to be, so never a fact, a
// number, an opinion or a promise about what comes next. The text lives in prototype/api/speech/lines.py (spoken by
// reference, tpl:reflex.*), and the product lead owns the wording (VOX-07, the persona bible).
import type { ClipStats } from "./guard"

export const REFLEX_KEYS = ["reflex.one_moment", "reflex.thinking", "reflex.got_it", "reflex.let_me_see"] as const
export type ReflexKey = (typeof REFLEX_KEYS)[number]

/** Below this, a clip is a voice command ("confirm", "yes", "stop"), which answers with its own line: no reflex. */
export const REFLEX_MIN_VOICED_S = 1.2
/** Hands-free sends a draft, not a clip: fewer words than this is a command too. */
export const REFLEX_MIN_WORDS = 4

/** The next line: rotates, so the same one never plays twice in a row. */
export function nextReflex(last: ReflexKey | null): ReflexKey {
  const i = last ? REFLEX_KEYS.indexOf(last) : -1
  return REFLEX_KEYS[(i + 1) % REFLEX_KEYS.length]
}

/** Hold to talk: a reflex only for a clip the guard keeps (`dropped` null) with real speech in it. */
export function reflexForClip(stats: ClipStats, dropped: string | null): boolean {
  return !dropped && stats.voicedSeconds >= REFLEX_MIN_VOICED_S
}

/** Hands-free: a reflex when the sent draft is a question or a request, not a short command. */
export function reflexForDraft(text: string): boolean {
  return text.trim().split(/\s+/).filter(Boolean).length >= REFLEX_MIN_WORDS
}
