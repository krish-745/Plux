/**
 * Onboarding on /mvp, two small parts of the original card's steps:
 *   UnsureTalk  YAP-01: "Not sure yet" opens a short talk (enjoy, tried, afraid) and ends in two or three trial
 *               journeys, never a commitment. One question at a time, in the card's own pick tiles.
 *   WhenThen    WHEN-01, ECO-04: "When's your deck? Pick a moment, not a time", and the week target, 2 to 7 proof-days.
 */
import { useState, type CSSProperties } from 'react'
import { useTrack } from '@/base/store'
import { cx } from '@/base/cx'
import { TARGET_MAX, TARGET_MIN, setTarget, week } from './deck'
import { FEAR_LINE, UNSURE, trialWhy, trialsFrom } from './onboard'
import { JOURNEYS, type JourneyId } from './prefs'
import { MOMENTS, rhythm } from './rhythm'
import './onboard-more.css'

const nameOf = (j: JourneyId) => JOURNEYS.find((x) => x.id === j)!.t

export function UnsureTalk({ onDone }: { onDone: (trials: JourneyId[]) => void }) {
  const [picks, setPicks] = useState<string[]>([])
  const q = UNSURE[picks.length]
  const fear = picks[2]
  if (!q) {
    const trials = trialsFrom(picks)
    return (
      <div className="ob-unsure" data-req="YAP-01">
        <p className="ob-unsure-say">{fear && FEAR_LINE[fear]}</p>
        <h1>Try {trials.length === 3 ? 'these three' : 'these two'} for two weeks.</h1>
        <ol className="ob-trials">
          {trials.map((j, i) => (
            <li key={j} style={{ '--i': i } as CSSProperties}>
              <b>{nameOf(j)}</b>
              <small>{trialWhy(j, picks)}</small>
              {!JOURNEYS.find((x) => x.id === j)!.planned && <small className="ob-trial-note">A taster for now; its full plan comes later.</small>}
            </li>
          ))}
        </ol>
        <p className="sub">Nothing is locked in. After two weeks you’ll see which one your checks point to.</p>
        <div className="row">
          <button type="button" className="pill accent" onClick={() => onDone(trials)}>
            Start the trials
          </button>
          <button type="button" className="b-quiet" onClick={() => setPicks([])}>
            Answer again
          </button>
        </div>
      </div>
    )
  }
  return (
    <div className="ob-unsure" data-req="YAP-01">
      <p className="ob-unsure-say">{picks.length === 0 ? 'No goal is fine. Three questions, then a couple of things to try.' : 'Got it.'}</p>
      <h1 key={q.id}>{q.ask}</h1>
      <ol className="b-dots" aria-label={`Question ${picks.length + 1} of ${UNSURE.length}`}>
        {UNSURE.map((x, i) => (
          <li key={x.id} data-on={i < picks.length || undefined} data-now={i === picks.length || undefined} />
        ))}
      </ol>
      <div key={`u${picks.length}`} className="tiles two">
        {q.options.map((o, i) => (
          <button key={o.t} type="button" className="pick short" style={{ '--i': i } as CSSProperties} onClick={() => setPicks([...picks, o.t])}>
            <b>{o.t}</b>
          </button>
        ))}
      </div>
    </div>
  )
}

export function WhenThen() {
  useTrack(rhythm, week)
  const [typing, setTyping] = useState(false)
  const own = !(MOMENTS as readonly string[]).includes(rhythm.moment)
  return (
    <div className="ob-when" data-req="WHEN-01 ECO-04">
      <div>
        <small id="ob-when-h">Your moment</small>
        <div className="chips-row" role="group" aria-labelledby="ob-when-h">
          {MOMENTS.map((m) => (
            <button key={m} type="button" className={cx('chip', { on: rhythm.moment === m })} aria-pressed={rhythm.moment === m} onClick={() => ((rhythm.moment = m), setTyping(false))}>
              {m}
            </button>
          ))}
          {typing || own ? (
            <input
              className="chip ob-when-own"
              aria-label="Your own moment"
              autoFocus={typing}
              maxLength={28}
              placeholder="after the gym"
              defaultValue={own ? rhythm.moment : ''}
              onChange={(e) => e.target.value.trim() && (rhythm.moment = e.target.value.trim())}
            />
          ) : (
            <button type="button" className="chip" onClick={() => setTyping(true)}>
              I’ll type it
            </button>
          )}
        </div>
      </div>
      <div>
        <small id="ob-target-h">Proof-days a week. A week counts as kept at {week.target}.</small>
        <div className="chips-row" role="group" aria-labelledby="ob-target-h">
          {Array.from({ length: TARGET_MAX - TARGET_MIN + 1 }, (_, i) => i + TARGET_MIN).map((n) => (
            <button key={n} type="button" className={cx('chip', 'ob-target', { on: week.target === n })} aria-pressed={week.target === n} onClick={() => setTarget(n)}>
              {n}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
