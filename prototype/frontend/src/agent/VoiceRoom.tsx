/**
 * Plux's voice, for Talk (Just talk, §3.5) and the Arena's interview, role-play and viva rooms (§3.4, MOD-10).
 * One orb moves through four moods: Ready, Listening, Thinking, Speaking (plus Cut off and No voice). Under it, the
 * live line and the call timer; around it, the transcript. Typing works at every point, with or without a microphone
 * (VOX-05). Plux keeps its ink face in a cap; in a room it plays a part and says so first (03b §4), and its face stays
 * Focused (MOOD-05).
 *
 * Nothing here listens to words. With the student's yes, the microphone gives the glow its level and nothing else;
 * speech to text is the backend's, so a held key plays the sample answer, as the Arena already does (VOX-06, PS §5).
 *
 * `useCall` runs a scripted call (the opener, free turns, the close), so the lead can wire the Arena rooms to the
 * same component. Three orbs sit behind the dev picker (`?dev&proto=orb`): the face in the orb (picked), the orb as
 * its glow, and a ring.
 */
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useMicrophone } from 'voice-glow'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { Transcript, clock, type Role, type Turn } from '@/base/ds/Arena'
import { Beam, Voice, useHidden, useReducedMotion } from './fx'
import { useFollowEnd } from './follow'
import { JumpRail } from './JumpRail'
import type { Say, TalkVoice } from '@/voice/talk'
import type { Show } from './api'
import { DEEPEN_CAP_MS } from './agent'
import { Choice, ShowItem } from './LiveReply'

export type Mood = 'ready' | 'listening' | 'thinking' | 'speaking' | 'interrupted' | 'failed'
export const MOOD_WORD: Record<Mood, string> = { ready: 'Ready', listening: 'Listening', thinking: 'Thinking', speaking: 'Speaking', interrupted: 'Cut off', failed: 'No voice' }
export type OrbLook = 'face' | 'glow' | 'ring'
export const ORB_LOOKS: OrbLook[] = ['face', 'glow', 'ring']

export interface Exchange {
  them: string
  you?: string
}

/** A page cite under a live reply (the turn's `sources`). */
export interface CallSource {
  label: string
  url?: string | null
}
/** What a live backend gave back for one turn. A plain string is a normal reply. */
export interface CallReply {
  text: string
  /** The model didn't answer: the text is the backend's stand-in line. Shown as that, not as a reply. */
  fallback?: boolean
  sources?: CallSource[]
  /** The backend's turn id, for barge-in (POST /api/plux/heard). */
  turnId?: string
  /** A voiced reply's lines, played by ref (voice/talk.ts). */
  says?: Say[]
  /** The reply cites no note, so a deeper notes search may find a better one (`done.deeper`). */
  deeper?: boolean
  /** What the reply's tools put on screen: a lesson, cards on the plan, a choice to pick. */
  shows?: Show[]
  /** The question this answers and whether it was spoken, for the deeper pass. */
  ask?: string
  spoken?: boolean
}
/** The deeper notes search under a reply, as the sidebar shows it (LiveReply): running, swapped in, or no better. */
export type Deep = 'run' | 'done' | 'same' | 'stopped'
/** A transcript turn, plus what a live reply carried. Transcript ignores the extra fields. */
export type CallTurn = Turn & { fallback?: boolean; sources?: CallSource[]; shows?: Show[] }

/** Labels a stand-in reply wherever the reply shows. */
export const FALLBACK_LABEL = 'The model didn’t answer, so this is a stand-in reply.'
export const UNREACHED_LINE = 'I couldn’t reach Plux just now. Try again in a moment.'

/* ---------- The level the glow follows ---------- */

/** A level for the glow: the microphone's while listening (if allowed), a made-up meter from the words while
 *  speaking, a slow breath otherwise. A getter, so nothing re-renders per frame. */
function useLevel(mood: Mood) {
  const m = useRef(mood)
  m.current = mood
  return useMemo(() => {
    const t0 = performance.now()
    return () => {
      const t = (performance.now() - t0) / 1000
      if (m.current === 'speaking') return 0.42 + 0.3 * Math.abs(Math.sin(t * 7.3)) * (0.6 + 0.4 * Math.sin(t * 2.1))
      if (m.current === 'listening') return 0.35 + 0.35 * Math.abs(Math.sin(t * 5.1 + Math.sin(t * 1.7)))
      if (m.current === 'thinking') return 0.3
      return 0.12 + 0.05 * Math.sin(t * 1.4)
    }
  }, [])
}

