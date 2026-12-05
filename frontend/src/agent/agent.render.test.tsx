// @vitest-environment happy-dom
/* The agent's parts render without WebGL, a microphone or a model, and the voice room works in text alone (VOX-05). */
import { useState } from 'react'
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import { Mvp } from '@/mvp/edition'
import { dock } from '@/mvp/dock'
import AgentSidebar from './AgentSidebar'
import { agent, ask, clearAgent, closeAgent } from './agent'
import { Beam, Voice } from './fx'
import { sweepInto } from '@/base/glass/sweep'
import TalkScreen from './TalkScreen'
import VoiceRoom, { FALLBACK_LABEL, UNREACHED_LINE, VoiceOrb, useCall, type CallReply, type Exchange } from './VoiceRoom'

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
  it('shows each turn, and a capture gets a tool card with Undo (offline: the labelled sample)', async () => {
    vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')))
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
    expect(screen.getAllByText(/Offline: Plux can’t be reached/).length).toBe(2)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Undo' })))
    expect(screen.getByText('Taken back.')).toBeTruthy()
    expect(agent.turns[0]!.undone).toBe(true)
  })

  it('shows what Plux can see and how much of its context the turn used (done.context)', async () => {
    const sseBody = [
      { type: 'text', delta: 'Start with sorting.' },
      { type: 'done', turn_id: 't9', lane: 'main', cites: [], sources: [], fallback: false, context: { used: 30000, cap: 50000, sees: ['card', 'memories'], gathered: true }, remembered: [] }
    ]
      .map((e) => `data: ${JSON.stringify(e)}

`)
      .join('')
    vi.stubGlobal('fetch', async () => new Response(sseBody, { status: 200, headers: { 'content-type': 'text/event-stream' } }))
    render(<AgentSidebar />)
    act(() => void ask('what next?'))
    for (let i = 0; i < 20 && !screen.queryByRole('meter'); i++) await act(async () => void (await Promise.resolve()))
    expect(screen.getByRole('meter', { name: 'Context used: About half used' })).toBeTruthy()
    expect(screen.getByText('Your profile')).toBeTruthy()
    expect(screen.getByText('What it remembers')).toBeTruthy()
    act(() => fireEvent.click(screen.getByRole('button', { name: 'New chat' })))
    expect(screen.queryByRole('meter')).toBeNull()
  })

  it('Past chats and What Plux remembers read the backend and draw with the chat parts', async () => {
    const json = (b: unknown) => new Response(JSON.stringify(b), { status: 200, headers: { 'content-type': 'application/json' } })
    vi.stubGlobal('fetch', async (u: string) =>
      u.includes('/threads?') ? json([{ id: 'th-1', title: 'what is a heap?', status: 'closed', turns: 2, last_turn_at: null }, { id: 'th-0', title: null, status: 'open', turns: 0 }]) : json({ active: [{ id: 5, name: 'viva', description: 'Has a viva on Friday' }] })
    )
    const flush = async (until: () => unknown) => {
      for (let i = 0; i < 20 && !until(); i++) await act(async () => void (await Promise.resolve()))
    }
    render(<AgentSidebar />)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Past chats' })))
    await flush(() => screen.queryByText('what is a heap?'))
    expect(screen.getByText('what is a heap?')).toBeTruthy()
    act(() => fireEvent.click(screen.getByRole('button', { name: 'What Plux remembers' })))
    await flush(() => screen.queryByText('Has a viva on Friday'))
    expect(screen.getByText('Has a viva on Friday')).toBeTruthy()
    vi.unstubAllGlobals()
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
    expect(screen.getByText('Uses mic level only, if you allow it.')).toBeTruthy()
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

describe('the voice room, live (T263, C38)', () => {
  function LiveRoom({ reply, holdOff }: { reply: () => Promise<CallReply>; holdOff?: string }) {
    const call = useCall(SCRIPT, ['Okay.'], reply, { live: true })
    return <VoiceRoom title="Just talk" call={call} onLeave={() => {}} end={<p>Done here.</p>} holdOff={holdOff} />
  }
  async function typeOne(text: string) {
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Type instead' })))
    await act(async () => void vi.advanceTimersByTime(2000))
    const box = screen.getByLabelText('Your answer')
    act(() => fireEvent.change(box, { target: { value: text } }))
    await act(async () => void fireEvent.submit(box.closest('form')!))
    await act(async () => void vi.advanceTimersByTime(100))
  }

  it('labels a fallback reply as a stand-in, under the orb and in the transcript', async () => {
    render(<LiveRoom reply={async () => ({ text: 'I’ll have that in a moment.', fallback: true })} />)
    await typeOne('Why this order?')
    expect(screen.getByText(FALLBACK_LABEL)).toBeTruthy()
  })

  it('shows the turn’s sources as chips, linked when they have a url', async () => {
    render(<LiveRoom reply={async () => ({ text: 'O(1) on average.', sources: [{ label: 'CLRS p. 253' }, { label: 'Hashing lecture', url: 'http://example.invalid/h' }] })} />)
    await typeOne('How fast is hashing?')
    expect(screen.queryByText(FALLBACK_LABEL)).toBeNull()
    expect(screen.getByText('CLRS p. 253')).toBeTruthy()
    expect(screen.getByText('Hashing lecture').closest('a')?.getAttribute('href')).toBe('http://example.invalid/h')
  })

  it('a failed first turn shows the error, never a scripted line as Plux’s answer', async () => {
    render(<LiveRoom reply={async () => Promise.reject(new Error('Plux turn failed: 500'))} />)
    await typeOne('Why this order?')
    await act(async () => void vi.advanceTimersByTime(3000))
    expect(screen.getAllByText(UNREACHED_LINE).length).toBeGreaterThan(0)
    expect(screen.queryByText(SCRIPT[1]!.them)).toBeNull()
    // The input stays open after a failure, turn after turn (it used to lock once the script ran out).
    for (const n of [2, 3]) {
      const box = screen.getByLabelText('Your answer') as HTMLInputElement
      expect(box.placeholder).toBe('Type your reply')
      act(() => fireEvent.change(box, { target: { value: `Again ${n}` } }))
      expect((box.closest('form')!.querySelector('button[type="submit"]') as HTMLButtonElement).disabled).toBe(false)
      await act(async () => void fireEvent.submit(box.closest('form')!))
      await act(async () => void vi.advanceTimersByTime(100))
    }
    expect(screen.getAllByText(UNREACHED_LINE).length).toBeGreaterThanOrEqual(2)
  })

  it('End mid-turn aborts the request, and its reply never lands', async () => {
    let signal: AbortSignal | undefined
    let answer: (r: CallReply) => void = () => {}
    function Slow() {
      const call = useCall(SCRIPT, ['Okay.'], (_t, _s, sig) => ((signal = sig), new Promise<CallReply>((r) => (answer = r))), { live: true })
      return (
        <>
          <VoiceRoom title="Just talk" call={call} onLeave={() => {}} end={<p>Done here.</p>} />
          <button type="button" onClick={call.end}>End now</button>
        </>
      )
    }
    render(<Slow />)
    await typeOne('Why this order?')
    expect(signal?.aborted).toBe(false)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'End now' })))
    expect(signal?.aborted).toBe(true)
    await act(async () => answer({ text: 'Late reply.' }))
    expect(screen.queryByText('Late reply.')).toBeNull()
    expect(screen.queryByText(UNREACHED_LINE)).toBeNull()
  })

  it('leaving the screen mid-turn aborts the request', async () => {
    let signal: AbortSignal | undefined
    function Slow() {
      const call = useCall(SCRIPT, ['Okay.'], (_t, _s, sig) => ((signal = sig), new Promise<CallReply>(() => {})), { live: true })
      return <VoiceRoom title="Just talk" call={call} onLeave={() => {}} />
    }
    const view = render(<Slow />)
    await typeOne('Why this order?')
    expect(signal?.aborted).toBe(false)
    view.unmount()
    expect(signal?.aborted).toBe(true)
  })

  it('a call started as the sample stays the sample when the backend turns up mid-call', async () => {
    const reply = vi.fn(async () => ({ text: 'Live.' }))
    function Flip() {
      const [live, setLive] = useState(false)
      const call = useCall(SCRIPT, ['Okay.'], live ? reply : undefined, { live })
      return (
        <>
          <VoiceRoom title="Just talk" call={call} onLeave={() => {}} end={<p>Done here.</p>} />
          <button type="button" onClick={() => setLive(true)}>Go live</button>
        </>
      )
    }
    render(<Flip />)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Type instead' })))
    await act(async () => void vi.advanceTimersByTime(2000))
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Go live' })))
    const box = screen.getByLabelText('Your answer')
    act(() => fireEvent.change(box, { target: { value: 'Because.' } }))
    await act(async () => void fireEvent.submit(box.closest('form')!))
    await act(async () => void vi.advanceTimersByTime(4000))
    expect(reply).not.toHaveBeenCalled()
    expect(screen.getByText('Done here.')).toBeTruthy()
  })

  it('the input stops at maxLength', async () => {
    function Capped() {
      const call = useCall(SCRIPT, ['Okay.'], async () => ({ text: 'ok' }), { live: true })
      return <VoiceRoom title="Just talk" call={call} onLeave={() => {}} maxLength={4000} />
    }
    render(<Capped />)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Type instead' })))
    await act(async () => void vi.advanceTimersByTime(2000))
    expect((screen.getByLabelText('Your answer') as HTMLInputElement).maxLength).toBe(4000)
  })

  it('with holdOff, the hold button is off, Space sends nothing, and the line says why', async () => {
    const reply = vi.fn(async () => ({ text: 'Live.' }))
    render(<LiveRoom reply={reply} holdOff="Voice is off on this server. Type instead." />)
    act(() => fireEvent.click(screen.getByRole('button', { name: 'Start voice chat' })))
    await act(async () => void vi.advanceTimersByTime(3000))
    const hold = screen.getByRole('button', { name: /Hold to talk/ }) as HTMLButtonElement
    expect(hold.disabled).toBe(true)
    expect(screen.getByText('Voice is off on this server. Type instead.')).toBeTruthy()
    act(() => void fireEvent.keyDown(window, { key: ' ' }))
    await act(async () => void vi.advanceTimersByTime(2000))
    act(() => void fireEvent.keyUp(window, { key: ' ' }))
    await act(async () => void vi.advanceTimersByTime(2000))
    expect(reply).not.toHaveBeenCalled()
  })
})

