<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch, nextTick } from 'vue'
import Dim from './Dim.vue'
import Guide from './Guide.vue'
import Icon from './Icon.vue'
import SkillCard from './SkillCard.vue'
import Sky from './Sky.vue'
import Stream from './Stream.vue'
import { PERSONAS, persona, personaId, setProof, toGo, type PersonaId, type Proof, type Skill } from './journey'
import type { MoodId } from './moods'
import { vReveal } from './reveal'

const STEPS = ['meet', 'who', 'goal', 'sharpen', 'background', 'claim', 'check', 'time', 'voice', 'reveal'] as const
const SECTION_ENDS = [3, 7, 10]
const at = ref(0)
const step = computed(() => STEPS[at.value]!)
const dir = ref(1)

const guide = ref<InstanceType<typeof Guide> | null>(null)
const adult = ref(false)
const consent = ref(false)
const name = ref('')
const goal = ref<PersonaId | ''>('')
const voice = ref('')
const voiceOn = ref(true)
const toggled = ref(false)
const time = ref('')
const electives = ref('')
const branch = ref('')
const year = ref('')
const claims = ref<string[]>([])
const answer = ref('')
const sure = ref('')
const shown = ref(0)

const GOALS: { id: PersonaId; art: string; t: string; s: string; prev: string[] }[] = [
  { id: 'sde', art: 'code', t: 'Software engineer', s: 'Placements, backend, product companies', prev: ['Search trees', 'Databases', 'Mock rounds'] },
  { id: 'pm', art: 'sprout', t: 'Product or founder', s: 'Build something people actually want', prev: ['Customer interviews', 'Metrics', 'Pitching'] }
]
const EXAMPLES_OF: Record<PersonaId, string[]> = {
  sde: ['Backend at a product company', 'IT services to start with', 'First ten engineers at a startup'],
  pm: ['Associate PM at a product company', 'Founder, selling to businesses', 'Founder, a consumer app']
}
const EXAMPLES = computed(() => EXAMPLES_OF[goal.value || 'sde'])
const CLAIMS_OF: Record<PersonaId, string[]> = { sde: ['arrays', 'recursion', 'bst', 'sched', 'sql'], pm: ['problem', 'interviews', 'metrics', 'proto', 'pitch'] }
const skillOf = (id: string) => Object.values(PERSONAS).flatMap((p) => p.branches).flatMap((b) => b.skills).find((x) => x.id === id)!
const claimable = computed(() => CLAIMS_OF[goal.value || 'sde'].map(skillOf))
function toggleClaim(id: string, e: Event) {
  claims.value = claims.value.includes(id) ? claims.value.filter((x) => x !== id) : [...claims.value, id]
  tap(e)
}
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
const results = ref<{ q: Q; right: boolean; guess: boolean }[]>([])
const question = computed(() => {
  const set = CHECKS[goal.value || 'sde']
  if (!results.value.length) return set.first
  return results.value[0]!.right ? set.harder : set.easier
})
function recordAnswer() {
  results.value = [...results.value, { q: question.value, right: answer.value === question.value.right, guess: sure.value === 'Guessing' }]
  answer.value = ''
  sure.value = ''
}

/* What gets dealt at the end. Each card says where it came from, because a test and a claim aren't worth the same. */
const dealt = computed<{ skill: Skill; proof: Proof; note: string }[]>(() => {
  const out: { skill: Skill; proof: Proof; note: string }[] = []
  for (const r of results.value) {
    if (out.some((d) => d.skill.id === r.q.skill)) continue
    out.push({ skill: skillOf(r.q.skill), proof: r.right && !r.guess ? 'practising' : 'new', note: r.right ? (r.guess ? 'Right, but a guess' : 'Tested, right') : 'Tested, not yet' })
  }
  for (const id of claims.value) {
    if (out.length < 3 && !out.some((d) => d.skill.id === id)) out.push({ skill: skillOf(id), proof: 'claimed', note: 'You said so' })
  }
  for (const s of claimable.value) {
    if (out.length < 3 && !out.some((d) => d.skill.id === s.id)) out.push({ skill: s, proof: 'new', note: 'Not tested yet' })
  }
  return out.slice(0, 3)
})
const verdict = computed(() => {
  const r = results.value.find((x) => claims.value.includes(x.q.skill))
  if (!r) return 'Anything you only tell me stays an outline until a test backs it up.'
  const t = skillOf(r.q.skill).t
  return r.right ? `You said ${t} was fine, and you showed it. I’ll skip the intro.` : `You said ${t} was fine, but that one went wrong. It stays in the plan and we’ll test it again.`
})

