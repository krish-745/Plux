// @vitest-environment happy-dom
/* A live turn (POST /api/plux/turn) draws with the chat layer: its tools in a ToolBox, its words in the streaming part,
   what it asks as the suggestion row and its page cites as doc cards. No hand-rolled tool line is left. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Turn } from '@/mvp/dock'
import LiveReply, { FALLBACK_LINE } from './LiveReply'
import * as agentStore from './agent'

afterEach(cleanup)

type Live = Extract<Turn, { kind: 'live' }>
const done: Live = {
  kind: 'live',
  state: 'done',
  text: 'Two cards are shaky, so redo convolution first.',
  tools: ['search_notes', 'show_cards', 'propose_change'],
  shows: [
    { kind: 'lesson', data: { card: 'conv-1' } },
    { kind: 'cards', data: { ids: ['a', 'b'] } },
    { kind: 'choice', data: { question: 'Which first?', options: ['Convolution', 'Sampling'] } }
  ],
  sources: [{ kind: 'note', label: 'Signals notes p.12' }, { kind: 'web', label: 'Lecture 4', url: 'https://example.com' }],
  fallback: false
}

describe('LiveReply', () => {
  it('a deeper notes search shows its wait as a status line with Stop searching', () => {
    const stop = vi.spyOn(agentStore, 'stopDeepen').mockImplementation(() => {})
    render(<LiveReply t={{ ...done, deepening: 'run' }} turnId="t1" />)
    expect(screen.getByRole('status').textContent).toContain('Searching your notes more closely')
    fireEvent.click(screen.getByRole('button', { name: 'Stop searching' }))
    expect(stop).toHaveBeenCalledWith('t1')
    stop.mockRestore()
  })

  it('after the search it says what happened in one quiet line', () => {
    const { rerender } = render(<LiveReply t={{ ...done, deepening: 'done' }} turnId="t1" />)
    expect(screen.getByText('Updated from your notes.')).toBeTruthy()
    rerender(<LiveReply t={{ ...done, deepening: 'same' }} turnId="t1" />)
    expect(screen.getByText('Nothing more in your notes. This answer stands.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Stop searching' })).toBeNull()
  })

  it('shows the tools as a design-system box with the shared labels', () => {
    const { container } = render(<LiveReply t={done} turnId="t1" />)
    expect(container.querySelector('.fa-tool')).toBeNull()
    const head = screen.getByRole('button', { name: /Used 3 tools/ })
    fireEvent.click(head)
    expect(screen.getByText('Read your notes')).toBeTruthy()
    expect(screen.getByText('Read your cards')).toBeTruthy()
  })

  it('draws the words, the links, the choice and the cites with the chat parts', () => {
    const ask = vi.fn()
    const { container } = render(<LiveReply t={done} onAsk={ask} turnId="t1" />)
    expect(container.querySelector('.cht-md')?.textContent).toContain('Two cards are shaky')
    // real place hrefs (the old '#board/…' and '#map' did nothing on a /riffs page); a click changes place in-app
    expect(screen.getByRole('link', { name: /Open the lesson on the Board/ }).getAttribute('href')).toBe('/mvp#board/conv-1')
    expect(screen.getByRole('link', { name: /See 2 on your plan/ }).getAttribute('href')).toMatch(/^\/riffs\/plan\/v\d+$/)
    fireEvent.click(screen.getByRole('button', { name: 'Sampling' }))
    expect(ask).toHaveBeenCalledWith('Sampling')
    expect(screen.getByText('Signals notes p.12')).toBeTruthy()
    expect(screen.getAllByRole('button', { name: 'Open' }).length).toBe(1)
    expect(screen.getByRole('button', { name: /Save to notebook/ })).toBeTruthy()
  })

  it('streams without links, cites or tools until it is done, and names an error', () => {
    const { container, rerender } = render(<LiveReply t={{ ...done, state: 'stream', tools: [], shows: [], sources: [], text: 'Warming' }} turnId="t1" />)
    expect(container.querySelector('.cht-md.live')).toBeTruthy() // the caret is .cht-md.live's last line ::after (chat.css)
    expect(screen.queryByRole('button', { name: /Save to notebook/ })).toBeNull()
    rerender(<LiveReply t={{ ...done, state: 'error', error: '500', text: '', tools: [], shows: [], sources: [] }} />)
    expect(screen.getByRole('alert').textContent).toContain('couldn’t answer')
  })

  it('says what Plux will remember, and Forget calls the memory route', async () => {
    const fetchMock = vi.fn(async (_url: string) => new Response('{"ok":true}', { status: 200, headers: { 'content-type': 'application/json' } }))
    vi.stubGlobal('fetch', fetchMock)
    render(<LiveReply t={{ ...done, remembered: [{ id: 7, text: 'Has a viva on Friday' }] }} turnId="t1" />)
    expect(screen.getByText(/Has a viva on Friday/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Forget' }))
    expect(await screen.findByText(/Forgotten/)).toBeTruthy()
    expect(String(fetchMock.mock.calls[0]![0])).toMatch(/\/memory\/7$/)
    vi.unstubAllGlobals()
  })

  it('shows what search_notes read as the retrieval box, not as a second tool row', () => {
    render(<LiveReply t={{ ...done, reads: [{ id: 'N1', source: 'DSA notes', where: 'p. 4', kind: 'note', excerpt: 'Heaps keep the min on top.', match: 'close' }] }} turnId="t1" />)
    expect(screen.getByRole('button', { name: /Read 1 passage/ })).toBeTruthy()
    expect(screen.getByRole('button', { name: /Used 2 tools/ })).toBeTruthy()
  })

  it('labels a stand-in reply, and tags a main-lane answer that cites none of the notes', () => {
    const { rerender } = render(<LiveReply t={{ ...done, fallback: true }} />)
    expect(screen.getByText(FALLBACK_LINE)).toBeTruthy()
    expect(screen.queryByText('Not from your notes')).toBeNull()
    rerender(<LiveReply t={{ ...done, lane: 'main', cites: [] }} />)
    expect(screen.getByText('Not from your notes')).toBeTruthy()
    rerender(<LiveReply t={{ ...done, lane: 'main', cites: ['N1'] }} />)
    expect(screen.queryByText('Not from your notes')).toBeNull()
    rerender(<LiveReply t={done} />) // a restored history turn: no cites known, no tag
    expect(screen.queryByText('Not from your notes')).toBeNull()
  })
})
