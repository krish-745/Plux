<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import CardStack from './CardStack.vue'
import Dim from './Dim.vue'
import Face from './Face.vue'
import Guide from './Guide.vue'
import Icon from './Icon.vue'
import Logo from './Logo.vue'
import Sky from './Sky.vue'
import Stream from './Stream.vue'
import type { MoodId } from './moods'
import { vReveal } from './reveal'

/* The hero is a real exchange: the board and the professor's face move with each line. */
const SCRIPT: { line: string; mood: MoodId; at: number }[] = [
  { line: 'Binary search trees today.', mood: 'listening', at: 900 },
  { line: 'Where does 7 go?', mood: 'asking', at: 2600 },
  { line: 'Not yet. At 3 you turned left.', mood: 'notYet', at: 5200 },
  { line: 'Walk it down with me.', mood: 'listening', at: 7600 },
  { line: 'There. Bigger than 6, so right of it.', mood: 'right', at: 10000 }
]
const beat = ref(-1)
const heroLine = computed(() => SCRIPT[beat.value]?.line ?? '')
const heroMood = computed<MoodId>(() => SCRIPT[beat.value]?.mood ?? 'thinking')
const NODES = [
  { x: 150, y: 30, t: '8' },
  { x: 80, y: 90, t: '3' },
  { x: 220, y: 90, t: '10' },
  { x: 40, y: 150, t: '1' },
  { x: 120, y: 150, t: '6' }
]

/* One professor, many faces. Each is a moment in the product, never decoration. */
const MOMENTS: { t: string; s: string; mood: MoodId; say: string }[] = [
  { t: 'You open a new board', s: 'Nothing on it yet', mood: 'newBoard', say: 'Blank board. What are we working out?' },
  { t: 'It’s building your lesson', s: 'Every step is named', mood: 'thinking', say: 'Pulling this week’s past papers.' },
  { t: 'You’re talking', s: 'Interrupt it any time', mood: 'listening', say: 'Go on, I’m listening.' },
  { t: 'Your answer’s off', s: 'It finds where you turned', mood: 'notYet', say: 'Not yet. Show me what you did at 3.' },
  { t: 'You got it first try', s: 'That counts for more', mood: 'firstTry', say: 'First try. Okay, show-off.' },
  { t: 'An exam is close', s: 'The plan moves before you panic', mood: 'deadline', say: 'OS in 19 days. I’ve started saving time.' },
  { t: 'Your plan changed', s: 'It says what, why and how to undo it', mood: 'note', say: 'I moved Databases up. Undo if you’d rather not.' },
  { t: 'You’ve really got it', s: 'Proven means shown, not clicked', mood: 'proven', say: 'That one’s proven. I saw you do it.' },
  { t: 'It’s late', s: 'Short sets before bed', mood: 'tonight', say: 'Six cards, then sleep.' },
  { t: 'You delete a memory', s: 'It’s your record', mood: 'forgot', say: 'Gone. I’ve forgotten it.' }
]
const moment = ref(0)
const touched = ref(false)
const now = computed(() => MOMENTS[moment.value]!)
function pick(i: number) {
  touched.value = true
  moment.value = i
}

const FAQ: { q: string; a: string; mood: MoodId }[] = [
  { q: 'Is it another chatbot?', mood: 'recheck', a: 'No. It teaches on a board, asks you to work things out, and checks that you did before it counts anything as learned.' },
  { q: 'What happens when I fall behind?', mood: 'replan', a: 'The plan changes, and it tells you what changed and why. You can undo any of it.' },
  { q: 'Can I see what it knows about me?', mood: 'sheepish', a: 'Yes. Everything sits on one page, where you can edit or delete it.' }
]
const open = ref(0)
const YOURS = [
  { n: 'Asha’s', line: 'GATE in 140 days, graphs first', c: 'lav', art: 'chart' },
  { n: 'Dev’s', line: 'Analyst roles, SQL before cases', c: 'ink', art: 'code' },
  { n: 'Meher’s', line: 'UPSC, forty minutes a night', c: 'mar', art: 'pillar' },
  { n: 'Yours?', line: 'Tell it your goal', c: 'pis', art: 'sprout' }
]
const CHANGES: { t: string; s: string; mood: MoodId }[] = [
  { t: 'I moved Databases up to Sem 5', s: 'You said backend, so it comes before electives.', mood: 'replan' },
  { t: 'Trees are back on Thursday', s: 'You needed a walk-through on Tuesday.', mood: 'note' },
  { t: 'OS mid-sem is in 19 days', s: 'I’ve started saving time for it.', mood: 'deadline' }
]

const timers: number[] = []
let cycle = 0
onMounted(() => {
  SCRIPT.forEach((s, i) => timers.push(window.setTimeout(() => (beat.value = i), s.at)))
  cycle = window.setInterval(() => {
    if (!touched.value) moment.value = (moment.value + 1) % MOMENTS.length
  }, 3400)
})
onBeforeUnmount(() => {
  timers.forEach(clearTimeout)
  clearInterval(cycle)
})
</script>

