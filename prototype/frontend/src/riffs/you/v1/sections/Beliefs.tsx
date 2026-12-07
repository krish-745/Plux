/**
 * What I think you know (YOU-10, YOU-11), as an open learner model, read top down: one line that sums it up, the one
 * thing Plux asks of you (a claim to prove), then every skill as a row (Today's row), the ones that need you first. A
 * tap asks Plux why, and the answer lands in the agent sidebar with its sources; the row keeps only the ways to disagree. Three things
 * stay separate on every belief: how well (the proof word and its line), how sure Plux is (from how much evidence,
 * in words) and the student's own say. "That's wrong" offers a 60-second check or "Disputed for now", which keeps
 * both views. After a check, only the words the evidence changed ink in amber, with a dated proof mark.
 */
import { useEffect, useState } from 'react'
import { hideUnbuilt } from '@/base/demoFlags'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { CLAIM, PROOF_WORD, READS, STOPS, SURE_WORD } from '../data'
import { beliefOf, beliefs, claimShown, live, you } from '../state'
import { loadYou } from '../api'
import { disputeK, errorAt, prefs, undisputeK } from '../api-prefs'
import { explain } from '../explain'
import LiveClaim from './LiveClaim'
import {
  cancelCheck, claimLater, claimPick, claimStart, nextQ, pick, record, startCheck,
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

const ICON: Record<string, string> = { proven: 'check', practising: 'cycle', review_due: 'clock', you_said_so: 'quotes', not_started: 'bulb' }

/** Plux's why, said in the sidebar: the reason, your say, how sure and from what, the sources as its citations */
function ask(id: string) {
  const b = beliefOf(id)!
  const st = stOf(id)
  const say = st.disputed ? ` You say ${st.disputed.yours}; both views stay until a check.` : b.say ? ` You say ${b.say}. That counts as told, not proven.` : ''
  const from = b.n === 0 ? ' I have nothing to go on yet.' : ` ${SURE_WORD[st.sure].replace('Plux isn’t', 'I’m not').replace('Plux is', 'I’m')}, from ${b.n} ${b.n === 1 ? 'piece' : 'pieces'} of evidence.`
  explain(`Why do you think that about ${name(id)}?`, `${b.why}${say}${from}`, b.sources.map((x) => `${x.what}, ${x.day}`), { id, t: name(id), state: st.state, line: st.line })
}

/** one skill, as one of Today's rows: its mark, its name and line, its word. A tap asks Plux why, in the sidebar. */
function Row({ id, on, onPick }: { id: string; on: boolean; onPick: () => void }) {
  useTrack(record, live)
  const st = stOf(id)
  const b = beliefOf(id)!
  const [arguing, setArguing] = useState(false)
  const checking = record.check?.id === id
  return (
    <li className={cx('yr-t', on && 'on', st.disputed && 'disputed')} data-tone={TONE[st.state]}>
      <button type="button" className="yr-t-main" aria-pressed={on} onClick={() => { onPick(); ask(id) }}>
        <span className="yr-t-ic"><Icon name={ICON[st.state] ?? 'bulb'} size={18} /></span>
        <span className="yr-t-text">
          <span className="yr-t-title">{name(id)}</span>
          <span className="yr-t-meta"><Line text={st.line} inked={st.inked} />{st.provedOn && <> · proof added {st.provedOn}</>}</span>
        </span>
        <span className={cx('yr-t-word', st.inked && 'fresh')}>{st.disputed ? 'Disputed' : PROOF_WORD[st.state]}</span>
        <Icon name="chev" size={16} className="yr-t-chev" />
      </button>
      {on && (
        <div className="yr-t-acts">
          {checking ? <Check id={id} /> : arguing ? (
            <>
              {b.check
                ? <button type="button" className="pill small matte accent" onClick={() => { setArguing(false); startCheck(id) }}>Take the check</button>
                : <span className="yr-faint">No check for this yet, so it stays your word.</span>}
              <button type="button" className="yr-link" onClick={() => void disputeK(id).then((ok) => ok && setArguing(false))}>Mark disputed for now</button>
              <button type="button" className="yr-link" onClick={() => setArguing(false)}>Never mind</button>
            </>
          ) : st.disputed ? (
            <>
              {b.check && <button type="button" className="pill small matte accent" onClick={() => startCheck(id)}>Settle it</button>}
              <button type="button" className="yr-link" onClick={() => void undisputeK(id)}>Drop the dispute</button>
            </>
          ) : (
            <>
              <button type="button" className="pill small matte" onClick={() => setArguing(true)}>That’s wrong</button>
              {b.check && st.state !== 'proven' && <button type="button" className="yr-link" onClick={() => startCheck(id)}>Take a check</button>}
              <span className="yr-faint yr-t-hint">Why is in the sidebar</span>
            </>
          )}
        </div>
      )}
    </li>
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
  useTrack(record, live, prefs, you)
  useEffect(loadYou, [])
  const [on, setOn] = useState<string | null>(null)
  const ids = [...beliefs()].sort((a, b) => (stOf(a.id).disputed ? -1 : 0) - (stOf(b.id).disputed ? -1 : 0) || RANK[stOf(a.id).state]! - RANK[stOf(b.id).state]!).map((b) => b.id)
  return (
    <div className="yr-beliefs">
      <Summary />
      {errorAt('beliefs') && <p className="yr-receipt" role="alert">{errorAt('beliefs')}</p>}
      {claimShown() && !hideUnbuilt && <Claim />}
      {hideUnbuilt && <LiveClaim />}
      <ul className="yr-list" aria-label="Skills">
        {ids.map((id) => <Row key={id} id={id} on={on === id} onPick={() => setOn(id)} />)}
      </ul>
      {claimShown() && <Reads />}
    </div>
  )
}
