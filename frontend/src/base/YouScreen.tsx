/** You: your own professor, and everything it knows about you. */
import { Radio, RadioGroup } from '@ui-sdk/react/radio'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Guide, { type GuideHandle } from './Guide'
import Icon from './Icon'
import Tabs from './Tabs'
import TiltCard from './TiltCard'
import { TransitionGroup } from './Transition'
import { cx } from './cx'
import { PROOF_WORD, activeSkills, journey, multiplier, nextMultiplier, persona, proven, readiness } from './journey'
import { reveal } from './reveal'
import { useTrack } from './store'
import { COLOURS, setAccent, theme } from './theme'
import { useMvp } from '@/mvp/edition'
import { PROOF4 } from '@/mvp/proof4'
import DataToggle from '@/mvp/DataToggle'
import Rewards from '@/mvp/Rewards'
import { Heatmap, Memory, Reads, Settings, SOURCES, ThinksYouKnow } from '@/mvp/YouMore'

type Know = { k: string; v: string; i: string; c: string }
const knowsFor = (): Know[] => {
  const sde = journey.personaId === 'sde'
  return [
    { k: 'Goal', v: persona().aim, i: 'flag', c: 'blue' },
    { k: 'Why', v: sde ? '“I want to build the thing, not support it.”' : '“I want to find out if people actually want this.”', i: 'spark', c: 'lav' },
    { k: 'Best time', v: 'After class, around 20 minutes', i: 'clock', c: 'pis' },
    { k: 'Watch out for', v: sde ? 'Turns left too early in tree problems' : 'Asks questions that lead the witness', i: 'map', c: 'mar' }
  ]
}
const BAR = { proven: 0.92, fading: 0.55, practising: 0.42, claimed: 0.12, new: 0 }

