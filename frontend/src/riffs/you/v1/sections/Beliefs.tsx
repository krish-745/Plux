/**
 * What I think you know (YOU-10, YOU-11), as an open learner model, read top down: one line that sums it up, the one
 * thing Plux asks of you (a claim to prove), then every skill as a row, the ones that need you first. A row opens in
 * place (one at a time) to show why, from what, and the ways to disagree: progressive disclosure, no inspector. Three things
 * stay separate on every belief: how well (the proof word and its line), how sure Plux is (from how much evidence,
 * in words) and the student's own say. "That's wrong" offers a 60-second check or "Disputed for now", which keeps
 * both views. After a check, only the words the evidence changed ink in amber, with a dated proof mark.
 */
import { useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { BELIEFS, CLAIM, PROOF_WORD, READS, STOPS, SURE_WORD, belief, type Source } from '../data'
import {
  cancelCheck, claimLater, claimPick, claimStart, dispute, nextQ, pick, record, startCheck, undispute,
} from '../record'

const name = (id: string) => STOPS.find((s) => s.id === id)?.t ?? id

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

const RANK: Record<string, number> = { you_said_so: 0, review_due: 1, practising: 2, not_started: 3, proven: 4 }
const TONE: Record<string, string> = { proven: 'ok', practising: 'mid', review_due: 'low', you_said_so: 'said', not_started: 'none' }

/** the sum of it, in one sentence with its numbers */
function Summary() {
  useTrack(record)
  const all = Object.values(record.beliefs)
  const n = (s: string) => all.filter((b) => b.state === s).length
  const parts = [
    [n('proven'), 'proven', 'ok'],
    [n('practising'), 'in progress', 'mid'],
    [n('review_due'), 'shaky', 'low'],
    [n('you_said_so') + n('not_started'), 'not tested yet', 'said'],
  ].filter(([k]) => k) as [number, string, string][]
  return (
    <p className="yr-sum">
      {parts.map(([k, w, t], i) => (
        <span key={w} className="yr-sum-part" data-tone={t}><i aria-hidden /><b className="num">{k}</b> {w}{i < parts.length - 1 ? '' : ''}</span>
      ))}
    </p>
  )
}

/** one skill: its card, its word, its line; opens in place */
function Row({ id, open, onToggle }: { id: string; open: boolean; onToggle: () => void }) {
  useTrack(record)
  const st = record.beliefs[id]!
  return (
    <li className={cx('yr-row', open && 'open', st.disputed && 'disputed')} data-tone={TONE[st.state]}>
      <button type="button" className="yr-row-head" aria-expanded={open} onClick={onToggle}>
        <span className="yr-row-t">
          <b>{name(id)}</b>
          <span className="yr-row-line"><Line text={st.line} inked={st.inked} /></span>
        </span>
        <span className={cx('yr-row-word', st.inked && 'fresh')}>{st.disputed ? 'Disputed' : PROOF_WORD[st.state]}</span>
        <span className="yr-row-sure">{SURE_WORD[st.sure]}</span>
        <Icon name="chev" size={16} className="yr-row-chev" />
      </button>
      <div className="yr-row-more" inert={!open}>
        <div className="yr-row-in">{open && <Opened id={id} />}</div>
      </div>
    </li>
  )
}

/** the row, opened: why (its sources underline the words they back), your say, and the ways to disagree */
function Opened({ id }: { id: string }) {
  useTrack(record)
  const b = belief(id)!
  const st = record.beliefs[id]!
  const [hot, setHot] = useState<Source | null>(null)
  const [arguing, setArguing] = useState(false)
  const checking = record.check?.id === id
  return (
    <div className="yr-open">
      <div className="yr-open-why">
        <Why text={b.why} hot={hot} />
        {st.provedOn && <span className="yr-proved"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>Proof added {st.provedOn}</span>}
        <p className="yr-say">{st.disputed ? <>You say <b>{st.disputed.yours}</b>. Disputed {st.disputed.on}; both views stay until a check.</> : b.say ? <>You say <b>{b.say}</b>. That counts as told, not proven.</> : <span className="yr-faint">{b.n === 0 ? 'Nothing to go on yet.' : `From ${b.n} ${b.n === 1 ? 'piece' : 'pieces'} of evidence.`}</span>}</p>
      </div>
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
          <div className="yr-acts">
            {b.check
              ? <button type="button" className="pill small matte accent" onClick={() => { setArguing(false); startCheck(id) }}>Take the check</button>
              : <span className="yr-faint">No check for this yet, so it stays your word.</span>}
            <button type="button" className="yr-link" onClick={() => { dispute(id); setArguing(false) }}>Mark disputed for now</button>
            <button type="button" className="yr-link" onClick={() => setArguing(false)}>Never mind</button>
          </div>
        ) : st.disputed ? (
          <div className="yr-acts">
            {b.check && <button type="button" className="pill small matte accent" onClick={() => startCheck(id)}>Settle it</button>}
            <button type="button" className="yr-link" onClick={() => undispute(id)}>Drop the dispute</button>
          </div>
        ) : (
          <div className="yr-acts">
            <button type="button" className="pill small matte" onClick={() => setArguing(true)}>That’s wrong</button>
            {b.check && st.state !== 'proven' && <button type="button" className="yr-link" onClick={() => startCheck(id)}>Take a check</button>}
          </div>
        )}
      </div>
    </div>
  )
}

