/* T264 / T279 C34, C36, C37: the Arena's live adapters, marking and refusal words. */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/api/client'
import { MOCK } from './arena'
import { answerRapid, asLive, detailOf, gradeMock, gradesOf, isLivePaper, isRight, paperGrading, paperRoom, deskError, deskQuestions, isClosedPaper, paperAfter409, toPastResults, checkDesk, finishDesk, markLive, mockAnswers, pickText, rightText, saveableLive, sprintLive, submitError, submitLive, toMockQuestions, toRapidStep, writeError, type LiveQ } from './arenaApi'

const envelope = {
  minutes: 20,
  ready: true,
  questions: [
    { item_id: 'a', format: 'mcq', text: 'Pick one', options: ['x', 'y'], topic_name: 'Heaps', sources: [{ label: 'Past paper' }] },
    { item_id: 'n', format: 'numeric', text: 'How many?', stem: 'A train has 14 stops.', options: null, topic_name: 'Counting' },
    { item_id: 'm', format: 'msq', text: 'Pick several', options: ['p', 'q'] }
  ]
}

afterEach(() => vi.unstubAllGlobals())

describe('the live mock as questions', () => {
  it('keeps picks and typed numbers, drops pick-several, joins a stem to its text', () => {
    const qs = toMockQuestions(envelope)
    expect(qs.map((q) => [q.id, q.format])).toEqual([['a', 'mcq'], ['n', 'numeric']])
    expect(qs[1]!.options).toEqual([])
    expect(qs[1]!.q).toBe('A train has 14 stops.\n\nHow many?')
    expect(qs[0]!.source).toBe('Past paper')
  })
  it('a closed mock has no questions', () => {
    expect(toMockQuestions({ ready: false, questions: [], why: 'practise 3 topics' })).toEqual([])
  })
  it('C34: only the scheduled mock is live; a paper mock never is', () => {
    expect(isLivePaper(undefined)).toBe(true)
    expect(isLivePaper('oa')).toBe(true)
    expect(isLivePaper('os-midsem')).toBe(false)
  })
  it('round 3: the OS paper hash maps to the server’s paper room; anything else has none', () => {
    expect(paperRoom('os-midsem')).toBe('osmid')
    expect(paperRoom(undefined)).toBeNull()
    expect(paperRoom('oa')).toBeNull()
  })
})

describe('the answers it posts', () => {
  const qs = toMockQuestions(envelope)
  it('an index for a pick, the trimmed text for a number, null for a blank', () => {
    expect(mockAnswers(qs, { a: 1, n: ' 14 ' })).toEqual([{ item_id: 'a', response: 1 }, { item_id: 'n', response: '14' }])
    expect(mockAnswers(qs, { n: '   ' })).toEqual([{ item_id: 'a', response: null }, { item_id: 'n', response: null }])
  })
  it('never posts a sample mock', async () => {
    const fetch = vi.fn()
    vi.stubGlobal('fetch', fetch)
    await expect(submitLive({ live: false, qs: asLive(MOCK) }, { m1: 0 }, 60)).rejects.toThrow(/sample/)
    expect(fetch).not.toHaveBeenCalled()
  })
  it('posts a live mock with whole seconds', async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ results: [] }), { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    await submitLive({ live: true, qs }, { a: 0, n: '14' }, 61.6)
    const [url, init] = fetch.mock.calls[0]!
    expect(String(url)).toMatch(/\/api\/students\/[^/]+\/mock\/answers$/)
    expect(JSON.parse(init.body)).toEqual({ answers: [{ item_id: 'a', response: 0 }, { item_id: 'n', response: '14' }], seconds: 62 })
  })
})

describe('round 3: a past paper', () => {
  const qs = toMockQuestions({ questions: [{ item_id: 'p1', format: 'mcq', text: 'Pick', options: ['x', 'y'], skill: 'Paging' }] })
  it('posts to its own route, picks only, whole seconds', async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ right: 1, of: 1, results: [{ item_id: 'p1', correct: true, answer: 'B. y', answer_index: 1, solution: null }] }), { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    const g = await submitLive({ live: true, qs, room: 'osmid' }, { p1: 1 }, 30.4)
    const [url, init] = fetch.mock.calls[0]!
    expect(String(url)).toMatch(/\/arena\/paper\/osmid\/submit$/)
    expect(JSON.parse(init.body)).toEqual({ answers: [{ item_id: 'p1', response: 1 }], seconds: 30 })
    expect(gradeMock(qs, { p1: 1 }, g)[0]!.right).toBe(1)
  })
  it('a wrong pick takes the right option from the server’s index, and a null correct is wrong', () => {
    const g = paperGrading({ right: 0, of: 1, results: [{ item_id: 'p1', correct: null, answer: 'y', answer_index: 1, solution: 's' }] })
    expect(g.results![0]!.correct).toBe(false)
    const graded = gradeMock(qs, { p1: 0 }, g)
    expect(graded[0]!.right).toBe(1)
    expect(rightText(graded[0]!)).toBe('y')
  })
  it('a 403 (not served here) asks for a reload', () => {
    expect(submitError(new ApiError(403, '/x', JSON.stringify({ detail: 'that question was not served in this room' })))).toMatch(/not served.*Reload/)
  })
})

