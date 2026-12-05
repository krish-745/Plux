/**
 * Studio Talk: the seed pitch (M19, 03g §2/§3), drawn as the room it is. Two investors sit across a table, each behind
 * a folded name card: the angel and the seed fund, both Plux in a different hat (03b: it steps out, plays the part,
 * steps back). The student's side is the transcript and the talk key. Three minutes on the clock for the pitch, then
 * four questions, built from what the student just said (pitch.ts).
 *
 * The moment: when the pitch lands, the two investors turn to each other and exchange a look, a beat of silence, before
 * one leans across the table to ask. Whoever is asking leans in; the other sits back in the dark.
 *
 * Code checks what code can, live in the bar (STU-02); the rest is a rubric, Practised only. The report card is the
 * pitch as said, with a pin on each place a check found.
 */
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { Notice, useHandIn } from '../Wait'
import type { ApiStudioCheck } from '../api'
import { PluxTag } from '@/base/PluxTag'
import { ChatProvider, ChatThread, useChat, type ChatMsg, type Script } from '@/base/chat'
import { StepLoader } from '@/base/ds/States'
import { Cells, Clock, OpponentCard, Pin, StudioBar, StudioReport, type CellState, type Opponent } from '@/base/arena'
import type { GoalId } from '../data'
import { CLOSER, LIMIT_SECS, OPENER, PANEL, WPM, mmss, pitchChecks, questions, readPitch, type Q, type Seat, type Venture, VENTURES } from './pitch-data'
import './pitch.css'

const ROUNDS = 4
/** the look: how long the two investors hold it before the first question */
const LOOK_MS = 1700
const SCORING = [{ label: 'Plux steps out of both parts', secs: 1 }, { label: 'Checking the pitch by code', secs: 1 }, { label: 'Marking your answers', secs: 1 }]
const WORD: Record<Seat, string> = { angel: 'Angel', fund: 'Seed fund' }

const textOf = (m: ChatMsg) => m.parts.map((p) => (p.type === 'text' ? p.text : '')).join('')
const said = (msgs: readonly ChatMsg[]) => msgs.filter((m) => m.role === 'user').map(textOf)
const seatOf = (m?: ChatMsg): Seat | null => (!m ? null : textOf(m).startsWith(`${WORD.fund}:`) ? 'fund' : textOf(m).startsWith(`${WORD.angel}:`) ? 'angel' : null)
const asOpp = (s: Seat): Opponent => ({
  id: s, title: PANEL[s].title, who: PANEL[s].who, art: PANEL[s].art, tint: PANEL[s].tint, icon: PANEL[s].icon, mins: 3, counts: 'capped', push: {}, rules: [],
  brief: s === 'angel' ? 'Backs people first. Asks why you, and why now.' : 'Backs numbers first. Asks where each one comes from.',
})

function script(v: Venture): Script {
  const qsFor = (msgs: readonly ChatMsg[]) => questions(readPitch(said(msgs)[0] ?? '', v), v)
  return {
    open: [{ say: `${WORD.angel}: ${OPENER}` }],
    suggestions: (msgs) => {
      const n = said(msgs).length
      return n === 0 ? [{ prompt: v.sample, title: 'Say the sample pitch' }] : n <= ROUNDS ? [{ prompt: v.answers[n - 1]!, title: 'Say a sample answer' }] : []
    },
    reply: (_input, msgs) => {
      const n = said(msgs).length
      if (n > ROUNDS + 1) return []
      if (n === ROUNDS + 1) return [{ wait: 500 }, { say: `${WORD.angel}: ${CLOSER}` }]
      const q = qsFor(msgs)[n - 1]!
      return [{ wait: n === 1 ? LOOK_MS : 600 }, { say: `${WORD[q.seat]}: ${q.say}` }]
    },
  }
}

export default function PitchRoom({ goal, onLeave }: { goal: GoalId; onLeave: () => void }) {
  const [run, setRun] = useState(0)
  return <Run key={run} v={VENTURES[goal]} goal={goal} onLeave={onLeave} again={() => setRun((r) => r + 1)} />
}

