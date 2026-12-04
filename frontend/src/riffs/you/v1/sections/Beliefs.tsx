/**
 * What I think you know (YOU-10, YOU-11), as an open learner model: the skills are objects (the Plan trail's card
 * faces) with a name and one proof word beside each; the picked one opens in the inspector at the right. Three things
 * stay separate on every belief: how well (the proof word and its line), how sure Plux is (from how much evidence,
 * in words) and the student's own say. "That's wrong" offers a 60-second check or "Disputed for now", which keeps
 * both views. After a check, only the words the evidence changed ink in amber, with a dated proof mark.
 */
import { useEffect, useState, type CSSProperties } from 'react'
import { DeckFace } from '@/mvp/PlainCard'
import { findSkill } from '@/base/journey'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CLAIM, FACE, PROOF_WORD, READS, STOPS, SURE_WORD, type Source } from '../data'
import { beliefOf, beliefs, live } from '../state'
import { loadYou, skillFor } from '../api'
import {
  cancelCheck, claimLater, claimPick, claimStart, dispute, nextQ, pick, record, startCheck, undispute,
} from '../record'

const name = (id: string) => live.names[id] ?? STOPS.find((s) => s.id === id)?.t ?? id
/** a belief's state; a live id the store hasn't seeded yet (or after the dev reset) reads as not started */
const stOf = (id: string) => record.beliefs[id] ?? { state: 'not_started' as const, line: '', sure: 'none' as const, inked: null, provedOn: null, disputed: null }

/** The line, with the words the last check changed inked in amber (the re-ink plays once, on mount). */
function Line({ text, inked }: { text: string; inked: string | null }) {
  if (!inked || !text.includes(inked)) return <>{text}</>
  const [a, b] = [text.slice(0, text.indexOf(inked)), text.slice(text.indexOf(inked) + inked.length)]
  return <>{a}<mark className="yr-ink">{inked}</mark>{b}</>
}

/** The why, with the words the hovered source supports underlined in amber. */
function Why({ text, hot }: { text: string; hot: Source | null }) {
  if (!hot || !text.includes(hot.span)) return <p className="yr-why">{text}</p>
  const i = text.indexOf(hot.span)
  return <p className="yr-why">{text.slice(0, i)}<span className="yr-under">{hot.span}</span>{text.slice(i + hot.span.length)}</p>
}

/** The deck wall: every skill standing in one row, overlapping like boards on a shop wall. Hover lifts one; the
 * picked one is pulled out (up and in front) and the rest step back. One readout line under the wall names whichever
 * card you're on, so the cards carry no words of their own and nothing shifts. */
function Wall({ on, onPick }: { on: string; onPick: (id: string) => void }) {
  useTrack(record, live)
  const [hot, setHot] = useState<string | null>(null)
  const id = hot ?? on
  const st = stOf(id)
  const list = beliefs()
  return (
    <div className="yr-wall-wrap">
      <div className="yr-wall" role="list" aria-label="Skills" onPointerLeave={() => setHot(null)}>
        {list.map((b, i) => {
          const s = stOf(b.id)
          const skill = findSkill(b.id) ?? (live.beliefs ? skillFor(b.id, s.state, name(b.id), s.line) : undefined)
          return (
            <div
              role="listitem"
              key={b.id}
              className={cx('yr-board', on === b.id && 'on', s.disputed && 'disputed', s.inked && 'fresh')}
              style={{ '--yr-i': i, '--yr-n': list.length } as CSSProperties}
              onPointerEnter={() => setHot(b.id)}
              onFocus={() => setHot(b.id)}
              onBlur={() => setHot(null)}
            >
              {skill && <DeckFace skill={skill} proof={FACE[s.state]} onOpen={() => onPick(b.id)} />}
              <span className={cx('yr-board-tick', s.state)} aria-hidden />
            </div>
          )
        })}
      </div>
      <p className="yr-wall-read" aria-live="polite">
        <b>{name(id)}</b>
        <span className={cx('yr-word', st.inked && 'fresh')}>{PROOF_WORD[st.state]}{st.state === 'you_said_so' ? ', you said' : ''}</span>
        <span className={cx('yr-spot-sure')}>{st.disputed ? 'Disputed' : SURE_WORD[st.sure]}</span>
        {hot && hot !== on && <span className="yr-faint">Click to open</span>}
      </p>
    </div>
  )
}

