// @vitest-environment happy-dom
/* The agent's parts render without WebGL, a microphone or a model, and the voice room works in text alone (VOX-05). */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import { Mvp } from '@/mvp/edition'
import { dock } from '@/mvp/dock'
import AgentSidebar from './AgentSidebar'
import FullScreenChat from './FullScreenChat'
import { agent, ask, clearAgent, closeAgent } from './agent'
import { Beam, Sweep, Voice } from './fx'
import VoiceRoom, { VoiceOrb, useCall, type Exchange } from './VoiceRoom'

beforeAll(() => {
  Element.prototype.getAnimations ??= () => []
  Element.prototype.scrollIntoView ??= () => {}
  HTMLElement.prototype.showPopover ??= () => {}
  HTMLElement.prototype.hidePopover ??= () => {}
})

beforeEach(() => {
  vi.useFakeTimers()
  clearAgent()
  closeAgent()
  agent.fx.fullscreen = 0
  agent.fx.sidebar = 0
  dock.asked = 0
  dock.subject = null
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('effects', () => {
  it('each wrapper renders its children, and the wave stays out without WebGL 2', () => {
    const { container } = render(
      <>
        <Beam active>
          <p>beam</p>
        </Beam>
        <Voice level={0.4}>
          <p>voice</p>
        </Voice>
        <Sweep />
      </>
    )
    expect(screen.getByText('beam')).toBeTruthy()
    expect(screen.getByText('voice')).toBeTruthy()
    expect(container.querySelector('.ag-sweep')).toBeNull()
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
    act(() => void ask('open my plan'))
    expect(agent.open).toBe(true)
    act(() => void fireEvent.keyDown(window, { key: 'Escape' }))
    expect(agent.open).toBe(false)
    expect(agent.turns).toHaveLength(1)
  })
})

describe('full-screen chat', () => {
  it('renders conversational answers and lets you pop over to the sidebar quietly', async () => {
    render(
      <Mvp.Provider value>
        <FullScreenChat />
      </Mvp.Provider>
    )
    act(() => void ask('explain heaps', null, { from: 'dock' }))
    expect(agent.fullscreen).toBe(true)
    expect(agent.fx.sidebar).toBe(0)
    await act(async () => void vi.advanceTimersByTime(1000))
    expect(screen.getByText('explain heaps')).toBeTruthy()
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Open in sidebar' })))
    expect(agent.fullscreen).toBe(false)
    expect(agent.open).toBe(true)
    expect(agent.fx.sidebar).toBe(0)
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
})