const fits = ref<string[]>([])
const fly = ref('')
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
const REVEAL_STEPS = computed(() => ['Reading your answers', `Checking them against the ${persona.value.goal} skills`, 'Laying out your first plan'])
const revealAt = ref(0)
/** These steps drop the card: big tiles straight on the sky, Continue right under them. */
const OPEN = ['goal', 'background', 'claim', 'time', 'check']
const open = computed(() => OPEN.includes(step.value))
const called = computed(() => name.value.trim() || 'Riya')
const rise = computed(() => 0.22 + (at.value / (STEPS.length - 1)) * 0.78)

const ready = computed(() => {
  switch (step.value) {
    case 'who': return adult.value && consent.value
    case 'goal': return !!goal.value
    case 'sharpen': return shownExample.value === null
    case 'background': return !!branch.value && !!year.value
    case 'voice': return !!voice.value
    case 'time': return !!time.value && !!electives.value
    case 'check': return !!answer.value && (answer.value === DONT || !!sure.value)
    case 'reveal': return revealAt.value >= REVEAL_STEPS.value.length
    default: return true
  }
})
/** What it looks like while each step is up. */
const STEP_MOOD: Partial<Record<(typeof STEPS)[number], MoodId>> = { who: 'listening', goal: 'asking', sharpen: 'asking', background: 'listening', claim: 'asking', check: 'asking' }
const stepMood = computed<MoodId>(() => {
  if (step.value === 'reveal') return revealAt.value < REVEAL_STEPS.value.length ? 'thinking' : 'almost'
  if (step.value === 'meet') return shown.value === 0 ? 'newBoard' : 'rest'
  return STEP_MOOD[step.value] ?? 'rest'
})
const shownExample = computed(() => EXAMPLES.value[fits.value.length] ?? null)
const fill = computed(() => {
  let start = 0
  return SECTION_ENDS.map((end) => {
    const v = Math.max(0, Math.min(1, (at.value + 1 - start) / (end - start)))
    start = end
    return v
  })
})
const cta = computed(() => (step.value === 'meet' ? 'Sounds good' : step.value === 'reveal' ? 'Open my plan' : step.value === 'check' && !results.value.length ? 'Next question' : 'Continue'))
const skippable = computed(() => ['sharpen', 'claim'].includes(step.value))
const MISSING: Record<string, string> = { who: 'Tick both to carry on', goal: 'Pick one', background: 'Pick your branch and year', voice: 'Pick how I should sound', time: 'Pick a time and your electives', check: 'Pick an answer. “Don’t know” counts', sharpen: 'Answer the last one first', reveal: 'Nearly there' }
const missing = ref('')
const wrap = ref<HTMLElement | null>(null)
const shaker = ref<HTMLElement | null>(null)
let revertTimer = 0