/** The 60-second check, inline: answer first, the right one shows only after you pick. */
function Check({ id }: { id: string }) {
  useTrack(record)
  const b = beliefOf(id)!
  const c = record.check!
  const q = b.check![c.i]!
  const picked = c.picked[c.i]
  const last = c.i === b.check!.length - 1
  return (
    <div className="yr-check" role="group" aria-label={`Check: ${name(id)}`}>
      <div className="yr-check-head">
        <span className="yr-faint num">Question {c.i + 1} of {b.check!.length}</span>
        <button type="button" className="pill small ghosted" onClick={cancelCheck}>Stop</button>
      </div>
      <p className="yr-check-q">{q.q}</p>
      <div className="yr-check-a">
        {q.a.map((a, k) => (
          <button
            key={a}
            type="button"
            className={cx('pill small ghosted yr-opt', picked != null && k === q.ok && 'right', picked === k && k !== q.ok && 'wrong')}
            disabled={picked != null}
            onClick={() => pick(k)}
          >{a}</button>
        ))}
      </div>
      <div className="yr-check-foot">
        <span className="yr-faint">{picked == null ? 'Pick one first. The answer shows after.' : picked === q.ok ? 'Right.' : `It’s ${q.a[q.ok]}.`}</span>
        <button type="button" className="pill small matte accent" disabled={picked == null} onClick={nextQ}>{last ? 'Done' : 'Next question'}</button>
      </div>
    </div>
  )
}