/* ---------- The orb ---------- */

export function VoiceOrb({ mood, look = 'face', stream, size = 176 }: { mood: Mood; look?: OrbLook; stream?: MediaStream | null; size?: number }) {
  const level = useLevel(mood)
  const reduced = useReducedMotion()
  const hidden = useHidden()
  const live = mood === 'listening' || mood === 'speaking'
  /* The breath and the bloom follow the level through one CSS variable, written once a frame while it's visible. */
  const el = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (reduced || hidden) return
    let raf = 0
    const tick = () => {
      el.current?.style.setProperty('--lv', level().toFixed(3))
      raf = requestAnimationFrame(tick)
    }
    tick()
    return () => cancelAnimationFrame(raf)
  }, [level, reduced, hidden])

  const face = <MascotIcon size={Math.round(size * 0.46)} className="vo-face" />
  return (
    <div ref={el} className={cx('vo', `vo-${look}`, `is-${mood}`)} style={{ '--vo': `${size}px` } as React.CSSProperties} role="img" aria-label={`Plux, ${MOOD_WORD[mood].toLowerCase()}`}>
      {look === 'face' && (
        <>
          <i className="vo-bloom" aria-hidden="true" />
          <Voice className="vo-voice" type="pill" stream={mood === 'listening' ? stream : null} level={level} thinking={mood === 'thinking'} active={mood !== 'failed'}>
            <div className="vo-disc">{face}</div>
          </Voice>
        </>
      )}
      {look === 'glow' && (
        <>
          <i className="vo-sky" aria-hidden="true" />
          <div className="vo-sit">{face}</div>
        </>
      )}
      {look === 'ring' && (
        <Beam active={live || mood === 'thinking'} size="pulse-outside" strength={mood === 'thinking' ? 0.6 : 1} className="vo-ring">
          <div className="vo-disc">{face}</div>
        </Beam>
      )}
    </div>
  )
}

/* ---------- A scripted call ---------- */

const words = (s: string) => s.split(' ')

/** Runs a call from a script: Plux (or the part it plays) speaks word by word, the student holds to talk or types,
 *  a short true-whatever-you-said line fills the wait (the reflex lane), and the call closes after the last line. */
