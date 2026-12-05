/**
 * Notebook v1 on the real backend (prototype/api/notebook.py): blocks are saved per student as versions, so a save,
 * an edit and a remove each reach the server. The shelf's books, skills, dots and class notes stay the sample: the
 * notebook never writes mastery (NB-06), and the backend has no routes for them.
 */
import { api, get, post, sid } from '@/api/client'
import type { Blk, By, Kind, Version } from './data'
import { BOOKS } from './data'

export interface ApiBlockRow {
  block_id: string
  version: number
  kind: 'text' | 'scene' | 'question' | 'citation' | 'own words'
  source_id: string | null
  skill_id: string | null
  author: 'student' | 'plux' | 'verbatim'
  content: Record<string, unknown>
  created_at: string
}

const base = () => `/api/students/${encodeURIComponent(sid())}/notebook`
const AUTHOR: Record<By, ApiBlockRow['author']> = { you: 'student', plux: 'plux', saved: 'verbatim' }
const BY: Record<ApiBlockRow['author'], By> = { student: 'you', plux: 'plux', verbatim: 'saved' }

export const listBlocks = () => get<ApiBlockRow[]>(base())
export const listHistory = () => get<ApiBlockRow[]>(`${base()}/history`)
export const deleteBlock = (id: string) => api<{ deleted: string }>(`${base()}/${id}`, { method: 'DELETE' })

const str = (v: unknown) => (typeof v === 'string' ? v : undefined)

/** A block as the server stores it: the page's own fields ride in `content`, so nothing is lost on reload. */
export function toRow(b: Blk, what: string) {
  const { id: _id, at: _at, fresh: _f, skill, src, by, kind, ...rest } = b
  return {
    kind: kind === 'own' ? 'own words' : kind === 'side' ? 'text' : kind,
    source_id: src,
    skill_id: skill,
    author: AUTHOR[by],
    content: { ...rest, ui: kind, what },
  }
}
export const saveBlock = (b: Blk, what: string, blockId?: string) =>
  post<ApiBlockRow>(base(), { ...toRow(b, what), block_id: blockId ?? null })

const minutesAgo = (iso: string) => Math.max(0, (Date.now() - new Date(iso).getTime()) / 60000)
export function whenWord(iso: string) {
  const m = minutesAgo(iso)
  if (m < 60) return 'Just now'
  if (m < 1440) return 'Today'
  if (m < 2880) return 'Yesterday'
  return new Date(iso).toLocaleDateString(undefined, { weekday: 'long' })
}

/** A stored row back into the page's block. Uploaded notes (no `ui` field) show as plain lines. */
export function fromRow(r: ApiBlockRow): Blk {
  const c = r.content
  const ui = (str(c.ui) ?? (r.kind === 'own words' ? 'own' : r.kind)) as Kind
  const upload = str(c.filename)
  return {
    id: r.block_id,
    kind: ui,
    src: r.source_id ?? r.block_id,
    skill: r.skill_id,
    home: str(c.home) ?? BOOKS[0]!.id,
    by: BY[r.author],
    text: str(c.text) ?? '',
    from: str(c.from) ?? (upload ? `Uploaded ${upload}` : 'Saved'),
    at: minutesAgo(r.created_at),
    cite: str(c.cite),
    scene: str(c.scene) as Blk['scene'],
    yours: str(c.yours),
    right: str(c.right),
    options: Array.isArray(c.options) ? (c.options as string[]) : undefined,
    answer: typeof c.answer === 'number' ? c.answer : undefined,
    due: str(c.due),
  }
}

/** Every version row, oldest first, as the History list: numbered 1, 2, 3... across the whole notebook. */
export function versionsOf(rows: ApiBlockRow[]): (Version & { blk: string })[] {
  return rows
    .map((r, i) => ({
      n: i + 1,
      what: str(r.content.what) ?? (r.version > 1 ? 'Edited a note' : 'Saved a note'),
      who: BY[r.author],
      when: whenWord(r.created_at),
      book: str(r.content.home) ?? BOOKS[0]!.id,
      blk: r.block_id,
    }))
    .reverse()
}
