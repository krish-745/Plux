/**
 * A talk room (M5 interview, M6 role play), on Arena kit v2 and the app's own chat layer. The opponent's card is the
 * character Plux plays (03b: Plux steps out, plays the part, steps back): it stands at the left, its name tag saying
 * what it is doing. The transcript is the chat thread every conversation in Funda uses (assistant-ui primitives,
 * streamed words, the composer and SendKey), so an interview reads like talking to Plux, in a different hat.
 *
 * Voice is drawn ahead (Voice-1): holding the talk key "says" the sample answer, as /mvp does; nothing listens (PS §5).
 * Mistakes cost nothing mid-session; the report comes after: a fixed rubric scores each criterion in code, the
 * student's own words quoted, the one to fix with a stronger version, what it changed, and one next step.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { PluxTag } from '@/base/PluxTag'
import { ChatProvider, ChatThread, useChat, type ChatMsg, type Script } from '@/base/chat'
import { StepLoader } from '@/base/ds/States'
import { Cells, Clock, OpponentCard, RubricRow, TapeMove, type CellState, type Opponent } from '@/base/arena'
import { REFLEX, SCRIPT } from '@/mvp/arena'

const SCORING = [{ label: 'Plux steps back out of the part', secs: 1 }, { label: 'Scoring each criterion', secs: 1 }, { label: 'Finding your words for each', secs: 1 }]

/** what the fixed recipe scored, with the student's words; one to fix */
const REPORT = [
  { k: 'Problem solving', level: 3, quote: 'Then a token bucket per key in Redis, refilled every second, so short bursts are fine.', why: 'Picked a real design and placed it.' },
  { k: 'Trade-offs', level: 2, quote: 'Sliding window is more exact, I think. The bucket is cheaper and allows bursts.', why: 'Named the option, not what each one costs.', fix: true,
    better: 'A bucket allows bursts up to its size and costs one counter; a sliding window is exact but keeps a log per key. For shared team keys I’d pick the bucket and size it to the team.' },
  { k: 'Clarity', level: 3, quote: 'First, is the limit per user or per API key?', why: 'Asked before designing.' },
  { k: 'Edge cases', level: 2, quote: 'We could just let requests through? Or keep a small local count on each server.', why: 'Found the fallback; didn’t say what failing open risks.' },
]

const studentTurns = (msgs: readonly ChatMsg[]) => msgs.filter((m) => m.role === 'user').length
const ROUNDS = SCRIPT.length - 1

function script(): Script {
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

export default function TalkRoom({ o, axis, onLeave }: { o: Opponent; axis: { k: string; you: number }; onLeave: () => void }) {
  const s = useMemo(script, [])
  const [phase, setPhase] = useState<'live' | 'scoring' | 'done'>('live')
  return (
    <ChatProvider script={s}>
      {phase === 'done' ? <Report o={o} axis={axis} onLeave={onLeave} /> : <Live o={o} phase={phase} onEnd={() => setPhase('scoring')} onScored={() => setPhase('done')} onLeave={onLeave} />}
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

function Live({ o, phase, onEnd, onScored, onLeave }: { o: Opponent; phase: 'live' | 'scoring'; onEnd: () => void; onScored: () => void; onLeave: () => void }) {
  const chat = useChat()
  const left = useClock(o.mins * 60)
  const n = studentTurns(chat.msgs)
  const over = n >= ROUNDS && !chat.running && !chat.typing
  const [held, setHeld] = useState(false)
  const [step, setStep] = useState(0)
  const status = phase === 'scoring' ? 'Stepping back' : held ? 'Listening' : chat.typing || chat.running ? 'Thinking' : null
  const cells: CellState[] = Array.from({ length: ROUNDS }, (_, i) => (i < n ? 'done' : 'blank'))

  useEffect(() => {
    if (!over || phase !== 'live') return
    const t = setTimeout(onEnd, 1200)
    return () => clearTimeout(t)
  }, [over, phase])
  useEffect(() => {
    if (phase !== 'scoring') return
    const a = setTimeout(() => setStep(1), 700), b = setTimeout(() => setStep(2), 1400), c = setTimeout(onScored, 2200)
    return () => [a, b, c].forEach(clearTimeout)
  }, [phase])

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

function Report({ o, axis, onLeave }: { o: Opponent; axis: { k: string; you: number }; onLeave: () => void }) {
  const solid = REPORT.filter((r) => r.level >= 3).length
  const fix = REPORT.find((r) => r.fix)!
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end is-talk">
        <OpponentCard o={o} w={84} live={false} />
        <h1>Solid on {solid} of {REPORT.length}. {fix.k} is the one to fix.</h1>
        <p className="ar1-end-sub">Scored by a fixed rubric, your own words beside each. Practice: it counts a little, never alone.</p>
        <ol className="ak-rubric">
          {REPORT.map((r) => <RubricRow key={r.k} {...r} />)}
        </ol>
        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            <TapeMove k={axis.k} from={axis.you} to={axis.you} />
            <p>Practice moves a level slowly. A timed set on {fix.k.toLowerCase()} would move it faster.</p>
          </div>
          <div className="ar1-end-block">
            <h2>Next</h2>
            <p className="ar1-next">Redo turn 3: say what each option costs.</p>
            <div className="ar1-end-acts">
              <button type="button" className="pill small" onClick={() => toast('Turn 3, again')}>Redo turn 3</button>
              <button type="button" className="pill small ghosted" onClick={() => toast('Rate limiting, Notebook')}><Icon name="book" size={14} /> Learn this</button>
            </div>
          </div>
        </div>
        <div className="ar1-end-out"><button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button></div>
      </section>
    </main>
  )
}