export function useCall(
  script: Exchange[],
  reflex: string[] = ['Okay.', 'Achha, okay.', 'Right.'],
  onSend?: (text: string, step: number, signal: AbortSignal, how?: 'type' | 'ptt') => Promise<string | CallReply | undefined>,
  /** `live`: the backend is there, so a failed turn shows an error and never plays a scripted line as Plux's answer.
   *  Read once, at start(): a call that began as the sample stays the sample, and never starts posting mid-call. */
  opts: {
    live?: boolean
    /** PRD v2 §3.4: the device can hear (speech to text on this build) and Plux's replies are spoken. Live calls only. */
    voice?: TalkVoice | null
    /** Barge-in: how many lines of a turn were heard before the student cut in. */
    onHeard?: (turnId: string, upto: number) => void
    /** The deeper pass (POST /api/plux/turn with deeper_of) for a reply that cites no note: null or no text when it
     *  found nothing better. */
    onDeepen?: (reply: CallReply, signal: AbortSignal) => Promise<CallReply | null>
  } = {}
) {
  const [mood, setMood] = useState<Mood>('ready')
  const [turns, setTurns] = useState<CallTurn[]>([])
  const [step, setStep] = useState(0)
  const [started, setStarted] = useState<number | null>(null)
  const [ended, setEnded] = useState(false)
  /** Whether this call is live and has a sender, both fixed when it starts (null before). A call that starts with no
   *  sender stays scripted even if one turns up later. */
  const [atStart, setAtStart] = useState<{ live: boolean; sends: boolean } | null>(null)
  const isLive = atStart?.live ?? !!opts.live
  const sends = useRef(!!onSend)
  /** The turn in flight: End and unmount abort it, so its reply never lands after the call is over. */
  const inflight = useRef<AbortController | null>(null)
  /* Once the backend has answered (onSend returned a reply), the call is a live chat: the script no longer paces or
     ends it, and the student can keep typing for as many turns as they like. */
  const [liveChat, setLiveChat] = useState(false)
  const timers = useRef<number[]>([])
  const [deep, setDeep] = useState<Deep | undefined>(undefined)
  const deepCtl = useRef<AbortController | null>(null)
  const live = useRef({ mood, step, liveChat, backend: isLive })
  live.current = { mood, step, liveChat, backend: isLive }
  const stopAll = () => {
    timers.current.forEach((t) => (clearTimeout(t), clearInterval(t)))
    timers.current = []
  }
  useEffect(
    () => () => {
      stopAll()
      inflight.current?.abort()
      deepCtl.current?.abort()
    },
    []
  )
  /** Stop searching (or a new question, or End): the first answer stays, as in the sidebar. */
  function stopDeep(shown: Deep | undefined = 'stopped') {
    if (!deepCtl.current) return
    deepCtl.current.abort()
    deepCtl.current = null
    setDeep(shown)
  }
  /** The reply cited no note: search the notes again while it plays. A cited answer replaces the line once the first
   *  one has been spoken, and is spoken too; anything else leaves the first answer as it is. */
  async function deepen(reply: CallReply, spoken: Promise<void>) {
    const ctl = new AbortController()
    deepCtl.current = ctl
    setDeep('run')
    const cap = window.setTimeout(() => ctl.abort(), DEEPEN_CAP_MS)
    let better: CallReply | null = null
    try {
      better = (await opts.onDeepen!(reply, ctl.signal)) ?? null
    } catch {
      better = null
    } finally {
      clearTimeout(cap)
    }
    if (deepCtl.current !== ctl) return // stopped, or a newer question took over
    if (ctl.signal.aborted || !better?.text) {
      deepCtl.current = null
      return setDeep(ctl.signal.aborted ? undefined : 'same')
    }
    await spoken
    if (deepCtl.current !== ctl) return
    deepCtl.current = null
    const swap = { text: better.text, ...(better.sources?.length ? { sources: better.sources } : {}), ...(better.shows?.length ? { shows: better.shows } : {}) }
    setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 && x.who === 'them' ? { ...x, ...swap } : x)))
    setDeep('done')
    if (opts.voice && better.says?.length && live.current.mood !== 'listening' && live.current.mood !== 'thinking') {
      setMood('speaking')
      live.current.mood = 'speaking'
      await opts.voice.speak(undefined, better.says) // its own refs: a cut-in here doesn't trim the stored first answer
      if (live.current.mood === 'speaking') setMood('ready')
    }
  }
  const stamp = () => clock(started ? (Date.now() - started) / 1000 : 0)

  function speak(n: number) {
    const ws = words(script[n]!.them)
    let k = 0
    setMood('speaking')
    setTurns((ts) => [...ts, { who: 'them', text: '', at: stamp(), partial: true }])
    const t = window.setInterval(() => {
      k++
      setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 ? { ...x, text: ws.slice(0, k).join(' '), partial: k < ws.length } : x)))
      if (k >= ws.length) {
        clearInterval(t)
        setMood('ready')
        if (n === script.length - 1) setEnded(true)
      }
    }, 140)
    timers.current.push(t)
  }
  function start() {
    setAtStart({ live: !!opts.live, sends: !!onSend })
    live.current.backend = !!opts.live
    sends.current = !!onSend
    setStarted(Date.now())
    timers.current.push(window.setTimeout(() => speak(0), 400))
  }
  /** Hold to talk. Cutting in while Plux speaks stops it and keeps only what was heard (VOX-03). */
  function press(down: boolean) {
    const s = live.current.mood
    const v = opts.voice
    if (down) stopDeep(undefined) // a new question: the last answer stays as it is
    if (v && (live.current.liveChat || live.current.backend)) return void pressVoice(down, v)
    const mine = script[live.current.step]?.you
    if (down) {
      if (s === 'thinking' || !started || ended || !mine) return
      if (s === 'speaking') {
        stopAll()
        setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 ? { ...x, partial: false, cut: true } : x)))
      }
      const ws = words(mine)
      let k = 0
      setMood('listening')
      setTurns((ts) => [...ts, { who: 'you', text: '', at: stamp(), partial: true }])
      const t = window.setInterval(() => {
        k = Math.min(ws.length, k + 1)
        setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 ? { ...x, text: ws.slice(0, k).join(' ') } : x)))
        if (k >= ws.length) clearInterval(t)
      }, 160)
      timers.current.push(t)
      return
    }
    if (s !== 'listening') return
    stopAll()
    send(mine!)
  }
  /** Hold to talk in a live call: the mic records, the clip becomes text on this device, and that text is the turn.
   *  Cutting in stops Plux's voice and tells the backend how much was heard (VOX-03, R-102). */
  async function pressVoice(down: boolean, v: TalkVoice) {
    const s = live.current.mood
    if (down) {
      if (s === 'thinking' || !started || ended) return
      if (s === 'speaking') {
        const heard = v.stop()
        if (heard) opts.onHeard?.(heard.turnId, heard.upto)
        setTurns((ts) => ts.map((x, i) => (i === ts.length - 1 && x.who === 'them' ? { ...x, partial: false, cut: true } : x)))
      }
      setMood('listening')
      live.current.mood = 'listening'
      try {
        await v.hold()
      } catch {
        setMood('failed')
      }
      return
    }
    if (s !== 'listening') return
    setMood('thinking')
    live.current.mood = 'thinking'
    let text = ''
    try {
      text = await v.release()
    } catch {
      text = ''
    }
    if (!text) return setMood('ready')
    void send(text, 'ptt')
  }
  async function send(text: string, how: 'type' | 'ptt' = 'type') {
    if (!text.trim() || ended) return
    stopDeep(undefined)
    setDeep(undefined)
    setTurns((ts) => {
      const last = ts[ts.length - 1]
      const mine = { who: 'you' as const, text: text.trim(), at: last?.who === 'you' ? last.at : stamp() }
      return last?.who === 'you' && last.partial ? [...ts.slice(0, -1), mine] : [...ts, mine]
    })
    const n = live.current.step + 1
    const wasLive = live.current.liveChat || live.current.backend
    setStep(n)
    // A scripted call ends when the script runs out; a live chat ends only on End.
    if (!wasLive && n >= script.length) return setEnded(true)
    setMood('thinking')
    const sender = sends.current ? onSend : undefined
    if (sender) {
      const ctl = new AbortController()
      inflight.current?.abort()
      inflight.current = ctl
      try {
        const got = await sender(text.trim(), n - 1, ctl.signal, how)
        if (ctl.signal.aborted) return
        const reply: CallReply | undefined = typeof got === 'string' ? (got ? { text: got } : undefined) : got
        if (reply?.text) {
          const extra = { ...(reply.fallback ? { fallback: true, name: 'Plux (stand-in)' } : {}), ...(reply.sources?.length ? { sources: reply.sources } : {}), ...(reply.shows?.length ? { shows: reply.shows } : {}) }
          setTurns((ts) => [...ts, { who: 'them', text: reply.text, at: stamp(), ...extra }])
          setLiveChat(true)
          live.current.liveChat = true
          let spoke = () => {}
          const spoken = new Promise<void>((r) => (spoke = r))
          if (reply.deeper && !reply.fallback && opts.onDeepen) void deepen(reply, spoken)
          if (opts.voice && reply.says?.length) {
            setMood('speaking')
            live.current.mood = 'speaking'
            await opts.voice.speak(reply.turnId, reply.says)
            if (live.current.mood === 'speaking') setMood('ready')
            spoke()
            return
          }
          setMood('ready')
          spoke()
          return
        }
      } catch {
        if (ctl.signal.aborted) return
      } finally {
        if (inflight.current === ctl) inflight.current = null
      }
      if (wasLive || !script[n]) {
        // Mid live chat the script has nothing left to say: say so and keep the input open.
        setTurns((ts) => [...ts, { who: 'them', text: UNREACHED_LINE, at: stamp() }])
        setMood('ready')
        return
      }
    }
    timers.current.push(
      window.setTimeout(() => setTurns((ts) => [...ts, { who: 'them', text: reflex[n % reflex.length]!, at: stamp(), reflex: true }]), 420),
      window.setTimeout(() => speak(n), 1200)
    )
  }
  function end() {
    stopDeep(undefined)
    stopAll()
    opts.voice?.stop()
    inflight.current?.abort()
    inflight.current = null
    setMood('ready')
    setEnded(true)
  }
  const cut = mood === 'ready' && turns[turns.length - 1]?.cut
  return { mood: (cut ? 'interrupted' : mood) as Mood, turns, started, ended, waiting: !!started && !ended && mood === 'ready' && (liveChat || isLive || !!script[step]?.you), live: isLive, start, press, send, end, deep, stopDeep: () => stopDeep() }
}

