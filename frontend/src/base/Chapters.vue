<script setup lang="ts">
/**
 * The lesson from above: every chapter as one row with its title, a line about it, its time and a small picture of its board.
 * Nothing here changes size while it scrolls. A click steps into a chapter; a click on the empty board goes back.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from './Icon.vue'
import { CHAPTERS, EDGES, LADDER, NEW_EDGE, NEW_NODE, NODES, PATH_TO_NEW, SLOTS, edgePath, wobble } from './lesson'

const props = defineProps<{
  /* the chapter the lesson is on, the furthest one taught, and the furthest one that may be opened */
  at: number
  reached: number
  limit: number
  /* the whole lesson is finished */
  done?: boolean
  /* opened by a scroll: the rest of that same scroll should not carry the list away */
  swallow?: boolean
}>()
const emit = defineEmits<{ pick: [number]; close: [] }>()

const box = ref<HTMLElement | null>(null)
const rows = ref<HTMLElement[]>([])
const going = ref(-1)

const total = CHAPTERS.reduce((s, c) => s + c.mins, 0)
const left = computed(() => (props.done ? 0 : CHAPTERS.slice(props.at).reduce((s, c) => s + c.mins, 0)))
const canOpen = (i: number) => props.done || i <= props.limit
const state = (i: number) => (!canOpen(i) ? 'locked' : props.done || i < props.at ? 'done' : i === props.at ? 'now' : 'open')
const word = (i: number) => ({ locked: 'Answer the question first', done: 'Done', now: 'You’re here', open: 'Up next' })[state(i)]
const go = (i: number) => (state(i) === 'now' ? 'Carry on' : state(i) === 'done' ? 'Go over it' : 'Start here')

/* What each chapter's board holds when it ends. */
const SCENES = [
  { tree: false, h: 0 },
  { tree: true, h: 272 },
  { tree: true, h: 272, rule: true },
  { tree: true, h: 372, ask: true },
  { tree: false, h: 0 },
  { tree: true, h: 372, placed: true },
  { tree: false, h: 0 }
]
const ink = (n: { x: number; y: number }, i: number) => wobble(n.x, n.y, 30, i + 2)

const still = typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

/* A scroll that opened this view keeps coasting for a second. That tail is dropped, so the list lands still on the chapter you were in. */
let eating = props.swallow
let ateAt = 0
function onWheel(e: WheelEvent) {
  if (!eating) return
  if (e.timeStamp - ateAt > 180) {
    eating = false
    return
  }
  ateAt = e.timeStamp
  e.preventDefault()
}

function pick(i: number) {
  if (!canOpen(i) || going.value >= 0) return
  going.value = i
  window.setTimeout(() => emit('pick', i), still ? 0 : 180)
}
function onBack(e: MouseEvent) {
  if (going.value < 0 && !(e.target as Element).closest('.ch-card')) emit('close')
}

function onKey(e: KeyboardEvent) {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
  e.preventDefault()
  const on = rows.value.findIndex((r) => r.contains(document.activeElement))
  const from = on < 0 ? props.at : on
  const step = e.key === 'ArrowDown' ? 1 : -1
  let to = from + (on < 0 ? 0 : step)
  while (to >= 0 && to < CHAPTERS.length && !canOpen(to)) to += step
  const btn = rows.value[to]?.querySelector('button')
  btn?.focus({ preventScroll: true })
  btn?.scrollIntoView({ block: 'nearest', behavior: still ? 'auto' : 'smooth' })
}

