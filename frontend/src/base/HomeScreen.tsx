/**
 * Home: the professor in the middle with the one thing to do next, and a place to talk to it right underneath.
 * What's coming sits on its left, the cards you're collecting on its right, and it reacts to whichever you touch.
 */
import { useEffect, useState, type CSSProperties } from 'react'
import CardStack from './CardStack'
import Face from './Face'
import Icon from './Icon'
import SkillCard from './SkillCard'
import Stream from './Stream'
import SwapText from './SwapText'
import Tabs from './Tabs'
import { activeSkills, journey, multiplier, nextUnlock, persona, proven, readiness, toGo, type Skill } from './journey'
import type { MoodId } from './moods'
import { reveal } from './reveal'
import { useTrack } from './store'
import { askProfessor, feel, rest } from './theme'
import ChangeCards from '@/mvp/ChangeCards'
import OutsideStep from '@/mvp/OutsideStep'
import { useMvp } from '@/mvp/edition'

/* HOME-01, MVP only: "something else" offers two alternatives, never a list. */
const ELSE: Record<string, { title: string; why: string; cta: string; mood: MoodId }[]> = {
  sde: [
    { title: 'Keep your Recursion card', why: 'It fades before Friday. Ten minutes on base cases keeps it.', cta: 'Start, 10 min', mood: 'notYet' },
    { title: 'One Scheduling question', why: 'The OS mid-sem is in 19 days. One question keeps it warm.', cta: 'Start, 5 min', mood: 'deadline' }
  ],
  pm: [
    { title: 'Keep your Metrics card', why: 'It fades this week. Ten minutes on retention keeps it.', cta: 'Start, 10 min', mood: 'notYet' },
    { title: 'Script your next interview', why: 'Two down, three to go by Friday. Five questions, none leading.', cta: 'Start, 10 min', mood: 'deadline' }
  ]
}

/* The pile leads with what wants attention: fading first, then what you're working on, then what you've earned. */
const ORDER: Record<Skill['proof'], number> = { fading: 0, practising: 1, proven: 2, claimed: 3, new: 4 }

