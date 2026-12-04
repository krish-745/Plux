/**
 * Talk (Just talk, §3.5): a mode of the dock, opened full screen (NAV-02). Voice or text. The sample call covers
 * "Why is this here?" (YAP-03) and a switch rehearsal (YAP-02); Plux answers from the plan's reasons and never
 * changes the plan on its own (YAP-05). Esc or Back returns to where the student was.
 */
import { useEffect, useState } from 'react'
import { useTrack } from '@/base/store'
import { mvpDials } from '@/mvp/mvpDialState'
import { agent } from './agent'
import VoiceRoom, { ORB_LOOKS, useCall, type Exchange } from './VoiceRoom'
import { listTalkThreads, openTalkThread, pluxTurn } from './api'

/** A sample call, worked out from the sample plan. Labelled as a sample on screen. */
export const TALK: Exchange[] = [
  { them: 'Ask why anything is in your plan, or what a switch would cost.', you: 'Why is Operating Systems before Databases?' },
  { them: 'Your mid-sem is in 19 days and Scheduling is at 3 of 5. Databases has no exam this month.', you: 'What if I switch to data science?' },
  { them: 'Recursion, Hashing and SQL carry over, so you keep 31%. It’s about 40 more hours. Nothing changes unless you pick it. Want the numbers on your plan?' }
]

export default function TalkScreen() {
  useTrack(mvpDials)
  const [threadId, setThreadId] = useState<string>()
  useEffect(() => {
    let alive = true
    // Reuse the student's dock thread; open one when the list is empty (200 []) or can't be read.
    listTalkThreads()
      .catch(() => [])
      .then((threads) => threads[0]?.id ?? openTalkThread().then((thread) => thread.id))
      .then((id) => alive && id && setThreadId(id))
      .catch(() => undefined)
    return () => {
      alive = false
    }
  }, [])
  const call = useCall(TALK, ['Okay.', 'Achha, okay.', 'Right.'], async (text) => {
    // The thread comes from GET/POST /threads; the turn stream's done event carries only a turn_id.
    const reply = await pluxTurn(text, threadId)
    return reply.text
  })
  const proto = new URLSearchParams(location.search).has('dev') && new URLSearchParams(location.search).get('proto') === 'orb'
  const leave = () => (agent.talk = false)
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === 'Escape' && (e.stopPropagation(), leave())
    addEventListener('keydown', k, { capture: true })
    return () => removeEventListener('keydown', k, { capture: true })
  }, [])

  return (
    <div className="ag-talkscreen" role="dialog" aria-modal="true" aria-label="Talk">
      <VoiceRoom
        title="Just talk"
        call={call}
        look={mvpDials.orbLook}
        orbSize={mvpDials.talkOrbSize}
        onLeave={leave}
        leaveLabel="Back"
        sample="Sample conversation, worked out from your plan."
        end={
          <>
            <p>Nothing in your plan changed.</p>
            <a className="pill small accent" href="#map" onClick={leave}>
              Open your plan
            </a>
          </>
        }
      />
      {proto && (
        <nav className="proto-picker ag-picker" data-position="top" data-ready="" aria-label="Orb variants">
          {ORB_LOOKS.map((l) => (
            <button key={l} type="button" className={l === mvpDials.orbLook ? 'proto-picker-item on' : 'proto-picker-item'} aria-pressed={l === mvpDials.orbLook} onClick={() => (mvpDials.orbLook = l)}>
              {l === 'face' ? 'Face in orb' : l === 'glow' ? 'Orb is glow' : 'Ring'}
            </button>
          ))}
        </nav>
      )}
    </div>
  )
}
