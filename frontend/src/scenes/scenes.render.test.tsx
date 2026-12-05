// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import LearnBoard from '@/base/LearnBoard'
import { journey } from '@/base/journey'
import { Mvp } from '@/mvp/edition'
import { resetAll } from '@/mvp/log'
import { isSaved } from '@/mvp/notebook'
import { strengthOf, verdict } from './arc'
import LessonsScreen from './LessonsScreen'
import { STOCK } from './stock'
import { componentOf } from './components'

beforeEach(() => {
  sessionStorage.setItem('funda-board-intro', '1')
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'requestAnimationFrame', 'cancelAnimationFrame'] })
  globalThis.ResizeObserver ??= class {
    observe() {}
    disconnect() {}
    unobserve() {}
  } as unknown as typeof ResizeObserver
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  resetAll()
})
const skill = (id: string) => Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => b.skills).find((s) => s.id === id)!
const run = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
const click = async (name: RegExp | string) => {
  await act(async () => void fireEvent.click(screen.getAllByRole('button', { name })[0]!))
  await run(400)
}

describe('a lesson runs on the original Board', () => {
  it('opens each named lesson directly on a fresh visit, without consuming the blank Board tour', async () => {
    sessionStorage.removeItem('funda-board-intro')
    const before = location.href
    history.replaceState(null, '', '#board/problem')
    render(<Mvp.Provider value><LessonsScreen /></Mvp.Provider>)
    try {
      await run(30000)
      expect(screen.getByRole('heading', { name: 'Which line is the problem?' })).toBeTruthy()
      for (const [card, title] of [['pitch', 'Which reason is weakest?'], ['segments', 'Who do you sell to first?']]) {
        history.replaceState(null, '', `#board/${card}`)
        act(() => window.dispatchEvent(new HashChangeEvent('hashchange')))
        await run(30000)
        expect(screen.getByRole('heading', { name: title })).toBeTruthy()
      }
      expect(sessionStorage.getItem('funda-board-intro')).toBeNull()
      history.replaceState(null, '', '#board')
      act(() => window.dispatchEvent(new HashChangeEvent('hashchange')))
      expect(screen.getByRole('heading', { name: 'I teach out loud' })).toBeTruthy()
    } finally {
      history.replaceState(null, '', before)
    }
  }, 20000)

  it('teaches the scene in the Board’s loop, marks in code, and holds proof to the bar', async () => {
    render(
      <Mvp.Provider value>
        <LearnBoard card="bst" />
      </Mvp.Provider>
    )
    await run(30000)
    expect(screen.getByText('Checked lesson · Search tree', { exact: false })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Right of 6' })).toBeTruthy()
    // The answers are the dashed spots on the drawing, not a row of text buttons (review B1).
    expect(screen.queryByRole('group', { name: 'Your answer' })).toBeNull()
    // LOOP-29: the lesson opens on its own check, with no help offered. A miss starts the lesson at the build.
    expect(screen.queryByRole('group', { name: 'Help' })).toBeNull()
    await click('Right of 1')
    await run(30000)
    expect(screen.getByRole('button', { name: 'Right of 6' })).toBeTruthy()
    await click('Right of 1')
    await run(8000)
    expect(screen.getByText(/Not yet. Walk it with me/)).toBeTruthy()
    for (let i = 0; i < 6 && screen.queryByRole('button', { name: /Next step|Try it now/ }); i++) await click(/Next step|Try it now/)
    await click('Right of 6')
    await run(20000)
    await click('Right of 25')
    await run(12000)
    const field = screen.getByRole('textbox') as HTMLInputElement
    await act(async () => void fireEvent.change(field, { target: { value: 'compare at each node, smaller left, until an empty spot' } }))
    await click('Check my answer')
    await run(5000)
    // A missed check and a wrong first try make the right answer medium: one strong pass isn't the bar (CARD-09).
    expect(screen.getByText('In progress')).toBeTruthy()
    expect(skill('bst').proof).toBe('practising')
    await click('Save this scene')
    expect(isSaved('scene-bst')).toBe(true)
    expect(screen.getByRole('button', { name: 'In your notebook' })).toBeTruthy()
  }, 20000)

  it('a passed opening check skips the lesson and goes to the unseen one (LOOP-29)', async () => {
    render(
      <Mvp.Provider value>
        <LearnBoard card="bst" />
      </Mvp.Provider>
    )
    await run(30000)
    await click('Right of 6')
    await run(12000)
    expect(screen.getByText(/Lesson skipped/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Right of 25' })).toBeTruthy()
  }, 20000)

  it('takes a typed answer from the Board’s typing bar, and lists the lessons in its drawer', async () => {
    render(
      <Mvp.Provider value>
        <LearnBoard card="bst" />
      </Mvp.Provider>
    )
    await run(30000)
    /* The drawer is the chat kit's thread list (assistant-ui): one row per lesson, the open one active. */
    const list = document.querySelector('.boards .cht-threads')!
    const rows = [...list.querySelectorAll('.cht-thread')]
    expect(rows.map((r) => r.querySelector('.cht-thread-last')?.textContent)).toContain(STOCK.find((s) => s.card === 'sql')!.title)
    expect(list.querySelector('.cht-thread[data-active] .cht-thread-last')?.textContent).toBe(STOCK.find((s) => s.card === 'bst')!.title)
    expect(list.querySelectorAll('.cht-threads-group-h').length).toBeGreaterThan(0)
    const field = screen.getByRole('textbox', { name: 'Your message' }) as HTMLInputElement
    await act(async () => void fireEvent.change(field, { target: { value: 'right of 6' } }))
    await act(async () => void fireEvent.submit(field.form!))
    await run(4000)
    expect(screen.getByText(/First try, no hints/)).toBeTruthy()
  }, 20000)

  it('keeps a side question in the board’s thread, drawn by the chat kit, and sends with its send key', async () => {
    render(
      <Mvp.Provider value>
        <LearnBoard card="bst" />
      </Mvp.Provider>
    )
    await run(30000)
    const field = screen.getByRole('textbox', { name: 'Your message' }) as HTMLTextAreaElement
    expect(field.tagName).toBe('TEXTAREA')
    expect(document.querySelector('.dock .send-slot .cht-key')).toBeTruthy()
    await act(async () => void fireEvent.change(field, { target: { value: 'By the way, is a heap the same?' } }))
    await act(async () => void fireEvent.submit(field.form!))
    await run(500)
    /* By the way lives in the right-hand chat panel, not a canvas popover; the answer is Plux's real reply (no canned text). */
    expect(document.querySelector('.btw')).toBeNull()
    const panel = document.querySelector('.drawer.open')!
    expect(panel.querySelector('.cht-msg.cht-u')?.textContent).toContain('is a heap the same?')
    expect(document.body.textContent).not.toContain('Sample answer')
  }, 20000)

  it('asks about a drawn part: the part goes along as context, Plux points at it, the answer cites the lesson', async () => {
    render(
      <Mvp.Provider value>
        <LearnBoard card="bst" />
      </Mvp.Provider>
    )
    await run(30000)
    // Never while answering: a question about the drawing could give the answer away.
    expect(document.querySelector('.mv-scene [data-ask]')).toBeNull()
    await click('Right of 1')
    let part: Element | null = null
    for (let t = 0; t < 100 && !part; t++) {
      await run(100)
      part = document.querySelector('.mv-scene .sb-node[data-ask]')
    }
    expect(part).toBeTruthy()
    const label = part!.getAttribute('aria-label')!.replace('Ask about ', '')
    await act(async () => void fireEvent.click(part!))
    await run(500)
    const panel = document.querySelector('.drawer.open')!
    expect(panel.querySelector('.cht-ctx-name')?.textContent).toBe(`${label} on the board`)
    expect(panel.querySelector('.cht-msg.cht-u')?.textContent).toContain(`What is ${label} here?`)
    expect(panel.querySelector('.cht-cite')?.getAttribute('aria-label')).toBe(`Source 1: ${STOCK.find((s) => s.card === 'bst')!.title}`)
    expect(document.querySelector('.mv-scene .sb-node.mark')).toBeTruthy()
  }, 30000)
})

describe('Make me notes beside the lesson (NAV-05, NB-09)', () => {
  const openNotes = async (card: string) => {
    render(
      <Mvp.Provider value>
        <LearnBoard card={card} />
      </Mvp.Provider>
    )
    await run(30000)
    /* Miss the opening check (the notes pane stays shut while a check is answered alone), with a wrong answer the
       component itself names. */
    const sc = STOCK.find((x) => x.card === card)!
    const c = componentOf<unknown>(sc.kind)
    const ask = sc.beats.find((x) => x.ask)!.ask!
    const wrong = c.options(sc.data as never, ask).find((o) => o.id !== c.answer(sc.data as never, ask))!
    await click(wrong.label)
    await run(1500)
    await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'Words and notes' })))
    return screen.getByRole('region', { name: 'Make me notes' })
  }
  it('drafts from the class notes only, every line cited, and Keep files them; Not now files nothing', async () => {
    const pane = await openNotes('bst')
    await act(async () => void fireEvent.click(within(pane).getByRole('button', { name: /Make me notes/ })))
    expect(pane.querySelector('.cht-cite')).toBeTruthy()
    await act(async () => void fireEvent.click(within(pane).getByRole('button', { name: 'Not now' })))
    expect(isSaved('notes-cn-ds-11')).toBe(false)
    await act(async () => void fireEvent.click(within(pane).getByRole('button', { name: /Make me notes/ })))
    await act(async () => void fireEvent.click(within(pane).getByRole('button', { name: 'Keep in Notebook' })))
    expect(isSaved('notes-cn-ds-11')).toBe(true)
    expect(within(pane).getByText(/in the Notebook/)).toBeTruthy()
  }, 30000)
  it('a topic with no class notes says so, and offers nothing made up', async () => {
    const pane = await openNotes('sql')
    expect(within(pane).getByText(/No class notes for this topic/)).toBeTruthy()
    expect(within(pane).queryByRole('button', { name: /Make me notes/ })).toBeNull()
  }, 30000)
})

