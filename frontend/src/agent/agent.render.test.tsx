// @vitest-environment happy-dom
/* The agent's parts render without WebGL, a microphone or a model, and the voice room works in text alone (VOX-05). */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import { Mvp } from '@/mvp/edition'
import { dock } from '@/mvp/dock'
import AgentSidebar from './AgentSidebar'
import { agent, ask, clearAgent, closeAgent } from './agent'
import { Beam, Voice } from './fx'
import { sweepInto } from '@/base/glass/sweep'
import VoiceRoom, { VoiceOrb, useCall, type Exchange } from './VoiceRoom'

beforeEach(() => {
  vi.useFakeTimers()
  clearAgent()
  closeAgent()
  dock.asked = 0
  dock.subject = null
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('effects', () => {
  it('each wrapper renders its children, and the wave turns the page at once without WebGL 2', () => {
    render(
      <>
        <Beam active>
          <p>beam</p>
        </Beam>
        <Voice level={0.4}>
          <p>voice</p>
        </Voice>
      </>
    )
    expect(screen.getByText('beam')).toBeTruthy()
    expect(screen.getByText('voice')).toBeTruthy()
    let turned = 0
    expect(sweepInto(() => turned++)).toBe(false)
    expect(turned).toBe(1)
  })
})

describe('the sidebar', () => {
  it('shows each turn, and a capture gets a tool card with Undo', async () => {
    render(
      <Mvp.Provider value>
        <AgentSidebar />
      </Mvp.Provider>
    )
    act(() => void ask('note: hashing is O(1) on average'))
    act(() => void ask('what should I improve?'))
    await act(async () => void vi.advanceTimersByTime(3000))
    expect(screen.getByText('note: hashing is O(1) on average')).toBeTruthy()
    expect(screen.getByText(/Filed under/)).toBeTruthy()
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Undo' })))
    expect(screen.getByText('Taken back.')).toBeTruthy()
    expect(agent.turns[0]!.undone).toBe(true)
  })

  it('Esc hands the space back and keeps the conversation', () => {
    render(<AgentSidebar />)
    act(() => void ask('what should I improve?'))
    act(() => void fireEvent.keyDown(window, { key: 'Escape' }))
    expect(agent.open).toBe(false)
    expect(agent.turns).toHaveLength(1)
  })
})

const SCRIPT: Exchange[] = [{ them: 'Why this one?', you: 'Because.' }, { them: 'Fair.' }]
function Room() {
  const call = useCall(SCRIPT)
  return <VoiceRoom title="Just talk" call={call} onLeave={() => {}} end={<p>Done here.</p>} />
}

describe('the voice room', () => {
  it('the orb names its mood in words', () => {
    render(<VoiceOrb mood="thinking" />)
    expect(screen.getByRole('img', { name: 'Plux, thinking' })).toBeTruthy()
  })

  it('a whole call works in text, with no microphone', async () => {
    render(<Room />)
    expect(screen.getByText('Uses your microphone level only, if you allow it.')).toBeTruthy()
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Type instead' })))
    await act(async () => void vi.advanceTimersByTime(2000))
    const box = screen.getByLabelText('Your answer')
    act(() => fireEvent.change(box, { target: { value: 'Because.' } }))
    act(() => fireEvent.submit(box.closest('form')!))
    await act(async () => void vi.advanceTimersByTime(4000))
    expect(screen.getByText('Done here.')).toBeTruthy()
  })

  it('a live chat keeps Send open turn after turn, past the end of the script', async () => {
    const asked: string[] = []
    function LiveRoom() {
      const call = useCall(SCRIPT, ['Okay.'], async (text) => (asked.push(text), `Live reply ${asked.length}.`))
      return <VoiceRoom title="Just talk" call={call} onLeave={() => {}} end={<p>Done here.</p>} />
    }
    render(<LiveRoom />)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Type instead' })))
    await act(async () => void vi.advanceTimersByTime(2000))
    for (const n of [1, 2, 3]) {
      const box = screen.getByLabelText('Your answer') as HTMLInputElement
      expect(box.placeholder).toBe('Type your reply')
      act(() => fireEvent.change(box, { target: { value: `Question ${n}` } }))
      const sendButton = box.closest('form')!.querySelector('button[type="submit"]') as HTMLButtonElement
      expect(sendButton.disabled).toBe(false)
      await act(async () => void fireEvent.submit(box.closest('form')!))
      await act(async () => void vi.advanceTimersByTime(100))
      expect(screen.getAllByText(`Live reply ${n}.`).length).toBeGreaterThan(0)
    }
    expect(asked).toEqual(['Question 1', 'Question 2', 'Question 3'])
    expect(screen.queryByText('Done here.')).toBeNull()
    expect((screen.getByLabelText('Your answer') as HTMLInputElement).placeholder).toBe('Type your reply')
  })
})
