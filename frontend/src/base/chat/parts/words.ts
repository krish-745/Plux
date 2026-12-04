// Small pure helpers the parts share: times and amounts in everyday words, citation markers, find matches.
import type { Chunk, DocKind, FindMessage } from './types'

const MIN = 60_000
const HOUR = 60 * MIN
const DAY = 24 * HOUR
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "Just now", "5 min ago", "3 h ago", "Yesterday", "Mon", "3 Dec". `now` is passed in so a render is repeatable. */
export function whenWords(at: number, now: number): string {
  const d = Math.max(0, now - at)
  if (d < MIN) return 'Just now'
  if (d < HOUR) return `${Math.floor(d / MIN)} min ago`
  const a = new Date(at)
  const n = new Date(now)
  const startOfToday = new Date(n.getFullYear(), n.getMonth(), n.getDate()).getTime()
  if (at >= startOfToday) return `${Math.floor(d / HOUR)} h ago`
  if (at >= startOfToday - DAY) return 'Yesterday'
  if (at >= startOfToday - 6 * DAY) return DAYS[a.getDay()] ?? ''
  return `${a.getDate()} ${MONTHS[a.getMonth()]}`
}

/** How full Plux's context is, said the way a person would. */
export function roomWords(used: number, total: number): { words: string; level: 'low' | 'mid' | 'high' } {
  const r = total > 0 ? used / total : 0
  if (r < 0.4) return { words: 'Plenty of room', level: 'low' }
  if (r < 0.75) return { words: 'About half used', level: 'mid' }
  if (r < 0.95) return { words: 'Nearly full', level: 'high' }
  return { words: 'Full: older messages fold away', level: 'high' }
}

export const MATCH_WORDS: Record<Chunk['match'], string> = { close: 'Close match', related: 'Related', loose: 'Loose match' }

export const KIND: Record<DocKind, { icon: string; word: string }> = {
  pdf: { icon: 'checked-doc', word: 'PDF' },
  note: { icon: 'notes', word: 'Note' },
  slides: { icon: 'board', word: 'Slides' },
  page: { icon: 'book', word: 'Page' },
  web: { icon: 'globe', word: 'Web page' }
}

/** Text with `[1]` or `[1, 2]` markers, split into words and citation numbers. */
export type Piece = { text: string } | { cite: number[] }
export function splitCitations(text: string): Piece[] {
  const out: Piece[] = []
  const re = /\[(\d+(?:\s*,\s*\d+)*)\]/g
  let last = 0
  for (let m = re.exec(text); m; m = re.exec(text)) {
    if (m.index > last) out.push({ text: text.slice(last, m.index) })
    out.push({ cite: (m[1] ?? '').split(',').map((s) => Number(s.trim())) })
    last = m.index + m[0].length
  }
  if (last < text.length) out.push({ text: text.slice(last) })
  return out
}

/** Every place `query` appears in the messages, in reading order (case-insensitive). */
export type Match = { msg: string; start: number; end: number }
export function findMatches(msgs: readonly FindMessage[], query: string): Match[] {
  const q = query.trim().toLowerCase()
  if (!q) return []
  const out: Match[] = []
  for (const m of msgs) {
    const t = m.text.toLowerCase()
    for (let i = t.indexOf(q); i !== -1; i = t.indexOf(q, i + q.length)) out.push({ msg: m.id, start: i, end: i + q.length })
  }
  return out
}
