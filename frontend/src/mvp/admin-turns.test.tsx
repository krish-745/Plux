// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('./turnsApi', () => ({ turns: vi.fn(), callPrompt: vi.fn() }))
import AdminTurns from './AdminTurns'
import * as api from './turnsApi'

const turn = (id: number, over = {}) => ({
  id, turn_id: `t${id}`, at: '2026-12-04 10:00', asked: `question ${id}`, answer: 'an answer', intent: 'ask', source: 'notes',
  cites: [], sources: [{ label: 'Notes A', pages: [3] }], memory_used: [], checks: {},
  tool_calls: [{ name: 'search_notes', args: { q: 'x' }, result: { n: 1 }, ok: true, ms: 12 }],
  model_calls: [{ id: 9, call_type: 'answer', model: 'm', ok: true, latency_ms: 40, input_tokens: 10, output_tokens: 5, cost_usd: 0.001 }],
  totals: { calls: 1, ms: 40, usd: 0.001, input_tokens: 10, output_tokens: 5 }, ...over
})

afterEach(() => { cleanup(); vi.clearAllMocks() })

describe('AdminTurns', () => {
  it('shows a tool call and totals, and Load older appends', async () => {
    vi.mocked(api.turns).mockResolvedValueOnce({ student_id: 'S1', turns: [turn(2)], next_before: 2 })
      .mockResolvedValueOnce({ student_id: 'S1', turns: [turn(1)], next_before: null })
    render(<AdminTurns sid="S1" />)
    expect(await screen.findByText('question 2')).toBeTruthy()
    expect(screen.getByText('search_notes')).toBeTruthy()
    expect(screen.getByText(/Total: 1 calls, 40 ms/)).toBeTruthy()
    expect(screen.getByText('Every check passed.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Load older' }))
    await waitFor(() => expect(screen.getByText('question 1')).toBeTruthy())
    expect(screen.getByText('question 2')).toBeTruthy()
    expect(api.turns).toHaveBeenLastCalledWith('S1', 2)
    expect(screen.queryByRole('button', { name: 'Load older' })).toBeNull()
  })
  it('says so when the backend is off', async () => {
    vi.mocked(api.turns).mockRejectedValueOnce(new TypeError('fetch failed'))
    render(<AdminTurns sid="S1" />)
    expect(await screen.findByText(/Backend is off/)).toBeTruthy()
  })
})
