/**
 * Focus tags (BRD-22, 04b §A.4): a line Plux says can carry `<f ref="partId">word</f>`. The pointer goes to that part
 * and arrives before the word does, the way a teacher points at the board while talking. Framework-free and pure, so
 * the backend can lint the same tags and the timing is testable.
 *
 * - Timing (§A.4 rule 2): with no word timestamps, a tag's moment is its word's place in the line times the
 *   word-reveal step (52 ms a word), started 150 ms early so it lands before the word.
 * - Lint (L2, L4, L6): every ref names a part on the board, at most two tags a sentence and one a clause, and no tag
 *   points at a part that gives an open answer away.
 */

export interface Focus {
  ref: string
  /** Which word of the plain line the tag starts on, from 0. */
  word: number
  do: 'point' | 'circle' | 'underline' | 'zoom'
}
export const WORD_MS = 52
export const LEAD_MS = 150

const TAG = /<f\s+ref="([^"]+)"(?:\s+do="(point|circle|underline|zoom)")?\s*>(.*?)<\/f>/g

/** The line with its tags stripped (for speech, the transcript and the bubble), and where each tag sat. */
export function parseFocus(line: string): { text: string; tags: Focus[] } {
  const tags: Focus[] = []
  let text = ''
  let last = 0
  for (const m of line.matchAll(TAG)) {
    text += line.slice(last, m.index)
    const before = text.trim() ? text.trim().split(/\s+/).length : 0
    /* A tag that starts mid-word ("re<f>cursion</f>") belongs to that word. */
    const midWord = text.length > 0 && !/\s$/.test(text)
    tags.push({ ref: m[1]!, word: midWord ? before - 1 : before, do: (m[2] as Focus['do']) ?? 'point' })
    text += m[3]
    last = m.index! + m[0].length
  }
  text += line.slice(last)
  return { text, tags }
}
export const plain = (line: string) => parseFocus(line).text

/** When the pointer leaves for each tag, in ms from the line's first word. Never before 0. */
export function pointPlan(tags: Focus[], wordMs = WORD_MS, leadMs = LEAD_MS) {
  return tags.map((t) => ({ ref: t.ref, do: t.do, at: Math.max(0, t.word * wordMs - leadMs) }))
}

/** L2, L4 and L6 for one line. `ids` are the parts on the board; `secret` are parts that give an answer away. */
export function lintFocus(line: string, ids: Set<string>, secret: Set<string> = new Set()): string[] {
  const errs: string[] = []
  const { tags } = parseFocus(line)
  for (const t of tags) {
    if (!ids.has(t.ref)) errs.push(`points at "${t.ref}", which isn’t on the board`)
    if (secret.has(t.ref)) errs.push(`points at "${t.ref}", which gives the answer away`)
  }
  /* L4: count tags per sentence and per clause on the tagged line itself. */
  for (const sentence of line.split(/(?<=[.?!])\s+/)) {
    const n = (sentence.match(/<f\s/g) ?? []).length
    if (n > 2) errs.push('more than two focus tags in one sentence')
    for (const clause of sentence.split(/[,;:]/)) if ((clause.match(/<f\s/g) ?? []).length > 1) errs.push('more than one focus tag in one clause')
  }
  if (/<\/?f\b/.test(line.replace(TAG, ''))) errs.push('a focus tag isn’t closed')
  return errs
}
