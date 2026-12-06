/**
 * Talk (Just talk, §3.5): a mode of the dock, opened full screen (NAV-02). Voice or text. The sample call covers
 * "Why is this here?" (YAP-03) and a switch rehearsal (YAP-02); Plux answers from the plan's reasons and never
 * changes the plan on its own (YAP-05). Esc or Back returns to where the student was.
 */
import { useEffect, useRef, useState } from 'react'
import { useTrack } from '@/base/store'
import { dock } from '@/mvp/dock'
import { mvpDials } from '@/mvp/mvpDialState'
import SaveToNotebook from '@/base/SaveToNotebook'
import { agent } from './agent'
import { goPlace } from '@/base/placeNav'
import { placeHref } from '@/base/places'
import VoiceRoom, { ORB_LOOKS, useCall, type CallReply, type Exchange } from './VoiceRoom'
import { TURN_MAX, holdOffLine, markHeard, openTalkThread, pluxTurn, speechConfig } from './api'
import { createTalkVoice, type TalkVoice } from '@/voice/talk'
import { sid } from '@/api/client'

/** A sample call, worked out from the sample plan. Labelled as a sample on screen. */
export const TALK: Exchange[] = [
  { them: 'Ask why anything is in your plan, or what a switch would cost.', you: 'Why is Operating Systems before Databases?' },
  { them: 'Your mid-sem is in 19 days and Scheduling is at 3 of 5. Databases has no exam this month.', you: 'What if I switch to data science?' },
  { them: 'Recursion, Hashing and SQL carry over, so you keep 31%. It’s about 40 more hours. Nothing changes unless you pick it. Want the numbers on your plan?' }
]

/** One live turn, bound to the thread the screen opened and sent off the record when the dock says so. */
/** The live answers of this call, for the Save controls on the end screen. */
const kept: { id: string; text: string; cites: string[] }[] = []
const hash = (x: string) => { let h = 5381; for (let i = 0; i < x.length; i++) h = ((h * 33) ^ x.charCodeAt(i)) >>> 0; return h.toString(36) }

export async function talkTurn(text: string, thread: Promise<string | null>, signal?: AbortSignal, voice?: TalkVoice | null): Promise<CallReply> {
  const offRecord = dock.offRecord
  // Off the record, the turn names no thread: nothing should tie it to a stored conversation.
  const threadId = offRecord ? undefined : ((await thread) ?? undefined)
  // A spoken turn (PRD v2 §3.4): the reflex plays while Plux thinks, and the reply comes back as lines to play.
  const spoken = voice ? { voice: true, mode: 'ptt' as const, onReflex: (ref: string) => voice.reflex(ref) } : {}
  const reply = await pluxTurn(text, { threadId, offRecord, signal, ...spoken })
  /* NB-01: only a real answer, on the record, can be kept; a stand-in line or an off-the-record turn never is */
  if (!reply.fallback && !offRecord) kept.push({ id: reply.turnId ?? `t${reply.text.length}-${hash(reply.text)}`, text: reply.text, cites: reply.sources.map((x) => x.label) })
  return {
    text: reply.text,
    fallback: reply.fallback,
    sources: reply.sources,
    turnId: reply.turnId,
    ask: text,
    spoken: !!voice,
    ...(reply.shows?.length ? { shows: reply.shows } : {}),
    ...(reply.deeper && !offRecord && reply.turnId ? { deeper: true } : {}),
    ...(reply.says ? { says: reply.says } : {})
  }
}

/** The deeper pass for a Talk reply that cited no note (same as the sidebar's, agent.ts deepen): the backend searches
 *  the notes first and answers again. A spoken question gets its better answer spoken too. Null when nothing better. */
export async function talkDeeper(first: CallReply, thread: Promise<string | null>, signal: AbortSignal): Promise<CallReply | null> {
  if (!first.turnId || !first.ask) return null
  const threadId = (await thread) ?? undefined
  const r = await pluxTurn(first.ask, { threadId, signal, deeperOf: first.turnId, ...(first.spoken ? { voice: true, mode: 'ptt' as const } : {}) })
  if (!r.improved || !r.text) return null
  const k = kept.find((x) => x.id === first.turnId)
  if (k) Object.assign(k, { text: r.text, cites: r.sources.map((x) => x.label) })
  return { text: r.text, sources: r.sources, ...(r.shows?.length ? { shows: r.shows } : {}), ...(r.says ? { says: r.says } : {}) }
}

export default function TalkScreen() {
  useTrack(mvpDials)
  useTrack(dock)
  /* Live means the backend answered. On the record that's POST /threads opening (or resuming) the dock thread; off
     the record no thread is opened, and the speech config read stands in as the check. Start waits until this
     settles (`ready`); if the backend can't be reached, the sample call runs and nothing is posted. */
  const [live, setLive] = useState(false)
  const [ready, setReady] = useState(false)
  const [holdOff, setHoldOff] = useState<string | null>(holdOffLine('loading'))
  const thread = useRef<Promise<string | null>>(Promise.resolve(null))
  /** The device's voice, once speech to text is known to be on this build (SPEECH=parakeet). */
  const [voice, setVoice] = useState<TalkVoice | null>(null)
  useEffect(() => {
    kept.length = 0
    let alive = true
    const speech = speechConfig()
    // POST /threads is open-or-resume: it returns the open dock thread, never a closed one from the list.
    thread.current = dock.offRecord ? Promise.resolve(null) : openTalkThread().then((t) => t.id).catch(() => null)
    const reached = dock.offRecord ? speech.then(() => true, () => false) : thread.current.then((id) => !!id)
    void reached.then((ok) => {
      if (!alive) return
      setLive(ok)
      setReady(true)
    })
    const tv = createTalkVoice({ sid })
    speech.then(
      async (cfg) => {
        const hears = cfg.enabled ? await tv.canHear() : false
        if (!alive) return
        setHoldOff(holdOffLine(cfg, hears))
        // The model (about 0.66 GB) is usually loaded already (AgentLayer warms it while the page is idle); if not,
        // it starts now, so it's ready by the first hold.
        if (hears) {
          setVoice(tv)
          void tv.warm().catch(() => {})
        }
      },
      () => alive && setHoldOff(holdOffLine('error'))
    )
    return () => {
      alive = false
      tv.close()
    }
  }, [])
  const call = useCall(
    TALK,
    ['Okay.', 'Achha, okay.', 'Right.'],
    live ? (text, _step, signal, how) => talkTurn(text, thread.current, signal, how === 'ptt' ? voice : null) : undefined,
    { live, voice: live ? voice : null, onHeard: (t, upto) => void markHeard(t, upto), onDeepen: (r, signal) => talkDeeper(r, thread.current, signal) }
  )
  // Once the call starts, its own flag decides what the screen says, so a sample call keeps its label.
  const isLive = call.started ? call.live : live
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
        sample={isLive ? (dock.offRecord ? 'Off the record. This chat isn’t kept.' : undefined) : 'Sample conversation, worked out from your plan.'}
        holdOff={isLive ? holdOff : null}
        ready={ready}
        maxLength={TURN_MAX}
        end={
          <>
            <p>Nothing in your plan changed.</p>
            {isLive && kept.slice(-3).map((k) => (
              <SaveToNotebook key={k.id} item={{ source: `plux-${k.id}`, skill: null, kind: 'citation', author: 'plux', text: k.text, from: 'Plux · in Talk', extra: { cite: k.cites.join(' · '), cites: k.cites } }} />
            ))}
            <a className="pill small accent" href={placeHref('map')} onClick={(e) => { e.preventDefault(); leave(); void goPlace(placeHref('map')) }}>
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
