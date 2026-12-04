import { Checkbox } from '@ui-sdk/react/checkbox'
import { Radio, RadioGroup } from '@ui-sdk/react/radio'
import { Switch, SwitchThumb } from '@ui-sdk/react/switch'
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
import { UnsureTalk, WhenThen } from '@/mvp/Unsure'
import { PROOF_WORD, evidenceLine, proofLabel } from './journey'
import { DONT as DONT_MVP, MICRO, TEACH, TESTOUT, clearOnb, clock, gapOf, isRight, loadOnb, rapidDone, rapidFor, saveOnb, testoutLine, testoutProof, type Answer, type Q as MQ } from '@/mvp/onboard'
import '@/mvp/screens-b.css'

const STEPS_ROOT = ['meet', 'who', 'goal', 'sharpen', 'background', 'claim', 'check', 'time', 'voice', 'reveal'] as const
/* /mvp (LOOP-21, `03c` §3.1): proof before the goal. Teach-a-junior and its test-out come first, rapid fire after the goal. */
const STEPS_MVP = ['meet', 'who', 'teach', 'testout', 'goal', 'sharpen', 'background', 'rapid', 'time', 'when', 'voice', 'reveal'] as const
type StepId = (typeof STEPS_ROOT)[number] | (typeof STEPS_MVP)[number]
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
const OPEN = ['goal', 'background', 'claim', 'time', 'when', 'check', 'teach', 'testout', 'rapid']
/** What it looks like while each step is up. */
const STEP_MOOD: Partial<Record<StepId, MoodId>> = { who: 'listening', goal: 'asking', sharpen: 'asking', background: 'listening', claim: 'asking', check: 'asking', teach: 'asking', testout: 'asking', rapid: 'listening', when: 'asking' }
const MISSING: Record<string, string> = { teach: 'Pick one, or “Nothing yet”', testout: 'Pick an answer. “Don’t know” counts', rapid: 'Tap an answer. “Don’t know” is fine', who: 'Tick both to carry on', goal: 'Pick one', background: 'Pick your branch and year', voice: 'Pick how I should sound', time: 'Pick a time and your electives', check: 'Pick an answer. “Don’t know” counts', sharpen: 'Answer the last one first', reveal: 'Nearly there' }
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
  const STEPS: readonly StepId[] = mvp ? STEPS_MVP : STEPS_ROOT
  const SECTION_ENDS = mvp ? [4, 8, 12] : [3, 7, 10]
  /* ONB resume on /mvp: a student who left part-way comes back to the step they left. */
  const [saved] = useState(() => (mvp ? loadOnb() : null))
  const [at, setAt] = useState(() => Math.min(saved?.at ?? 0, STEPS.length - 1))
  const step = STEPS[at]!
  const [dir, setDir] = useState(1)

  const guide = useRef<GuideHandle>(null)
  const [adult, setAdult] = useState(false)
  const [consent, setConsent] = useState(false)
  const [name, setName] = useState(saved?.name ?? '')
  const [goal, setGoal] = useState<PersonaId | ''>(saved?.goal ?? '')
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

  /* ── /mvp day 0: teach-a-junior, its test-out (or a micro-lesson), and rapid fire ── */
  const [topic, setTopic] = useState(saved?.topic ?? '')
  const [started] = useState(() => Date.now() - (saved?.spent ?? 0))
  const [tests, setTests] = useState<Answer[]>(saved?.tests ?? [])
  const [firstAt, setFirstAt] = useState(() => (saved?.firstAt ? started + saved.firstAt : 0))
  const [beat, setBeat] = useState(0)
  const [rapid, setRapid] = useState<Answer[]>(saved?.rapid ?? [])
  const micro = topic === 'none'
  const taughtId = micro ? MICRO.skill : topic
  const testQs: MQ[] = micro ? [MICRO.check] : (TESTOUT[topic] ?? [])
  const testDone = testQs.length > 0 && tests.length >= testQs.length
  const testQ = testQs[tests.length]
  const inBeats = micro && beat < MICRO.beats.length
  const testProof = micro ? (tests[0] && isRight(tests[0]) ? 'practising' : 'new') : testoutProof(tests)
  const queue = rapidFor((goal || 'sde') as PersonaId, topic)
  const rapidOver = rapidDone(rapid, queue)
  const gap = gapOf(rapid)
  function answerTest() {
    if (!testQ) return
    const a = { q: testQ, pick: answer, sure: answer !== DONT_MVP && sure !== 'Guessing' }
    const all = [...tests, a]
    setTests(all)
    setAnswer('')
    setSure('')
    if (all.length >= testQs.length) {
      setFirstAt(Date.now())
      /* the first proof is real at once, not at the end of onboarding: a student who leaves here keeps it */
      const proof = micro ? (isRight(all[0]!) ? 'practising' : 'new') : testoutProof(all)
      if (proof !== 'new') setProof(taughtId, proof, micro ? 'After a 3-minute lesson' : testoutLine(all))
      guide.current?.feel(all.filter(isRight).length >= 2 ? 'proven' : 'almost')
    }
  }
  function answerRapid(o: string, e: React.MouseEvent) {
    const q = queue[rapid.length]
    if (!q || rapidOver) return
    guide.current?.lookAt(e.currentTarget)
    const all = [...rapid, { q, pick: o, sure: true }]
    setRapid(all)
    if (rapidDone(all, queue)) guide.current?.feel(gapOf(all) ? 'notYet' : 'proven')
  }
  useEffect(() => {
    if (!mvp) return
    if (step === 'reveal') return
    saveOnb({ at, name, goal, topic, spent: Date.now() - started, tests, rapid, firstAt: firstAt ? firstAt - started : 0 })
  }, [mvp, at, name, goal, topic, started, step, tests, rapid, firstAt])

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
      if (out.length < 3 && !out.some((d) => d.skill.id === id)) out.push({ skill: skillOf(id), proof: 'claimed', note: 'You said you know it' })
    }
    for (const s of claimable) {
      if (out.length < 3 && !out.some((d) => d.skill.id === s.id)) out.push({ skill: s, proof: 'new', note: 'Not tested yet' })
    }
    return out.slice(0, 3)
  })()
  /* /mvp: the cards day 0 actually earned: the taught topic, the gap rapid fire found, one more to start on. */
  const dealtMvp = (() => {
    if (!mvp) return []
    const out: { skill: Skill; proof: Proof; note: string; label?: string }[] = []
    if (taughtId && tests.length) out.push({ skill: skillOf(taughtId), proof: testProof, note: micro ? 'After a 3-minute lesson' : testoutLine(tests), label: PROOF_WORD[testProof] })
    if (gap && !out.some((d) => d.skill.id === gap)) out.push({ skill: skillOf(gap), proof: 'new', note: 'The gap rapid fire found', label: 'Gap found' })
    for (const a of rapid) if (out.length < 3 && isRight(a) && !out.some((d) => d.skill.id === a.q.skill)) out.push({ skill: skillOf(a.q.skill), proof: 'practising', note: 'Right on rapid fire', label: 'In progress' })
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
  const rise = 0.22 + (at / (STEPS.length - 1)) * 0.78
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
      case 'teach': return !!topic
      case 'testout': return testDone || (inBeats ? true : !!answer && (answer === DONT_MVP || !!sure))
      case 'rapid': return rapidOver
      case 'reveal': return revealAt >= REVEAL_STEPS.length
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
    return SECTION_ENDS.map((end) => {
      const v = Math.max(0, Math.min(1, (at + 1 - start) / (end - start)))
      start = end
      return v
    })
  })()
  const cta = step === 'testout' && inBeats ? 'Got it' : step === 'testout' && !testDone ? (tests.length === testQs.length - 1 ? 'Check it' : 'Next question') : step === 'meet' ? 'Sounds good' : step === 'reveal' ? 'Open my plan' : step === 'check' && !results.length ? 'Next question' : 'Continue'
  const skippable = ['sharpen', 'claim'].includes(step)
  const [missing, setMissing] = useState('')
  const wrap = useRef<HTMLElement>(null)
  const shaker = useRef<HTMLSpanElement>(null)
  const revertTimer = useRef(0)

  function go(d: number) {
    setDir(d)
    setAt((a) => Math.max(0, Math.min(STEPS.length - 1, a + d)))
  }
  function next() {
    if (!ready) {
      guide.current?.react('shake')
      complain()
      return
    }
    if (step === 'testout' && inBeats) {
      setBeat((b) => b + 1)
      return
    }
    if (step === 'testout' && !testDone) return answerTest()
    if (step === 'reveal' && mvp) {
      dealtMvp.forEach((d) => d.note !== 'The gap rapid fire found' && setProof(d.skill.id, d.proof, d.note))
      clearOnb()
      location.hash = 'today'
    } else if (step === 'reveal') {
      dealt.forEach((d) => d.note !== 'Not tested yet' && setProof(d.skill.id, d.proof, d.note))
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
  function lookAtChoice(event: Event | undefined, value: string) {
    const group = event?.target instanceof Element ? event.target.closest('[role="radiogroup"]') : null
    const selected = Array.from(group?.querySelectorAll<HTMLElement>('[data-choice]') ?? [])
      .find((item) => item.dataset.choice === value)
    if (selected) guide.current?.lookAt(selected)
  }
  /* YAP-01: "I'm not sure yet" opens a short talk that ends in two or three trials. The first trial with a plan leads,
     the others ride along as "also exploring"; nothing is a commitment. */
  const [unsure, setUnsure] = useState(false)
  function endUnsure(trials: JourneyId[]) {
    const lead = (trials.find((j) => j === 'sde' || j === 'pm') ?? 'sde') as PersonaId
    setClaims([])
    setResults([])
    setFits([])
    setGoal(lead)
    journey.personaId = lead
    prefs.also = trials.filter((j) => j !== lead).slice(0, 2)
    prefs.notSure = true
    setUnsure(false)
    guide.current?.react('cheer')
  }
  /* ONB-04 on /mvp: up to three journeys in all, the picked tile leading. "Not sure" is an answer too. */
  function toggleAlso(id: JourneyId) {
    prefs.notSure = false
    if (prefs.also.includes(id)) prefs.also = prefs.also.filter((x) => x !== id)
    else if (prefs.also.length < 2) prefs.also = [...prefs.also, id]
  }
  function pickGoal(id: PersonaId, event: Event | undefined) {
    if (mvp) prefs.also = prefs.also.filter((x) => x !== id)
    if (goal !== id) {
      setClaims([])
      setResults([])
      setFits([])
    }
    setGoal(id)
    journey.personaId = id
    lookAtChoice(event, id)
    guide.current?.react('hop')
  }
  function vote(v: 'Yes' | 'Unsure' | 'No', e: React.MouseEvent) {
    tap(e, v === 'No' ? 'tilt' : 'nod')
    setFly(v)
    setTimeout(() => {
      setFits((f) => [...f, v])
      setFly('')
    }, 300)
  }
  function pickVoice(id: string, event: Event | undefined) {
    setVoice(id)
    if (mvp) prefs.voice = id as Voice
    lookAtChoice(event, id)
    guide.current?.feel(VOICE_MOOD[id]!)
  }
  function pickAnswer(o: string, event: Event | undefined) {
    setAnswer(o)
    lookAtChoice(event, o)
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

      <section className={cx('ob-card', open && 'open', `is-${step}`, { 'b-live': step === 'rapid' && !rapidOver })}>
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
                  <h1>{mvp ? 'Meet Plux.' : 'Meet your professor.'}</h1>
                  <p className="meet-line">
                    <Stream text={line} />
                  </p>
                  {/* PLX-01: a fixed line, never generated, never skippable */}
                  {mvp && <p className="b-ai" data-req="PLX-01">Plux is an AI. It can be wrong, so it always shows you why.</p>}
                  {mvp && saved && saved.at > 0 && <p className="b-resume">Picking up where you left off.</p>}
                </>
              ) : step === 'teach' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">What could you teach a junior right now?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">Pick one. Three quick questions could make it your first proven card.</p>
                  </div>
                  <div className="tiles b-teach">
                    {TEACH.map((t, i) => (
                      <button
                        key={t.id}
                        className={cx('pick', { on: topic === t.id })}
                        aria-pressed={topic === t.id}
                        style={{ '--i': i } as CSSProperties}
                        onClick={(e) => {
                          setTopic(t.id)
                          setTests([])
                          setBeat(0)
                          tap(e, 'hop')
                        }}
                      >
                        <Dim name={t.art} size={44} />
                        <b>{t.t}</b>
                        <small>{t.s}</small>
                      </button>
                    ))}
                  </div>
                  {/* LOOP-23: claiming nothing is a real answer, and it leads to a 3-minute lesson, not a dead end */}
                  <button
                    className={cx('b-none', { on: micro })}
                    aria-pressed={micro}
                    onClick={(e) => {
                      setTopic('none')
                      setTests([])
                      setBeat(0)
                      tap(e, 'nod')
                    }}
                  >
                    Nothing yet. Teach me something small first.
                  </button>
                </>
              ) : step === 'testout' ? (
                inBeats ? (
                  <div key={`beat${beat}`} className="b-micro">
                    <h1>{MICRO.beats[beat]!.say}</h1>
                    <p className="sub">A 3-minute lesson, {beat + 1} of {MICRO.beats.length + 1}.</p>
                    <ol className="b-boxes" aria-label="An array of four boxes">
                      {MICRO.beats[beat]!.show.map((x, i) => (
                        <li key={x} style={{ '--i': i } as CSSProperties}>
                          <b>{x}</b>
                          <small>{i}</small>
                        </li>
                      ))}
                    </ol>
                  </div>
                ) : testDone ? (
                  <div className="b-proof">
                    <span className="sc-slot b-proof-card">
                      <SkillCard skill={skillOf(taughtId)} proof={testProof} />
                    </span>
                    <div ref={reveal} className="t-stagger">
                      <h1 className="t-stagger-line t-stagger-line--1">
                        {testProof === 'proven' ? `${skillOf(taughtId).t}: proven.` : testProof === 'practising' ? `${skillOf(taughtId).t}: in progress.` : `${skillOf(taughtId).t}: we start here.`}
                      </h1>
                      <p className="sub t-stagger-line t-stagger-line--2">
                        {micro ? (tests[0] && isRight(tests[0]) ? 'Right after one lesson. That’s Beginner.' : 'Not yet. We’ll go over it again in your first lesson.') : `${testoutLine(tests)}. ${proofLabel(skillOf(taughtId), testProof)}.`}
                      </p>
                    </div>
                    {/* LOOP-21's first clock, measured from sign-up to this card */}
                    <p className="b-clock">
                      <Icon name="clock" size={15} /> First evidence in {clock(firstAt - started)}
                    </p>
                  </div>
                ) : testQ ? (
                  <>
                    <div key={testQ.ask} ref={reveal} className="t-stagger">
                      <h1 className="t-stagger-line t-stagger-line--1">{testQ.ask}</h1>
                      <p className="sub t-stagger-line t-stagger-line--2">{micro ? 'Your check.' : `${skillOf(topic).t} · ${tests.length + 1} of ${testQs.length}`}</p>
                    </div>
                    <div key={`t${tests.length}`} className="check">
                      {testQ.code && (
                        <pre>
                          <code>{testQ.code}</code>
                        </pre>
                      )}
                      <RadioGroup className={cx('tiles', testQ.options.join('').length > 30 ? 'two' : 'four')} aria-label="Your answer" value={answer || null} onValueChange={(v, details) => v && pickAnswer(v, details.event)}>
                        {testQ.options.map((o, i) => (
                          <Radio key={o} value={o} data-choice={o} className={cx('pick short', { on: answer === o })} style={{ '--i': i } as CSSProperties}>
                            <b>{o}</b>
                          </Radio>
                        ))}
                      </RadioGroup>
                      <Transition name="pop">
                        {answer && answer !== DONT_MVP && (
                          <div key="sure" className="sure">
                            <small>How sure are you?</small>
                            <RadioGroup className="chips-row" aria-label="How sure are you?" value={sure || null} onValueChange={(v) => v && setSure(v)}>
                              {['Sure', 'Think so', 'Guessing'].map((x) => (
                                <Radio key={x} value={x} className={cx('chip', { on: sure === x })}>
                                  {x}
                                </Radio>
                              ))}
                            </RadioGroup>
                          </div>
                        )}
                      </Transition>
                    </div>
                  </>
                ) : null
              ) : step === 'rapid' ? (
                rapidOver ? (
                  <div className="b-gap">
                    {gap ? (
                      <>
                        <span className="sc-slot b-proof-card">
                          <SkillCard skill={skillOf(gap)} proof="new" note="Found it" />
                        </span>
                        <div ref={reveal} className="t-stagger">
                          <h1 className="t-stagger-line t-stagger-line--1">Found one: {skillOf(gap).t}.</h1>
                          <p className="sub t-stagger-line t-stagger-line--2">Week one starts there. {evidenceLine(skillOf(gap), 'new')}</p>
                        </div>
                      </>
                    ) : (
                      <div ref={reveal} className="t-stagger">
                        <h1 className="t-stagger-line t-stagger-line--1">No gap in these {rapid.length}.</h1>
                        <p className="sub t-stagger-line t-stagger-line--2">Week one starts a level up.</p>
                      </div>
                    )}
                  </div>
                ) : (
                  <>
                    <div key={queue[rapid.length]?.ask} className="b-rapid-q">
                      <h1>{queue[rapid.length]?.ask}</h1>
                      <p className="sub">No score. Just where to start.</p>
                    </div>
                    {/* progress without a score (LOOP-20): the dots fill, but never say right or wrong */}
                    <ol className="b-dots" aria-label={`Question ${rapid.length + 1}, up to ${queue.length}`}>
                      {queue.map((q, i) => (
                        <li key={q.skill} data-on={i < rapid.length || undefined} data-now={i === rapid.length || undefined} />
                      ))}
                    </ol>
                    <div key={`r${rapid.length}`} className={cx('tiles', (queue[rapid.length]?.options.join('').length ?? 0) > 30 ? 'two' : 'four')}>
                      {queue[rapid.length]?.options.map((o, i) => (
                        <button key={o} className="pick short" style={{ '--i': i } as CSSProperties} onClick={(e) => answerRapid(o, e)}>
                          <b>{o}</b>
                        </button>
                      ))}
                    </div>
                  </>
                )
              ) : step === 'who' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">What should I call you?</h1>
                  </div>
                  <input value={name} onChange={(e) => setName(e.target.value)} className="big-field" placeholder="First name" aria-label="First name" autoFocus />
                  <div className="stack">
                    <Checkbox className="option t-check" checked={adult} onCheckedChange={(c) => setAdult(c === true)} onClick={(e) => tap(e)}>
                      <span className="box">
                        <svg viewBox="0 0 24 24">
                          <path d="M6 13l4 4 8-9" />
                        </svg>
                      </span>
                      <span>
                        <b>I’m 18 or over</b>
                        <small>Younger students get a restricted mode.</small>
                      </span>
                    </Checkbox>
                    <Checkbox className="option t-check" checked={consent} onCheckedChange={(c) => setConsent(c === true)} onClick={(e) => tap(e)}>
                      <span className="box">
                        <svg viewBox="0 0 24 24">
                          <path d="M6 13l4 4 8-9" />
                        </svg>
                      </span>
                      <span>
                        <b>Use my answers to plan for me</b>
                        <small>You can see, change or delete anything later.</small>
                      </span>
                    </Checkbox>
                  </div>
                </>
              ) : step === 'goal' && mvp && unsure ? (
                <UnsureTalk onDone={endUnsure} />
              ) : step === 'goal' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">What do you want to be ready for?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">{called}, your whole plan points at this. You can change it later and keep your progress.</p>
                  </div>
                  <RadioGroup className="tiles two" aria-label="What do you want to be ready for?" value={goal || null} onValueChange={(v, details) => v && pickGoal(v, details.event)}>
                    {GOALS.map((g, i) => (
                      <Radio key={g.id} value={g.id} data-choice={g.id} className={cx('pick persona', { on: goal === g.id })} style={{ '--i': i } as CSSProperties}>
                        <Dim name={g.art} size={72} />
                        <b>{g.t}</b>
                        <small>{g.s}</small>
                        <span className="persona-prev">
                          {g.prev.map((x) => (
                            <i key={x}>{x}</i>
                          ))}
                        </span>
                      </Radio>
                    ))}
                  </RadioGroup>
                  {mvp && !goal && (
                    <button type="button" className="b-quiet ob-notsure" data-req="YAP-01" onClick={() => setUnsure(true)}>
                      I’m not sure yet
                    </button>
                  )}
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
                  <RadioGroup className="voices" aria-label="How should I sound?" value={voice || null} onValueChange={(v, details) => v && pickVoice(v, details.event)}>
                    {VOICES.map((v) => (
                      <Radio key={v.id} value={v.id} data-choice={v.id} className={cx('voice', { on: voice === v.id })}>
                        <span className="voice-head">
                          <b>{v.id}</b>
                          <small>{mvp && v.id === 'Strict' ? 'The teacher you remember' : v.line}</small>
                        </span>
                        <span className="voice-says">{LINES[goal || 'sde'][v.id]!(called)}</span>
                      </Radio>
                    ))}
                  </RadioGroup>
                  <div className="voice-row">
                    Voice on{' '}
                    <Switch
                      className={cx('t-toggle', { 'is-init': toggled })}
                      checked={voiceOn}
                      aria-label="Voice on"
                      data-on={voiceOn}
                      onCheckedChange={(on) => {
                        setVoiceOn(on)
                        setToggled(true)
                      }}
                    >
                      <SwitchThumb className="t-toggle-thumb" />
                    </Switch>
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
                      <RadioGroup className="chips-row" aria-label="Your branch" value={branch || null} onValueChange={(v, details) => {
                        if (!v) return
                        setBranch(v)
                        lookAtChoice(details.event, v)
                        guide.current?.react('nod')
                      }}>
                        {BRANCHES.map((b) => (
                          <Radio key={b} value={b} data-choice={b} className={cx('chip', { on: branch === b })}>
                            {b}
                          </Radio>
                        ))}
                      </RadioGroup>
                    </div>
                    <div>
                      <small>Your year</small>
                      <RadioGroup className="chips-row" aria-label="Your year" value={year || null} onValueChange={(v, details) => {
                        if (!v) return
                        setYear(v)
                        lookAtChoice(details.event, v)
                        guide.current?.react('nod')
                      }}>
                        {YEARS.map((y) => (
                          <Radio key={y} value={y} data-choice={y} className={cx('chip', { on: year === y })}>
                            {y}
                          </Radio>
                        ))}
                      </RadioGroup>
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
                        <SkillCard skill={s} proof={claims.includes(s.id) ? 'claimed' : 'new'} note={claims.includes(s.id) ? 'You said you know it' : 'Tap to claim'} />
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
                    <RadioGroup className={cx('tiles', question.options.join('').length > 30 ? 'two' : 'four')} aria-label="Your answer" value={answer || null} onValueChange={(v, details) => v && pickAnswer(v, details.event)}>
                      {question.options.map((o, i) => (
                        <Radio key={o} value={o} data-choice={o} className={cx('pick short', { on: answer === o })} style={{ '--i': i } as CSSProperties}>
                          <b>{o}</b>
                        </Radio>
                      ))}
                    </RadioGroup>
                    <Transition name="pop">
                      {answer && answer !== DONT && (
                        <div key="sure" className="sure">
                          <small>How sure are you?</small>
                          <RadioGroup className="chips-row" aria-label="How sure are you?" value={sure || null} onValueChange={(v) => {
                            if (!v) return
                            setSure(v)
                            guide.current?.feel(v === 'Guessing' ? 'sheepish' : 'proven')
                          }}>
                            {['Sure', 'Think so', 'Guessing'].map((x) => (
                              <Radio key={x} value={x} className={cx('chip', { on: sure === x })}>
                                {x}
                              </Radio>
                            ))}
                          </RadioGroup>
                        </div>
                      )}
                    </Transition>
                  </div>
                </>
              ) : step === 'when' ? (
                <>
                  {/* WHEN-01: after the first proof, one question. The deck and the booking follow the moment. */}
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">When’s your deck?</h1>
                    <p className="sub t-stagger-line t-stagger-line--2">Pick a moment, not a time. Moments survive a changed timetable.</p>
                  </div>
                  <WhenThen />
                </>
              ) : step === 'time' ? (
                <>
                  <div ref={reveal} className="t-stagger">
                    <h1 className="t-stagger-line t-stagger-line--1">How much time on a normal day?</h1>
                  </div>
                  <RadioGroup className="tiles four" aria-label="How much time on a normal day?" value={time || null} onValueChange={(v) => {
                    const selected = TIMES.find((option) => option.id === v)
                    if (!selected) return
                    setTime(selected.id)
                    guide.current?.feel(selected.mood)
                  }}>
                    {TIMES.map((t, i) => (
                      <Radio
                        key={t.id}
                        value={t.id}
                        className={cx('pick', { on: time === t.id })}
                        style={{ '--i': i } as CSSProperties}
                      >
                        <Dim name={t.art} size={48} />
                        <b>{t.id}</b>
                        <small>{t.line}</small>
                      </Radio>
                    ))}
                  </RadioGroup>
                  <div className="ob-rows centre">
                    <div>
                      <small>Open electives you have left</small>
                      <RadioGroup className="chips-row" aria-label="Open electives you have left" value={electives || null} onValueChange={(v, details) => {
                        if (!v) return
                        setElectives(v)
                        lookAtChoice(details.event, v)
                        guide.current?.react('nod')
                      }}>
                        {ELECTIVES.map((x) => (
                          <Radio key={x} value={x} data-choice={x} className={cx('chip', { on: electives === x })}>
                            {x}
                          </Radio>
                        ))}
                      </RadioGroup>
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
                    {(mvp ? dealtMvp : dealt).map((d, i) => (
                      <span key={d.skill.id} className="sc-slot" style={{ '--i': i } as CSSProperties}>
                        <SkillCard skill={d.skill} proof={d.proof} note={('label' in d && typeof d.label === 'string' && d.label) || d.note} />
                      </span>
                    ))}
                  </div>
                  {!mvp && <p className="ob-verdict">{verdict}</p>}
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