function go(d: number) {
  dir.value = d
  at.value = Math.max(0, Math.min(STEPS.length - 1, at.value + d))
}
function next() {
  if (!ready.value) {
    guide.value?.react('shake')
    complain()
    return
  }
  if (step.value === 'reveal') {
    dealt.value.forEach((d) => d.note !== 'Not tested yet' && setProof(d.skill.id, d.proof, d.note))
    location.hash = 'today'
  }
  else if (step.value === 'check' && !results.value.length) recordAnswer()
  else {
    if (step.value === 'check') recordAnswer()
    go(1)
  }
}
/* transitions.dev error state: say what's missing, shake, and let it fade. */
function complain() {
  const w = wrap.value
  const t = shaker.value
  if (!w || !t) return
  missing.value = MISSING[step.value] ?? ''
  w.classList.add('is-error')
  t.classList.add('is-error')
  t.classList.remove('is-shaking')
  void t.offsetWidth
  t.classList.add('is-shaking')
  window.setTimeout(() => t.classList.remove('is-shaking'), 300)
  clearTimeout(revertTimer)
  revertTimer = window.setTimeout(() => {
    w.classList.remove('is-error')
    t.classList.remove('is-error')
  }, 2600)
}
function onKey(e: KeyboardEvent) {
  if (e.key !== 'Enter' || e.defaultPrevented) return
  if ((e.target as HTMLElement).tagName === 'BUTTON') return
  e.preventDefault()
  next()
}
function skip() {
  if (step.value === 'sharpen') fits.value = [...EXAMPLES.value]
  go(1)
}
function tap(e: Event, beat: 'hop' | 'nod' | 'cheer' | 'tilt' = 'nod') {
  guide.value?.lookAt(e.currentTarget as Element)
  guide.value?.react(beat)
}
function pickGoal(id: PersonaId, e: Event) {
  if (goal.value !== id) {
    claims.value = []
    results.value = []
    fits.value = []
  }
  goal.value = id
  personaId.value = id
  tap(e, 'hop')
}
function vote(v: 'Yes' | 'Unsure' | 'No', e: Event) {
  tap(e, v === 'No' ? 'tilt' : 'nod')
  fly.value = v
  setTimeout(() => {
    fits.value = [...fits.value, v]
    fly.value = ''
  }, 300)
}
const VOICE_MOOD: Record<string, MoodId> = { Warm: 'right', Crisp: 'listening', Strict: 'strict' }
function pickVoice(id: string, e: Event) {
  voice.value = id
  guide.value?.lookAt(e.currentTarget as Element)
  guide.value?.feel(VOICE_MOOD[id]!)
}
function pickAnswer(o: string, e: Event) {
  answer.value = o
  guide.value?.lookAt(e.currentTarget as Element)
  guide.value?.feel(o === DONT ? 'sheepish' : 'asking')
}

watch(name, () => guide.value?.bob())
watch(step, (s) => {
  clearTimeout(revertTimer)
  wrap.value?.classList.remove('is-error')
  shaker.value?.classList.remove('is-error')
  nextTick(() => guide.value?.react('perk'))
  if (s === 'reveal') {
    revealAt.value = 0
    const t = setInterval(() => {
      revealAt.value += 1
      if (revealAt.value >= REVEAL_STEPS.value.length) {
        clearInterval(t)
      }
    }, 900)
  }
})
const MEET = ['Stuck on a problem? Show me.', "I'll explain it another way until it clicks.", 'And you can just talk to me, any time.']
const line = computed(() => MEET[Math.min(shown.value, MEET.length - 1)]!)
const timers: number[] = []
onMounted(() => {
  ;[3000, 6200].forEach((t, i) => timers.push(window.setTimeout(() => (shown.value = i + 1), t)))
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  timers.forEach(clearTimeout)
  window.removeEventListener('keydown', onKey)
})

/* Small flat objects drifting round the card. */
const FLOATS = [
  { art: 'tree', l: 8, t: 16, s: 58, d: 0, c: '#96c5f9' }, { art: 'book', l: 14, t: 46, s: 44, d: 2, c: '#c8b3d3' }, { art: 'code', l: 6, t: 70, s: 62, d: 4, c: '#bed599' }, { art: 'bolt', l: 20, t: 84, s: 38, d: 1, c: '#f9f2ae' },
  { art: 'chart', l: 88, t: 12, s: 46, d: 3, c: '#bed599' }, { art: 'exam', l: 82, t: 38, s: 64, d: 1.5, c: '#f9f2ae' }, { art: 'stack', l: 91, t: 62, s: 48, d: 3.5, c: '#96c5f9' }, { art: 'sprout', l: 80, t: 84, s: 42, d: 0.5, c: '#c8b3d3' }
]
</script>

