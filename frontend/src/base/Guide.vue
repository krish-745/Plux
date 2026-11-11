<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import FundaAvatar from '@/funda/FundaAvatar.vue'
import ASCIIWake from './ASCIIWake.vue'
import { MOODS, type Mood, type MoodId } from './moods'

export type { Beat } from './moods'
type AnyBeat = 'hop' | 'nod' | 'shake' | 'tilt' | 'perk' | 'cheer' | 'surprise'

const props = withDefaults(defineProps<{ size?: number; mood?: MoodId; tone?: string; idle?: boolean; wakeGlyph?: number }>(), {
  size: 88,
  mood: 'rest',
  tone: 'Paper',
  idle: true
})

const body = ref<HTMLElement | null>(null)
const inner = ref<HTMLElement | null>(null)
const face = ref<InstanceType<typeof FundaAvatar> | null>(null)
const beat = ref('')
/** What it is doing for now, what it goes back to. */
const passing = ref<MoodId | null>(null)
const resting = ref<MoodId | null>(null)
const now = computed<Mood>(() => MOODS[passing.value ?? resting.value ?? props.mood])
let clear = 0
let moodOff = 0
let beats = 0

function play(kind: string) {
  const el = body.value
  if (!el) return
  beat.value = ''
  void el.offsetWidth
  beat.value = kind
  clearTimeout(clear)
  clear = window.setTimeout(() => (beat.value = ''), 760)
}

function react(kind: AnyBeat) {
  if (kind === 'cheer') return feel('right')
  if (kind === 'surprise') return feel('surprised')
  play(kind)
}

/** A passing reaction: the face and its beat, then back to the resting mood. */
function feel(id: MoodId, hold?: number) {
  const m: Mood = MOODS[id]
  passing.value = id
  if (m.beat) play(m.beat)
  clearTimeout(moodOff)
  moodOff = window.setTimeout(() => (passing.value = null), hold ?? m.hold ?? 1600)
}

/** Changes the mood it returns to. Null hands it back to the prop. */
function settle(id: MoodId | null) {
  resting.value = id
  passing.value = null
  clearTimeout(moodOff)
}

function lookAt(target: Element | { x: number; y: number } | null | undefined, seconds?: number) {
  if (!target) return
  if ('getBoundingClientRect' in target) {
    const b = target.getBoundingClientRect()
    face.value?.lookAt(b.left + b.width / 2, b.top + b.height / 2, seconds)
  } else face.value?.lookAt(target.x, target.y, seconds)
}

/** One small lift per spoken word. */
function bob() {
  const amount = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--bob')) || 0
  if (!amount || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  inner.value?.animate(
    [{ transform: 'none' }, { transform: `translateY(${-1.6 * amount}px) scale(${1 - 0.008 * amount}, ${1 + 0.022 * amount})` }, { transform: 'none' }],
    { duration: 190, easing: 'cubic-bezier(.22,1,.36,1)' }
  )
}

function idleBeat() {
  beats = window.setTimeout(() => {
    const on = getComputedStyle(document.documentElement).getPropertyValue('--idle-beats').trim() !== '0'
    if (on && props.idle && !beat.value && now.value.state === 'idle') play(Math.random() < 0.5 ? 'tilt' : 'perk')
    idleBeat()
  }, 6500 + Math.random() * 5000)
}

/* Under the hand it turns into a halftone of itself, live, and the hand drags 0s and 1s through it. */
const waking = ref(false)
const wakeSize = ref(8)
const wakeZoom = ref(1)
const wakeFeel = ref({ lag: 50, follow: 0.8, reach: 92, trail: 1.4, in: 100, out: 100 })
const wake = ref<InstanceType<typeof ASCIIWake> | null>(null)
const picture = () => inner.value?.querySelector<HTMLCanvasElement>(':scope > canvas')
function handIn(e: PointerEvent) {
  if (e.pointerType === 'touch' || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const read = (name: string, fallback: number) => {
    const v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name))
    return Number.isNaN(v) ? fallback : v
  }
  wakeFeel.value = { lag: read('--wake-lag', 50), follow: read('--wake-follow', 0.8), reach: read('--wake-reach', 92), trail: read('--wake-trail', 1.4), in: read('--wake-in', 100), out: read('--wake-out', 100) }
  const seen = body.value?.getBoundingClientRect().width ?? props.size
  const k = seen / props.size
  wakeZoom.value = k
  wakeSize.value = props.wakeGlyph ?? Math.min(11, Math.max(6, seen / 14)) / k
  waking.value = true
}
/* It starts going back the moment the hand leaves: the dots shrink away as the professor fades up. */
function handOut() {
  wake.value?.release()
  waking.value = false
}

onMounted(idleBeat)
onBeforeUnmount(() => {
  clearTimeout(clear)
  clearTimeout(moodOff)
  clearTimeout(beats)
})

defineExpose({ react, feel, settle, lookAt, bob })
</script>

<template>
  <span ref="body" class="gd" :class="[beat && `gd-${beat}`, { 'gd-waking': waking }]" :data-beat="beat" :data-mood="passing ?? resting ?? mood" :style="{ width: `${size}px`, height: `${size}px` }" @pointerenter="play('tilt'); handIn($event)" @pointerleave="handOut">
    <span ref="inner" class="gd-in"><FundaAvatar ref="face" :state="now.state" :expression="now.expression ?? 'neutre'" :size="size" :tone="tone" follow /><Transition name="gd-asc"><ASCIIWake v-if="waking" ref="wake" class="gd-asc" glyphs="Binary" :width="size" :height="size" :size="wakeSize" :zoom="wakeZoom" :reach="wakeFeel.reach" :trail="wakeFeel.trail" :lag="wakeFeel.lag" :follow="wakeFeel.follow" :fade-in="wakeFeel.in" :fade-out="wakeFeel.out" :source="picture" /></Transition></span>
  </span>
</template>
