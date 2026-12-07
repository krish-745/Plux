import { afterEach, describe, expect, it, vi } from 'vitest'
import { confirmBody, confirmRows, pointsToLetter, ready, toEditRows, uploadFailed, uploadTranscript, type ApiRow } from './transcript'

const row = (o: Partial<ApiRow> = {}): ApiRow => ({
  term: 1, course_code: 'MA101', credits: 6, grade_raw: 'AA', grade_points: 10, result: 'pass', in_catalogue: true, confidence: 'high', ...o
})

afterEach(() => vi.unstubAllGlobals())

describe('letters', () => {
  it('maps points to institute letters', () => {
    expect([10, 9, 8, 7, 6, 5, 4, 0].map(pointsToLetter)).toEqual(['AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'FF'])
    expect(pointsToLetter(7.5)).toBe('')
    expect(pointsToLetter(null)).toBe('')
  })
})

describe('rows', () => {
  it('flags low confidence and unknown grades, and holds Confirm until fixed', () => {
    const rows = toEditRows([row(), row({ course_code: 'XX1', confidence: 'low', notes: ['Not in our catalogue, please check.'] }), row({ grade_points: 3, grade_raw: '3' })])
    expect(rows.map((r) => r.low)).toEqual([false, true, true])
    expect(rows[2]?.grade).toBe('')
    expect(ready(rows)).toBe(false)
    rows[2]!.grade = 'DD'
    expect(ready(rows)).toBe(true)
  })
  it('shows the printed code and sends our list’s code for a matched row', () => {
    const [m, n] = toEditRows([
      row({ course_code: 'MEX04', printed_code: 'ME1102', matched: 'title', course_name: 'Engineering Mechanics', credits: 4 }),
      row({ course_code: 'ZZ9', printed_code: 'ZZ9', matched: 'none', in_catalogue: false })
    ])
    expect([m?.printed, m?.code, m?.matched, n?.matched]).toEqual(['ME1102', 'MEX04', true, false])
    expect(confirmBody([m!]).rows[0]?.course_code).toBe('MEX04')
  })
  it('sends points and pass or fail, and leaves out no-grade courses', () => {
    const rows = toEditRows([row({ grade_points: 0, grade_raw: 'FF', result: 'fail' }), row({ course_code: 'NS101', credits: 0, grade_points: null, grade_raw: 'PP' })])
    expect(confirmBody(rows)).toEqual({ rows: [{ term: 1, course_code: 'MA101', credits: 6, grade_points: 0, result: 'fail' }] })
  })
})

describe('requests', () => {
  it('uploads multipart with consent and the real file', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify({ route: 'vision', rows: [], terms_found: [], missing_terms: [] })))
    vi.stubGlobal('fetch', f)
    await uploadTranscript('U0001', new File(['%PDF-1.4'], 't.pdf', { type: 'application/pdf' }), 3)
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit]
    const body = init.body as FormData
    expect(url).toBe('/api/students/U0001/record/upload')
    expect((body.get('file') as File).name).toBe('t.pdf')
    expect(body.get('consent')).toBe('true')
    expect(body.get('current_semester')).toBe('3')
    expect(new Headers(init.headers).has('content-type')).toBe(false)
  })
  it('confirms the checked rows as json', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify({ saved: [], skipped: [] })))
    vi.stubGlobal('fetch', f)
    await confirmRows('U0001', toEditRows([row()]))
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/students/U0001/record/confirm')
    expect(JSON.parse(init.body as string).rows[0].grade_points).toBe(10)
  })
  it('words a failed upload', () => {
    expect(uploadFailed({ status: 413 })).toMatch(/15 MB/)
    expect(uploadFailed(new Error('x'))).toMatch(/couldn’t read/)
  })
})
