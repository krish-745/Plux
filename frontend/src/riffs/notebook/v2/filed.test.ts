import { afterEach, describe, expect, it, vi } from 'vitest'
import * as m from './mastery'
import { fromRow } from './api'
import * as data from './data'

/* 7.21: the server files a missed check question and a lesson line under a topic id and a home book id
 * (a course code, or the goal's id). The shelf orders topics by name and calls the goal book 'goal'. */
const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })
const MODEL = { topics: [
  { topic: 'heap', name: 'Heaps', state: 'practising', for_goal: true, goal_level: 3 },
  { topic: 'bst_delete', name: 'BST delete', state: 'not_started' },
] }
const SEM = { goal: 'Software engineer', goal_id: 'GOAL_SDE', semesters: [{ semester: 3, courses: [{ code: 'CS201', name: 'Data Structures', feeds: ['BST delete'] }] }] }
const row = (skill_id: string, home: string) => ({
  block_id: '3f2b8c1e-1d2a-4c3b-9e8f-0a1b2c3d4e5f', version: 1, kind: 'question', source_id: `chk-${skill_id}`, skill_id, author: 'verbatim',
  content: { kind: 'question', text: 'Which node replaces it?', yours: '7', right: '9', from: 'Check · Q2', home }, created_at: new Date().toISOString(),
})

afterEach(() => vi.unstubAllGlobals())

describe('server-filed notebook entries (7.21)', () => {
  it('file into the student’s own book section by topic name, and a goal home lands in the goal book', async () => {
    vi.stubGlobal('fetch', vi.fn(async (url: string) => json(url.includes('/model') ? MODEL : url.includes('/plan/semester') ? SEM : {})))
    await m.loadMastery()
    data.setLiveBooks(await m.loadBooks())

    const course = fromRow(row('bst_delete', 'CS201') as never)
    expect(course).toMatchObject({ skill: 'BST delete', home: 'CS201', kind: 'question' })
    const ds = data.BOOKS.find((b) => b.id === 'CS201')!
    expect(data.fileBook(ds, [course], data.BOOKS).sections.find((s) => s.skill === 'BST delete')?.blocks).toHaveLength(1)

    const goal = fromRow(row('heap', 'GOAL_SDE') as never)
    expect(goal).toMatchObject({ skill: 'Heaps', home: 'goal' })
    const g = data.BOOKS.find((b) => b.id === 'goal')!
    expect(data.blocksIn(g, [goal], data.BOOKS)).toHaveLength(1)
  }, 30_000)

  it('an unknown topic id stays as it came, so nothing is lost', async () => {
    expect(fromRow(row('x_unseen', 'CS999') as never).skill).toBe('x_unseen')
  })
})
