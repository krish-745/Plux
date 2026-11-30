import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Dim from './Dim'
import Drift from './Drift'
import Guide, { type GuideHandle } from './Guide'
import Icon from './Icon'
import SkillCard from './SkillCard'
import Sky from './Sky'
import Stream from './Stream'
import { Transition } from './Transition'
import { cx } from './cx'
import { PERSONAS, goalName, journey, persona, setProof, toGo, type PersonaId, type Proof, type Skill } from './journey'
import type { MoodId } from './moods'
import { reveal } from './reveal'
import { useTrack } from './store'
import { useMvp } from '@/mvp/edition'
import { JOURNEYS, prefs, type JourneyId, type Voice } from '@/mvp/prefs'
import TeachJunior, { type Taught } from '@/mvp/onboarding/TeachJunior'
import RapidFire from '@/mvp/onboarding/RapidFire'
import type { Answer } from '@/mvp/onboarding/bank'

const STEPS = ['meet', 'who', 'goal', 'sharpen', 'background', 'claim', 'check', 'time', 'voice', 'reveal'] as const
const SECTION_ENDS = [3, 7, 10]
/* /mvp (LOOP-23, LOOP-20, R-197): the teach-a-junior opener comes right after the consent step, so a first proof lands
   before the goal question; rapid fire takes the check's place. Three sections still: you, your goal, your week. */
const MVP_STEPS = ['meet', 'who', 'teach', 'goal', 'sharpen', 'background', 'claim', 'rapid', 'time', 'voice', 'reveal'] as const
const MVP_SECTION_ENDS = [4, 8, 11]
type StepId = (typeof STEPS)[number] | (typeof MVP_STEPS)[number]
const GOALS: { id: PersonaId; art: string; t: string; s: string; prev: string[] }[] = [
  { id: 'sde', art: 'code', t: 'Software engineer', s: 'Placements, backend, product companies', prev: ['Search trees', 'Databases', 'Mock rounds'] },
  { id: 'pm', art: 'sprout', t: 'Product or founder', s: 'Build something people actually want', prev: ['Customer interviews', 'Metrics', 'Pitching'] }
]
const EXAMPLES_OF: Record<PersonaId, string[]> = {
  sde: ['Backend at a product company', 'IT services to start with', 'First ten engineers at a startup'],
  pm: ['Associate PM at a product company', 'Founder, selling to businesses', 'Founder, a consumer app']
}
const CLAIMS_OF: Record<PersonaId, string[]> = { sde: ['arrays', 'recursion', 'bst', 'sched', 'sql'], pm: ['problem', 'interviews', 'metrics', 'proto', 'pitch'] }
const skillOf = (id: string) => Object.values(PERSONAS).flatMap((p) => p.branches).flatMap((b) => b.skills).find((x) => x.id === id)!
const skillOfMaybe = (id: string) => Object.values(PERSONAS).flatMap((p) => p.branches).flatMap((b) => b.skills).some((x) => x.id === id)
const BRANCHES = ['Computer Science', 'Electronics', 'Mechanical', 'Chemical', 'Civil', 'Other']
const YEARS = ['1st year', '2nd year', '3rd year', '4th year']
const ELECTIVES = ['None', '1', '2', '3 or more']