export default function YouScreen() {
  useTrack(journey, theme)
  const mvp = useMvp()
  const [knows, setKnows] = useState(knowsFor)
  /* /mvp: one question per view, like the Board. What I know is first because it's what the student can correct. */
  /* /mvp (PRD v2 §3.14): what Plux thinks you know comes first, then your proof, what it keeps, and settings. */
  const [part, setPart] = useState<'think' | 'proof' | 'keep' | 'stamps' | 'settings' | 'know'>(mvp ? 'think' : 'know')
  const show = (k: typeof part) => !mvp || part === k
  const key = `${journey.personaId}|${persona().aim}`
  const seen = useRef(key)
  useEffect(() => {
    if (seen.current === key) return
    seen.current = key
    setKnows(knowsFor())
  }, [key])
  const proof = activeSkills()
    .filter((s) => s.proof !== 'new')
    .slice(0, 5)
    .map((s) => ({ t: s.t, s: mvp ? PROOF4[s.proof] : PROOF_WORD[s.proof], v: BAR[s.proof], skill: s }))
  const guide = useRef<GuideHandle>(null)
  const [editing, setEditing] = useState('')
  const [draft, setDraft] = useState('')

  function edit(k: string, v: string) {
    setEditing(k)
    setDraft(v)
    guide.current?.settle('listening')
  }
  function save(i: number) {
    if (draft.trim()) setKnows((list) => list.map((n, j) => (j === i ? { ...n, v: draft.trim() } : n)))
    setEditing('')
    guide.current?.settle(null)
    guide.current?.feel('saved')
  }
  function forget(i: number) {
    setKnows((list) => list.filter((_, j) => j !== i))
    guide.current?.feel('forgot')
  }
  function colour(id: string) {
    setAccent(id)
    guide.current?.react('cheer')
  }

  return (
    <main className={cx('scene you', { mv: mvp })}>
      <aside className="you-left">
        {/* On /mvp the card is the shared rail width (frame.css), so the title lines up with Plan; / keeps 320 */}
        <TiltCard width={mvp ? 272 : 320} height={mvp ? 340 : 400} corner={28}>
          <div className="me">
            {mvp ? (
              <h4>Riya</h4>
            ) : (
              <h4>
                Riya’s
                <br />
                Funda
              </h4>
            )}
            <small>{persona().aim}</small>
            <div className="me-disc">
              <Guide ref={guide} size={168} tone="Moon" />
            </div>
          </div>
        </TiltCard>
        {mvp && <YouStats />}
        <RadioGroup className="swatches" aria-label="Your colour" value={theme.accentId} onValueChange={(v) => v && colour(v)}>
          {COLOURS().map((c) => (
            <Radio key={c.id} value={c.id} className={cx('swatch', { on: theme.accentId === c.id })} aria-label={c.label} style={{ background: c.dot }} />
          ))}
        </RadioGroup>
      </aside>

      <section className="you-right">
        <div ref={reveal} className="t-stagger">
          <h1 className="t-stagger-line t-stagger-line--1">What I know about you</h1>
          <p className="lead t-stagger-line t-stagger-line--2">Everything here shapes your plan. Change or remove anything.</p>
        </div>
        {mvp && (
          <div className="mv-you-nav">
            <Tabs
              label="About you"
              options={[
                { id: 'think', label: 'What you know' },
                { id: 'proof', label: 'Your proof' },
                { id: 'keep', label: 'What I keep' },
                { id: 'stamps', label: 'Stamps and chalk' },
                { id: 'settings', label: 'Settings' }
              ]}
              value={part}
              quiet
              onChange={(v) => setPart(v as typeof part)}
            />
          </div>
        )}
        {show('know') && (
        <TransitionGroup tag="ul" name="forget" className="knows">
          {knows.map((n, i) => (
            <li key={n.k} className={n.c}>
              <span className="know-i">
                <Icon name={n.i} size={18} />
              </span>
              <small>{n.k}</small>
              {editing === n.k ? (
                <form
                  className="know-edit"
                  onSubmit={(e) => {
                    e.preventDefault()
                    save(i)
                  }}
                >
                  <input value={draft} onChange={(e) => setDraft(e.target.value)} aria-label={n.k} autoFocus />
                  <button className="pill small paper">Save</button>
                </form>
              ) : (
                <>
                  <b>{n.v}</b>
                  {mvp && SOURCES[n.k] && (
                    <small className="mv-src-line" data-req="YOU-01">
                      {SOURCES[n.k]!.src} · <i data-str={SOURCES[n.k]!.str}>{SOURCES[n.k]!.str}</i>
                    </small>
                  )}
                  <span className="know-acts">
                    <button className="pill small ghosted" onClick={() => edit(n.k, n.v)}>
                      <Icon name="pen" size={13} /> Edit
                    </button>
                    <button className="pill small ghosted" onPointerEnter={() => guide.current?.feel('forgetting')} onClick={() => forget(i)}>
                      Forget
                    </button>
                  </span>
                </>
              )}
            </li>
          ))}
        </TransitionGroup>
        )}

        {mvp && part === 'think' && <ThinksYouKnow />}
        {mvp && part === 'keep' && <Memory />}

        {show('proof') && (
        <>
        <h3>Proof so far</h3>
        {mvp && <Reads />}
        {mvp && <Heatmap />}
        <div className="proof">
          {proof.map((p, i) => (
            <div key={p.t} className="proof-item">
              <b>{p.t}</b>
              <i>
                <u style={{ '--v': p.v, '--d': `${500 + i * 90}ms` } as CSSProperties} />
              </i>
              <small>{p.s}</small>
            </div>
          ))}
        </div>
        </>
        )}
        {mvp && part === 'stamps' && <Rewards />}
        {mvp && part === 'settings' && <Settings />}
        {mvp && <DataToggle />}
      </section>
    </main>
  )
}

/** /mvp: the three numbers the student plays for, each with what the next step is. Nothing here is new mechanics:
 * the streak multiplier, points and proof all live in journey.ts. */
function YouStats() {
  useTrack(journey)
  const next = nextMultiplier()
  const all = activeSkills().filter((s) => s.weight !== 'stretch').length
  const done = proven()
  const toNext = next ? next.days - journey.streak : 0
  const from = next ? (next.days === 3 ? 0 : next.days === 7 ? 3 : 7) : 14
  const streakFill = next ? (journey.streak - from) / (next.days - from) : 1
  return (
    <dl className="mv-stats" aria-label="Your progress">
      <div className="mv-stat" data-k="streak">
        <dt>Streak</dt>
        <dd>
          <b>
            <Icon name="flame" bold size={18} /> {journey.streak} days
          </b>
          <i className="mv-stat-bar" style={{ '--v': streakFill } as CSSProperties} />
          <small>{next ? `${toNext} ${toNext === 1 ? 'day' : 'days'} to ×${next.x} points` : `×${multiplier()} points, the top rate`}</small>
        </dd>
      </div>
      <div className="mv-stat" data-k="points">
        <dt>Points</dt>
        <dd>
          <b>
            <Icon name="bolt" bold size={18} /> {journey.points}
          </b>
          <small>Earning ×{multiplier()} now</small>
        </dd>
      </div>
      <div className="mv-stat" data-k="proven">
        <dt>Proven</dt>
        <dd>
          <b>
            {done}
            <span>/{all}</span>
          </b>
          <i className="mv-stat-bar" style={{ '--v': all ? done / all : 0 } as CSSProperties} />
          <small>{readiness()}% of the way there</small>
        </dd>
      </div>
    </dl>
  )
}