describe('the Talk screen (T263 review)', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    dock.offRecord = false
  })
  const ok = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })

  it('Start waits until the thread settles, then the call is live, and voice is checked before saying it is off', async () => {
    let openThread: (r: Response) => void = () => {}
    let config: (r: Response) => void = () => {}
    vi.stubGlobal('fetch', vi.fn((url: string) => new Promise<Response>((r) => (String(url).includes('/threads') ? (openThread = r) : (config = r)))))
    render(<TalkScreen />)
    const start = () => screen.getByRole('button', { name: 'Start voice chat' }) as HTMLButtonElement
    expect(start().disabled).toBe(true)
    expect((screen.getByRole('button', { name: 'Type instead' }) as HTMLButtonElement).disabled).toBe(true)
    await act(async () => openThread(ok({ id: 't1', status: 'open' })))
    expect(start().disabled).toBe(false)
    expect(screen.queryByText('Sample conversation, worked out from your plan.')).toBeNull()
    act(() => fireEvent.click(start()))
    await act(async () => void vi.advanceTimersByTime(3000))
    expect(screen.getByText('Checking voice. You can type meanwhile.')).toBeTruthy()
    await act(async () => config(ok({ enabled: false, stt: {} })))
    expect(screen.getByText('Voice is off on this server. Type instead.')).toBeTruthy()
  })

  it('off the record, opens no thread', async () => {
    dock.offRecord = true
    const fetchMock = vi.fn(async () => ok({ enabled: false, stt: {} }))
    vi.stubGlobal('fetch', fetchMock)
    render(<TalkScreen />)
    await act(async () => void vi.advanceTimersByTime(10))
    expect((screen.getByRole('button', { name: 'Start voice chat' }) as HTMLButtonElement).disabled).toBe(false)
    expect(fetchMock.mock.calls.map((c) => String((c as unknown[])[0]))).toEqual(['/api/speech/config'])
    expect(screen.getByText('Off the record. This chat isn’t kept.')).toBeTruthy()
  })
})