/* ---------- The room ---------- */

export interface VoiceRoomProps {
  /** "Just talk", or the part Plux plays. */
  title: string
  /** In a room, the part Plux plays; Talk has none. */
  role?: Role
  /** The step-out line, said before a room starts (03b §4). */
  stepOut?: string
  /** What the other side is called in the transcript. */
  them?: string
  call: ReturnType<typeof useCall>
  /** A countdown for timed rooms; otherwise the call timer counts up. */
  limit?: number
  look?: OrbLook
  orbSize?: number
  onLeave: () => void
  leaveLabel?: string
  /** The close: what happens when the call ends (a report, a summary, back). */
  end?: ReactNode
  sample?: string
  /** Hold-to-talk can't be used (a live call with no speech to text): the button is off, Space does nothing, and this
   *  line says why. */
  holdOff?: string | null
  /** False while the screen is still finding out whether the call is live: Start waits, so it can't begin as the
   *  sample and turn live halfway. */
  ready?: boolean
  /** The longest message the backend takes; the box stops there. */
  maxLength?: number
}

export default function VoiceRoom({ title, role, stepOut, them = 'Plux', call, limit, look = 'face', orbSize = 176, onLeave, leaveLabel = 'Leave', end, sample, holdOff, ready = true, maxLength }: VoiceRoomProps) {
  const [mode, setMode] = useState<'voice' | 'text'>('voice')
  const [draft, setDraft] = useState('')
  const mic = useMicrophone()
  const now = useTick(!!call.started && !call.ended)
  const secs = call.started ? Math.floor((now - call.started) / 1000) : 0
  const mood: Mood = mode === 'voice' && mic.state === 'error' ? 'failed' : call.mood

  /* Space holds to talk, except while typing. */
  useEffect(() => {
    if (!call.started || mode !== 'voice' || holdOff) return
    const typing = (e: KeyboardEvent) => e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || (e.target as HTMLElement)?.closest?.('button')
    const down = (e: KeyboardEvent) => e.key === ' ' && !e.repeat && !typing(e) && (e.preventDefault(), call.press(true))
    const up = (e: KeyboardEvent) => e.key === ' ' && !typing(e) && (e.preventDefault(), call.press(false))
    addEventListener('keydown', down)
    addEventListener('keyup', up)
    return () => (removeEventListener('keydown', down), removeEventListener('keyup', up))
  })

  /* The transcript follows the call until the reader scrolls up, and names what came while they were away. */
  const tail = useFollowEnd<HTMLDivElement>(call.turns)
  const line: CallTurn | undefined = [...call.turns].reverse().find((t) => !t.reflex || call.mood === 'thinking')
  const shown = call.started && line?.who === 'them' && !line.partial ? line : undefined

  return (
    <section className={cx('vr', { 'is-live': !!call.started })} aria-label={title}>
      <header className="vr-bar">
        <button type="button" className="pill small ghosted" onClick={onLeave}>
          <Icon name="chevron" size={14} className="vr-back" /> {leaveLabel}
        </button>
        <div className="vr-title">
          <b>{title}</b>
          {role && (
            <span className="vr-badge" aria-label={`Plux, playing ${role.title}`}>
              <span className={cx('an-role', role.kind && `is-${role.kind}`)} aria-hidden="true">
                {role.glyph}
              </span>
              In character
            </span>
          )}
        </div>
        <span className="vr-time" aria-label={limit ? 'Time left' : 'Call time'}>
          {clock(limit ? Math.max(0, limit - secs) : secs)}
        </span>
      </header>

      <div className="vr-stage">
        <div className="vr-orb">
          <VoiceOrb mood={mood} look={look} size={orbSize} stream={mic.stream} />
          <p className="vr-mood" role="status">
            {MOOD_WORD[mood]}
          </p>
          <p key={shown && call.deep === 'done' ? 'deep' : 'line'} className={cx('vr-line', { 'is-swapped': !!shown && call.deep === 'done' })} aria-live="polite">
            {call.started ? (line?.text ?? '') : (stepOut ?? '')}
          </p>
          {shown?.fallback && <small className="vr-sample">{FALLBACK_LABEL}</small>}
          {shown && <DeepLine deep={call.deep} onStop={call.stopDeep} />}
          {!!shown?.sources?.length && <Sources sources={shown.sources} />}
          {!!shown?.shows?.length && <Shows shows={shown.shows} onAsk={call.waiting ? (o) => call.send(o) : undefined} />}
        </div>

        {!call.started ? (
          <div className="vr-start">
            <button
              type="button"
              className="pill accent"
              disabled={!ready}
              onClick={() => {
                if (mode === 'voice' && mic.supported && !holdOff) void mic.start()
                call.start()
              }}
            >
              {role ? 'I’m ready' : 'Start voice chat'}
            </button>
            <button type="button" className="pill ghosted" disabled={!ready} onClick={() => (setMode('text'), call.start())}>
              Type instead
            </button>
            <small>Uses mic level only, if you allow it.</small>
          </div>
        ) : call.ended ? (
          <div className="vr-end">{end}</div>
        ) : (
          <div className="vr-talk">
            {mode === 'voice' ? (
              <button
                type="button"
                className={cx('vr-hold', { on: call.mood === 'listening' })}
                aria-pressed={call.mood === 'listening'}
                disabled={!!holdOff || (!call.waiting && call.mood !== 'speaking' && call.mood !== 'listening')}
                onPointerDown={() => !holdOff && call.press(true)}
                onPointerUp={() => !holdOff && call.press(false)}
                onPointerLeave={() => !holdOff && call.mood === 'listening' && call.press(false)}
              >
                <Icon name="mic" bold size={20} />
                {call.mood === 'listening' ? 'Release to send' : 'Hold to talk'}
                <kbd className="ui-kbd">Space</kbd>
              </button>
            ) : (
              <form
                className="vr-type"
                onSubmit={(e) => {
                  e.preventDefault()
                  if (!call.waiting) return
                  call.send(draft)
                  setDraft('')
                }}
              >
                <label className="mv-sr" htmlFor="vr-type">
                  Your answer
                </label>
                <input id="vr-type" className="ui-input" value={draft} onChange={(e) => setDraft(e.target.value)} placeholder={call.waiting ? 'Type your reply' : 'Wait for Plux to finish'} autoComplete="off" maxLength={maxLength} />
                <button type="submit" className="pill small accent" disabled={!draft.trim() || !call.waiting}>
                  Send
                </button>
              </form>
            )}
            <button type="button" className="pill small ghosted" onClick={() => setMode((m) => (m === 'voice' ? 'text' : 'voice'))}>
              {mode === 'voice' ? 'Type instead' : 'Talk instead'}
            </button>
            {mode === 'voice' && holdOff && <small className="vr-sample">{holdOff}</small>}
          </div>
        )}
      </div>

      {call.turns.filter((t) => !t.reflex).length > (call.ended ? 0 : 1) && (
        <div className="vr-log" ref={tail.ref}>
          {/* The newest line is already under the orb while the call is live; the transcript holds the rest. */}
          <Transcript turns={call.turns.filter((t) => !t.reflex && (call.ended || t !== line))} them={them} />
          <JumpRail show={tail.behind} words={`More from ${them}`} onJump={tail.jump} />
        </div>
      )}
      {sample && <small className="vr-sample">{sample}</small>}
    </section>
  )
}

