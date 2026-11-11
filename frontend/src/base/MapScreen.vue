<script setup lang="ts">
/** Plan: the degree as one object, a term per column, or one course as a map of skills. */
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import Dim from './Dim.vue'
import Icon from './Icon.vue'
import JourneyTree from './JourneyTree.vue'
import SwapText from './SwapText.vue'
import Tabs from './Tabs.vue'
import { persona, personaId, readiness } from './journey'
import type { MoodId } from './moods'
import { feel, rest } from './theme'

type State = 'proven' | 'going' | 'new' | 'shaky'
interface Skill { id: string; label: string; x: number; y: number; state: State; ev: string }

const zoom = ref<'tree' | 'journey' | 'skills'>('tree')
const moved = ref(true)
const sel = ref<Skill | null>(null)
const page = ref<HTMLElement | null>(null)

const WORDS: Record<string, string> = { proven: 'Proven', going: 'In progress', new: 'Not started' }
const SEMS = computed(() => [
  { n: 'Sem 4', tag: 'Done', c: 'past', done: '2 of 2 proven', list: [{ t: 'Discrete Maths', s: 'proven' }, { t: 'Programming', s: 'proven' }] },
  { n: 'Sem 5', tag: 'You’re here', c: 'now', done: '2 under way', list: [{ t: 'Data Structures', s: 'going', open: true }, { t: 'Operating Systems', s: 'going' }, ...(moved.value ? [{ t: 'Databases', s: 'new', moved: true }] : [])] },
  { n: 'Sem 6', tag: 'Planned', c: 'next', done: 'Starts in January', list: [{ t: 'Networks', s: 'new' }, ...(moved.value ? [] : [{ t: 'Databases', s: 'new', moved: true }]), { t: 'System Design', s: 'new' }] },
  { n: 'Sem 7', tag: 'Planned', c: 'next', done: 'Before placements', list: [{ t: 'Interview sprint', s: 'new' }] }
])
/* The degree and skill maps are only written out for the software path so far. */
const VIEWS = computed(() => (personaId.value === 'sde' ? [{ id: 'tree', label: 'Journey' }, { id: 'journey', label: 'Degree' }, { id: 'skills', label: 'Skills' }] : [{ id: 'tree', label: 'Journey' }]))
function setView(v: string) {
  zoom.value = v as 'tree' | 'journey' | 'skills'
  if (v !== 'skills') sel.value = null
  feel(v === 'skills' ? 'solid' : 'replan')
}

/** Moves Databases between semesters, and animates it from where it was. */
async function toggleMove() {
  const q = () => page.value?.querySelector<HTMLElement>('[data-c="Databases"]')
  const a = q()?.getBoundingClientRect()
  moved.value = !moved.value
  await nextTick()
  const el = q()
  if (!el || !a) return
  const b = el.getBoundingClientRect()
  el.style.transition = 'none'
  el.style.transform = `translate(${a.left - b.left}px, ${a.top - b.top}px)`
  el.style.zIndex = '5'
  void el.offsetWidth
  el.style.transition = 'transform 620ms cubic-bezier(0.34, 1.36, 0.64, 1)'
  el.style.transform = ''
  el.addEventListener('transitionend', () => (el.style.cssText = ''), { once: true })
  feel('replan', el)
}

const SKILLS: Skill[] = [
  { id: 'a', label: 'Arrays', x: 80, y: 70, state: 'proven', ev: '5 of 5 without hints. Strong evidence.' },
  { id: 'b', label: 'Linked lists', x: 80, y: 210, state: 'proven', ev: '4 of 5 without hints. Strong evidence.' },
  { id: 'c', label: 'Recursion', x: 260, y: 140, state: 'shaky', ev: '2 of 4 right, one with a hint. Medium evidence.' },
  { id: 'd', label: 'Trees', x: 440, y: 70, state: 'proven', ev: '3 of 4 without hints. Medium evidence.' },
  { id: 'e', label: 'Search trees', x: 625, y: 70, state: 'going', ev: 'You’re on this one. One right placement after a walk-through.' },
  { id: 'f', label: 'Heaps', x: 440, y: 210, state: 'new', ev: 'Not tested yet.' },
  { id: 'g', label: 'Graphs', x: 625, y: 210, state: 'new', ev: 'Not tested yet.' },
  { id: 'h', label: 'Balancing', x: 815, y: 140, state: 'new', ev: 'Not tested yet.' }
]
const LINKS = [['a', 'c'], ['b', 'c'], ['c', 'd'], ['c', 'f'], ['d', 'e'], ['f', 'g'], ['e', 'h'], ['g', 'h']] as const
const at = (id: string) => SKILLS.find((s) => s.id === id)!
const WORD: Record<State, string> = { proven: 'Proven', going: 'In progress', shaky: 'Shaky', new: 'Not started' }
const link = (a: string, b: string) => {
  const p = at(a)
  const q = at(b)
  return `M${p.x} ${p.y}C${(p.x + q.x) / 2} ${p.y} ${(p.x + q.x) / 2} ${q.y} ${q.x} ${q.y}`
}
const SKILL_MOOD: Record<State, MoodId> = { proven: 'proven', going: 'listening', shaky: 'notYet', new: 'notStarted' }
function choose(s: Skill, e: Event) {
  sel.value = s
  feel(SKILL_MOOD[s.state], e.currentTarget as Element)
}
onBeforeUnmount(() => rest(null))
</script>

