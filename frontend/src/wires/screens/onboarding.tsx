/* Round 3: Onboarding. One flow, two layouts. "I'm not sure yet" runs the real /mvp talk (UNSURE, trialsFrom,
 * trialWhy) and ends in displayed trials; a journey without a plan says so before the student commits. */
import { useEffect, useState } from 'react'
import { FEAR_LINE, UNSURE, trialWhy, trialsFrom } from '@/mvp/onboard'
import { JOURNEYS, type JourneyId } from '@/mvp/prefs'
import { In, Plux, type Screen } from '../kit'
import './onboarding.css'

const KEY = 'wires.onboarding.v1'
const VOICES = ['Warm', 'Direct', 'Playful'] // fixture
const SLOTS = ['Mon eve', 'Tue eve', 'Wed eve', 'Thu eve', 'Fri eve', 'Sat am', 'Sun am']
const OUTSIDE = ['Club', 'Sport', 'Part-time work', 'Travel home on weekends']
const CHECK = [ // fixture test-out: three quick questions on the goal's first card
  { ask: 'What does a recursive function need so it stops?', options: ['A base case', 'A loop', 'A global'], right: 'A base case' },
  { ask: 'Big-O of binary search on n items?', options: ['O(n)', 'O(log n)', 'O(1)'], right: 'O(log n)' },
  { ask: 'Stack or queue for undo?', options: ['Stack', 'Queue', 'Neither'], right: 'Stack' },
]

type Step = 'name' | 'goal' | 'unsure' | 'trials' | 'check' | 'week' | 'voice' | 'done'
interface S { step: Step; name: string; goal: JourneyId | 'unsure' | null; picks: string[]; qi: number; trials: JourneyId[]; answers: string[]; slots: string[]; outside: string[]; voice: string }
const START: S = { step: 'name', name: '', goal: null, picks: [], qi: 0, trials: [], answers: [], slots: [], outside: [], voice: '' }

function load(): S { try { const s = localStorage.getItem(KEY); return s ? { ...START, ...JSON.parse(s) } : START } catch { return START } }
const nameOf = (j: JourneyId) => JOURNEYS.find((x) => x.id === j)!.t
const planned = (j: JourneyId) => JOURNEYS.find((x) => x.id === j)!.planned

function useFlow() {
  const [s, set] = useState<S>(load)
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(s)) } catch { /* private mode */ } }, [s])
  const up = (p: Partial<S>) => set((o) => ({ ...o, ...p }))
  const reset = () => set(START)
  return { s, up, reset }
}

const toggle = (xs: string[], x: string) => (xs.includes(x) ? xs.filter((y) => y !== x) : [...xs, x])