/** The deeper notes search under the line, in the sidebar's words (LiveReply): a shimmer while it runs, with Stop. */
function DeepLine({ deep, onStop }: { deep?: Deep; onStop: () => void }) {
  if (deep === 'run')
    return (
      <div className="cht-deep vr-deep" role="status" aria-live="polite">
        <span className="cht-spin" aria-hidden="true" />
        <span className="cht-shine">Searching your notes more closely… about 5 seconds</span>
        <button type="button" className="pill small ghosted" onClick={onStop}>
          Stop searching
        </button>
      </div>
    )
  if (deep === 'done') return <small className="vr-sample vr-deep">Updated from your notes.</small>
  if (deep === 'same') return <small className="vr-sample vr-deep">Nothing more in your notes. This answer stands.</small>
  return null
}

/** What the reply's tools put on screen, as the sidebar draws it: a lesson or a place to open, a choice to pick. */
function Shows({ shows, onAsk }: { shows: Show[]; onAsk?: (o: string) => void }) {
  const links = shows.filter((s) => s.kind !== 'choice')
  return (
    <div className="vr-shows">
      {shows.filter((s) => s.kind === 'choice').map((s, i) => (
        <Choice key={i} s={s} onAsk={onAsk} />
      ))}
      {links.length > 0 && (
        <div className="cht-suggest">
          {links.map((s, i) => (
            <ShowItem key={i} s={s} />
          ))}
        </div>
      )}
    </div>
  )
}

/** A live reply's page cites, as chips under the line. */
function Sources({ sources }: { sources: CallSource[] }) {
  return (
    <div className="vr-start" aria-label="Sources">
      {sources.map((s, i) =>
        s.url ? (
          <a key={i} className="pill small ghosted" href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ) : (
          <span key={i} className="pill small ghosted">
            {s.label}
          </span>
        )
      )}
    </div>
  )
}

function useTick(on: boolean) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!on) return
    const t = window.setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [on])
  return now
}