export default function HomeScreen() {
  useTrack(journey)
  const mvp = useMvp()
  const [picked, setPicked] = useState('bus')
  const [other, setOther] = useState<number | null>(null)
  const [offering, setOffering] = useState(false)
  const p = persona()
  const base = p.steps.find((t) => t.id === picked)!
  const now = mvp && other !== null ? { ...base, ...ELSE[p.id]![other]!, id: `else-${other}` } : base
  const later = mvp ? p.later.filter((r) => r.id !== 'moved' && r.id !== 'midsem' && r.id !== 'talks') : p.later
  const options = p.steps.map(({ id, label }) => ({ id, label }))
  const [aside, setAside] = useState('')
  const said = aside || now.why
  const deck = [...activeSkills()].sort((a, b) => ORDER[a.proof] - ORDER[b.proof]).slice(0, 5)
  const unlock = nextUnlock()
  const ready = readiness()

  function pick(id: string) {
    setPicked(id)
    setOther(null)
    rest(p.steps.find((t) => t.id === id)!.mood)
  }
  function touch(say: string, mood: MoodId, e: React.SyntheticEvent) {
    setAside(say)
    feel(mood, e.currentTarget)
  }
  const untouch = () => setAside('')

  useEffect(() => {
    rest(now.mood)
    const hello = window.setTimeout(() => feel('note'), 1400)
    return () => {
      clearTimeout(hello)
      rest(null)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <main className="home">
      <section className="h-side h-later" aria-label="Coming up">
        {mvp && <ChangeCards />}
        <h2>Coming up</h2>
        {mvp && <OutsideStep />}
        {later.map((r) => (
          <a key={r.id} className="row-card" href={`#${r.href}`} onPointerEnter={(e) => touch(r.say, r.mood, e)} onPointerLeave={untouch} onFocus={(e) => touch(r.say, r.mood, e)} onBlur={untouch}>
            <span className="row-face">
              <Face mood={r.mood} size={44} />
            </span>
            <span className="row-copy">
              <b>{r.t}</b>
              <small>{r.s}</small>
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
        ))}
        {mvp && (
          <a className="row-card" href="#fork" data-req="HOME-08" onPointerEnter={(e) => touch('Semester ends soon. We’ll look at both journeys together.', 'asking', e)} onPointerLeave={untouch}>
            <span className="row-face">
              <Face mood="asking" size={44} />
            </span>
            <span className="row-copy">
              <b>Checkpoint in 5 days</b>
              <small>End of Sem 5: choose how your journeys share the week</small>
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
        )}
      </section>

      <section className="h-centre">
        <div key={now.id} ref={reveal} className="h-say t-stagger">
          <h1 className="t-stagger-line t-stagger-line--1">{now.title}</h1>
        </div>
        <p className="h-words">
          <Stream key={said} text={said} />
        </p>
        <Tabs label="How long have you got?" options={options} value={picked} quiet onChange={pick} />
        <a href="#board" className="pill accent go t-learn" onPointerEnter={() => feel('right')}>
          <SwapText text={now.cta} />
          <span className="t-learn-chevron">
            <svg width="22" height="22" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true">
              <path className="t-learn-arm t-learn-arm-top" d="M6 4L10 8" />
              <path className="t-learn-arm t-learn-arm-bot" d="M10 8L6 12" />
            </svg>
          </span>
        </a>
        {mvp && (
          <div className="mv-else" data-req="HOME-01">
            {offering ? (
              ELSE[p.id]!.map((o, i) => (
                <button
                  key={o.title}
                  className="mv-else-opt fade-up"
                  onClick={() => {
                    setOther(i)
                    setOffering(false)
                    rest(o.mood)
                  }}
                >
                  <b>{o.title}</b>
                  <small>{o.cta.replace('Start, ', '')}</small>
                </button>
              ))
            ) : (
              <button className="mv-else-btn" onClick={() => setOffering(true)}>
                {other === null ? 'Something else' : 'Show me other options'}
              </button>
            )}
            {other !== null && !offering && (
              <button className="mv-else-btn" onClick={() => setOther(null)}>
                Back to my step
              </button>
            )}
          </div>
        )}

        <div className="h-ask">
          <div className="h-bar">
            <button className="h-field" onClick={() => askProfessor()} onPointerEnter={() => feel('listening')}>
              <span>Ask me anything, or show me a problem</span>
              <kbd>/</kbd>
            </button>
            <button className="h-tool" aria-label="Snap a photo" data-tip="Snap the board" onClick={() => askProfessor()}>
              <Icon name="snap" bold size={22} />
            </button>
            <button className="h-tool talk" aria-label="Talk to your professor" data-tip="Just talk" onClick={() => askProfessor({ talk: true })} onPointerEnter={() => feel('listening')}>
              <Icon name="mic" bold size={22} />
            </button>
          </div>
          <div className="h-chips">
            {p.chips.map((c) => (
              <button key={c} onClick={() => askProfessor({ draft: c })}>
                {c}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="h-side h-cards" aria-label="Your cards">
        <h2>
          Your cards <small>{proven()} proven</small>
        </h2>
        <CardStack cards={deck} scale={1} face={(card, big) => <SkillCard skill={card} big={big} />} />

        <a className="row-card h-goal" href="#map">
          <svg className="h-ring" viewBox="0 0 44 44" aria-hidden="true">
            <circle cx="22" cy="22" r="18" />
            <circle className="v" pathLength="1" cx="22" cy="22" r="18" style={{ strokeDasharray: `${ready / 100} 1` } as CSSProperties} />
          </svg>
          <span className="row-copy">
            <b>
              {p.goal}, {ready}%
            </b>
            <small>{toGo()} skills to go</small>
          </span>
          <Icon name="chev" size={18} className="row-go" />
        </a>
        {unlock && (
          <a className="row-card h-power" href="#map">
            <span className="h-bolt">
              <Icon name="bolt" bold size={20} />
            </span>
            <span className="row-copy">
              <b>
                {journey.points} to spend<i>×{multiplier()} streak</i>
              </b>
              {journey.points >= (unlock.price ?? 0) ? <small>You can open {unlock.t} now</small> : <small>{(unlock.price ?? 0) - journey.points} more to open {unlock.t}</small>}
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
        )}
      </section>
    </main>
  )
}
