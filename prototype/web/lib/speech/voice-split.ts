// Shorter pieces for the voice (2026-11-30). Kokoro makes a line's audio all at once, and on a laptop CPU that takes
// about as long as the line takes to say. A long line therefore means a long silence before it. Cut at natural
// breaks (commas, semicolons, colons, dashes, then "and"/"but"/"because"/"so"), the first piece sounds sooner and
// each next piece is ready sooner, and the ear hears the same sentence. The text the server stored is unchanged;
// this only decides how it is handed to the voice. Pure; tested in tests/voice-split.test.mjs.

// Measured 2026-11-30 (e2e/voice-gaps.mjs): this laptop makes Kokoro audio at about real time, so the silence
// before a piece is roughly (time to make it) - (length of the piece before it). Short pieces of similar length keep
// that near zero; a 1.9 s line followed by a 4.4 s one left 2.7 s of silence.
export const MAX_PIECE = 50 // characters: about 3 seconds of speech (40 measured no better: each piece has a fixed cost)
const MIN_PIECE = 18 // never leave a stub like "and so" on its own

/** Split one line into pieces of at most about MAX_PIECE characters, at the latest good break in each window. */
export function splitForVoice(text: string, max = MAX_PIECE): string[] {
  const t = text.trim()
  if (t.length <= max) return t ? [t] : []
  const out: string[] = []
  let rest = t
  while (rest.length > max) {
    const cut = bestCut(rest, max)
    out.push(rest.slice(0, cut).trim())
    rest = rest.slice(cut).trim()
  }
  if (rest) out.push(rest)
  return out
}

function bestCut(s: string, max: number): number {
  const window = s.slice(0, max + 1)
  // punctuation breaks: after , ; : or a spaced dash, not inside a number like 3,500 or 3.5
  const punct = [...window.matchAll(/[,;:](?=\s)|\s[–—-](?=\s)/g)].map((m) => m.index + m[0].length)
  const p = punct.filter((i) => i >= MIN_PIECE).pop()
  if (p) return p
  // a joining word: cut before it, so the next piece starts with "and …"
  const joins = [...window.matchAll(/\s(?=(?:and|but|because|so|which|while|or|then)\s)/gi)].map((m) => m.index)
  const j = joins.filter((i) => i >= MIN_PIECE).pop()
  if (j) return j
  // any space
  const sp = window.lastIndexOf(" ")
  return sp >= MIN_PIECE ? sp : max
}
