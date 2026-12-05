// @vitest-environment happy-dom
import { describe, expect, it, vi } from 'vitest'
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { renderToStaticMarkup } from 'react-dom/server'
import { Shelf, type ShelfBook } from './Shelf'
import { BlockView, NotebookContents, NotebookLog, VersionHistory } from './Notebook'

const html = (el: React.ReactElement) => renderToStaticMarkup(el)
async function mount(el: React.ReactElement) {
  const host = document.createElement('div')
  document.body.append(host)
  const root = createRoot(host)
  await act(async () => root.render(el))
  return host
}
const BOOKS: ShelfBook[] = [
  { id: 'ds', title: 'Data Structures', code: 'CS 201', kind: 'course', coming: 1, fresh: 2, peek: { lines: [{ skill: 'Heaps', text: 'O(n) build' }], dots: ['proven'], count: '8 kept' } },
  { id: 'db', title: 'Databases', code: 'CS 204', kind: 'course', peek: { lines: [], dots: [], count: '' } },
]

describe('the shelf', () => {
  it('stands every book spine out, names it for screen readers, and marks the open one', () => {
    const out = html(<Shelf books={BOOKS} open="db" onOpen={() => {}} add={{ label: 'New mix', onClick: () => {} }} />)
    expect(out).toContain('aria-label="Data Structures, CS 201, 8 kept, 2 new"')
    expect(out).toContain('Databases, CS 204. Open now')
    expect(out).toMatch(/data-open=""[^>]*aria-current="true"/)
    expect(out).toContain('Nothing kept yet')
    expect(out).toContain('New mix')
    expect(out).toContain('1 coming back')
  })
  it('turns a book out on focus and opens it on click', async () => {
    const onOpen = vi.fn()
    const onFace = vi.fn()
    const host = await mount(<Shelf books={BOOKS} onOpen={onOpen} onFace={onFace} />)
    const book = host.querySelector<HTMLButtonElement>('.ds-book')!
    await act(async () => { book.focus(); await new Promise((r) => setTimeout(r, 120)) })
    expect(book.hasAttribute('data-face')).toBe(true)
    expect(onFace).toHaveBeenLastCalledWith('ds')
    await act(async () => book.click())
    expect(onOpen).toHaveBeenCalledWith('ds')
  })
})

describe('notebook parts that act', () => {
  it('keeps a saved mistake’s answer hidden until a pick', async () => {
    const host = await mount(<ul><BlockView b={{ kind: 'question', q: 'Delete 8?', yours: '7', right: '9, the successor', options: ['7', '9'], answer: 1, from: 'mock' }} /></ul>)
    expect(host.textContent).not.toContain('9, the successor')
    await act(async () => host.querySelector<HTMLButtonElement>('.an-q-opts .pill')!.click())
    await act(async () => host.querySelectorAll<HTMLButtonElement>('.an-q-opts .pill')[1]!.click())
    expect(host.textContent).toContain('Right this time.')
    expect(host.textContent).toContain('9, the successor')
    expect(host.textContent).toContain('isn’t counted')
  })
  it('draws a saved scene only when asked, then asks its check', async () => {
    const host = await mount(<ul><BlockView b={{ kind: 'scene', title: 'Tree', from: 'Board', art: (n) => <svg data-play={n} />, check: { q: 'Where?', options: ['L', 'R'], right: 0 } }} /></ul>)
    expect(host.querySelector('svg')).toBeNull()
    await act(async () => host.querySelector<HTMLButtonElement>('.an-scene-head .pill')!.click())
    expect(host.querySelector('svg')?.getAttribute('data-play')).toBe('1')
    expect(host.textContent).toContain('Draw it again')
    expect(host.textContent).toContain('Where?')
  })
  it('groups the log by day and dims what isn’t in the lit book', () => {
    const out = html(<NotebookLog onOpen={() => {}} items={[{ id: 'a', kind: 'Mistake', text: 'q', where: 'w', day: 'Today', loud: true }, { id: 'b', kind: 'Line', text: 'l', where: 'w', day: 'Today', dim: true }, { id: 'c', kind: 'Line', text: 'm', where: 'w', day: 'Last week' }]} />)
    expect(out.match(/an-log-day/g)?.length).toBe(2)
    expect(out).toContain('is-dim')
    expect(out).toContain('is-loud')
  })
  it('lets a skill with nothing kept sit in the contents, but not be jumped to', () => {
    const out = html(<NotebookContents onJump={() => {}} items={[{ id: 'a', skill: 'Hashing', m: 'new', n: 0 }]} />)
    expect(out).toContain('disabled')
  })
  it('restores a version through its button', async () => {
    const onRestore = vi.fn()
    const host = await mount(<VersionHistory onRestore={onRestore} versions={[{ n: 7, what: 'now', who: 'you', when: 'now' }, { n: 6, what: 'before', who: 'saved', when: 'then' }]} />)
    await act(async () => host.querySelector<HTMLButtonElement>('.an-ver .pill')!.click())
    expect(onRestore).toHaveBeenCalledWith(6)
    expect(host.textContent).toContain('Saved')
  })
})