<template>
  <main ref="page" class="scene plan">
    <header class="plan-head">
      <div>
        <p class="h-goal">{{ persona.aim }}, by {{ persona.by }}</p>
        <h1><SwapText :text="zoom === 'tree' ? `${persona.goal}, ${readiness}% there` : zoom === 'journey' ? 'Your whole degree' : 'Data Structures, skill by skill'" /></h1>
      </div>
      <Tabs label="Plan view" :options="VIEWS" :model-value="zoom" @update:model-value="setView" />
    </header>

    <Transition name="board-swap" mode="out-in">
      <JourneyTree v-if="zoom === 'tree'" key="t" />
      <div v-else-if="zoom === 'journey'" key="j" class="degree">
        <section v-for="s in SEMS" :key="s.n" class="term" :class="s.c">
          <header><h2>{{ s.n }}</h2><small>{{ s.tag }}</small></header>
          <button v-for="c in s.list" :key="c.t" class="course" :class="{ moved: 'moved' in c && moved, opens: 'open' in c }" :data-c="c.t" @click="'open' in c && c.open ? (zoom = 'skills') : undefined">
            <i class="st" :class="c.s" /><span><b>{{ c.t }}</b><small>{{ WORDS[c.s] }}</small></span>
            <Icon v-if="'open' in c" name="chev" :size="16" />
          </button>
          <p class="term-foot">{{ s.done }}</p>
        </section>
        <section class="term goal">
          <header><h2>SDE-ready</h2></header>
          <small>August 2027</small>
          <Dim name="cap" :size="88" />
        </section>
      </div>

      <div v-else key="s" class="graph">
        <div class="graph-map">
          <svg viewBox="0 0 900 280" preserveAspectRatio="none" aria-hidden="true">
            <path v-for="([a, b], i) in LINKS" :key="a + b" class="glink" :class="{ on: sel && (sel.id === a || sel.id === b) }" pathLength="1" :style="{ '--i': i }" :d="link(a, b)" />
          </svg>
          <button v-for="(s, i) in SKILLS" :key="s.id" class="sk-node" :class="[s.state, { sel: sel?.id === s.id }]" :style="{ left: `${s.x / 9}%`, top: `${s.y / 2.8}%`, '--i': i }" :aria-label="`${s.label}: ${WORD[s.state]}`" @click="choose(s, $event)">{{ s.label }}</button>
        </div>
        <footer class="graph-foot">
          <div class="legend"><span v-for="(w, k) in WORD" :key="k" :class="k">{{ w }}</span></div>
          <Transition name="swap-text" mode="out-in">
            <aside v-if="sel" :key="sel.id" class="diff ev"><div><b>{{ sel.label }}</b><small>{{ WORD[sel.state] }}. {{ sel.ev }}</small></div><a href="#board" class="pill small paper">{{ sel.state === 'new' ? 'Start' : 'Practise' }}</a></aside>
            <p v-else class="muted">Pick a skill to see the evidence behind it.</p>
          </Transition>
        </footer>
      </div>
    </Transition>

    <aside class="diff plan-diff t-toast" :class="{ 'is-open': zoom === 'journey' }" role="status">
        <Dim name="book" :size="34" />
        <Transition name="swap-text" mode="out-in">
          <div :key="String(moved)"><b>{{ moved ? 'I moved Databases up to Sem 5' : 'Databases is back in Sem 6' }}</b><small>{{ moved ? 'You said backend at a product company, so it now comes before electives.' : 'Tell me if you’d like it earlier again.' }}</small></div>
        </Transition>
        <button class="pill small dark" :tabindex="zoom === 'journey' ? 0 : -1" @click="toggleMove"><Icon name="undo" :size="14" /> <SwapText :text="moved ? 'Undo' : 'Move it back'" /></button>
    </aside>
  </main>
</template>
