// @vitest-environment happy-dom
/* The chat layer in a DOM, at pace 0: a form opens in the composer, is answered, and the conversation goes on; the
   work group runs, fails once, waits for Allow, folds, and Plux goes on. */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ChatProvider, ChatThread } from '.'
import type { Script } from './types'

afterEach(cleanup)
vi.spyOn(console, 'warn').mockImplementation(() => {})

const script: Script = {
  open: [
    { say: 'Which course comes first?' },
    { tool: 'ask', args: { kind: 'pick', id: 'first', title: 'Start with', options: [{ id: 'a', label: 'Algebra' }, { id: 'b', label: 'Biology' }] } }
  ],
  reply: (input) => {
    if (input.kind === 'answer' && input.tool === 'ask') return [{ say: 'Biology first.' }, { tool: 'calls', args: { id: 'work', calls: [
      { id: 'one', icon: 'book', doing: 'Reading', done: 'Read', meta: '2 notes', ms: 1, fails: { title: 'Couldn’t read', why: 'Try again.' } },
      { id: 'two', icon: 'flag', doing: 'Adding', done: 'Added', ms: 1, asks: { title: 'Add it to Today?', note: 'You can take it back.', no: 'Left it' } }
    ] } }]
    if (input.kind === 'answer' && input.tool === 'calls') return [{ say: 'All set.' }]
    return [{ say: 'Noted.' }]
  }
}

describe('ChatThread', () => {
  it('turns the composer into the form, takes the answer, runs the work group, and goes on', async () => {
    render(
      <ChatProvider script={script} pace={0}>
        <ChatThread />
      </ChatProvider>
    )
    const form = await screen.findByRole('group', { name: 'Plux asks: Start with' })
    expect(form).toBeTruthy()
    fireEvent.click(screen.getByRole('radio', { name: /Biology/ }))
    fireEvent.click(await screen.findByRole('button', { name: 'Start with Biology' }))

    await screen.findByText('Biology first.', { selector: '.tw\\:sr-only' })
    expect(screen.queryByRole('group', { name: 'Plux asks: Start with' })).toBeNull()

    fireEvent.click(await screen.findByRole('button', { name: 'Retry' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Allow' }))
    await screen.findByText('All set.', { selector: '.tw\\:sr-only' })
    await waitFor(() => expect(screen.getByRole('button', { name: /Used 2 tools/ }).getAttribute('aria-expanded')).toBe('false'))
  })

  it('draws no mascot beside Plux, opens a plain tool call to its request and result, and stamps the time', async () => {
    const tools: Script = {
      open: [{ say: 'Hi.' }],
      reply: () => [{ say: 'Looking.' }, { tool: 'read_syllabus', args: { course: 'Algebra' }, result: { units: 6 } }, { say: 'Six units.' }]
    }
    const { container } = render(
      <ChatProvider script={tools} pace={0}>
        <ChatThread />
      </ChatProvider>
    )
    fireEvent.change(screen.getByLabelText('Reply to Plux', { selector: 'textarea' }), { target: { value: 'algebra' } })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    await screen.findByText('Six units.', { selector: '.tw\\:sr-only' })
    expect(container.querySelector('[data-ic="mascot"]')).toBeNull()
    const group = screen.getByRole('button', { name: /Used 1 tool/ })
    expect(group.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(group)
    const row = screen.getByRole('button', { name: 'Details: Read the syllabus' })
    expect(row.getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(row)
    expect(screen.getByText('Request')).toBeTruthy()
    expect(screen.getByText('Course')).toBeTruthy()
    fireEvent.mouseEnter(container.querySelector('.cht-a:last-of-type')!)
    await waitFor(() => expect(container.querySelector('time.cht-time')).toBeTruthy())
  })
})