describe('marking by the server', () => {
  const qs = toMockQuestions(envelope)
  const grading = { results: [{ item_id: 'a', correct: false, answer: 'A. x' }, { item_id: 'n', correct: true, answer: '14', solution: '14 stops, so 14.' }] }
  it('a typed number is right when the server says so, and shows its answer', () => {
    const graded = gradeMock(qs, { a: 1, n: '14.0' }, grading)
    const grades = gradesOf(grading)
    expect(isRight(graded[1]!, { n: '14.0' }, grades)).toBe(true)
    expect(rightText(graded[1]!)).toBe('14')
    expect(graded[1]!.why).toBe('14 stops, so 14.')
    expect(rightText(graded[0]!)).toBe('x')
    expect(markLive(graded, { a: 1, n: '14.0' }, grades)).toEqual({ right: 1, of: 2, wrong: ['a'] })
  })
  it('an unanswered item has no result and counts as wrong', () => {
    const grades = gradesOf({ results: [grading.results[1]!] })
    expect(markLive(qs, { n: '14' }, grades).wrong).toEqual(['a'])
    expect(rightText(gradeMock(qs, { n: '14' }, { results: [grading.results[1]!] })[0]!)).toBeNull()
  })
  it('the sample marks by its own key, numbers never by index', () => {
    const live = asLive(MOCK)
    const allRight = Object.fromEntries(MOCK.map((q) => [q.id, q.right]))
    expect(markLive(live, allRight, null)).toEqual({ right: 5, of: 5, wrong: [] })
    const typed: LiveQ = { ...live[0]!, format: 'numeric', right: 0 }
    expect(isRight(typed, { [typed.id]: 0 }, null)).toBe(false)
  })
  it('saves wrong or flagged, and a weak run opens a sprint', () => {
    const grades = gradesOf(grading)
    expect(saveableLive(qs, {}, ['n'], grades).map((q) => q.id)).toEqual(['a', 'n'])
    expect(sprintLive(qs, {}, { a: false, n: false })).toEqual({ skill: 'Heaps', days: 4 })
    expect(sprintLive(qs, {}, { a: true, n: true })).toBeNull()
  })
  it('says what the student gave', () => {
    expect(pickText(qs[0]!, 1)).toBe('y')
    expect(pickText(qs[1]!, ' 7 ')).toBe('7')
    expect(pickText(qs[1]!, '')).toBeNull()
  })
})

