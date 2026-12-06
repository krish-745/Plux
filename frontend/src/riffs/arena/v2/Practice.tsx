/**
 * The practice desk (R-034, R-130), on Arena kit v2. Hints are free and the student sets the pace: no clock, the
 * question on the app's own pick rows, and the hint ladder as a deck of slips beside it (HintStack). One pick settles
 * a question: the right row turns pistachio, a wrong pick takes the amber edge, and the reason follows in a line.
 *
 * The questions, the hints (the first two are the stored ones, POST /api/items/{id}/hint) and the marking all come from
 * the server (api.ts); the key never reaches the browser until a question is answered or shown. The third rung shows the
 * answer, so it asks the server to reveal it (and nothing is counted on that question).
 *
 * The cells in the bar keep the honest record as it goes: alone (paper), with a hint (half), shown (a ring, not counted),
 * not right (amber). The end says how many went alone, adds them to the solo rate (R-127), and points at the mock.
 */
import { placeHref } from '@/base/places'
import { useEffect, useRef, useState } from 'react'
import Icon from '@/base/Icon'
import { toast } from '@/base/glass'
import { AskRow, numberKey, rove } from '@/base/chat'
import MathText from '@/base/MathText'
import { Cells, HintStack, type CellState, type Opponent } from '@/base/arena'
import { HINT_RUNGS } from '@/mvp/arena'
import { checkAnswer, finishDesk, hintText, loadDesk, type ApiCheck, type ApiQuestion } from './api'
import { ApiError } from '@/api/client'
import { LOOP_MODE_LINE, fetchLoopDesk, type LoopDesk } from '@/mvp/arenaApi'
import { useLoopDesk } from '@/mvp/useLoopDesk'
import { Loading, Notice } from './Wait'

type Try = { pick: number | null; rung: number; shown: boolean; ok: boolean }

const stateOf = (t?: Try): CellState => (!t ? 'blank' : t.shown ? 'shown' : !t.ok ? 'wrong' : t.rung ? 'hint' : 'done')
const noteOf = (t: Try) => (t.shown ? 'Shown, not counted' : !t.ok ? 'Not this one' : t.rung ? `With ${t.rung} hint${t.rung > 1 ? 's' : ''}` : 'Alone')
const GETTING = [{ label: 'Getting your questions', secs: 1 }]

export default function PracticeRoom({ o, room, onLeave }: { o: Opponent; room: string; onLeave: () => void }) {
  const [desk, setDesk] = useState<ApiQuestion[] | 'loading' | 'failed'>('loading')
  const [loop, setLoop] = useState<LoopDesk | null>(null)
  const [again, setAgain] = useState(0)
  useEffect(() => {
    let alive = true
    setDesk('loading')
    setLoop(null)
    // The core loop's desk first, one question at a time; the server says 404/409 for a room it has none for or under
    // P1_PRACTISE=blocks, and then the fixed desk plays as before. Any other failure is a failed desk, said so.
    fetchLoopDesk(room)
      .catch((e) => {
        if (e instanceof ApiError && (e.status === 404 || e.status === 409)) return null
        throw e
      })
      .then((l) => {
        // nothing for the loop to ask (every topic proven, nothing due): practise the fixed set instead of a dead end
        if (l?.loop && l.next_topic) return void (alive && setLoop(l))
        return loadDesk(room).then((d) => alive && setDesk(d.questions))
      })
      .catch(() => alive && setDesk('failed'))
    return () => { alive = false }
  }, [room, again])
  if (loop) return <LoopPractice o={o} room={room} desk={loop} onLeave={onLeave} />
  if (desk === 'loading') return <Loading steps={GETTING} />
  if (desk === 'failed') return <Notice title="The desk didn’t load." line="The server couldn’t be reached. Nothing was started." onRetry={() => setAgain((n) => n + 1)} onLeave={onLeave} />
  if (!desk.length) return <Notice title="Nothing on this desk yet." line="No question here can be marked by code right now." onLeave={onLeave} />
  return <Desk o={o} room={room} qs={desk} onLeave={onLeave} />
}