function Run({ v, goal, onLeave, again }: { v: Venture; goal: GoalId; onLeave: () => void; again: () => void }) {
  const s = useMemo(() => script(v), [v])
  const [phase, setPhase] = useState<'live' | 'scoring' | 'done'>('live')
  /* the pitch and the answers go to the server at the end; its checks are what the report shows */
  const { graded, send } = useHandIn('talk', goal)
  const sent = useRef<string[]>([])
  const end = (l: string[]) => { sent.current = l; send({ text: l[0] ?? '', answers: l.slice(1, ROUNDS + 1) }); setPhase('scoring') }
  return (
    <ChatProvider script={s}>
      {phase === 'done' && graded === 'failed' ? <Notice title="Your pitch didn’t get checked." line="The server couldn’t be reached. What you said is still here." onRetry={() => { const l = sent.current; send({ text: l[0] ?? '', answers: l.slice(1, ROUNDS + 1) }) }} onLeave={onLeave} /> : phase === 'done' && Array.isArray(graded) ? <Report v={v} checks={graded} onLeave={onLeave} again={again} /> : <Live v={v} phase={phase === 'scoring' ? 'scoring' : 'live'} ready={graded !== null} onEnd={end} onScored={() => setPhase('done')} onLeave={onLeave} />}
    </ChatProvider>
  )
}

/** the pitch clock: three minutes from the room opening, frozen the moment the pitch is said */
function usePitchClock(stopped: boolean) {
  const [left, setLeft] = useState(LIMIT_SECS)
  const t0 = useRef(0)
  useEffect(() => {
    if (stopped) return
    if (!t0.current) t0.current = performance.now()
    const id = setInterval(() => setLeft(Math.max(0, LIMIT_SECS - (performance.now() - t0.current) / 1000)), 250)
    return () => clearInterval(id)
  }, [stopped])
  return left
}

