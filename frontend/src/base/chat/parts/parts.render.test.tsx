// @vitest-environment happy-dom
/* Every chat part mounts on sample data, and its main interaction works: forget and undo, find steps, the palette's
   keys, a prompt picked, a chip removed, a thread switched and archived. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  CitedText,
  ContextChips,
  ContextMeter,
  DocRef,
  FindBar,
  Marked,
  MemoryList,
  MemoryNote,
  PaletteBody,
  PromptList,
  RetrievalGroup,
  SAMPLE_CHUNKS,
  SAMPLE_CITED,
  SAMPLE_COMMANDS,
  SAMPLE_CONTEXT,
  SAMPLE_DOCS,
  SAMPLE_FIND,
  SAMPLE_MEMORIES,
  SAMPLE_NOW,
  SAMPLE_PROMPTS,
  SAMPLE_SOURCES,
  SAMPLE_THREADS,
  SAMPLE_TODOS,
  ThreadList,
  TodoList,
  ToolRun,
  filterCommands,
  findMatches,
  splitCitations,
  whenWords
} from '..'

afterEach(cleanup)
vi.spyOn(console, 'warn').mockImplementation(() => {})

describe('words', () => {
  it('splits citations, finds matches, says times', () => {
    expect(splitCitations('a [1] b [2, 3].')).toEqual([{ text: 'a ' }, { cite: [1] }, { text: ' b ' }, { cite: [2, 3] }, { text: '.' }])
    expect(findMatches(SAMPLE_FIND, 'rate').length).toBe(5)
    expect(whenWords(SAMPLE_NOW - 3 * 60_000, SAMPLE_NOW)).toBe('3 min ago')
    expect(whenWords(SAMPLE_NOW - 26 * 3_600_000, SAMPLE_NOW)).toBe('Yesterday')
    expect(filterCommands(SAMPLE_COMMANDS, 'quiz').flatMap((g) => g.items.map((i) => i.id))).toEqual(['quiz'])
  })
})

describe('chat parts', () => {
  it('cited text draws a marker per source, inside the streamed words', () => {
    render(<CitedText text={SAMPLE_CITED} sources={SAMPLE_SOURCES} />)
    expect(document.querySelector('.cht-said > .cht-cites')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Source 1: Chemical kinetics/ })).toBeTruthy()
    expect(screen.getAllByRole('button', { name: /^Source \d/ }).length).toBe(3)
  })

  it('retrieval folds open to its chunks, and has reading and error states', () => {
    const { rerender } = render(<RetrievalGroup chunks={SAMPLE_CHUNKS} />)
    const head = screen.getByRole('button', { name: /Read 4 passages/ })
    expect(head.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(head)
    expect(head.getAttribute('aria-expanded')).toBe('true')
    expect(screen.getAllByText('Close match').length).toBe(2)
    rerender(<RetrievalGroup chunks={SAMPLE_CHUNKS.slice(0, 1)} state="reading" />)
    expect(screen.getByText('Reading your notes')).toBeTruthy()
    const retry = vi.fn()
    rerender(<RetrievalGroup chunks={[]} state="error" onRetry={retry} />)
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }))
    expect(retry).toHaveBeenCalled()
  })

  it('a document reference opens, a missing one says so', () => {
    const open = vi.fn()
    render(
      <>
        <DocRef doc={SAMPLE_DOCS[0]!} onOpen={open} />
        <DocRef doc={SAMPLE_DOCS[3]!} onOpen={open} />
      </>
    )
    fireEvent.click(screen.getByRole('button', { name: 'Open' }))
    expect(open).toHaveBeenCalledWith(SAMPLE_DOCS[0])
    expect(screen.getByText('Moved or deleted')).toBeTruthy()
  })

  it('memory: forget then undo, and the list', () => {
    const forget = vi.fn()
    const { rerender } = render(<MemoryNote memory={SAMPLE_MEMORIES[0]!} onForget={forget} />)
    fireEvent.click(screen.getByRole('button', { name: 'Forget' }))
    expect(forget).toHaveBeenCalled()
    rerender(<MemoryNote memory={SAMPLE_MEMORIES[0]!} forgotten onUndo={() => {}} />)
    expect(screen.getByRole('button', { name: 'Undo' })).toBeTruthy()
    cleanup()
    render(<MemoryList memories={SAMPLE_MEMORIES} forgotten={['m2']} now={SAMPLE_NOW} onForget={() => {}} onUndo={() => {}} />)
    expect(screen.getByText('4 things')).toBeTruthy()
    expect(screen.getAllByRole('button', { name: /^Forget:/ }).length).toBe(4)
    cleanup()
    render(<MemoryList memories={[]} now={SAMPLE_NOW} />)
    expect(screen.getByText(/Nothing yet/)).toBeTruthy()
  })

  it('to-do is open while a step runs and folds when the plan is done', () => {
    const { rerender } = render(<TodoList items={SAMPLE_TODOS.map((t, i) => ({ ...t, state: i < 2 ? 'done' : i === 2 ? 'running' : 'pending' }))} />)
    const head = screen.getByRole('button', { name: /Working through the plan, 2 of 4/ })
    expect(head.getAttribute('aria-expanded')).toBe('true')
    expect(screen.getByText('Pick one worked example to start with')).toBeTruthy()
    expect(screen.queryByText('Write three questions for after')).toBeNull()
    rerender(<TodoList items={SAMPLE_TODOS.map((t) => ({ ...t, state: 'done' }))} />)
    expect(screen.getByRole('button', { name: /Did 4 steps/ }).getAttribute('aria-expanded')).toBe('false')
  })

  it('the palette moves with the arrows and runs on Enter', () => {
    const run = vi.fn()
    render(<PaletteBody groups={SAMPLE_COMMANDS} onRun={run} />)
    const input = screen.getByRole('combobox', { name: 'Search commands' })
    fireEvent.keyDown(input, { key: 'ArrowDown' })
    fireEvent.keyDown(input, { key: 'Enter' })
    expect(run.mock.calls[0]![0].id).toBe('quiz')
    fireEvent.change(input, { target: { value: 'zzz' } })
    expect(screen.getByText(/No commands match/)).toBeTruthy()
  })

  it('context chips come off with undo; the meter speaks in words', () => {
    const remove = vi.fn()
    render(
      <>
        <ContextChips items={SAMPLE_CONTEXT} onRemove={remove} />
        <ContextMeter used={58} total={100} />
      </>
    )
    fireEvent.click(screen.getByRole('button', { name: 'Stop showing Kinetics, lecture 6' }))
    expect(remove).toHaveBeenCalledWith(SAMPLE_CONTEXT[0])
    expect(screen.getByRole('meter').getAttribute('aria-valuetext')).toBe('About half used')
  })

  it('a saved prompt is picked by search and Enter', () => {
    const pick = vi.fn()
    render(<PromptList prompts={SAMPLE_PROMPTS} onPick={pick} />)
    const input = screen.getByRole('combobox', { name: 'Search saved prompts' })
    fireEvent.change(input, { target: { value: 'quiz' } })
    fireEvent.keyDown(input, { key: 'Enter' })
    expect(pick).toHaveBeenCalledWith(SAMPLE_PROMPTS[1])
  })

  it('threads list on assistant-ui, switch and archive', async () => {
    const onSwitch = vi.fn()
    const onArchive = vi.fn()
    render(<ThreadList threads={SAMPLE_THREADS} current="th1" now={SAMPLE_NOW} onSwitch={onSwitch} onArchive={onArchive} />)
    fireEvent.click(await screen.findByText('Integration by parts'))
    await vi.waitFor(() => expect(onSwitch).toHaveBeenCalledWith('th2'))
    fireEvent.click(screen.getByRole('button', { name: 'Archive Week plan' }))
    await vi.waitFor(() => expect(onArchive).toHaveBeenCalledWith('th3'))
    expect(screen.getByText('2 min ago')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Archived/ })).toBeTruthy()
  })

  it('threads group under headings (the Board drawer), switch by index, and can hide archive', async () => {
    const onSwitch = vi.fn()
    const boards = [
      { id: 'bst', title: 'Search trees', last: 'Where does a new key go?', group: 'In your plan' },
      { id: 'sql', title: 'Databases', last: 'What comes back?', group: 'Other lessons' },
      { id: 'rec', title: 'Recursion', last: '', group: 'In your plan' }
    ]
    render(<ThreadList threads={boards} current="sql" now={SAMPLE_NOW} label="Boards" newLabel="New board" groups={['In your plan', 'Other lessons']} archivable={false} foot="Your own questions show up here." onSwitch={onSwitch} />)
    const heads = screen.getAllByRole('heading', { level: 5 }).map((h) => h.textContent)
    expect(heads).toEqual(['In your plan', 'Other lessons'])
    const plan = screen.getByRole('region', { name: 'In your plan' })
    expect([...plan.querySelectorAll('.cht-thread-title')].map((t) => t.textContent)).toEqual(['Search trees', 'Recursion'])
    expect(await screen.findByText('New board')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /^Archive / })).toBeNull()
    expect(document.querySelector('.cht-thread[data-active] .cht-thread-title')?.textContent).toBe('Databases')
    fireEvent.click(screen.getByText('Recursion'))
    await vi.waitFor(() => expect(onSwitch).toHaveBeenCalledWith('rec'))
  })

  it('find marks matches and steps', () => {
    const step = vi.fn()
    const matches = findMatches(SAMPLE_FIND, 'rate')
    render(
      <>
        <FindBar query="rate" onQuery={() => {}} count={matches.length} index={1} onStep={step} />
        <p>
          <Marked msg={SAMPLE_FIND[1]!} matches={matches} current={matches[1]} />
        </p>
      </>
    )
    expect(screen.getByText('2 of 5')).toBeTruthy()
    fireEvent.keyDown(screen.getByRole('textbox', { name: 'Find in this chat' }), { key: 'Enter', shiftKey: true })
    expect(step).toHaveBeenCalledWith(-1)
    expect(document.querySelector('mark[data-current]')).toBeTruthy()
  })
})

describe('ToolRun (a reply’s tools)', () => {
  it('names the backend tools in the design system’s words, folded to a head, and opens on a tap', () => {
    render(<ToolRun names={['search_notes', 'show_cards', 'propose_change', 'update_profile']} />)
    const head = screen.getByRole('button', { name: /Used 4 tools/ })
    expect(head.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(head)
    expect(screen.getByText('Read your notes')).toBeTruthy()
    expect(screen.getByText('Drafted a plan change')).toBeTruthy()
    expect(screen.getByText('Updated your profile')).toBeTruthy()
  })
  it('says what it is doing while it waits, and draws nothing for no tools', () => {
    const { rerender, container } = render(<ToolRun names={[]} running doing="Reading your cards" />)
    expect(screen.getByRole('button', { name: /Using 1 tool/ }).getAttribute('aria-expanded')).toBe('true')
    expect(screen.getByText('Reading your cards')).toBeTruthy()
    rerender(<ToolRun names={[]} />)
    expect(container.textContent).toBe('')
  })
})