<template>
  <div class="onb" :class="{ open }" :style="{ '--rise': rise }">
    <div class="stg" aria-hidden="true"><div class="stg-glow"><Sky still /></div></div>
    <div class="ob-floats" aria-hidden="true"><span v-for="f in FLOATS" :key="f.art" class="ob-float" :style="{ left: `${f.l}%`, top: `${f.t}%`, color: f.c, '--cut': '#161618', animationDelay: `${-f.d}s` }"><Dim :name="f.art" :size="f.s" /></span></div>
    <div class="segments" aria-hidden="true"><i v-for="(f, n) in fill" :key="n"><b :style="{ transform: `scaleX(${f})` }" /></i></div>

    <section class="ob-card" :class="[open && 'open', `is-${step}`]">
      <button class="corner back" :style="{ visibility: at > 0 ? 'visible' : 'hidden' }" aria-label="Back" @click="go(-1)"><Icon name="arrow" :size="18" style="transform: rotate(180deg)" /></button>
      <button v-if="skippable" class="corner skip" @click="skip">Skip</button>
      <div class="onb-m" :class="{ big: step === 'meet' }"><Guide ref="guide" :mood="stepMood" :size="132" tone="Moon" /></div>

      <div class="ob-stage">
        <Transition :name="dir > 0 ? 'step-next' : 'step-back'">
          <main :key="step" class="float-body" :class="`at-${step}`">
            <template v-if="step === 'meet'">
              <h1>Meet your professor.</h1>
              <p class="meet-line"><Stream :text="line" /></p>
            </template>

            <template v-else-if="step === 'who'">
              <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">What should I call you?</h1></div>
              <input v-model="name" class="big-field" placeholder="First name" aria-label="First name" autofocus />
              <div class="stack">
                <button class="option t-check" role="checkbox" :aria-checked="adult" @click="adult = !adult; tap($event)"><span class="box"><svg viewBox="0 0 24 24"><path d="M6 13l4 4 8-9" /></svg></span><span><b>I’m 18 or over</b><small>Younger students get a restricted mode.</small></span></button>
                <button class="option t-check" role="checkbox" :aria-checked="consent" @click="consent = !consent; tap($event)"><span class="box"><svg viewBox="0 0 24 24"><path d="M6 13l4 4 8-9" /></svg></span><span><b>Use my answers to plan for me</b><small>You can see, change or delete anything later.</small></span></button>
              </div>
            </template>

            <template v-else-if="step === 'goal'">
              <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">What do you want to be ready for?</h1><p class="sub t-stagger-line t-stagger-line--2">{{ called }}, your whole plan points at this. You can change it later and keep your progress.</p></div>
              <div class="tiles two"><button v-for="(g, i) in GOALS" :key="g.id" class="pick persona" :class="{ on: goal === g.id }" :aria-pressed="goal === g.id" :style="{ '--i': i }" @click="pickGoal(g.id, $event)"><Dim :name="g.art" :size="72" /><b>{{ g.t }}</b><small>{{ g.s }}</small><span class="persona-prev"><i v-for="p in g.prev" :key="p">{{ p }}</i></span></button></div>
            </template>

            <template v-else-if="step === 'sharpen'">
              <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">Which of these sound like you?</h1><p class="sub t-stagger-line t-stagger-line--2">{{ Math.min(fits.length + 1, EXAMPLES.length) }} of {{ EXAMPLES.length }}</p></div>
              <div class="deck">
                <div v-if="shownExample" :key="shownExample" class="swipe" :class="fly && `fly-${fly}`"><b>{{ shownExample }}</b></div>
                <div v-else class="swipe done"><b>Got it. That goes in your plan.</b></div>
                <div v-if="shownExample" class="votes"><button v-for="v in (['No', 'Unsure', 'Yes'] as const)" :key="v" class="pill ghosted" @click="vote(v, $event)">{{ v }}</button></div>
              </div>
            </template>

            <template v-else-if="step === 'voice'">
              <h1 class="center">How should I sound?</h1>
              <div class="voices">
                <button v-for="v in VOICES" :key="v.id" class="voice" :class="{ on: voice === v.id }" :aria-pressed="voice === v.id" @click="pickVoice(v.id, $event)">
                  <span class="voice-head"><b>{{ v.id }}</b><small>{{ v.line }}</small></span>
                  <span class="voice-says">{{ LINES[goal || 'sde'][v.id]!(called) }}</span>
                </button>
              </div>
              <div class="voice-row">Voice on <button class="t-toggle" :class="{ 'is-init': toggled }" role="switch" :aria-checked="voiceOn" aria-label="Voice on" :data-on="voiceOn" @click="voiceOn = !voiceOn; toggled = true"><span class="t-toggle-thumb" /></button></div>
            </template>

            <template v-else-if="step === 'background'">
              <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">Where are you right now?</h1><p class="sub t-stagger-line t-stagger-line--2">So I only plan courses you can actually take.</p></div>
              <div class="ob-rows">
                <div><small>Your branch</small><div class="chips-row"><button v-for="b in BRANCHES" :key="b" class="chip" :class="{ on: branch === b }" @click="branch = b; tap($event)">{{ b }}</button></div></div>
                <div><small>Your year</small><div class="chips-row"><button v-for="y in YEARS" :key="y" class="chip" :class="{ on: year === y }" @click="year = y; tap($event)">{{ y }}</button></div></div>
              </div>
            </template>

            <template v-else-if="step === 'claim'">
              <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">What are you already good at?</h1><p class="sub t-stagger-line t-stagger-line--2">Tap what you’d claim. It stays an outline until you’ve been tested on it.</p></div>
              <div class="ob-claims"><button v-for="(s, i) in claimable" :key="s.id" class="sc-slot" :class="{ picked: claims.includes(s.id) }" :style="{ '--i': i }" :aria-pressed="claims.includes(s.id)" :aria-label="s.t" @click="toggleClaim(s.id, $event)"><SkillCard :skill="s" :proof="claims.includes(s.id) ? 'claimed' : 'new'" :note="claims.includes(s.id) ? 'You said so' : 'Tap to claim'" /></button></div>
            </template>

            <template v-else-if="step === 'check'">
              <div :key="question.ask" v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">{{ question.ask }}</h1><p class="sub t-stagger-line t-stagger-line--2">{{ results.length ? 'Last one.' : 'Two questions. Not a test of you, just where to start.' }}</p></div>
              <div :key="`a${results.length}`" class="check">
                <pre v-if="question.code"><code>{{ question.code }}</code></pre>
                <div class="tiles" :class="question.options.join('').length > 30 ? 'two' : 'four'"><button v-for="(o, i) in question.options" :key="o" class="pick short" :class="{ on: answer === o }" :style="{ '--i': i }" @click="pickAnswer(o, $event)"><b>{{ o }}</b></button></div>
                <Transition name="pop"><div v-if="answer && answer !== DONT" class="sure"><small>How sure are you?</small><div class="chips-row"><button v-for="s in ['Sure', 'Think so', 'Guessing']" :key="s" class="chip" :class="{ on: sure === s }" @click="sure = s; guide?.feel(s === 'Guessing' ? 'sheepish' : 'proven')">{{ s }}</button></div></div></Transition>
              </div>
            </template>

            <template v-else-if="step === 'time'">
              <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">How much time on a normal day?</h1></div>
              <div class="tiles four"><button v-for="(t, i) in TIMES" :key="t.id" class="pick" :class="{ on: time === t.id }" :aria-pressed="time === t.id" :style="{ '--i': i }" @click="time = t.id; guide?.feel(t.mood)"><Dim :name="t.art" :size="48" /><b>{{ t.id }}</b><small>{{ t.line }}</small></button></div>
              <div class="ob-rows centre"><div><small>Open electives you have left</small><div class="chips-row"><button v-for="e in ELECTIVES" :key="e" class="chip" :class="{ on: electives === e }" @click="electives = e; tap($event)">{{ e }}</button></div></div></div>
            </template>

            <template v-else>
              <div v-if="revealAt < REVEAL_STEPS.length" class="named">
                <ul><li v-for="(s, i) in REVEAL_STEPS" :key="s" :class="{ done: i < revealAt, now: i === revealAt }"><span class="tick"><span v-if="i < revealAt" class="t-success-check" data-state="in"><svg viewBox="0 0 24 24" fill="none"><path d="M6 13l4 4 8-9" /></svg></span></span><span :class="{ 't-shimmer': i === revealAt }" :data-text="s">{{ s }}</span></li></ul>
              </div>
              <div v-else class="result">
                <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">{{ called }}, you’re {{ toGo }} skills from {{ persona.goal }}.</h1><p class="sub t-stagger-line t-stagger-line--2">Your first cards.</p></div>
                <div class="ob-deal"><span v-for="(d, i) in dealt" :key="d.skill.id" class="sc-slot" :style="{ '--i': i }"><SkillCard :skill="d.skill" :proof="d.proof" :note="d.note" /></span></div>
                <p class="ob-verdict">{{ verdict }}</p>
                <div class="row-card ob-first"><span class="row-copy"><b>First up: {{ persona.steps[1]!.title }}</b><small>{{ persona.steps[1]!.cta.replace('Start, ', '') }}, whenever you’re ready</small></span></div>
              </div>
            </template>
          </main>
        </Transition>
      </div>

      <footer ref="wrap" class="float-foot t-input-wrap">
        <p class="t-error-msg" role="status">{{ missing }}</p>
        <span ref="shaker" class="t-input"><button class="pill accent block" :class="{ dull: !ready }" @click="next">{{ cta }}</button></span>
      </footer>
    </section>
  </div>
</template>