/* ── a short check that adapts: get the first right and the second is harder, miss it and the second is easier ── */
interface Q { skill: string; ask: string; code?: string; options: string[]; right: string }
const DONT = 'Don’t know'
const CHECKS: Record<PersonaId, { first: Q; harder: Q; easier: Q }> = {
  sde: {
    first: { skill: 'recursion', ask: 'Quick one. What does this print?', code: 'def f(n):\n    if n == 0: return 0\n    return n + f(n - 1)\n\nprint(f(3))', options: ['3', '5', '6', DONT], right: '6' },
    harder: { skill: 'bst', ask: 'A search tree has 8 at the top, 3 to its left, and 6 right of 3. Where does 7 go?', options: ['Left of 6', 'Right of 6', 'Left of 8', DONT], right: 'Right of 6' },
    easier: { skill: 'arrays', ask: 'Let’s try this one. What is a[2] if a = [4, 9, 1, 7]?', options: ['4', '9', '1', DONT], right: '1' }
  },
  pm: {
    first: { skill: 'metrics', ask: 'Signups are up 40%, but weekly users are flat. What do you check first?', options: ['Ad spend', 'Whether new signups come back', 'App store rating', DONT], right: 'Whether new signups come back' },
    harder: { skill: 'interviews', ask: 'Which question gets you the most honest answer?', options: ['Would you pay for this?', 'How did you solve this last time?', 'Do you like the idea?', DONT], right: 'How did you solve this last time?' },
    easier: { skill: 'problem', ask: 'Let’s try this one. Which of these is a problem, not a solution?', options: ['We need an app', 'Students miss deadlines', 'Add a calendar', DONT], right: 'Students miss deadlines' }
  }
}
const LINES: Record<PersonaId, Record<string, (n: string) => string>> = {
  sde: {
    Warm: (n) => `${n}, take your time. At 3 you turned left, so let's walk it down together.`,
    Crisp: (n) => `${n}, wrong turn at 3. Smaller goes left. Try again.`,
    Strict: (n) => `${n}, you've made this mistake twice. Show me the rule first.`
  },
  pm: {
    Warm: (n) => `${n}, nice start. That question led them a little, so let's rewrite it together.`,
    Crisp: (n) => `${n}, that one leads the witness. Ask about last time instead.`,
    Strict: (n) => `${n}, that's your second leading question. Show me a better one.`
  }
}
const VOICES = [
  { id: 'Warm', line: 'A senior at the canteen' },
  { id: 'Crisp', line: 'A TA before the exam' },
  { id: 'Strict', line: 'The professor you remember' }
]
const TIMES = [
  { id: 'A bus ride', line: '10 minutes', art: 'bus', mood: 'listening' as MoodId },
  { id: 'A chai break', line: '20 minutes', art: 'chai', mood: 'right' as MoodId },
  { id: 'A free period', line: '45 minutes', art: 'bell', mood: 'almost' as MoodId },
  { id: 'A proper sit-down', line: 'An hour or more', art: 'lamp', mood: 'proven' as MoodId }
]
/** These steps drop the card: big tiles straight on the sky, Continue right under them. */
const OPEN = ['goal', 'background', 'claim', 'time', 'check', 'teach', 'rapid']
/** What it looks like while each step is up. */
const STEP_MOOD: Partial<Record<StepId, MoodId>> = { who: 'listening', goal: 'asking', sharpen: 'asking', background: 'listening', claim: 'asking', check: 'asking', teach: 'asking', rapid: 'asking' }
const MISSING: Record<string, string> = { who: 'Tick both to carry on', goal: 'Pick one', background: 'Pick your branch and year', voice: 'Pick how I should sound', time: 'Pick a time and your electives', check: 'Pick an answer. “Don’t know” counts', sharpen: 'Answer the last one first', reveal: 'Nearly there', teach: 'Pick a topic, or Nothing yet', rapid: 'Answer this one first' }
const VOICE_MOOD: Record<string, MoodId> = { Warm: 'right', Crisp: 'listening', Strict: 'strict' }
const MEET = ['Stuck on a problem? Show me.', "I'll explain it another way until it clicks.", 'And you can just talk to me, any time.']
/* Small flat objects drifting round the card. */
const FLOATS = [
  { art: 'tree', l: 8, t: 16, s: 58, d: 0, c: '#96c5f9' }, { art: 'book', l: 14, t: 46, s: 44, d: 2, c: '#c8b3d3' }, { art: 'code', l: 6, t: 70, s: 62, d: 4, c: '#bed599' }, { art: 'bolt', l: 20, t: 84, s: 38, d: 1, c: '#f9f2ae' },
  { art: 'chart', l: 88, t: 12, s: 46, d: 3, c: '#bed599' }, { art: 'exam', l: 82, t: 38, s: 64, d: 1.5, c: '#f9f2ae' }, { art: 'stack', l: 91, t: 62, s: 48, d: 3.5, c: '#96c5f9' }, { art: 'sprout', l: 80, t: 84, s: 42, d: 0.5, c: '#c8b3d3' }
]