function Live({ v, phase, ready, onEnd, onScored, onLeave }: { v: Venture; phase: 'live' | 'scoring'; ready: boolean; onEnd: (lines: string[]) => void; onScored: () => void; onLeave: () => void }) {
  const chat = useChat()
  const lines = said(chat.msgs)
  const n = lines.length
  const busy = chat.typing || chat.running
  const last = [...chat.msgs].reverse().find((m) => m.role === 'assistant')
  /* who's asking: the seat of the last line. The look is the beat between the pitch and the first question */
  const look = phase === 'live' && n === 1 && !!last && textOf(last).includes(OPENER)
  const speaking: Seat | null = look || phase !== 'live' ? null : seatOf(last)
  const over = n > ROUNDS && !busy
  const left = usePitchClock(n > 0)
  const checks = pitchChecks(lines[0] ?? null, lines.slice(1), v)
  const [held, setHeld] = useState(false)
  const [step, setStep] = useState(0)
  const cells: CellState[] = Array.from({ length: ROUNDS }, (_, i) => (i < n - 1 ? 'done' : 'blank'))

  useEffect(() => {
    if (!over || phase !== 'live') return
    const t = setTimeout(() => onEnd(lines), 1400)
    return () => clearTimeout(t)
  }, [over, phase])
  useEffect(() => {
    if (phase !== 'scoring') return
    const a = setTimeout(() => setStep(1), 700), b = setTimeout(() => setStep(2), 1400)
    return () => [a, b].forEach(clearTimeout)
  }, [phase])
  /* the report opens once the server has checked the pitch */
  useEffect(() => { if (phase === 'scoring' && ready) onScored() }, [phase, ready])

  /* the talk key: hold it (or Space) and, let go, the scripted voice says the sample; nothing listens (PS §5) */
  const room = useRef<HTMLElement>(null)
  const say = () => room.current?.querySelector<HTMLElement>('.cht-suggestion')?.click()
  useEffect(() => {
    const down = (e: KeyboardEvent) => { if (e.code === 'Space' && !(e.target as HTMLElement).closest('input, textarea, [contenteditable]') && !e.repeat) { e.preventDefault(); setHeld(true) } }
    const up = (e: KeyboardEvent) => { if (e.code === 'Space' && held) { e.preventDefault(); setHeld(false); say() } }
    addEventListener('keydown', down)
    addEventListener('keyup', up)
    return () => { removeEventListener('keydown', down); removeEventListener('keyup', up) }
  }, [held])

  const status = () => (phase === 'scoring' ? 'Stepping back' : look ? 'Thinking' : held && n === 0 ? 'Listening' : null)
  const stage = n === 0 ? 'Your pitch' : look ? 'They look at each other' : n <= ROUNDS ? `Question ${n} of ${ROUNDS}` : 'That’s the pitch'

  return (
    <main ref={room} className="ar1-room pt1-room">
      <StudioBar
        icon="mic"
        word="Talk"
        brief={<>Pitch <b>{v.name}</b>, {v.what}, to an angel and a seed fund. {v.yours}</>}
        checks={checks}
        ready={checks.every((c) => c.pass)}
        onLeave={() => { onLeave(); toast('Left the pitch. Nothing was scored.') }}
        onHand={n > 0 && phase === 'live' ? () => onEnd(lines) : undefined}
        hand="End the pitch"
        end={n === 0 ? <Clock left={left} total={LIMIT_SECS} /> : <Cells cells={cells} at={Math.min(n - 1, ROUNDS - 1)} label="Questions" />}
      />

      <div className="pt1-stage">
        <section className="pt1-panel" aria-label="The panel" data-look={look ? '' : undefined} data-live={speaking ? '' : undefined}>
          <div className="pt1-seats">
            {(['angel', 'fund'] as Seat[]).map((s) => (
              <figure key={s} className={cx('pt1-seat', `is-${s}`)} data-speaking={speaking === s ? '' : undefined} data-back={speaking && speaking !== s ? '' : undefined}>
                <OpponentCard o={asOpp(s)} w={132} />
                <figcaption><PluxTag status={status()} size={24} /><span>as {PANEL[s].title.toLowerCase()}</span></figcaption>
              </figure>
            ))}
          </div>
          {/* the table, a folded name card in front of each seat */}
          <div className="pt1-table" aria-hidden="true">
            <span className="pt1-tent is-angel">The angel</span>
            <span className="pt1-tent is-fund">Seed fund</span>
          </div>
          <div className="pt1-you">
            <span className="pt1-stage-word" aria-live="polite">{stage}</span>
            <button
              type="button"
              className={cx('pill matte ar1-hold', held && 'on')}
              disabled={phase !== 'live' || over || busy}
              onPointerDown={() => setHeld(true)}
              onPointerUp={() => { setHeld(false); say() }}
              onPointerLeave={() => held && setHeld(false)}
            >
              {held ? <span className="ar1-level" aria-hidden="true"><i /><i /><i /><i /><i /></span> : <Icon name="mic" size={16} />}
              {held ? 'Listening' : n === 0 ? 'Hold to pitch' : 'Hold to answer'}
              {!held && <kbd className="ui-kbd">Space</kbd>}
            </button>
            <p className="pt1-note">{n === 0 ? `Or type it. Three minutes said aloud is about ${(LIMIT_SECS / 60) * WPM} words.` : 'Or type. Nothing is scored until the end.'}</p>
          </div>
        </section>

        <section className="pt1-thread" aria-label="The conversation">
          {phase === 'scoring'
            ? <div className="pt1-marking"><StepLoader steps={SCORING} at={step} /></div>
            : <ChatThread files={false} placeholder={over ? 'That’s the pitch' : n === 0 ? 'Your pitch, or hold to talk' : 'Your answer'} />}
        </section>
      </div>
    </main>
  )
}

/** the pitch as said, with a pin on each place a check found something */
function Said({ pitch, answers, qs, v }: { pitch: string; answers: string[]; qs: Q[]; v: Venture }) {
  const r = readPitch(pitch, v)
  const checks = pitchChecks(pitch, answers, v)
  const st = (k: number) => (checks[k - 1]!.pass ? 'pass' : 'fail') as 'pass' | 'fail'
  const money = r.ask && r.money ? { text: r.money, at: pitch.indexOf(r.money, r.ask.at) } : r.ask
  const marks = ([[r.cust, 2], [r.market, 3], [money, 4]] as [{ text: string; at: number } | null, number][])
    .filter((m): m is [{ text: string; at: number }, number] => !!m[0] && m[0].at >= 0)
    .sort((a, b) => a[0].at - b[0].at)
  const parts: ReactNode[] = []
  let at = 0
  for (const [f, k] of marks) {
    if (f.at < at) continue
    parts.push(pitch.slice(at, f.at))
    parts.push(<mark key={k}>{pitch.slice(f.at, f.at + f.text.length)} <Pin n={k} state={st(k)} /></mark>)
    at = f.at + f.text.length
  }
  parts.push(pitch.slice(at))
  return (
    <div className="pt1-said">
      <header><Pin n={1} state={st(1)} /><b>Your pitch</b><span>{mmss(r.secs)} said aloud · {r.words} words</span></header>
      <p className="pt1-said-pitch">{parts}</p>
      <header><Pin n={5} state={st(5)} /><b>Their questions</b></header>
      <ol className="pt1-said-qs">
        {qs.map((q, i) => (
          <li key={i}>
            <span className="pt1-said-q"><em>{WORD[q.seat]}</em> {q.say}</span>
            <span className="pt1-said-a">{answers[i] ?? <i>No answer</i>}</span>
          </li>
        ))}
      </ol>
    </div>
  )
}

