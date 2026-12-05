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

/** The one upload call. A file goes as multipart; the server's own words for each refusal come back as a line to show. */
export interface UploadOut { id: string; filename: string; media_type: string; text: string; message: string | null }
export class UploadError extends Error {
  constructor(public code: 'consent' | 'off' | 'big' | 'type' | 'utf8' | 'down', line: string) { super(line) }
}
export async function uploadNote(file: File, onProgress?: (done: number) => void): Promise<UploadOut> {
  const form = new FormData()
  form.append('file', file)
  return new Promise<UploadOut>((resolve, reject) => {
    const x = new XMLHttpRequest()
    x.open('POST', `${base()}/uploads`)
    x.upload.onprogress = (e) => e.lengthComputable && onProgress?.(e.loaded / e.total)
    x.onerror = () => reject(new UploadError('down', 'The server could not be reached. Nothing was uploaded.'))
    x.onload = () => {
      if (x.status === 201) return resolve(JSON.parse(x.responseText) as UploadOut)
      const s = x.status
      if (s === 428) return reject(new UploadError('consent', 'Uploads need your OK first.'))
      if (s === 404) return reject(new UploadError('off', 'Uploads are switched off on this server.'))
      if (s === 413) return reject(new UploadError('big', 'That file is too big for the server (192 KB).'))
      if (s === 415) return reject(new UploadError('type', 'Only text notes (.txt, .md) and photos (PNG, JPEG, WebP) can be uploaded.'))
      if (s === 422) return reject(new UploadError('utf8', 'That text file is not UTF-8, so it could not be read.'))
      reject(new UploadError('down', 'The upload did not go through. Try again.'))
    }
    x.send(form)
  })
}
export const giveConsent = (consented: boolean) => post<{ consented: boolean }>(`${base()}/consent`, { consented })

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
    text: str(c.text) || (upload ? `${upload}: no text was read from this file` : ''),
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