<template>
  <div class="land">
    <div class="land-sky" aria-hidden="true"><Sky /></div>

    <header class="land-nav">
      <a class="mark" href="#landing" aria-label="Funda home"><Logo :height="26" /></a>
      <div class="land-right">
        <a href="#today" class="glass-btn">Log in</a>
        <a href="#welcome" class="pill accent nav">Get started</a>
      </div>
    </header>

    <section class="land-hero">
      <div v-reveal class="t-stagger">
        <h1 class="t-stagger-line t-stagger-line--1">Get ready for what you actually want</h1>
        <p class="t-stagger-line t-stagger-line--2">A professor that plans, teaches and tests, all toward your goal.</p>
      </div>
      <a href="#welcome" class="pill accent go">Start with your goal</a>

      <div class="demo">
        <svg class="demo-tree" viewBox="0 0 280 200" aria-hidden="true">
          <path class="ink" pathLength="1" d="M150 30L80 90M150 30L220 90M80 90L40 150M80 90L120 150" />
          <path v-if="beat >= 4" class="ink lit" pathLength="1" d="M120 150L160 186" />
          <g v-for="n in NODES" :key="n.t"><circle :cx="n.x" :cy="n.y" r="20" /><text :x="n.x" :y="n.y + 7">{{ n.t }}</text></g>
          <g class="demo-slot" :class="{ on: beat >= 1, done: beat >= 4 }"><circle cx="160" cy="186" r="18" /><text x="160" y="193">{{ beat >= 4 ? '7' : '?' }}</text></g>
        </svg>
        <div class="demo-talk">
          <Guide :mood="heroMood" :size="96" tone="Moon" />
          <p v-if="heroLine" :key="heroLine" class="demo-bubble"><Stream :text="heroLine" /></p>
        </div>
        <div class="demo-dock glass" aria-hidden="true">
          <span><Icon name="snap" bold :size="26" /></span><span><Icon name="keyboard" bold :size="26" /></span><span class="on"><Icon name="mic" bold :size="26" /></span>
        </div>
      </div>
    </section>

    <section class="land-moods">
      <div class="lm-stage">
        <Guide :mood="now.mood" :size="220" tone="Moon" :idle="false" />
        <p :key="now.say" class="lm-say"><Stream :text="now.say" /></p>
      </div>
      <div class="lm-list">
        <h2>It notices how it’s going</h2>
        <p class="lm-sub">You’ll see it on its face before it says a word.</p>
        <div class="lm-rows">
          <button v-for="(m, i) in MOMENTS" :key="m.t" class="row-card" :class="{ on: i === moment }" @pointerenter="pick(i)" @focus="pick(i)" @click="pick(i)">
            <span class="row-face"><Face :mood="m.mood" :size="48" /></span>
            <span class="row-copy"><b>{{ m.t }}</b><small>{{ m.s }}</small></span>
          </button>
        </div>
      </div>
    </section>

    <section class="land-grad">
      <div class="lg-copy"><h2>Stays on the one goal you care about</h2><p>Tell it you want a backend job. Your semester, your daily set and your mock interviews all line up behind that.</p><a href="#welcome" class="pill paper">Tell it your goal</a></div>
      <div class="lg-demo"><article v-for="c in CHANGES" :key="c.t" class="row-card"><span class="row-face"><Face :mood="c.mood" :size="52" /></span><span class="row-copy"><b>{{ c.t }}</b><small>{{ c.s }}</small></span><button class="glass-btn small" type="button">Undo</button></article></div>
    </section>

    <section class="land-light">
      <h2>Yours won’t look like anyone else’s</h2>
      <p>It learns what you’re good at, how long you’ve got and what you keep getting wrong.</p>
      <div class="land-fan">
        <CardStack :cards="YOURS" :scale="1.5">
          <template #face="{ card }">
            <div class="dk" :class="card.c"><h4>{{ card.n }}<br />Funda</h4><small>{{ card.line }}</small><div class="dk-art"><Dim :name="card.art" :size="120" /></div></div>
          </template>
        </CardStack>
      </div>
    </section>

    <section class="land-faq">
      <h2>Fair questions</h2>
      <div v-for="(f, i) in FAQ" :key="f.q" class="t-acc" :data-open="open === i">
        <button :aria-expanded="open === i" @click="open = open === i ? -1 : i"><span class="row-face"><Face :mood="f.mood" :size="48" /></span><b>{{ f.q }}</b><span class="acc-x"><Icon name="plus" :size="20" /></span></button>
        <div class="t-acc-panel"><div class="t-acc-panel-inner"><p>{{ f.a }}</p></div></div>
      </div>
      <a href="#welcome" class="pill accent go">Get started</a>
    </section>
  </div>
</template>