/** The picked belief, opened: three reads, the why with its sources, and the ways to disagree. */
function Inspector({ id }: { id: string }) {
  useTrack(record, live)
  const b = beliefOf(id)
  const st = stOf(id)
  const [hot, setHot] = useState<Source | null>(null)
  const [arguing, setArguing] = useState(false)
  const checking = record.check?.id === id
  if (!b) return null
  return (
    <aside className="yr-insp" aria-label={`${name(id)}: what Plux thinks`}>
      <header className="yr-insp-head">
        <h3>{name(id)}</h3>
        {st.provedOn && <span className="yr-proved"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>Proof added {st.provedOn}</span>}
      </header>
      <dl className="yr-three">
        <div><dt>How well</dt><dd><b className={cx(st.inked && 'yr-word fresh')}>{PROOF_WORD[st.state]}</b><span><Line text={st.line} inked={st.inked} /></span></dd></div>
        <div><dt>How sure</dt><dd><b>{SURE_WORD[st.sure]}</b><span className="num">{b.n === 0 ? 'Nothing to go on yet' : `From ${b.n} ${b.n === 1 ? 'piece' : 'pieces'} of evidence`}</span></dd></div>
        <div><dt>You say</dt><dd>{st.disputed ? <><b>{st.disputed.yours}</b><span>Disputed {st.disputed.on}. Both views stay until a check.</span></> : b.say ? <><b>{b.say}</b><span>Counts as told, not proven</span></> : <><b className="yr-faint">Nothing yet</b><span>Say so if it’s wrong</span></>}</dd></div>
      </dl>
      <Why text={b.why} hot={hot} />
      {b.sources.length > 0 && (
        <ul className="yr-sources" aria-label="Where this comes from">
          {b.sources.map((s) => (
            <li key={s.id} onPointerEnter={() => setHot(s)} onPointerLeave={() => setHot(null)} onFocus={() => setHot(s)} onBlur={() => setHot(null)} tabIndex={0}>
              <Icon name={s.kind === 'chat' ? 'quotes' : s.kind === 'quiz' ? 'clock' : s.kind === 'board' ? 'board' : 'check'} size={15} />
              <span>{s.what}</span>
              <span className="yr-faint num">{s.day}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="yr-insp-acts">
        {checking ? <Check id={id} /> : arguing ? (
          <div className="yr-argue">
            {b.check
              ? <button type="button" className="pill small matte accent" onClick={() => { setArguing(false); startCheck(id) }}>Take the check</button>
              : <span className="yr-faint">No check for this yet, so it stays your word.</span>}
            <button type="button" className="pill small ghosted" onClick={() => { dispute(id); setArguing(false) }}>Mark disputed for now</button>
            <button type="button" className="pill small ghosted" onClick={() => setArguing(false)}>Never mind</button>
          </div>
        ) : st.disputed ? (
          <div className="yr-argue">
            {b.check && <button type="button" className="pill small matte accent" onClick={() => startCheck(id)}>Settle it</button>}
            <button type="button" className="pill small ghosted" onClick={() => undispute(id)}>Drop the dispute</button>
          </div>
        ) : (
          <div className="yr-argue">
            <button type="button" className="pill small matte" onClick={() => setArguing(true)}>That’s wrong</button>
            {b.check && st.state !== 'proven' && <button type="button" className="pill small ghosted" onClick={() => startCheck(id)}>Take a check</button>}
          </div>
        )}
      </div>
    </aside>
  )
}

/** YOU-11: something the student said they know, with one offer to prove it. Later costs nothing. */
function Claim() {
  useTrack(record)
  if (record.claim === 'later') return <p className="yr-claim-later yr-faint">Heaps waits. Plux asks again after your quiz.</p>
  if (record.claim === 'proved') return <p className="yr-claim-later"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>Heaps: proven today. It’s off your plan. <span className="yr-faint">Called it.</span></p>
  if (record.claim === 'missed') return <p className="yr-claim-later">Heaps stays on your plan. <span className="yr-faint">No points lost.</span></p>
  return (
    <div className="yr-claim">
      <div className="yr-claim-t">
        <b>You said you know {CLAIM.t}</b>
        <span className="yr-faint">{CLAIM.said} {CLAIM.when}.</span>
      </div>
      {record.claim === 'checking' ? (
        <ol className="yr-claim-qs">
          {CLAIM.qs.map((q, k) => (
            <li key={q.q}>
              <span>{q.q}</span>
              <span className="yr-claim-a">
                {q.a.map((a, n) => {
                  const p = record.claimPicked[k]
                  return <button key={a} type="button" className={cx('pill small ghosted yr-opt', p != null && n === q.ok && 'right', p === n && n !== q.ok && 'wrong')} disabled={p != null} onClick={() => claimPick(k, n)}>{a}</button>
                })}
              </span>
            </li>
          ))}
        </ol>
      ) : (
        <div className="yr-claim-acts">
          <button type="button" className="pill small matte accent" onClick={claimStart}>Prove it</button>
          <button type="button" className="pill small ghosted" onClick={claimLater}>Later</button>
        </div>
      )}
    </div>
  )
}

/** R-033, R-127: each read shows once there's enough data, and says how much more it needs until then. */
function Reads() {
  const { sure, solo } = READS
  return (
    <div className="yr-reads">
      <span className="pill small ghosted ui-pill-meter yr-read" style={{ '--v': Math.min(1, sure.right / sure.total) } as CSSProperties} data-tip="When you said “got it”, how often you were right">
        Sure and right <b className="num">{sure.right} of {sure.total}</b>
        <svg className="ui-pill-meter-ring" aria-hidden><rect pathLength="1" /></svg>
      </span>
      {solo.tried >= solo.min
        ? <span className="pill small ghosted yr-read">Solved alone <b className="num">{solo.alone} of {solo.tried}</b></span>
        : <span className="pill small ghosted yr-read yr-wait" data-tip="Solved alone shows after 10 tries">Solved alone <b className="num">{solo.min - solo.tried} more {solo.min - solo.tried === 1 ? 'try' : 'tries'}</b></span>}
    </div>
  )
}

export default function Beliefs() {
  useTrack(record, live)
  useEffect(loadYou, [])
  const list = beliefs()
  const [picked, setOn] = useState('recursion')
  /* the live list arrives after mount: an id that isn't on the wall falls back to its first card */
  const on = list.some((b) => b.id === picked) ? picked : list[0]?.id ?? picked
  return (
    <div className="yr-beliefs">
      <Wall on={on} onPick={setOn} />
      <div className="yr-beliefs-open">
        <Inspector key={on} id={on} />
        <div className="yr-field">
          <Claim />
          <Reads />
        </div>
      </div>
    </div>
  )
}