/** The 60-second check, inline: answer first, the right one shows only after you pick. */
function Check({ id }: { id: string }) {
  useTrack(record)
  const b = belief(id)!
  const c = record.check!
  const q = b.check![c.i]!
  const picked = c.picked[c.i]
  const last = c.i === b.check!.length - 1
  return (
    <div className="yr-check" role="group" aria-label={`Check: ${name(id)}`}>
      <div className="yr-check-head">
        <span className="yr-faint num">Question {c.i + 1} of {b.check!.length}</span>
        <button type="button" className="yr-link" onClick={cancelCheck}>Stop</button>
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

/** YOU-11: something the student said they know, with one offer to prove it. Later costs nothing. */
function Claim() {
  useTrack(record)
  if (record.claim === 'later') return <p className="yr-claim-later yr-faint">Heaps waits. Plux asks again after your quiz.</p>
  if (record.claim === 'proved') return <p className="yr-claim-later"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>Heaps: proven today. It’s off your plan. <span className="yr-faint">Called it.</span></p>
  if (record.claim === 'missed') return <p className="yr-claim-later">Heaps stays on your plan. <span className="yr-faint">No points lost.</span></p>
  return (
    <div className="yr-claim">
      <div className="yr-claim-t">
        <span className="yo-advice-who">Plux asks</span>
        <b>You said you know {CLAIM.t}. Sixty seconds and it skips your plan.</b>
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
          <button type="button" className="pill small matte accent" onClick={claimStart}>Prove it · 60 s</button>
          <button type="button" className="yr-link" onClick={claimLater}>Later</button>
        </div>
      )}
    </div>
  )
}

/** R-033, R-127: how well Plux reads you, said once at the foot; each shows once there's enough to go on. */
function Reads() {
  const { sure, solo } = READS
  return (
    <p className="yr-reads">
      <span data-tip="When you said “got it”, how often you were right"><b className="num">{sure.right} of {sure.total}</b> times you felt sure, you were right.</span>
      {solo.tried >= solo.min
        ? <span><b className="num">{solo.alone} of {solo.tried}</b> solved alone.</span>
        : <span className="yr-faint">Solved alone shows after {solo.min} tries ({solo.min - solo.tried} more).</span>}
    </p>
  )
}

export default function Beliefs() {
  useTrack(record)
  const [on, setOn] = useState<string | null>('recursion')
  const ids = [...BELIEFS].sort((a, b) => (record.beliefs[a.id]!.disputed ? -1 : 0) - (record.beliefs[b.id]!.disputed ? -1 : 0) || RANK[record.beliefs[a.id]!.state]! - RANK[record.beliefs[b.id]!.state]!).map((b) => b.id)
  return (
    <div className="yr-beliefs">
      <Summary />
      <Claim />
      <ul className="yr-rows" aria-label="Skills">
        {ids.map((id) => <Row key={id} id={id} open={on === id} onToggle={() => setOn(on === id ? null : id)} />)}
      </ul>
      <Reads />
    </div>
  )
}