/** The desk on the core loop: one question at a time, the loop's pick said in the bar (a check question, a review),
 *  a retry after a wrong first try, "Show me" as giving up. State and calls are useLoopDesk, shared with the /mvp desk. */
function LoopPractice({ room, desk, onLeave }: { o: Opponent; room: string; desk: LoopDesk; onLeave: () => void }) {
  const d = useLoopDesk(room, desk)
  const list = useRef<HTMLDivElement>(null)
  const { q, qu } = d
  useEffect(() => { list.current?.querySelector<HTMLElement>('[data-row]')?.focus({ preventScroll: true }) }, [q?.attempt_id])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (d.phase !== 'ready' || e.defaultPrevented || e.metaKey || e.ctrlKey || (e.target as HTMLElement).closest('input, textarea, [contenteditable]')) return
      if ((e.key === 'h' || e.key === 'H') && !d.confirmish) { e.preventDefault(); d.openRung(d.rung) }
      else if (e.key === 'Enter' && d.res && !(e.target as HTMLElement).closest('button:not([data-row])')) { e.preventDefault(); d.next() }
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })
  if (d.phase === 'asking' && !q)
    return d.err ? <Notice title="The desk didn’t open." line={d.err} onRetry={d.retry} onLeave={onLeave} /> : <Loading steps={GETTING} />
  if (d.phase === 'empty') return <Notice title="Nothing to ask on this desk right now." line="The topics here are proven and none is due back yet. A review will come when it is due." onLeave={onLeave} />
  if (d.phase === 'done') {
    const alone = d.log.filter((t) => t.ok && !t.hints).length
    return (
      <main className="ar1-room is-end">
        <section className="ar1-end">
          <h1>{alone} of {d.log.length} alone.{alone < d.log.length ? ' Hints cost nothing.' : ' No nudges needed.'}</h1>
          <ol className="ar1-tally">
            {d.log.map((t, i) => (
              <li key={i}>
                <Cells cells={[t.shown ? 'shown' : !t.ok ? 'wrong' : t.hints ? 'hint' : 'done']} at={-1} label={desk.topics.find((x) => x.topic === t.topic)?.name ?? t.topic} />
                <span className="ar1-tally-q">
                  <b>{t.question ? <MathText text={t.question} /> : desk.topics.find((x) => x.topic === t.topic)?.name ?? t.topic}</b>
                  {t.question && <small>{desk.topics.find((x) => x.topic === t.topic)?.name ?? t.topic}{t.answer ? <> · Answer: <MathText text={t.answer} /></> : null}</small>}
                </span>
                <span>{t.shown ? 'Shown, given up' : !t.ok ? 'Not this one' : t.hints ? `With ${t.hints} hint${t.hints > 1 ? 's' : ''}` : 'Alone'}</span>
              </li>
            ))}
          </ol>
          <div className="ar1-end-row">
            <div className="ar1-end-block">
              <h2>What it changed</h2>
              {d.solo && <p className="ar1-solo"><b>{d.solo.alone} of {d.solo.tried}</b> solved alone, across all your practice</p>}
              <p>Practice never moves a level. The clean answers go toward proof of the topic.</p>
            </div>
          </div>
          <div className="ar1-end-out"><button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button></div>
        </section>
      </main>
    )
  }
  if (!q || !qu || !q.attempt_id) return null
  const cells: CellState[] = Array.from({ length: d.total }, (_, i) => {
    const t = d.log[i]
    return i === d.position - 1 && d.res ? (d.shown ? 'shown' : !d.ok ? 'wrong' : d.rung ? 'hint' : 'done')
      : t ? (t.shown ? 'shown' : !t.ok ? 'wrong' : t.hints ? 'hint' : 'done') : 'blank'
  })
  const rungs = HINT_RUNGS.map((label, i) => ({ label, body: i < 2 ? (d.texts[i] ? <MathText text={d.texts[i]} /> : '…') : d.answerText ? <><b><MathText text={d.answerText} />.</b> <MathText text={d.res?.solution} /></> : '…' }))
  const lead = d.verdict
  return (
    <main className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast('Left the desk. A desk is saved when you finish it.') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid"><Cells cells={cells} at={d.position - 1} /></div>
        <div className="ar1-bar-end"><span className="ui-status" data-state="idle">{LOOP_MODE_LINE[q.mode]}</span></div>
      </header>
      <div className="ar1-desk">
        <section className="ar1-q is-desk" key={q.attempt_id} aria-labelledby="ar1-qtext" aria-busy={d.busy}>
          <p className="ar1-q-meta">{desk.topics.find((t) => t.topic === q.topic)?.name ?? q.topic} · Question {d.position} of {d.total} · {qu.source ?? qu.sources?.[0]?.label ?? 'Question bank'}</p>
          <h2 id="ar1-qtext" style={{ whiteSpace: 'pre-line' }}><MathText text={qu.stem ? `${qu.stem}\n\n${qu.text}` : qu.text} /></h2>
          {d.fmt === 'numeric' ? (
            <div className="ar1-type">
              <input className="ui-input" inputMode="decimal" autoComplete="off" aria-label="Your answer" placeholder="Type the number"
                value={typeof d.given === 'string' ? d.given : ''} disabled={!!d.res || d.busy}
                onChange={(e) => d.type(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') void d.check() }} />
            </div>
          ) : (
            <div
              ref={list}
              className="cht-rows ar1-opts"
              role={d.fmt === 'msq' ? 'group' : 'radiogroup'}
              aria-labelledby="ar1-qtext"
              onKeyDown={(e) => { rove(e, list.current); if (!d.res && d.fmt === 'mcq') numberKey(e, d.options.length, d.choose); else if (/^[1-9]$/.test(e.key)) e.preventDefault() }}
            >
              {d.options.map((opt, i) => (
                <AskRow
                  key={opt}
                  opt={{ id: String(i), label: opt }}
                  i={i}
                  on={Array.isArray(d.given) ? d.given.includes(i) : d.given === i}
                  mark={d.res ? (i === d.right ? 'right' : undefined) : d.tried.includes(i) ? 'wrong' : undefined}
                  onPress={() => d.choose(i)}
                />
              ))}
            </div>
          )}
          {!d.res && (
            <div className="ar1-said">
              {lead && <p role="status"><b>{lead}</b></p>}
              <div className="ar1-end-acts">
                {d.confirmish && <button type="button" className="pill matte" disabled={d.busy} onClick={() => void d.reveal()}>Show me</button>}
                <button type="button" className="pill matte accent" disabled={!d.canCheck || d.busy} onClick={() => void d.check()}>{d.retrying ? 'Check again' : 'Check'}</button>
              </div>
            </div>
          )}
          {d.err && (
            <div className="ar1-said" role="alert">
              <p><b>{d.err}</b></p>
            </div>
          )}
          {d.res && (
            <div className="ar1-said" role="status">
              <p><b>{lead}</b> <MathText text={d.res.solution} /></p>
              <button type="button" className={d.last ? 'pill matte accent' : 'pill matte'} onClick={d.next}>
                {d.last ? 'Finish' : 'Next question'} <kbd className="ui-kbd">↵</kbd>
              </button>
            </div>
          )}
        </section>

        {!d.confirmish && (
          <aside className="ar1-stuck" aria-label="Hints">
            <h3>Stuck?</h3>
            <HintStack key={q.attempt_id} rungs={rungs} open={d.rung} onOpen={() => d.openRung(d.rung)} locked={!!d.res || d.busy} />
            <p className="ar1-stuck-note">Hints cost nothing. A hinted answer still goes in your log, marked as hinted.</p>
          </aside>
        )}
      </div>
    </main>
  )
}

function Desk({ o, room, qs, onLeave }: { o: Opponent; room: string; qs: ApiQuestion[]; onLeave: () => void }) {
  const [at, setAt] = useState(0)
  const [rung, setRung] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  const [res, setRes] = useState<ApiCheck | null>(null)
  const [texts, setTexts] = useState<Record<number, string>>({})
  const [busy, setBusy] = useState(false)
  const [oops, setOops] = useState(false)
  const [log, setLog] = useState<Try[]>([])
  const [tries, setTries] = useState<{ item_id: string; response: number | null; shown: boolean; hints: number }[]>([])
  const [done, setDone] = useState<{ alone: number; tried: number } | 'sending' | 'failed' | null>(null)
  const list = useRef<HTMLDivElement>(null)

  const q = qs[at]!
  const shown = !!res?.shown
  const answered = res != null
  const ok = res?.correct === true
  const last = at === qs.length - 1
  const right = res?.answer_index ?? -1
  const cells: CellState[] = qs.map((_, i) => (i === at && answered ? stateOf({ pick, rung, shown, ok }) : stateOf(log[i])))

  const ask = (response: number | null, reveal: boolean) => {
    setBusy(true)
    setOops(false)
    checkAnswer(room, q.item_id, response, reveal).then(setRes).catch(() => setOops(true)).finally(() => setBusy(false))
  }
  const choose = (i: number) => {
    if (answered || busy) return
    setPick(i)
    ask(i, false)
  }
  const hint = () => {
    if (answered || busy || rung >= HINT_RUNGS.length) return
    const r = rung
    setRung(r + 1)
    if (r < 2) {
      setTexts((t) => ({ ...t, [r]: '…' }))
      hintText(q.item_id, (r + 1) as 1 | 2).then((h) => setTexts((t) => ({ ...t, [r]: h.text }))).catch(() => setTexts((t) => ({ ...t, [r]: 'The hint didn’t load. Try again in a moment.' })))
    } else ask(null, true)
  }
  const send = (all: typeof tries) => {
    setDone('sending')
    finishDesk(room, all).then((d) => setDone({ alone: d.solo.alone, tried: d.solo.tried })).catch(() => setDone('failed'))
  }
  const next = () => {
    if (!res) return
    const all = [...tries, { item_id: q.item_id, response: shown ? null : pick, shown, hints: rung }]
    setTries(all)
    setLog((l) => [...l, { pick, rung, shown, ok }])
    if (last) return send(all)
    setAt(at + 1)
    setRung(0)
    setPick(null)
    setRes(null)
    setTexts({})
  }

  useEffect(() => { list.current?.querySelector<HTMLElement>('[data-row]')?.focus({ preventScroll: true }) }, [at])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (done || e.defaultPrevented || e.metaKey || e.ctrlKey || (e.target as HTMLElement).closest('input, textarea, [contenteditable]')) return
      if (e.key === 'h' || e.key === 'H') { e.preventDefault(); hint() }
      else if (e.key === 'Enter' && answered && !(e.target as HTMLElement).closest('button:not([data-row])')) { e.preventDefault(); next() }
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  if (done === 'sending') return <Loading steps={[{ label: 'Adding it to your practice log', secs: 1 }]} />
  if (done === 'failed') return <Notice title="Your practice didn’t save." line="The server couldn’t be reached. Your answers are still here." onRetry={() => send(tries)} onLeave={onLeave} />
  if (done) return <End o={o} room={room} qs={qs} log={log} solo={done} onLeave={onLeave} />

  const rungs = HINT_RUNGS.map((label, i) => ({
    label,
    body: i < 2 ? (texts[i] ? <MathText text={texts[i]} /> : '…') : right >= 0 ? <><b><MathText text={q.options[right]} />.</b> <MathText text={res?.solution} /></> : '…',
  }))
  const said = shown ? 'Shown, not counted.' : ok ? (rung ? `Right, with ${rung} hint${rung > 1 ? 's' : ''}.` : 'Right, alone.') : 'Not this one.'

  return (
    <main className="ar1-room">
      <header className="ar1-bar">
        <button type="button" className="pill small ghosted" onClick={() => { onLeave(); toast('Left the desk. A desk is saved when you finish it.') }}>
          <Icon name="arrow" size={14} style={{ rotate: '180deg' }} /> Leave
        </button>
        <div className="ar1-bar-mid">
          <Cells cells={cells} at={at} />
        </div>
        <div className="ar1-bar-end">
          <span className="ui-status" data-state="idle">Practice · hints are free</span>
        </div>
      </header>

      <div className="ar1-desk">
        <section className="ar1-q is-desk" key={q.item_id} aria-labelledby="ar1-qtext" aria-busy={busy}>
          <p className="ar1-q-meta">Question {at + 1} of {qs.length} · {q.source}</p>
          <h2 id="ar1-qtext" style={{ whiteSpace: 'pre-line' }}><MathText text={q.stem ? `${q.stem}\n\n${q.text}` : q.text} /></h2>
          <div
            ref={list}
            className="cht-rows ar1-opts"
            role="radiogroup"
            aria-labelledby="ar1-qtext"
            onKeyDown={(e) => { rove(e, list.current); if (!answered) numberKey(e, q.options.length, choose); else if (/^[1-9]$/.test(e.key)) e.preventDefault() }}
          >
            {q.options.map((opt, i) => (
              <AskRow
                key={opt}
                opt={{ id: String(i), label: opt }}
                i={i}
                on={pick === i}
                mark={answered ? (i === right ? 'right' : pick === i ? 'wrong' : undefined) : undefined}
                onPress={() => choose(i)}
              />
            ))}
          </div>
          {oops && (
            <div className="ar1-said" role="alert">
              <p><b>That didn’t reach the server.</b> Nothing was marked.</p>
              <button type="button" className="pill matte" onClick={() => (rung >= HINT_RUNGS.length ? ask(null, true) : pick != null && ask(pick, false))}>Try again</button>
            </div>
          )}
          {answered && (
            <div className="ar1-said" role="status">
              <p><b>{said}</b> <MathText text={res?.solution} /></p>
              <button type="button" className={last ? 'pill matte accent' : 'pill matte'} onClick={next}>
                {last ? 'Finish' : 'Next question'} <kbd className="ui-kbd">↵</kbd>
              </button>
            </div>
          )}
        </section>

        <aside className="ar1-stuck" aria-label="Hints">
          <h3>Stuck?</h3>
          <HintStack key={q.item_id} rungs={rungs} open={rung} onOpen={hint} locked={answered || busy} />
          <p className="ar1-stuck-note">Hints cost nothing. A hinted answer still goes in your log, marked as hinted.</p>
        </aside>
      </div>
    </main>
  )
}

function End({ qs, log, solo, onLeave }: { o: Opponent; room: string; qs: ApiQuestion[]; log: Try[]; solo: { alone: number; tried: number }; onLeave: () => void }) {
  const alone = log.filter((t) => t.ok && !t.rung).length
  const weak = qs.find((_, i) => !(log[i]!.ok && !log[i]!.rung))
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end">
        <h1>{alone} of {log.length} alone.{alone < log.length ? ' Hints cost nothing.' : ' No nudges needed.'}</h1>
        <ol className="ar1-tally">
          {qs.map((q, i) => (
            <li key={q.item_id}>
              <Cells cells={[stateOf(log[i])]} at={-1} label={q.skill} />
              <b>{q.skill}</b>
              <span>{noteOf(log[i]!)}</span>
            </li>
          ))}
        </ol>

        <div className="ar1-end-row">
          <div className="ar1-end-block">
            <h2>What it changed</h2>
            <p className="ar1-solo"><b>{solo.alone} of {solo.tried}</b> solved alone, across all your practice</p>
            <p>Practice never moves a level. It shows where you still need a nudge.</p>
          </div>
          <div className="ar1-end-block">
            <h2>Next</h2>
            <p className="ar1-next">{weak ? `${weak.skill} once more, then the timed mock.` : 'You’re ready for the timed mock.'}</p>
            <div className="ar1-end-acts">
              <button type="button" className="pill small" onClick={() => (location.hash = 'arena/mock')}>Sit the mock</button>
              {weak && <a className="pill small ghosted" href={placeHref('notebook')}><Icon name="book" size={14} /> Open Notebook</a>}
            </div>
          </div>
        </div>
        <div className="ar1-end-out"><button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button></div>
      </section>
    </main>
  )
}
