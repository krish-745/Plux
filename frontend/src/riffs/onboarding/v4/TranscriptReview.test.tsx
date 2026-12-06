// @vitest-environment happy-dom
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, describe, expect, it } from 'vitest'
import { TranscriptReview } from './TranscriptReview'
import { ready, toEditRows, type ApiRow, type EditRow } from './transcript'

;(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true

const api = (o: Partial<ApiRow>): ApiRow => ({
  term: 1, course_code: 'MEX04', printed_code: 'ME1102', matched: 'title', course_name: 'Engineering Mechanics', credits: 4,
  grade_raw: 'AA', grade_points: 10, result: 'pass', in_catalogue: true, confidence: 'high', notes: [], ...o
})

let host: HTMLDivElement
afterEach(() => host?.remove())

function draw(rows: EditRow[], edits: Partial<EditRow>[] = []) {
  host = document.createElement('div')
  document.body.append(host)
  act(() => createRoot(host).render(<TranscriptReview rows={rows} onEdit={(_, p) => edits.push(p)} onDrop={() => {}} />))
  return host
}

describe('TranscriptReview', () => {
  it('shows the title and the printed code for a matched row, with no code box', () => {
    const el = draw(toEditRows([api({})]))
    expect(el.querySelector('.tr-title')?.textContent).toBe('Engineering Mechanics')
    expect(el.querySelector('.tr-code')?.textContent).toBe('ME1102')
    expect(el.querySelector('.tr-code-field')).toBeNull()
    expect(el.querySelector('[data-low]')).toBeNull()
  })

  it('keeps the code editable on a flagged match, so a wrong match can be fixed', () => {
    const el = draw(toEditRows([api({ confidence: 'low', notes: ['Matched by name to Engineering Mechanics. Right course?'] })]))
    expect(el.querySelector<HTMLInputElement>('.tr-code-field input')?.value).toBe('MEX04')
  })

  it('flags an unmatched row with its note and an editable code, and Confirm waits for a grade', () => {
    const rows = toEditRows([api({ course_code: 'ZZ9', printed_code: 'ZZ9', matched: 'none', in_catalogue: false, course_name: 'Made Up', confidence: 'low', notes: ['Not in our course list. Fix the code or drop it'], grade_points: 7.5, grade_raw: '7.5' })])
    const edits: Partial<EditRow>[] = []
    const el = draw(rows, edits)
    expect(el.querySelector('.tr-row')?.hasAttribute('data-low')).toBe(true)
    expect(el.querySelector('.tr-notes')?.textContent).toContain('Not in our course list')
    expect(el.querySelector<HTMLInputElement>('.tr-code-field input')?.value).toBe('ZZ9')
    expect([...el.querySelectorAll('label .tr-label')].map((x) => x.textContent)).toEqual(['Code', 'Semester', 'Credits', 'Grade'])
    expect(ready(rows)).toBe(false)
  })
})