function Report({ v, checks, onLeave, again }: { v: Venture; checks: ApiStudioCheck[]; onLeave: () => void; again: () => void }) {
  const chat = useChat()
  const lines = said(chat.msgs)
  const pitch = lines[0] ?? ''
  const answers = lines.slice(1, ROUNDS + 1)
  const r = readPitch(pitch, v)
  const qs = questions(r, v)
  const miss = checks.find((c) => !c.pass)
  const title = !miss ? 'Every piece a pitch needs was there.'
    : miss.id === 'time' ? (r.words < 40 ? 'Too short to be a pitch yet.' : 'Over three minutes. Cut it down.')
    : miss.id === 'cust' ? 'They never heard who pays.'
    : miss.id === 'market' ? 'No number for the market.'
    : miss.id === 'ask' ? 'You never said what you’re raising.'
    : 'A question went unanswered.'
  const sentences = pitch.split(/(?<=[.!?])\s/).filter(Boolean)
  const avg = sentences.length ? r.words / sentences.length : 99
  const real = answers.filter((a) => a.trim().split(/\s+/).length >= 8)
  const sourced = /\b(from|counted|asked|lists|survey|data|aishe)\b/i.test(answers[0] ?? '')
  const shortest = [...answers].sort((a, b) => a.length - b.length)[0]
  const next = !miss
    ? 'Pitch it to someone real this week. Then run the customer interview: the angel’s second question is the one customers answer.'
    : miss.id === 'time' ? 'Cut it to five sentences: the problem, who pays, the number, the traction, the ask.'
    : miss.id === 'cust' ? `Say who pays in the first two sentences: a ${v.custWord}, not “people”.`
    : miss.id === 'market' ? 'Count the customers you could reach, and say where the count comes from.'
    : miss.id === 'ask' ? 'End on one line: how much, and what it buys in twelve months.'
    : 'Answer each question in a sentence or two, with one fact.'

  return (
    <main className="ar1-room is-end pt1-room">
      <StudioReport
        title={title}
        sub="Code checked what it can. The rest is a rubric, and a pitch only ever counts as practice."
        artefact={<Said pitch={pitch} answers={answers} qs={qs} v={v} />}
        checks={checks}
        marked={[
          { label: 'Clarity', level: avg <= 22 ? 3 : 2, quote: sentences[0], feedback: avg <= 22 ? 'Short sentences an investor can repeat to a partner.' : 'Long sentences. Say one thing in each.', practised: true },
          { label: 'Numbers', level: r.market && r.money ? (sourced ? 4 : 3) : r.market || r.money ? 2 : 1, quote: r.market?.text, feedback: sourced ? 'Asked where the number comes from, you had the source. That’s what the fund wanted.' : 'Every number gets “where’s that from?” Have the source ready before you say it.', practised: true },
          { label: 'Handling questions', level: Math.max(1, real.length), quote: shortest, feedback: real.length === ROUNDS ? 'Every question got a straight answer with a fact in it.' : 'A short answer reads as a dodge. One sentence, one fact.', practised: true },
        ]}
        next={next}
        acts={<>
          <button type="button" className="pill small" onClick={again}>Pitch it again</button>
          <button type="button" className="pill small ghosted" onClick={() => toast('Pitching, opened in the Notebook')}><Icon name="book" size={14} /> Learn this</button>
        </>}
        saved="Saved to your Notebook · Practised"
        onLeave={onLeave}
      />
    </main>
  )
}