export default function OnboardingScreen() {
  useTrack(journey, prefs)
  const mvp = useMvp()
  const [at, setAt] = useState(0)
  const steps: readonly StepId[] = mvp ? MVP_STEPS : STEPS
  const ends = mvp ? MVP_SECTION_ENDS : SECTION_ENDS
  const step = steps[at]!
  /* /mvp: what the opener proved, and whether rapid fire has stopped */
  const [taught, setTaught] = useState<Taught | null>(null)
  const [fired, setFired] = useState(false)
  const [dir, setDir] = useState(1)

  const guide = useRef<GuideHandle>(null)
  const [adult, setAdult] = useState(false)
  const [consent, setConsent] = useState(false)
  const [name, setName] = useState('')
  const [goal, setGoal] = useState<PersonaId | ''>('')
  const [voice, setVoice] = useState('')
  const [voiceOn, setVoiceOn] = useState(true)
  const [toggled, setToggled] = useState(false)
  const [time, setTime] = useState('')
  const [electives, setElectives] = useState('')
  const [branch, setBranch] = useState('')
  const [year, setYear] = useState('')
  const [claims, setClaims] = useState<string[]>([])
  const [answer, setAnswer] = useState('')
  const [sure, setSure] = useState('')
  const [shown, setShown] = useState(0)

  const examples = EXAMPLES_OF[goal || 'sde']
  const claimable = CLAIMS_OF[goal || 'sde'].map(skillOf)
  function toggleClaim(id: string, e: React.MouseEvent) {
    setClaims(claims.includes(id) ? claims.filter((x) => x !== id) : [...claims, id])
    tap(e)
  }

  /* ── a short check that adapts: get the first right and the second is harder, miss it and the second is easier ── */
  const [results, setResults] = useState<{ q: Q; right: boolean; guess: boolean }[]>([])
  const set = CHECKS[goal || 'sde']
  const question = !results.length ? set.first : results[0]!.right ? set.harder : set.easier
  function recordAnswer() {
    setResults([...results, { q: question, right: answer === question.right, guess: sure === 'Guessing' }])
    setAnswer('')
    setSure('')
  }

  /* What gets dealt at the end. Each card says where it came from, because a test and a claim aren't worth the same. */
  const dealt = (() => {
    const out: { skill: Skill; proof: Proof; note: string }[] = []
    for (const r of results) {
      if (out.some((d) => d.skill.id === r.q.skill)) continue
      out.push({ skill: skillOf(r.q.skill), proof: r.right && !r.guess ? 'practising' : 'new', note: r.right ? (r.guess ? 'Right, but a guess' : 'Tested, right') : 'Tested, not yet' })
    }
    for (const id of claims) {
      if (out.length < 3 && !out.some((d) => d.skill.id === id)) out.push({ skill: skillOf(id), proof: 'claimed', note: 'You said so' })
    }
    for (const s of claimable) {
      if (out.length < 3 && !out.some((d) => d.skill.id === s.id)) out.push({ skill: s, proof: 'new', note: 'Not tested yet' })
    }
    return out.slice(0, 3)
  })()
  const verdict = (() => {
    const r = results.find((x) => claims.includes(x.q.skill))
    if (!r) return 'Anything you only tell me stays an outline until a test backs it up.'
    const t = skillOf(r.q.skill).t
    return r.right ? `You said ${t} was fine, and you showed it. I’ll skip the intro.` : `You said ${t} was fine, but that one went wrong. It stays in the plan and we’ll test it again.`
  })()

  const [fits, setFits] = useState<string[]>([])
  const [fly, setFly] = useState('')
  const p = persona()
  const REVEAL_STEPS = ['Reading your answers', `Checking them against the ${goalName()} skills`, 'Laying out your first plan']
  const [revealAt, setRevealAt] = useState(0)
  const open = OPEN.includes(step)
  const called = name.trim() || 'Riya'
  const rise = 0.22 + (at / (steps.length - 1)) * 0.78
  const shownExample = examples[fits.length] ?? null

  const ready = (() => {
    switch (step) {
      case 'who': return adult && consent
      case 'goal': return !!goal
      case 'sharpen': return shownExample === null
      case 'background': return !!branch && !!year
      case 'voice': return !!voice
      case 'time': return !!time && !!electives
      case 'check': return !!answer && (answer === DONT || !!sure)
      case 'reveal': return revealAt >= REVEAL_STEPS.length
      case 'teach': return !!taught
      case 'rapid': return fired
      default: return true
    }
  })()
  const stepMood: MoodId = (() => {
    if (step === 'reveal') return revealAt < REVEAL_STEPS.length ? 'thinking' : 'almost'
    if (step === 'meet') return shown === 0 ? 'newBoard' : 'rest'
    return STEP_MOOD[step] ?? 'rest'
  })()
  const fill = (() => {
    let start = 0
    return ends.map((end) => {
      const v = Math.max(0, Math.min(1, (at + 1 - start) / (end - start)))
      start = end
      return v
    })
  })()
  const cta = step === 'meet' ? 'Sounds good' : step === 'reveal' ? 'Open my plan' : step === 'check' && !results.length ? 'Next question' : 'Continue'
  const skippable = ['sharpen', 'claim'].includes(step)
  const [missing, setMissing] = useState('')
  const wrap = useRef<HTMLElement>(null)
  const shaker = useRef<HTMLSpanElement>(null)
  const revertTimer = useRef(0)

  function go(d: number) {
    setDir(d)
    setAt((a) => Math.max(0, Math.min(steps.length - 1, a + d)))
  }
  function next() {
    if (!ready) {
      guide.current?.react('shake')
      complain()
      return
    }
    if (step === 'reveal') {
      dealt.forEach((d) => d.note !== 'Not tested yet' && setProof(d.skill.id, d.proof, d.note))
      /* the opener's card, when the goal has it: a proof stands, Beginner evidence is In progress */
      if (taught?.card && taught.outcome.word !== 'Not started' && skillOfMaybe(taught.card)) setProof(taught.card, taught.outcome.word === 'Proven' ? 'proven' : 'practising', taught.outcome.ev)
      location.hash = 'today'
    } else if (step === 'check' && !results.length) recordAnswer()
    else {
      if (step === 'check') recordAnswer()
      go(1)
    }
  }
  /* transitions.dev error state: say what's missing, shake, and let it fade. */
  function complain() {
    const w = wrap.current
    const t = shaker.current
    if (!w || !t) return
    setMissing(MISSING[step] ?? '')
    w.classList.add('is-error')
    t.classList.add('is-error')
    t.classList.remove('is-shaking')
    void t.offsetWidth
    t.classList.add('is-shaking')
    window.setTimeout(() => t.classList.remove('is-shaking'), 300)
    clearTimeout(revertTimer.current)
    revertTimer.current = window.setTimeout(() => {
      w.classList.remove('is-error')
      t.classList.remove('is-error')
    }, 2600)
  }
  // Enter moves on, read through a ref so the listener is added once.
  const nextRef = useRef(next)
  nextRef.current = next
  function skip() {
    if (step === 'sharpen') setFits([...examples])
    go(1)
  }
  function tap(e: React.SyntheticEvent, beat: 'hop' | 'nod' | 'cheer' | 'tilt' = 'nod') {
    guide.current?.lookAt(e.currentTarget as Element)
    guide.current?.react(beat)
  }
  /* ONB-04 on /mvp: up to three journeys in all, the picked tile leading. "Not sure" is an answer too. */
  function toggleAlso(id: JourneyId) {
    prefs.notSure = false
    if (prefs.also.includes(id)) prefs.also = prefs.also.filter((x) => x !== id)
    else if (prefs.also.length < 2) prefs.also = [...prefs.also, id]
  }
  function pickGoal(id: PersonaId, e: React.MouseEvent) {
    if (mvp) prefs.also = prefs.also.filter((x) => x !== id)
    if (goal !== id) {
      setClaims([])
      setResults([])
      setFits([])
    }
    setGoal(id)
    journey.personaId = id
    tap(e, 'hop')
  }
  function vote(v: 'Yes' | 'Unsure' | 'No', e: React.MouseEvent) {
    tap(e, v === 'No' ? 'tilt' : 'nod')
    setFly(v)
    setTimeout(() => {
      setFits((f) => [...f, v])
      setFly('')
    }, 300)
  }
  function pickVoice(id: string, e: React.MouseEvent) {
    setVoice(id)
    if (mvp) prefs.voice = id as Voice
    guide.current?.lookAt(e.currentTarget)
    guide.current?.feel(VOICE_MOOD[id]!)
  }
  function pickAnswer(o: string, e: React.MouseEvent) {
    setAnswer(o)
    guide.current?.lookAt(e.currentTarget)
    guide.current?.feel(o === DONT ? 'sheepish' : 'asking')
  }

  const firstName = useRef(true)
  useEffect(() => {
    if (firstName.current) {
      firstName.current = false
      return
    }
    guide.current?.bob()
  }, [name])

  const firstStep = useRef(true)
  useEffect(() => {
    if (firstStep.current) {
      firstStep.current = false
      return
    }
    clearTimeout(revertTimer.current)
    wrap.current?.classList.remove('is-error')
    shaker.current?.classList.remove('is-error')
    guide.current?.react('perk')
    /* a step entered again starts over, so Continue waits for its own answers */
    if (step === 'teach') setTaught(null)
    if (step === 'rapid') setFired(false)
    if (step !== 'reveal') return
    setRevealAt(0)
    let n = 0
    const t = setInterval(() => {
      n += 1
      setRevealAt(n)
      if (n >= 3) clearInterval(t)
    }, 900)
    // Vue let this interval run to its end even if the step changed; it is cleared on unmount here.
    return () => clearInterval(t)
  }, [step])

  const line = MEET[Math.min(shown, MEET.length - 1)]!
  useEffect(() => {
    const timers = [3000, 6200].map((t, i) => window.setTimeout(() => setShown(i + 1), t))
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Enter' || e.defaultPrevented) return
      if ((e.target as HTMLElement).tagName === 'BUTTON') return
      e.preventDefault()
      nextRef.current()
    }
    window.addEventListener('keydown', onKey)
    return () => {
      timers.forEach(clearTimeout)
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  return (
    <div className={cx('onb', { open })} style={{ '--rise': rise } as CSSProperties}>
      <div className="stg" aria-hidden="true">
        <div className="stg-glow">
          <Sky still />
        </div>
        <Drift id="today-drift-wordmark" on={!open} className="ob-drift" />
      </div>
      <div className="ob-floats" aria-hidden="true">
        {FLOATS.map((f) => (
          <span key={f.art} className="ob-float" style={{ left: `${f.l}%`, top: `${f.t}%`, color: f.c, '--cut': '#161618', animationDelay: `${-f.d}s` } as CSSProperties}>
            <Dim name={f.art} size={f.s} />
          </span>
        ))}
      </div>
      <div className="segments" aria-hidden="true">
        {fill.map((f, n) => (
          <i key={n}>
            <b style={{ transform: `scaleX(${f})` }} />
          </i>
        ))}
      </div>

      <section className={cx('ob-card', open && 'open', `is-${step}`)}>
        <button className="corner back" style={{ visibility: at > 0 ? 'visible' : 'hidden' }} aria-label="Back" onClick={() => go(-1)}>
          <Icon name="arrow" size={18} style={{ transform: 'rotate(180deg)' }} />
        </button>
        {skippable && (
          <button className="corner skip" onClick={skip}>
            Skip
          </button>
        )}
        <div className={cx('onb-m', { big: step === 'meet' })}>
          <Guide ref={guide} mood={stepMood} size={132} tone="Moon" />
        </div>

        <div className="ob-stage">
          <Transition name={dir > 0 ? 'step-next' : 'step-back'}>
            <main key={step} className={cx('float-body', `at-${step}`)}>
              {step === 'meet' ? (
                <>
                  <h1>{mvp ? 'Hi, I’m Plux.' : 'Meet your professor.'}</h1>
                  <p className="meet-line">
                    <Stream text={line} />
                  </p>
                  {/* PLX-01, R-041: a fixed line, not one of the lines that stream past */}
                  {mvp && (
                    <p className="ob-ai" data-req="PLX-01">
                      <span className="ob-ai-tag">AI</span>
                      Plux is an AI, not a person. It can be wrong, so it shows its working.
                    </p>
                  )}
                </>
              ) : step === 'teach' ? (
                <TeachJunior onDone={setTaught} feel={(m) => guide.current?.feel(m)} look={(el) => guide.current?.lookAt(el)} />
              ) : step === 'rapid' ? (
                <RapidFire
                  goal={goal || 'sde'}
                  tested={taught?.card}
                  feel={(m) => guide.current?.feel(m)}
                  look={(el) => guide.current?.lookAt(el)}
                  onDone={(a: Answer[]) => {
                    setResults(a.map((x) => ({ q: x.q, right: x.pick === x.q.right, guess: false })))
                    setFired(true)
                  }}
                />
              ) : step === 'who' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">What should I call you?</h1>
                  </div>
                  <input value={name} onChange={(e) => setName(e.target.value)} className="big-field" placeholder="First name" aria-label="First name" autoFocus />
                  <div className="stack">
                    <button
                      className="option t-check"
                      role="checkbox"
                      aria-checked={adult}
                      onClick={(e) => {
                        setAdult(!adult)
                        tap(e)
                      }}
                    >
                      <span className="box">
                        <svg viewBox="0 0 24 24">
                          <path d="M6 13l4 4 8-9" />
                        </svg>
                      </span>
                      <span>
                        <b>I’m 18 or over</b>
                        <small>Younger students get a restricted mode.</small>
                      </span>
                    </button>
                    <button
                      className="option t-check"
                      role="checkbox"
                      aria-checked={consent}
                      onClick={(e) => {
                        setConsent(!consent)
                        tap(e)
                      }}
                    >
                      <span className="box">
                        <svg viewBox="0 0 24 24">
                          <path d="M6 13l4 4 8-9" />
                        </svg>
                      </span>
                      <span>
                        <b>Use my answers to plan for me</b>
                        <small>You can see, change or delete anything later.</small>
                      </span>
                    </button>
                  </div>
                </>
              ) : step === 'goal' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">What do you want to be ready for?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">{called}, your whole plan points at this. You can change it later and keep your progress.</p>
                  </div>
                  <div className="tiles two">
                    {GOALS.map((g, i) => (
                      <button key={g.id} className={cx('pick persona', { on: goal === g.id })} aria-pressed={goal === g.id} style={{ '--i': i } as CSSProperties} onClick={(e) => pickGoal(g.id, e)}>
                        <Dim name={g.art} size={72} />
                        <b>{g.t}</b>
                        <small>{g.s}</small>
                        <span className="persona-prev">
                          {g.prev.map((x) => (
                            <i key={x}>{x}</i>
                          ))}
                        </span>
                      </button>
                    ))}
                  </div>
                  {mvp && goal && (
                    <div className="mv-also" data-req="ONB-04">
                      <p id="mv-also-h">
                        <b>{GOALS.find((g) => g.id === goal)!.t}</b> leads. Exploring anything else? Up to two more.
                      </p>
                      <div className="mv-also-opts" role="group" aria-labelledby="mv-also-h">
                        {JOURNEYS.filter((j) => j.id !== goal).map((j) => (
                          <button key={j.id} type="button" className={cx('mv-also-opt', { on: prefs.also.includes(j.id) })} aria-pressed={prefs.also.includes(j.id)} disabled={!prefs.also.includes(j.id) && prefs.also.length >= 2} onClick={() => toggleAlso(j.id)}>
                            {j.t}
                            {!j.planned && <small>noted for now</small>}
                          </button>
                        ))}
                        <button type="button" className={cx('mv-also-opt', { on: prefs.notSure })} aria-pressed={prefs.notSure} onClick={() => ((prefs.notSure = !prefs.notSure), (prefs.also = []))}>
                          Not sure yet
                        </button>
                      </div>
                    </div>
                  )}
                </>
              ) : step === 'sharpen' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">Which of these sound like you?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">
                      {Math.min(fits.length + 1, examples.length)} of {examples.length}
                    </p>
                  </div>
                  <div className="deck">
                    {shownExample ? (
                      <div key={shownExample} className={cx('swipe', fly && `fly-${fly}`)}>
                        <b>{shownExample}</b>
                      </div>
                    ) : (
                      <div className="swipe done">
                        <b>Got it. That goes in your plan.</b>
                      </div>
                    )}
                    {shownExample && (
                      <div className="votes">
                        {(['No', 'Unsure', 'Yes'] as const).map((v) => (
                          <button key={v} className="pill ghosted" onClick={(e) => vote(v, e)}>
                            {v}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              ) : step === 'voice' ? (
                <>
                  <h1 className="center">How should I sound?</h1>
                  <div className="voices">
                    {VOICES.map((v) => (
                      <button key={v.id} className={cx('voice', { on: voice === v.id })} aria-pressed={voice === v.id} onClick={(e) => pickVoice(v.id, e)}>
                        <span className="voice-head">
                          <b>{v.id}</b>
                          <small>{v.line}</small>
                        </span>
                        <span className="voice-says">{LINES[goal || 'sde'][v.id]!(called)}</span>
                      </button>
                    ))}
                  </div>
                  <div className="voice-row">
                    Voice on{' '}
                    <button
                      className={cx('t-toggle', { 'is-init': toggled })}
                      role="switch"
                      aria-checked={voiceOn}
                      aria-label="Voice on"
                      data-on={voiceOn}
                      onClick={() => {
                        setVoiceOn(!voiceOn)
                        setToggled(true)
                      }}
                    >
                      <span className="t-toggle-thumb" />
                    </button>
                  </div>
                </>
              ) : step === 'background' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">Where are you right now?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">So I only plan courses you can actually take.</p>
                  </div>
                  <div className="ob-rows">
                    <div>
                      <small>Your branch</small>
                      <div className="chips-row">
                        {BRANCHES.map((b) => (
                          <button
                            key={b}
                            className={cx('chip', { on: branch === b })}
                            onClick={(e) => {
                              setBranch(b)
                              tap(e)
                            }}
                          >
                            {b}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div>
                      <small>Your year</small>
                      <div className="chips-row">
                        {YEARS.map((y) => (
                          <button
                            key={y}
                            className={cx('chip', { on: year === y })}
                            onClick={(e) => {
                              setYear(y)
                              tap(e)
                            }}
                          >
                            {y}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                </>
              ) : step === 'claim' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">What are you already good at?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">Tap what you’d claim. It stays an outline until you’ve been tested on it.</p>
                  </div>
                  <div className="ob-claims">
                    {claimable.map((s, i) => (
                      <button key={s.id} className={cx('sc-slot', { picked: claims.includes(s.id) })} style={{ '--i': i } as CSSProperties} aria-pressed={claims.includes(s.id)} aria-label={s.t} onClick={(e) => toggleClaim(s.id, e)}>
                        <SkillCard skill={s} proof={claims.includes(s.id) ? 'claimed' : 'new'} note={claims.includes(s.id) ? 'You said so' : 'Tap to claim'} />
                      </button>
                    ))}
                  </div>
                </>
              ) : step === 'check' ? (
                <>
                  <div key={question.ask} ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">{question.ask}</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">{results.length ? 'Last one.' : 'Two questions. Not a test of you, just where to start.'}</p>
                  </div>
                  <div key={`a${results.length}`} className="check">
                    {question.code && (
                      <pre>
                        <code>{question.code}</code>
                      </pre>
                    )}
                    <div className={cx('tiles', question.options.join('').length > 30 ? 'two' : 'four')}>
                      {question.options.map((o, i) => (
                        <button key={o} className={cx('pick short', { on: answer === o })} style={{ '--i': i } as CSSProperties} onClick={(e) => pickAnswer(o, e)}>
                          <b>{o}</b>
                        </button>
                      ))}
                    </div>
                    <Transition name="pop">
                      {answer && answer !== DONT && (
                        <div key="sure" className="sure">
                          <small>How sure are you?</small>
                          <div className="chips-row">
                            {['Sure', 'Think so', 'Guessing'].map((x) => (
                              <button
                                key={x}
                                className={cx('chip', { on: sure === x })}
                                onClick={() => {
                                  setSure(x)
                                  guide.current?.feel(x === 'Guessing' ? 'sheepish' : 'proven')
                                }}
                              >
                                {x}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </Transition>
                  </div>
                </>
              ) : step === 'time' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">How much time on a normal day?</h1>
                  </div>
                  <div className="tiles four">
                    {TIMES.map((t, i) => (
                      <button
                        key={t.id}
                        className={cx('pick', { on: time === t.id })}
                        aria-pressed={time === t.id}
                        style={{ '--i': i } as CSSProperties}
                        onClick={() => {
                          setTime(t.id)
                          guide.current?.feel(t.mood)
                        }}
                      >
                        <Dim name={t.art} size={48} />
                        <b>{t.id}</b>
                        <small>{t.line}</small>
                      </button>
                    ))}
                  </div>
                  <div className="ob-rows centre">
                    <div>
                      <small>Open electives you have left</small>
                      <div className="chips-row">
                        {ELECTIVES.map((x) => (
                          <button
                            key={x}
                            className={cx('chip', { on: electives === x })}
                            onClick={(e) => {
                              setElectives(x)
                              tap(e)
                            }}
                          >
                            {x}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                </>
              ) : revealAt < REVEAL_STEPS.length ? (
                <div className="named">
                  <ul>
                    {REVEAL_STEPS.map((x, i) => (
                      <li key={x} className={cx({ done: i < revealAt, now: i === revealAt })}>
                        <span className="tick">
                          {i < revealAt && (
                            <span className="t-success-check" data-state="in">
                              <svg viewBox="0 0 24 24" fill="none">
                                <path d="M6 13l4 4 8-9" />
                              </svg>
                            </span>
                          )}
                        </span>
                        <span className={cx({ 't-shimmer': i === revealAt })} data-text={x}>
                          {x}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <div className="result">
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">
                      {called}, you’re {toGo()} skills from {goalName()}.
                    </h1>
                    <p className="sub t-stagger-line t-stagger-line--2">Your first cards.</p>
                  </div>
                  <div className="ob-deal">
                    {dealt.map((d, i) => (
                      <span key={d.skill.id} className="sc-slot" style={{ '--i': i } as CSSProperties}>
                        <SkillCard skill={d.skill} proof={d.proof} note={d.note} />
                      </span>
                    ))}
                  </div>
                  <p className="ob-verdict">{verdict}</p>
                  <div className="row-card ob-first">
                    <span className="row-copy">
                      <b>First up: {p.steps[1]!.title}</b>
                      <small>{p.steps[1]!.cta.replace('Start, ', '')}, whenever you’re ready</small>
                    </span>
                  </div>
                </div>
              )}
            </main>
          </Transition>
        </div>

        <footer ref={wrap} className="float-foot t-input-wrap">
          <p className="t-error-msg" role="status">
            {missing}
          </p>
          <span ref={shaker} className="t-input">
            <button className={cx('pill accent block', { dull: !ready })} onClick={next}>
              {cta}
            </button>
          </span>
        </footer>
      </section>
    </div>
  )
}