/** The step body, shared by both layouts. */
function Body({ s, up }: ReturnType<typeof useFlow>) {
  switch (s.step) {
    case 'name':
      return (
        <div className="ob-q">
          <h2>What should I call you?</h2>
          <input className="ob-in" value={s.name} placeholder="Your first name" onChange={(e) => up({ name: e.target.value })} />
          <button className="btn pri" disabled={!s.name.trim()} onClick={() => up({ step: 'goal' })}>Next</button>
        </div>
      )
    case 'goal':
      return (
        <div className="ob-q">
          <h2>Where are you heading, {s.name}?</h2>
          <div className="ob-opts">
            {JOURNEYS.map((j) => (
              <button key={j.id} className="ob-opt" data-on={s.goal === j.id ? '' : undefined} onClick={() => up({ goal: j.id })}>
                <b>{j.t}</b>
                {!j.planned && <small>A taster for now. Its full plan isn’t ready yet, so you’d get the first cards only.</small>}
              </button>
            ))}
            <button className="ob-opt ob-unsure" data-on={s.goal === 'unsure' ? '' : undefined} onClick={() => up({ goal: 'unsure' })}>
              <b>I’m not sure yet</b><small>Three quick questions, then two or three trials. Nothing is decided.</small>
            </button>
          </div>
          <button className="btn pri" disabled={!s.goal} onClick={() => up({ step: s.goal === 'unsure' ? 'unsure' : 'check', qi: 0 })}>
            {s.goal && s.goal !== 'unsure' && !planned(s.goal) ? 'Start the taster' : 'Next'}
          </button>
        </div>
      )
    case 'unsure': {
      const q = UNSURE[s.qi]!
      return (
        <div className="ob-q">
          <small className="faint">{s.qi + 1} of {UNSURE.length}</small>
          <h2>{q.ask}</h2>
          <div className="ob-opts">
            {q.options.map((o) => (
              <button key={o.t} className="ob-opt" onClick={() => {
                const picks = [...s.picks.filter((p) => !q.options.some((x) => x.t === p)), o.t]
                if (s.qi + 1 < UNSURE.length) up({ picks, qi: s.qi + 1 })
                else up({ picks, step: 'trials', trials: trialsFrom(picks) })
              }}><b>{o.t}</b></button>
            ))}
          </div>
        </div>
      )
    }
    case 'trials': {
      const fear = s.picks.find((p) => FEAR_LINE[p])
      return (
        <div className="ob-q">
          <h2>Try {s.trials.length === 3 ? 'these three' : 'these two'} for two weeks.</h2>
          <ol className="ob-trials">
            {s.trials.map((j, i) => (
              <In key={j} i={i} as="li" className="ob-trial">
                <b>{nameOf(j)}</b>
                <small>{trialWhy(j, s.picks)}</small>
                {!planned(j) && <small className="ob-warn">Can’t start a full trial yet: only a taster of its first cards.</small>}
              </In>
            ))}
          </ol>
          {fear && <p className="ob-fear"><Plux size={18} /> {FEAR_LINE[fear]}</p>}
          <div className="row"><button className="btn pri" onClick={() => up({ step: 'check' })}>Start the trials</button><button className="btn ghost" onClick={() => up({ step: 'goal', picks: [], qi: 0 })}>Pick one myself</button></div>
        </div>
      )
    }
    case 'check': {
      const i = s.answers.length
      if (i >= CHECK.length) {
        const right = s.answers.filter((a, k) => a === CHECK[k]!.right).length
        return (
          <div className="ob-q">
            <h2>{right} of 3 right.</h2>
            <p>{right === 3 ? 'Recursion starts as In progress, not Proven: one quick check never proves a card.' : 'Recursion is your first card. We start there.'} <span className="tag">fixture</span></p>
            <button className="btn pri" onClick={() => up({ step: 'week' })}>Next</button>
          </div>
        )
      }
      const q = CHECK[i]!
      return (
        <div className="ob-q">
          <small className="faint">Know some already? Three questions, about a minute. {i + 1} of 3 · <button className="ob-link" onClick={() => up({ step: 'week' })}>Skip</button></small>
          <h2>{q.ask}</h2>
          <div className="ob-opts">{[...q.options, 'Don’t know'].map((o) => <button key={o} className="ob-opt" onClick={() => up({ answers: [...s.answers, o] })}><b>{o}</b></button>)}</div>
        </div>
      )
    }
    case 'week':
      return (
        <div className="ob-q">
          <h2>When do you usually have time?</h2>
          <div className="ob-chips">{SLOTS.map((x) => <button key={x} className="chip" data-on={s.slots.includes(x) ? '' : undefined} onClick={() => up({ slots: toggle(s.slots, x) })}>{x}</button>)}</div>
          <h3>Anything else that takes your week?</h3>
          <div className="ob-chips">{OUTSIDE.map((x) => <button key={x} className="chip" data-on={s.outside.includes(x) ? '' : undefined} onClick={() => up({ outside: toggle(s.outside, x) })}>{x}</button>)}</div>
          <small className="faint">Or connect your calendar later in Settings.</small>
          <button className="btn pri" disabled={!s.slots.length} onClick={() => up({ step: 'voice' })}>Next</button>
        </div>
      )
    case 'voice':
      return (
        <div className="ob-q">
          <h2>How should I talk to you?</h2>
          <div className="ob-opts">{VOICES.map((v) => <button key={v} className="ob-opt" data-on={s.voice === v ? '' : undefined} onClick={() => up({ voice: v })}><b>{v}</b><small>“{v === 'Warm' ? 'Nice, that one’s close. One more try?' : v === 'Direct' ? 'Wrong base case. Try again.' : 'So close the stack almost overflowed. Again?'}”</small></button>)}</div>
          <button className="btn pri" disabled={!s.voice} onClick={() => up({ step: 'done' })}>Open Today</button>
        </div>
      )
    case 'done':
      return <TodayHandoff s={s} />
  }
}

