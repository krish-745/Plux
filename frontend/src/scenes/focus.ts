/**
 * Focus tags (BRD-22, BT-07, BT-09, R-044). A beat's line can name a part of the drawing right before a word:
 *
 *   "Smaller goes [[n3]]left, bigger goes [[n10]]right."
 *
 * When the board reaches a tagged word, the pencil travels to that part and settles, the part lights, and only then
 * does the word appear. The pointer leads the voice, never the other way round. A tag names a part id; the validator
 * rejects one that names a part the scene doesn't have.
 */
const TAG = /\[\[([A-Za-z0-9_-]+)\]\]/g

/** The line as it is said and written: tags out, words in order, and which part (if any) each word points at. */
export function parseFocus(say: string): { plain: string; words: string[]; at: (string | null)[] } {
  const words: string[] = []
  const at: (string | null)[] = []
  for (const raw of say.split(' ')) {
    let id: string | null = null
    const word = raw.replace(TAG, (_, t: string) => ((id = t), ''))
    if (!word) continue
    words.push(word)
    at.push(id)
  }
  return { plain: words.join(' '), words, at }
}

export const stripFocus = (say: string) => parseFocus(say).plain

export const focusIds = (say: string) => [...say.matchAll(TAG)].map((m) => m[1]!)

/** How long the pencil gets to reach a part and settle before its word, at 1x. Over the pencil's 240 ms glide. */
export const LEAD = 300

/**
 * The beat's timeline, at 1x: when the pointer leaves for each tagged part and when each word lands.
 * Pure, so the order (point, then word) is tested without a clock.
 */
export function focusTimeline(say: string, word = 52, lead = LEAD) {
  const { words, at } = parseFocus(say)
  const events: ({ t: number; kind: 'point'; id: string } | { t: number; kind: 'word'; i: number })[] = []
  let t = 0
  words.forEach((_, i) => {
    const id = at[i]
    if (id) {
      events.push({ t, kind: 'point', id })
      t += lead
    }
    events.push({ t, kind: 'word', i })
    t += word
  })
  return events
}
