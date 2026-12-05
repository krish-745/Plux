/**
 * A talk room (M5 interview, M6 role play), on Arena kit v2 and the app's own chat layer. The opponent's card is the
 * character Plux plays (03b: Plux steps out, plays the part, steps back): it stands at the left, its name tag saying
 * what it is doing. The transcript is the chat thread every conversation in Funda uses (assistant-ui primitives,
 * streamed words, the composer and SendKey), so an interview reads like talking to Plux, in a different hat.
 *
 * Voice is drawn ahead (Voice-1): holding the talk key "says" the sample answer, as /mvp does; nothing listens (PS §5).
 * Mistakes cost nothing mid-session; the report comes after: the server scores each criterion by a fixed recipe
 * (POST /arena/talk/{room}/score), the student's own words quoted, the one to fix with a stronger version, what it
 * changed (the server's level before and after), and one next step. The interviewer's lines are still the script.
 */
import { placeHref } from '@/base/places'
import { useEffect, useMemo, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { PluxTag } from '@/base/PluxTag'
import { ChatProvider, ChatThread, useChat, type ChatMsg, type Script } from '@/base/chat'
import { StepLoader } from '@/base/ds/States'
import { Cells, Clock, OpponentCard, RubricRow, TapeMove, type CellState, type Opponent } from '@/base/arena'
import { scoreTalk, type ApiCriterion, type ApiLevel } from './api'
import type { GoalId } from './data'
import { Notice, useMoved } from './Wait'
import { REFLEX, sessionOf } from '@/mvp/arena'

type Line = { them: string; you: string }

const SCORING = [{ label: 'Plux steps back out of the part', secs: 1 }, { label: 'Scoring each criterion', secs: 1 }, { label: 'Finding your words for each', secs: 1 }]

type Scored = { headline: string; criteria: ApiCriterion[] }

const studentTurns = (msgs: readonly ChatMsg[]) => msgs.filter((m) => m.role === 'user').length

/* each room plays its own script (the viva asks about your project, the pitch is a pitch), not the rate limiter's */
function script(SCRIPT: Line[]): Script {
  const ROUNDS = SCRIPT.length - 1
  return {
    open: [{ say: SCRIPT[0]!.them }],
    suggestions: (msgs) => {
      const n = studentTurns(msgs)
      return n < ROUNDS ? [{ prompt: SCRIPT[n]!.you, title: 'The sample answer' }] : []
    },
    reply: (_input, msgs) => {
      const n = studentTurns(msgs)
      const next = SCRIPT[n]
      if (!next) return []
      return [{ wait: 260 }, { say: `${REFLEX[n % REFLEX.length]} ${next.them}` }]
    },
  }
}

export default function TalkRoom({ o, room, goal, levels, axis, onLeave }: { o: Opponent; room: string; goal: GoalId; levels: Record<string, ApiLevel>; axis: { k: string; you: number }; onLeave: () => void }) {
  const [round, setRound] = useState(0)
  return <Round key={round} o={o} room={room} goal={goal} levels={levels} axis={axis} onLeave={onLeave} again={() => setRound((n) => n + 1)} />
}

function Round({ o, room, goal, levels, axis, onLeave, again }: { o: Opponent; room: string; goal: GoalId; levels: Record<string, ApiLevel>; axis: { k: string; you: number }; onLeave: () => void; again: () => void }) {
  const sc = sessionOf(room).script
  const s = useMemo(() => script(sc), [sc])
  const [phase, setPhase] = useState<'live' | 'scoring' | 'done'>('live')
  const [scored, setScored] = useState<Scored | 'failed' | null>(null)
  const turns = useRef<{ who: 'you' | 'them'; text: string }[]>([])
  const send = () => {
    setScored(null)
    scoreTalk(room, turns.current).then(setScored).catch(() => setScored('failed'))
  }
  /* what was said, read off the thread when the round ends, then sent to be scored */
  const end = (msgs: readonly ChatMsg[]) => {
    turns.current = msgs.map((m) => ({ who: m.role === 'user' ? 'you' as const : 'them' as const, text: m.parts.map((p) => (p.type === 'text' ? p.text : '')).join(' ').trim() })).filter((t) => t.text)
    setPhase('scoring')
    send()
  }
  return (
    <ChatProvider script={s}>
      {phase === 'done' && scored && scored !== 'failed'
        ? <Report o={o} scored={scored} goal={goal} levels={levels} axis={axis} onLeave={onLeave} again={again} />
        : phase === 'done' && scored === 'failed'
          ? <Notice title="Your round didn’t get scored." line="The server couldn’t be reached. What you said is still here." onRetry={send} onLeave={onLeave} />
          : <Live o={o} sc={sc} phase={phase === 'scoring' ? 'scoring' : 'live'} ready={scored !== null} onEnd={end} onScored={() => setPhase('done')} onLeave={onLeave} />}
    </ChatProvider>
  )
}

function useClock(total: number) {
  const [left, setLeft] = useState(total)
  useEffect(() => {
    const t0 = performance.now()
    const id = setInterval(() => setLeft(Math.max(0, total - (performance.now() - t0) / 1000)), 500)
    return () => clearInterval(id)
  }, [total])
  return left
}

function Live({ o, sc, phase, ready, onEnd, onScored, onLeave }: { o: Opponent; sc: Line[]; phase: 'live' | 'scoring'; ready: boolean; onEnd: (msgs: readonly ChatMsg[]) => void; onScored: () => void; onLeave: () => void }) {
  const chat = useChat()
  const left = useClock(o.mins * 60)
  const n = studentTurns(chat.msgs)
  const ROUNDS = sc.length - 1
  const over = n >= ROUNDS && !chat.running && !chat.typing
  const [held, setHeld] = useState(false)
  const [step, setStep] = useState(0)
  const status = phase === 'scoring' ? 'Stepping back' : held ? 'Listening' : chat.typing || chat.running ? 'Thinking' : null
  const cells: CellState[] = Array.from({ length: ROUNDS }, (_, i) => (i < n ? 'done' : 'blank'))

  useEffect(() => {
    if (!over || phase !== 'live') return
    const t = setTimeout(() => onEnd(chat.msgs), 1200)
    return () => clearTimeout(t)
  }, [over, phase])
  useEffect(() => {
    if (phase !== 'scoring') return
    const a = setTimeout(() => setStep(1), 700), b = setTimeout(() => setStep(2), 1400)
    return () => [a, b].forEach(clearTimeout)
  }, [phase])
  /* the report opens once the server has answered (or said it couldn't), never before */
  useEffect(() => { if (phase === 'scoring' && ready) onScored() }, [phase, ready])

  /* the talk key: hold it (or Space) and the scripted voice says the sample answer when let go */
  const room = useRef<HTMLElement>(null)
  const say = () => room.current?.querySelector<HTMLElement>('.cht-suggestion')?.click()
  useEffect(() => {
    const down = (e: KeyboardEvent) => { if (e.code === 'Space' && !(e.target as HTMLElement).closest('input, textarea, [contenteditable]') && !e.repeat) { e.preventDefault(); setHeld(true) } }
    const up = (e: KeyboardEvent) => { if (e.code === 'Space' && held) { e.preventDefault(); setHeld(false); say() } }
    addEventListener('keydown', down)
    addEventListener('keyup', up)
    return () => { removeEventListener('keydown', down); removeEventListener('keyup', up) }
  }, [held])

  return (
    <main ref={room} className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast('Left the room. Nothing was scored.') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid">
          <Clock left={left} total={o.mins * 60} />
          <Cells cells={cells} at={Math.min(n, ROUNDS - 1)} label="Turns" />
        </div>
        <div className="ar1-bar-end"><span className="ui-status" data-state="idle">Practice, capped</span></div>
      </header>

      <div className="ar1-talk">
        <aside className="ar1-talker">
          <OpponentCard o={o} w={220} lean={6} />
          <div className="ar1-talker-tag">
            <PluxTag status={status} size={30} />
            <span>as {o.who.toLowerCase()}</span>
          </div>
          <button
            type="button"
            className={cx('pill matte ar1-hold', held && 'on')}
            disabled={phase !== 'live' || over}
            onPointerDown={() => setHeld(true)}
            onPointerUp={() => { setHeld(false); say() }}
            onPointerLeave={() => held && setHeld(false)}
          >
            {held ? <span className="ar1-level" aria-hidden="true"><i /><i /><i /><i /><i /></span> : <Icon name="mic" size={16} />}
            {held ? 'Listening' : 'Hold to talk'}
            {!held && <kbd className="ui-kbd">Space</kbd>}
          </button>
          <p className="ar1-talker-note">Or type. Nothing is scored until the end.</p>
        </aside>
        <section className="ar1-thread" aria-label="The conversation">
          {phase === 'scoring'
            ? <div className="ar1-marking is-inline"><StepLoader steps={SCORING} at={step} /></div>
            : <ChatThread files={false} placeholder={over ? 'That’s the round' : 'Answer, or hold to talk'} />}
        </section>
      </div>
    </main>
  )
}

function Report({ o, scored, goal, levels, axis, onLeave, again }: { o: Opponent; scored: Scored; goal: GoalId; levels: Record<string, ApiLevel>; axis: { k: string; you: number }; onLeave: () => void; again: () => void }) {
  const REPORT = scored.criteria
  const fix = REPORT.find((r) => r.fix) ?? null
  const moves = useMoved(goal, REPORT.filter((r) => r.level > 0).map((r) => r.k), levels, true)
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end is-talk">
        <OpponentCard o={o} w={84} live={false} />
        <h1>{scored.headline}</h1>
        <p className="ar1-end-sub">Scored by the server with a fixed rubric (the interviewer’s lines are scripted; the score is not), your own words beside each. Practice: it counts a little, never alone.</p>
        <ol className="ak-rubric">
          {REPORT.map((r) => <RubricRow key={r.k} k={r.k} level={r.level} quote={r.quote} why={r.why} better={r.better} fix={r.fix} />)}
        </ol>
        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            {moves === null ? <p className="ar1-end-sub">Reading your levels</p> : moves.length ? moves.map((x) => <TapeMove key={x.k} k={x.k} from={x.from} to={x.to} />) : <TapeMove k={axis.k} from={axis.you} to={axis.you} />}
            <p>{fix ? `Practice moves a level slowly. A timed set on ${fix.k.toLowerCase()} would move it faster.` : 'Practice moves a level slowly.'}</p>
          </div>
          <div className="ar1-end-block">
            <h2>Next</h2>
            <p className="ar1-next">{fix ? `Say it again with ${fix.k.toLowerCase()} in it.` : 'Run it again and see what holds.'}</p>
            <div className="ar1-end-acts">
              <button type="button" className="pill small" onClick={again}>Go again</button>
              <a className="pill small ghosted" href={placeHref('notebook')}><Icon name="book" size={14} /> Open Notebook</a>
            </div>
          </div>
        </div>
        <div className="ar1-end-out"><button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button></div>
      </section>
    </main>
  )
}
