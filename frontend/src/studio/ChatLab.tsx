'use client'
/*
 * Studio: the agent chat layer (src/base/chat), assistant-ui on a scripted local runtime in Plux's look. The demo walks
 * every card and form once; the buttons open any form on its own. Sample turns from a script: no model, no network.
 */
import { ChatProvider, ChatThread, SAMPLE_ASKS, TERM_CALLS, demoScript, useChat, type AskSpec } from '@/base/chat'

const KINDS: { kind: AskSpec['kind']; label: string }[] = [
  { kind: 'field', label: 'One field' },
  { kind: 'pick', label: 'Pick one' },
  { kind: 'multi', label: 'Search and pick' },
  { kind: 'steps', label: 'Questions' }
]

export default function ChatLab() {
  return (
    <section className="ds-sec cht-lab" data-testid="chat-lab">
      <h2>Agent chat</h2>
      <p className="ds-note">
        assistant-ui&rsquo;s primitives on a local, scripted runtime, in our look: Plux&rsquo;s words with no face beside them (it lives in the header), streamed in; tool calls that open to their request and result; times and feedback on hover; a queue for what you send while Plux is busy; matte cards, glass on what you press. When Plux asks
        something, the composer becomes the form and goes back once it&rsquo;s answered. Sample turns, read from a script.
      </p>
      <ChatProvider script={demoScript}>
        <div className="cht-lab-grid">
          <div className="cht-lab-stage">
            <ChatThread empty="Ask about anything on the page." />
          </div>
          <Controls />
        </div>
      </ChatProvider>
    </section>
  )
}

function Controls() {
  const { play, restart, running, ask } = useChat()
  return (
    <aside className="cht-lab-side" aria-label="Demo controls">
      <div className="cht-lab-group">
        <h3>Open a form</h3>
        <div className="cht-lab-btns">
          {KINDS.map((k) => (
            <button key={k.kind} type="button" className="pill small" disabled={running || !!ask} onClick={() => play([{ say: 'Here it is.' }, { tool: 'ask', args: { ...SAMPLE_ASKS[k.kind], id: `${SAMPLE_ASKS[k.kind].id}-lab-${Date.now()}` } as never }])}>
              {k.label}
            </button>
          ))}
        </div>
      </div>
      <div className="cht-lab-group">
        <h3>Plux at work</h3>
        <p>Four lines, one at a time. One fails once, one waits for you.</p>
        <button type="button" className="pill small" disabled={running || !!ask} onClick={() => play([{ say: 'Let me look at your term.' }, { tool: 'calls', args: { id: `calls-lab-${Date.now()}`, calls: TERM_CALLS } }])}>
          Run it
        </button>
      </div>
      <div className="cht-lab-group">
        <h3>The walk</h3>
        <p>Type a course or tap a suggestion. Plux checks four things, then asks four ways: a name, one course, where your notes live, three questions. Then a week to trim, a count, and what it did.</p>
        <button type="button" className="pill small ghosted" onClick={restart}>
          Start over
        </button>
      </div>
      <div className="cht-lab-group">
        <h3>Keys</h3>
        <p>
          <kbd>1</kbd>–<kbd>9</kbd> pick a row, <kbd>↑</kbd> <kbd>↓</kbd> move, <kbd>Enter</kbd> sends, <kbd>Esc</kbd> skips a form that can be skipped.
        </p>
      </div>
    </aside>
  )
}
