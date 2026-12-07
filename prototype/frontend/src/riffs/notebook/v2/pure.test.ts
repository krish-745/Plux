import { describe, expect, it } from 'vitest'
import { BOOKS, START, fileBook, type Blk } from './data'
import { MAX_BLOCKS, propose, shorten, staleOf, targetWords } from './proposal'
import { notebookMarkdown } from './export'
import { turnToBlk } from './turn'
import { unitsOf } from './units'

const blk = (o: Partial<Blk> & { id: string }): Blk => ({ kind: 'text', src: o.id, skill: null, home: 'ds', by: 'saved', text: 'x', from: 'f', at: 0, ...o })

describe('units (NB-03, NB-10)', () => {
  const ds = BOOKS.find((b) => b.id === 'ds')!
  it('groups a course unit by unit, in syllabus order', () => {
    const f = fileBook(ds, START.map((b) => ({ ...b })), BOOKS)
    const g = unitsOf(ds, f.sections)
    expect(g.map((x) => x.unit)).toEqual(['Unit 3', 'Unit 4'])
    expect(g[0]!.sections.map((s) => s.skill)).toEqual(['BST insert', 'BST delete', 'Traversals', 'AVL rotations'])
  })
  it('files a skill with no unit under Other, last', () => {
    const book = { ...ds, order: ['Mystery', ...ds.order] }
    const g = unitsOf(book, book.order.map((skill) => ({ skill, blocks: [] as Blk[] })))
    expect(g.map((x) => x.unit)).toEqual(['Unit 3', 'Unit 4', 'Other'])
    expect(g.at(-1)!.sections[0]!.skill).toBe('Mystery')
  })
  it('a goal or a mix is one flat group', () => {
    const goal = BOOKS.find((b) => b.kind === 'goal')!
    expect(unitsOf(goal, goal.order.map((skill) => ({ skill })))).toHaveLength(1)
    expect(unitsOf(goal, [])).toEqual([])
  })
})

describe('saving what Plux said (NB-01, NB-10)', () => {
  it('a turn with citations is one citation block, word for word, filed under the first retrieved skill', () => {
    const b = turnToBlk({ id: 't9', text: 'Rotate at the first node out of balance.', cites: ['cn-14', 'cn-13'], skills: ['AVL rotations', 'Traversals'] })
    expect(b).toMatchObject({ kind: 'citation', by: 'saved', src: 't9', skill: 'AVL rotations', home: 'ds', cite: 'cn-14', cites: ['cn-14', 'cn-13'] })
  })
  it('a turn with none is text, and with no skill it is Loose', () => {
    const b = turnToBlk({ id: 't1', text: 'Hello', cites: [], skills: [] })
    expect(b).toMatchObject({ kind: 'text', by: 'saved', skill: null })
    expect(b.cites).toBeUndefined()
  })
  it('a /btw side answer is a citation too: no sixth kind', () => {
    expect(turnToBlk({ id: 'b1', text: 'x', cites: ['cn-1'], skills: [], side: true }).kind).toBe('citation')
  })
})

describe('edit-by-asking (NB-05, NB-10)', () => {
  const avl = START.find((b) => b.id === 'b9')!
  it('names what a request is about', () => {
    expect(targetWords('make the trees part shorter')).toEqual(['tree'])
  })
  it('shortens by cutting the longest middle sentence', () => {
    const p = shorten(avl.text)!
    expect(p.filter((x) => x.op === 'cut')).toHaveLength(1)
    expect(p.filter((x) => x.op !== 'cut').map((x) => x.t).join('')).toBe('An AVL tree rebalances with rotations. Left-left needs a right rotation.')
  })
  it('one request makes ONE proposal for one notebook', () => {
    const r = propose('make the tree part shorter', { id: 'ds', title: 'Data Structures' }, [avl])
    expect(r.ok).toBe(true)
    if (r.ok) expect(r.proposal).toMatchObject({ book: 'ds', source: 'sample', items: [{ id: 'b9' }] })
  })
  it('never carries more than 8 blocks', () => {
    const many = Array.from({ length: 12 }, (_, i) => blk({ id: `m${i}`, text: 'Trees are neat. Trees are kind of a lot to remember all at once. Trees end.' }))
    const r = propose('make the trees shorter', { id: 'ds', title: 'DS' }, many)
    expect(r.ok && r.proposal.items.length).toBe(MAX_BLOCKS)
    expect(r.ok && r.proposal.matched).toBe(12)
  })
  it('says so when nothing matches, and leaves citations and mistakes alone', () => {
    expect(propose('make the graphs part shorter', { id: 'ds', title: 'DS' }, [avl])).toMatchObject({ ok: false })
    const q = blk({ id: 'q', kind: 'question', text: 'Trees. Trees are many. And Trees end.' })
    expect(propose('make the trees shorter', { id: 'ds', title: 'DS' }, [q])).toMatchObject({ ok: false })
  })
  it('asks for nothing it cannot do', () => {
    expect(propose('translate this', { id: 'ds', title: 'DS' }, [avl])).toMatchObject({ ok: false })
  })
  it('is dropped as out of date when a block changed or went', () => {
    const r = propose('make the tree part shorter', { id: 'ds', title: 'DS' }, [avl])
    if (!r.ok) throw new Error('no proposal')
    expect(staleOf(r.proposal, [avl])).toBe(false)
    expect(staleOf(r.proposal, [{ ...avl, text: avl.text + ' More.' }])).toBe(true)
    expect(staleOf(r.proposal, [{ ...avl, removed: true }])).toBe(true)
    expect(staleOf(r.proposal, [])).toBe(true)
  })
})

describe('Download my notebook', () => {
  const md = notebookMarkdown(START.map((b) => ({ ...b })), BOOKS, new Date('2026-12-06T10:00:00Z'))
  it('is one Markdown file with every block once, grouped course, unit, skill', () => {
    expect(md).toContain('# My notebook')
    expect(md).toContain('14 blocks')
    expect(md).toContain('## Data Structures')
    expect(md).toContain('### Unit 3')
    expect(md).toContain('#### AVL rotations')
    for (const b of START) expect(md.split(b.text).length - 1).toBe(1)
  })
  it('keeps Loose lines, quotes and sources', () => {
    expect(md).toContain('ask about tries in the tutorial')
    expect(md).toContain('> Building a heap bottom-up')
    expect(md).toContain('Source: Lec 14')
  })
  it('leaves out what was removed', () => {
    const out = notebookMarkdown([blk({ id: 'a', text: 'kept words' }), blk({ id: 'b', text: 'gone words', removed: true })], BOOKS)
    expect(out).toContain('kept words')
    expect(out).not.toContain('gone words')
  })
})