onMounted(() => {
  ateAt = performance.now()
  const el = box.value
  const row = rows.value[props.at]
  if (el && row) el.scrollTop += row.getBoundingClientRect().top - el.getBoundingClientRect().top - (el.clientHeight - row.offsetHeight) / 2
  window.addEventListener('keydown', onKey)
  if (!props.swallow) nextTick(() => rows.value[props.at]?.querySelector('button')?.focus({ preventScroll: true }))
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <section class="chapters" :class="{ leaving: going >= 0 }" aria-label="Chapters" @click="onBack">
    <p class="ch-cap">
      <b>{{ CHAPTERS.length }} chapters</b><i />{{ total }} min<i /><template v-if="left">{{ left }} min left</template><template v-else>all done</template>
      <small>Planned from your goal</small>
    </p>

    <ol ref="box" class="ch-scroll" @wheel="onWheel">
      <li v-for="(c, i) in CHAPTERS" :key="c.t" ref="rows" class="ch" :class="[state(i), { going: i === going }]" :style="{ '--i': Math.abs(i - at) }">
        <button class="ch-card" :disabled="!canOpen(i)" :aria-current="i === at ? 'step' : undefined" :aria-label="`Chapter ${i + 1}: ${c.t}. ${c.mins} minutes. ${word(i)}.`" @click.stop="pick(i)">
          <span class="ch-n">
            <Icon v-if="state(i) === 'done'" name="check" bold :size="18" />
            <Icon v-else-if="state(i) === 'locked'" name="lock" :size="18" />
            <template v-else>{{ i + 1 }}</template>
          </span>

          <span class="ch-copy">
            <b>{{ c.t }}</b>
            <small>{{ c.d }}</small>
            <span class="ch-meta"><em>{{ word(i) }}</em><i />{{ c.mins }} min</span>
          </span>

          <span class="ch-thumb" aria-hidden="true">
            <span class="ch-board">
              <span v-if="i === 0" class="snap-words"><small>Today&rsquo;s focus</small><strong><mark>Where does a new key go?</mark></strong></span>

              <svg v-if="SCENES[i]!.tree" class="tree snap" :viewBox="`0 0 640 ${SCENES[i]!.h}`">
                <path v-for="e in EDGES" :key="e.key" class="ink" :class="{ lit: SCENES[i]!.placed && PATH_TO_NEW.includes(e.key) }" :d="edgePath(e.from, e.to)" />
                <g v-for="(n, k) in NODES" :key="n.id">
                  <path class="ink node" :class="{ lit: SCENES[i]!.placed && PATH_TO_NEW.includes(n.id) }" :d="ink(n, k)" />
                  <text :x="n.x" :y="n.y + 9">{{ n.label }}</text>
                </g>
                <template v-if="SCENES[i]!.ask">
                  <g class="key"><path class="ghostline" :d="wobble(566, 56, 30, 11)" /><text x="566" y="65">7</text><text class="note" x="566" y="112">new key</text></g>
                  <g v-for="s in SLOTS" :key="s.id" class="snap-slot">
                    <path class="ghostline" :d="edgePath(s.parent, s.id, s)" /><circle :cx="s.x" :cy="s.y" r="26" /><text :x="s.x" :y="s.y + 7">?</text>
                  </g>
                </template>
                <g v-if="SCENES[i]!.placed" class="proven">
                  <path class="ink lit" :d="edgePath(NEW_EDGE.from, NEW_EDGE.to)" /><path class="ink node lit" :d="ink(NEW_NODE, 8)" />
                  <text :x="NEW_NODE.x" :y="NEW_NODE.y + 9">7</text>
                </g>
              </svg>
              <span v-if="SCENES[i]!.rule" class="snap-rule">Smaller goes <mark>left</mark>. Bigger goes <mark>right</mark>.</span>

              <span v-if="i === 4" class="snap-rungs">
                <span v-for="r in LADDER" :key="r.against" class="rung" :class="{ done: reached > 4 }"><span>7 vs {{ r.against }}</span><i>&rarr;</i><b v-if="reached > 4">{{ r.answer }}</b><b v-else class="blank">______</b></span>
              </span>

              <span v-if="i === 6" class="snap-words"><small>In your own words</small><strong>Say the rule back in one line.</strong><i class="snap-line" /></span>
            </span>
            <span v-if="canOpen(i)" class="ch-go">{{ go(i) }} <Icon name="arrow" :size="14" /></span>
          </span>
        </button>
      </li>
    </ol>

    <p class="ch-hint glass" aria-hidden="true">Pick a chapter to step in <kbd>Esc</kbd> to go back</p>
  </section>
</template>