describe('reduced motion (04b §A.6)', () => {
  /* Plays the taught part of a lesson and collects every part that was ever marked, with reduced motion on or off. */
  const markedDuring = async (reduce: boolean) => {
    const was = globalThis.matchMedia
    globalThis.matchMedia = ((q: string) => ({ matches: reduce && q.includes('reduce'), media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {}, onchange: null, dispatchEvent: () => false })) as unknown as typeof matchMedia
    const seen = new Set<string>()
    try {
      render(
        <Mvp.Provider value>
          <LearnBoard card="bst" />
        </Mvp.Provider>
      )
      await run(30000)
      await click('Right of 1')
      for (let t = 0; t < 200; t++) {
        await run(100)
        document.querySelectorAll('.mv-scene .sb-part.mark').forEach((el) => seen.add(el.innerHTML))
      }
    } finally {
      cleanup()
      globalThis.matchMedia = was
    }
    return seen.size
  }
  it('holds a steady mark on each part being drawn, in place of the pencil travelling', async () => {
    const moving = await markedDuring(false)
    const still = await markedDuring(true)
    expect(still).toBeGreaterThan(moving)
  }, 60000)
})

describe('Plux gets quieter, Catch it (R-223, R-224)', () => {
  const open = async (card: string) => {
    render(
      <Mvp.Provider value>
        <LearnBoard card={card} />
      </Mvp.Provider>
    )
    await run(30000)
  }

  it('on an Intermediate card Plux plants one slip; catching it counts, then the student answers', async () => {
    expect(skill('recursion').proof).toBe('fading')
    await open('recursion')
    expect(screen.getByRole('group', { name: 'Catch it?' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Talk me through it' })).toBeTruthy()
    await click('That’s wrong')
    await run(4000)
    expect(screen.queryByRole('group', { name: 'Catch it?' })).toBeNull()
    expect(screen.getByText(/Caught it/)).toBeTruthy()
  }, 20000)

  it('a slip that gets through is owned and corrected, and the lesson teaches', async () => {
    await open('recursion')
    await click('Looks right')
    await run(3000)
    expect(screen.getByText(/I slipped on purpose/)).toBeTruthy()
  }, 20000)

  it('Talk me through it undoes the quiet; a card still in progress opens with the usual check', async () => {
    await open('recursion')
    await click('Talk me through it')
    await run(4000)
    expect(screen.queryByRole('group', { name: 'Catch it?' })).toBeNull()
    expect(screen.getByText(/Before I teach it, one question/)).toBeTruthy()
    cleanup()
    expect(skill('bst').proof).toBe('practising')
    await open('bst')
    expect(screen.queryByRole('group', { name: 'Catch it?' })).toBeNull()
  }, 30000)
})

describe('evidence', () => {
  it('help lowers it, showing makes it weak, and only the bar proves', () => {
    expect(strengthOf(true, 0, false)).toBe('strong')
    expect(strengthOf(false, 0, false)).toBe('medium')
    expect(strengthOf(true, 0, true)).toBe('weak')
    expect(verdict([{ what: 'On your own', strength: 'strong', right: true }])).toBe('practising')
    expect(verdict([{ what: 'Your turn', strength: 'strong', right: true }, { what: 'On your own', strength: 'strong', right: true }])).toBe('proven')
  })
})

describe('pulling back to the chapters (the original Board’s, on a generated lesson)', () => {
  it('a scroll past the top shows the lesson’s seven chapters with its own drawing, and an earlier one re-teaches', async () => {
    render(
      <Mvp.Provider value>
        <LearnBoard card="bst" />
      </Mvp.Provider>
    )
    await run(30000)
    const page = document.querySelector('.page')!
    for (let i = 0; i < 8; i++) act(() => void page.dispatchEvent(new WheelEvent('wheel', { deltaY: -40, bubbles: true, cancelable: true })))
    await run(600)
    const list = screen.getByRole('region', { name: 'Chapters' })
    expect(within(list).getByText('7 chapters')).toBeTruthy()
    expect(within(list).getByText('Build it')).toBeTruthy()
    // the thumbnails are the lesson's own drawing, not the hand-made tree
    expect(list.querySelectorAll('.ch-board .sb-board').length).toBeGreaterThan(0)
    // the later steps carry on only from where they are
    expect((within(list).getByRole('button', { name: /Chapter 5: Walk it/ }) as HTMLButtonElement).disabled).toBe(true)
    await act(async () => void fireEvent.click(within(list).getByRole('button', { name: /Chapter 2: Build it/ })))
    await run(1200)
    expect(screen.queryByRole('region', { name: 'Chapters' })).toBeNull()
  }, 20000)
})

describe('btwQuestion', () => {
  it('reads by the way / btw / /btw as a side question, case and comma free', async () => {
    const { btwQuestion } = await import('@/base/LearnBoard')
    expect(btwQuestion('By the way, what is a heap?')).toBe('what is a heap?')
    expect(btwQuestion('btw is it the same')).toBe('is it the same')
    expect(btwQuestion('/btw why')).toBe('why')
    expect(btwQuestion('by the way')).toBe('')
    expect(btwQuestion('the btw thing')).toBeNull()
    expect(btwQuestion('btwx')).toBeNull()
  })
})
