/**
 * Transcript upload client (T205), shared by onboarding's grades step and You -> Record import.
 * POST /api/students/{sid}/record/upload reads a PDF or photo into proposed rows (saves nothing); the student checks
 * them, then POST /api/students/{sid}/record/confirm saves the checked rows. Maths in the backend: transcript_read.py.
 */
import { api } from '@/api/client'

/** The institute's letters, best first. Points match LETTER_POINTS in prototype/api/transcript_read.py. */
export const LETTERS = ['AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'FF'] as const
export type Letter = (typeof LETTERS)[number]
export const LETTER_POINTS: Record<Letter, number> = { AA: 10, AB: 9, BB: 8, BC: 7, CC: 6, CD: 5, DD: 4, FF: 0 }
export const letterToPoints = (l: string): number | null => (l in LETTER_POINTS ? LETTER_POINTS[l as Letter] : null)
/** The letter for whole grade points, or '' when no institute letter has that value (the student picks one). */
export const pointsToLetter = (p: number | null | undefined): Letter | '' =>
  LETTERS.find((l) => LETTER_POINTS[l] === p) ?? ''

export const ACCEPT = 'application/pdf,image/*'
export const MAX_BYTES = 15 * 1024 * 1024

/** One row as the backend proposes it (transcript_read.Row). */
export interface ApiRow {
  term: number | null
  course_code: string
  course_name?: string
  credits: number | null
  grade_raw: string
  grade_points: number | null
  result: string
  in_catalogue: boolean
  confidence: 'high' | 'low'
  notes?: string[]
  /** the code as printed on the transcript; course_code is our list's code when the row matched */
  printed_code?: string
  matched?: 'code' | 'title' | 'none'
}
export interface UploadOut {
  route: string
  rows: ApiRow[]
  terms_found: number[]
  missing_terms: number[]
  message?: string
}

/** One row as the student edits it. */
export interface EditRow {
  id: number
  term: number | null
  /** the code saved on Confirm: our list's code when matched, else what the student typed or the file printed */
  code: string
  /** the code as printed on the transcript, shown to the student */
  printed: string
  /** matched to a course in our list: the code isn't edited, the title is ours */
  matched: boolean
  name: string
  credits: number | null
  grade: Letter | ''
  /** printed on the transcript, shown when no letter could be matched */
  raw: string
  /** a pass/no-pass course (NSS, NCC): no grade points, nothing to confirm */
  noGrade: boolean
  low: boolean
  notes: string[]
}

export function toEditRows(rows: ApiRow[]): EditRow[] {
  return rows.map((r, id) => {
    const grade = pointsToLetter(r.grade_points)
    const noGrade = r.grade_points == null && (r.result === 'pass' || r.result === 'fail') && r.credits === 0
    const notes = [...(r.notes ?? [])]
    if (!noGrade && !grade && r.grade_points != null && !notes.some((n) => /grade/i.test(n))) notes.push('Pick the letter grade, please')
    return {
      id, term: r.term, code: r.course_code, printed: r.printed_code || r.course_code,
      matched: r.matched ? r.matched !== 'none' : r.in_catalogue, name: r.course_name ?? '', credits: r.credits, grade, raw: r.grade_raw,
      noGrade, low: r.confidence === 'low' || (!noGrade && !grade), notes
    }
  })
}

/** What still blocks Confirm on a row; null when it's ready. */
export function problem(r: EditRow): string | null {
  if (r.noGrade) return null
  if (!r.code.trim()) return 'Course code missing'
  if (!r.term) return 'Pick a semester'
  if (r.credits == null || r.credits < 0) return 'Credits missing'
  if (!r.grade) return 'Pick a grade'
  return null
}
export const ready = (rows: EditRow[]) => rows.filter((r) => !r.noGrade).length > 0 && rows.every((r) => problem(r) === null)

export const fileTooBig = (f: File) => f.size > MAX_BYTES

const at = (sid: string) => `/api/students/${encodeURIComponent(sid)}/record`

/** Send the file for reading. `consent` must be true: the backend answers 428 without it. */
export function uploadTranscript(sid: string, file: File, currentSemester?: number): Promise<UploadOut> {
  const body = new FormData()
  body.append('file', file, file.name)
  body.append('consent', 'true')
  if (currentSemester && currentSemester > 0) body.append('current_semester', String(currentSemester))
  return api<UploadOut>(`${at(sid)}/upload`, { method: 'POST', body })
}

export interface ConfirmOut { saved: unknown[]; skipped: { term: number; course_code: string; reason: string }[] }

/** The rows as POST /record/confirm wants them: grade points 0..10, result pass or fail from the points. */
export function confirmBody(rows: EditRow[]) {
  return {
    rows: rows.filter((r) => !r.noGrade && problem(r) === null).map((r) => {
      const points = letterToPoints(r.grade) as number
      return { term: r.term as number, course_code: r.code.trim().toUpperCase(), credits: r.credits as number, grade_points: points, result: points >= 4 ? 'pass' : 'fail' }
    })
  }
}
export const confirmRows = (sid: string, rows: EditRow[]) => api<ConfirmOut>(`${at(sid)}/confirm`, { method: 'POST', json: confirmBody(rows) })

/** A friendly line for a failed upload, from the backend's status (428, 413, 415) or nothing at all. */
export function uploadFailed(e: unknown): string {
  const status = (e as { status?: number })?.status
  if (status === 413) return 'That file is over 15 MB. Try a smaller photo or the PDF.'
  if (status === 415) return 'I can read a PDF or a photo (JPEG, PNG, WebP).'
  if (status === 428) return 'I need your OK to send the file to the AI model.'
  return 'I couldn’t read that file.'
}
