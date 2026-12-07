/**
 * Guard against made-up text, ported from the speech stack (prototype/web/lib/speech/guard.ts, Part 5 v4 §5.4 step 4).
 * Speech to text can invent text on silence or a very short clip ("Thank you.", one token over and over). This runs in
 * the STT worker before a transcript leaves it. Pure, so the tests run it in Node.
 */

export const RATE = 16000
export const MIN_CLIP_S = 0.4
export const RMS_FLOOR = 0.005
export const PHANTOM_MAX_SPEECH_S = 1.0
export const VOICED_ZCR_MAX = 0.25
export const MIN_VOICED_S = 0.2
export const PHANTOMS = new Set(['thank you', 'thanks', 'thanks for watching', 'thank you for watching', 'you', 'bye'])
const FRAME = 480 // 30 ms at 16 kHz

export type Dropped = 'too_short' | 'too_quiet' | 'no_voice' | 'phantom' | 'empty'
export type ClipStats = { seconds: number; rms: number; speechSeconds: number; voicedSeconds: number }

export function clipStats(audio: Float32Array, rate: number = RATE): ClipStats {
  let sum = 0
  for (let i = 0; i < audio.length; i++) sum += audio[i]! * audio[i]!
  const rms = audio.length ? Math.sqrt(sum / audio.length) : 0
  let loud = 0
  let voiced = 0
  for (let at = 0; at + FRAME <= audio.length; at += FRAME) {
    let s = 0
    let zc = 0
    for (let i = at; i < at + FRAME; i++) {
      s += audio[i]! * audio[i]!
      if (i > at && audio[i]! >= 0 !== audio[i - 1]! >= 0) zc += 1
    }
    if (Math.sqrt(s / FRAME) < RMS_FLOOR) continue
    loud += 1
    if (zc / FRAME <= VOICED_ZCR_MAX) voiced += 1
  }
  return { seconds: audio.length / rate, rms, speechSeconds: (loud * FRAME) / rate, voicedSeconds: (voiced * FRAME) / rate }
}

/** Before the model: a clip too short or too quiet never reaches it. */
export function guardAudio(stats: ClipStats): Dropped | null {
  if (stats.seconds < MIN_CLIP_S) return 'too_short'
  if (stats.rms < RMS_FLOOR) return 'too_quiet'
  if (stats.voicedSeconds < MIN_VOICED_S) return 'no_voice'
  return null
}

/** Runs of the same word 4 or more times collapse to one. */
export function collapseRepeats(text: string): string {
  const words = text.split(/\s+/).filter(Boolean)
  const out: string[] = []
  let i = 0
  while (i < words.length) {
    const key = norm(words[i]!)
    let j = i + 1
    while (j < words.length && norm(words[j]!) === key && key !== '') j++
    if (j - i >= 4) out.push(words[i]!)
    else out.push(...words.slice(i, j))
    i = j
  }
  return out.join(' ')
}

function norm(s: string): string {
  return s
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s']/gu, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

/** After the model: drop known phantom phrases on short speech, and collapse repetition loops. */
export function guardText(text: string, stats: ClipStats): { text: string; dropped: Dropped | null } {
  const collapsed = collapseRepeats(text.trim())
  const n = norm(collapsed)
  if (!n) return { text: '', dropped: 'empty' }
  if (PHANTOMS.has(n) && stats.voicedSeconds < PHANTOM_MAX_SPEECH_S) return { text: '', dropped: 'phantom' }
  return { text: collapsed, dropped: null }
}