function TodayHandoff({ s }: { s: S }) {
  const paths = s.goal === 'unsure' ? s.trials : s.goal ? [s.goal] : []
  return (
    <div className="ob-q">
      <h2>Here’s your first Today, {s.name}.</h2>
      <div className="ob-today">
        <div className="ob-bubble"><Plux size={22} /> {s.slots[0] ?? 'Tonight'}: 10 minutes on Recursion?</div>
        {paths.length > 1 && <div className="ob-chips">{paths.map((j) => <span key={j} className="chip">Trial: {nameOf(j)}{!planned(j) && ' (taster)'}</span>)}</div>}
        <div className="card ob-step"><b>Recursion</b><small>Your first card · {s.voice} voice · {s.slots.length} {s.slots.length === 1 ? "slot" : "slots"} a week{s.outside.length ? ` around ${s.outside.join(', ').toLowerCase()}` : ''}</small><button className="btn pri sm">Start</button></div>
      </div>
    </div>
  )
}

const STEPS: { id: Step; t: string }[] = [{ id: 'name', t: 'You' }, { id: 'goal', t: 'Goal' }, { id: 'check', t: 'Quick check' }, { id: 'week', t: 'Your week' }, { id: 'voice', t: 'Voice' }, { id: 'done', t: 'Today' }]
const stepAt = (st: Step) => STEPS.findIndex((x) => x.id === (st === 'unsure' || st === 'trials' ? 'goal' : st))

/** Variant 1: Plux talks you through it, one question at a time; what it now knows builds on the right. */
function Talk() {
  const f = useFlow()
  const { s } = f
  return (
    <div className="ob-talk">
      <div className="ob-main"><Plux size={44} /><Body {...f} /></div>
      <aside className="ob-knows">
        <small className="faint">What I know so far</small>
        <ul>
          {s.name && <li>Call you {s.name}</li>}
          {s.goal && <li>{s.goal === 'unsure' ? (s.trials.length ? `Trying ${s.trials.map(nameOf).join(', ')}` : 'Not sure yet, and that’s fine') : `Heading to ${nameOf(s.goal)}`}</li>}
          {s.answers.length > 0 && <li>Quick check: {s.answers.filter((a, k) => a === CHECK[k]?.right).length} of {s.answers.length}</li>}
          {s.slots.length > 0 && <li>Free: {s.slots.join(', ')}</li>}
          {s.voice && <li>{s.voice} voice</li>}
        </ul>
        <button className="ob-link" onClick={f.reset}>Start over</button>
      </aside>
    </div>
  )
}

/** Variant 2: a step rail on the left; your card assembles in the middle as each step lands. */
function Build() {
  const f = useFlow()
  const { s } = f
  const at = stepAt(s.step)
  return (
    <div className="ob-build">
      <ol className="ob-rail">{STEPS.map((x, i) => <li key={x.id} data-on={i === at ? '' : undefined} data-done={i < at ? '' : undefined}>{x.t}</li>)}<li><button className="ob-link" onClick={f.reset}>Start over</button></li></ol>
      <div className="ob-main"><Body {...f} /></div>
      <div className="ob-card card">
        <Plux size={30} />
        <b>{s.name || 'Your name'}</b>
        <small>{s.goal === 'unsure' ? (s.trials.length ? s.trials.map(nameOf).join(' · ') : 'Not sure yet') : s.goal ? nameOf(s.goal) : 'Goal'}</small>
        <div className="ob-card-row"><span>Week</span><span>{s.slots.length ? `${s.slots.length} ${s.slots.length === 1 ? "slot" : "slots"}` : '–'}</span></div>
        <div className="ob-card-row"><span>Voice</span><span>{s.voice || '–'}</span></div>
      </div>
    </div>
  )
}

export const onboarding: Screen = {
  id: 'onboarding',
  label: 'Onboarding',
  tab: 'Today',
  variants: [
    { name: 'Talk', axis: 'Plux asks one thing at a time; what it knows builds beside you', bare: true, render: () => <Talk /> },
    { name: 'Build', axis: 'a step rail, and your card assembles as each step lands', bare: true, render: () => <Build /> },
  ],
}