describe('a failed submit, said plainly', () => {
  it('409 carries the server’s why', () => {
    const e = new ApiError(409, '/x', JSON.stringify({ detail: 'The mock test unlocks once you’ve practised 3 topics.' }))
    expect(submitError(e)).toMatch(/can't mark this mock yet\. The mock test unlocks/)
  })
  it('400 asks for a reload', () => {
    expect(submitError(new ApiError(400, '/x', JSON.stringify({ detail: 'z isn’t part of this mock test' })))).toMatch(/Reload the mock/)
  })
  it('a dropped line keeps the answers', () => {
    expect(submitError(new TypeError('fetch failed'))).toMatch(/isn’t answering.*still here/)
  })
  it('reads FastAPI’s detail as a string, a 422 list or an object', () => {
    expect(detailOf('{"detail":"no"}')).toBe('no')
    expect(detailOf('{"detail":[{"msg":"bad bid"}]}')).toBe('bad bid')
    expect(detailOf('{"detail":{"status":"short_slots"}}')).toBe('short_slots')
    expect(detailOf('Internal Server Error')).toBe('Internal Server Error')
    expect(writeError(new ApiError(404, '/g', '{"detail":"GATE draft mock is disabled"}'))).toBe('Not saved (error 404). GATE draft mock is disabled')
  })
})

describe('rapid fire', () => {
  const next = {
    done: false,
    reason: 'it weighs a lot for your goal',
    topic: { skill: 'dsu', name: 'Disjoint sets' },
    progress: { asked: 2, min: 3, max: 8 },
    question: { item_id: 'q1', format: 'numeric', text: 'How many sets?', stem: null, options: null, sources: [{ label: 'Made by AI' }] }
  }
  it('reads the next question, numeric included', () => {
    const s = toRapidStep(next)
    expect(s.done).toBe(false)
    expect(s.q).toMatchObject({ item_id: 'q1', format: 'numeric', text: 'How many sets?', topic: 'Disjoint sets', source: 'Made by AI', live: true })
  })
  it('a finished round is done, with what it set', () => {
    const s = toRapidStep({ done: true, reason: 'settled', progress: { asked: 3, min: 3, max: 8 }, week_one: { tested_items: 3, replanned: true } })
    expect(s).toMatchObject({ done: true, q: null, weekOne: { tested_items: 3 } })
  })
  it('a pick with no options is not guessed at', () => {
    const s = toRapidStep({ ...next, question: { ...next.question, format: 'mcq' } })
    expect(s.q).toBeNull()
    expect(s.done).toBe(false) // review fix 4: the round isn't over
    expect(s.reason).toBe('unreadable')
  })
  it('never posts a pick on a sample question', async () => {
    const fetch = vi.fn()
    vi.stubGlobal('fetch', fetch)
    await expect(answerRapid({ item_id: 's1', format: 'mcq', text: 't', options: ['a'], topic: '', source: '', live: false }, 0)).rejects.toThrow(/sample/)
    expect(fetch).not.toHaveBeenCalled()
  })
  it('posts a typed answer trimmed, and Don’t know with no response', async () => {
    const fetch = vi.fn().mockImplementation(async () => new Response('{"correct":true}', { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    const q = toRapidStep(next).q!
    await answerRapid(q, ' 14 ', { seconds: 7.4 })
    await answerRapid(q, '14', { dontKnow: true })
    expect(JSON.parse(fetch.mock.calls[0]![1].body)).toEqual({ item_id: 'q1', response: '14', dont_know: false, seconds: 7 })
    expect(JSON.parse(fetch.mock.calls[1]![1].body)).toEqual({ item_id: 'q1', response: null, dont_know: true, seconds: 0 })
  })
})

describe('round 3: the desk and the record', () => {
  it('a desk question keeps its key on the server and joins its stem', () => {
    expect(deskQuestions([{ item_id: 'x', text: 'Q', stem: 'S', options: ['a', 'b'], skill: 'BST', source: 'T' }, { item_id: 'y', text: 'no options', stem: null, options: [], skill: '', source: '' }]))
      .toEqual([{ id: 'x', skill: 'BST', q: 'S\n\nQ', options: ['a', 'b'], right: -1, why: '', source: 'T', hints: ['', ''] }])
  })
  it('check and finish send only the fields the server takes; a shown try sends no response; hints are 0 to 3', async () => {
    const fetch = vi.fn().mockImplementation(async () => new Response('{}', { status: 200 }))
    vi.stubGlobal('fetch', fetch)
    await checkDesk('trees', 'x', 1, true)
    await finishDesk('trees', [{ item_id: 'x', response: 1, shown: true, hints: 5 }])
    expect(JSON.parse(fetch.mock.calls[0]![1].body)).toEqual({ item_id: 'x', response: null, shown: true })
    expect(JSON.parse(fetch.mock.calls[1]![1].body)).toEqual({ tries: [{ item_id: 'x', response: null, shown: true, hints: 3 }] })
  })
  it('a 409 or 403 on the desk says to reopen it; a dropped line keeps the answer', () => {
    expect(deskError(new ApiError(409, '/x', JSON.stringify({ detail: 'open this room first' })), 'checked')).toMatch(/^Not checked\. open this room first.*open the desk again/)
    expect(deskError(new TypeError('fetch failed'), 'saved')).toMatch(/isn’t answering.*still here/)
  })
  it('the record as Past results: newest first, an open run left out, practice said', () => {
    const out = toPastResults([
      { id: 'a', room: 'oa', title: 'OA', state: 'counted', headline: '6 of 8 right.', at: '2026-12-01T00:00:00Z' },
      { id: 'b', room: 'osmid', title: 'Paper', state: 'practice', headline: '0 of 5 right.', at: '2026-12-02T00:00:00Z' },
      { id: 'c', room: 'sprint', title: 'Sprint', state: 'live', headline: '', at: '2026-12-03T00:00:00Z' }
    ])
    expect(out.map((r) => [r.id, r.agreed])).toEqual([['b', '0 of 5 right. Practice.'], ['a', '6 of 8 right.']])
  })
})

describe('review fix 2: a closed paper', () => {
  it('only a 409 on a paper counts as closed', () => {
    const e = new ApiError(409, '/x', '{}')
    expect(isClosedPaper(e, 'osmid')).toBe(true)
    expect(isClosedPaper(e, null)).toBe(false)
    expect(isClosedPaper(new ApiError(403, '/x', '{}'), 'osmid')).toBe(false)
  })
  it('a record that doesn’t load, or an older run, says it may already be marked', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('fetch failed')))
    expect(await paperAfter409('osmid', Date.now())).toMatch(/may already be marked/)
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ played: [{ id: 'o', room: 'osmid', title: 'P', state: 'practice', headline: 'old.', at: '2026-11-01T00:00:00Z' }] }), { status: 200 })))
    expect(await paperAfter409('osmid', Date.now())).toMatch(/may already be marked/)
  })
})
