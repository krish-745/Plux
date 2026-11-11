<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { defaultCycle } from '@/bot/cycles'
import { BotEngine } from '@/bot/engine'
import { EXPRESSION_BY_ID } from '@/bot/expressions'
import { RAYON } from '@/bot/repere'
import { SHAPE_BY_ID } from '@/bot/skins'
import { clamp, easings } from '@/bot/math'
import { STATE_BY_ID, type StateId } from '@/bot/states'
import { lookTarget, TURN_TIME, YAW_MAX } from '@/ui/gaze'
import { TONES, paint } from './ink'
import { CUT } from './register'

const props = withDefaults(
  defineProps<{
    state: StateId
    size?: number
    expression?: string
    tone?: string
    frozenAt?: number
    playing?: boolean
    follow?: boolean
  }>(),
  { size: 320, expression: 'neutre', tone: 'Ink', frozenAt: undefined, playing: false, follow: false }
)
const emit = defineEmits<{ 'update:state': [StateId] }>()

const shape = SHAPE_BY_ID.get('funda-head')!.radii
const expr = computed(() => EXPRESSION_BY_ID.get(props.expression) ?? null)
const engine = new BotEngine(RAYON, props.state, shape, expr.value)

const canvas = ref<HTMLCanvasElement | null>(null)
const dpr = Math.min(window.devicePixelRatio || 1, 2)
const px = computed(() => Math.round(props.size * dpr))

let clock = 0
let last = 0
let raf = 0

const blocks = defaultCycle().blocks.filter((b) => !CUT.has(b.state))
let block = 0
let nextAt = Infinity

function draw(t: number) {
  const ctx = canvas.value?.getContext('2d')
  if (!ctx) return
  paint(ctx, engine.sample(t), px.value, TONES[props.tone]!)
}

let pointer: { x: number; y: number } | null = null
/** A place the guide has been told to look at, which wins over the cursor until it expires. */
let glance: { x: number; y: number; until: number } | null = null
let aiming = false
let turnSince = 0

function release() {
  if (!aiming) return
  engine.setLook(null, clock, TURN_TIME)
  aiming = false
}

/** Upstream's follow, facing the viewer: no quarter turn towards its settings panel, no spin. */
function aim() {
  if (!STATE_BY_ID.get(engine.state)?.baseFace) {
    release()
    return
  }
  const box = canvas.value?.getBoundingClientRect()
  if (!box || box.width === 0 || box.height === 0) return
  if (!aiming) turnSince = clock
  if (glance && clock > glance.until) glance = null
  const at = glance ?? pointer
  const nx = at ? clamp((at.x - (box.left + box.width / 2)) / Math.max(1, innerWidth / 2), -1, 1) : 0
  const ny = at ? clamp((at.y - (box.top + box.height / 2)) / Math.max(1, innerHeight / 2), -1, 1) : 0
  const look = lookTarget({
    nx,
    ny,
    tour: easings.easeOutQuint(clamp((clock - turnSince) / TURN_TIME)),
    pointer: at !== null
  })
  engine.setLook({ ...look, yaw: nx * YAW_MAX, spin: 0 }, clock)
  aiming = true
}

function onMove(e: PointerEvent) {
  if (e.pointerType !== 'touch') pointer = { x: e.clientX, y: e.clientY }
}

function onLeave() {
  pointer = null
}

function tick(ms: number) {
  raf = requestAnimationFrame(tick)
  clock += last ? Math.min((ms - last) / 1000, 0.064) : 0
  last = ms
  if (props.playing && clock >= nextAt) {
    block = (block + 1) % blocks.length
    const b = blocks[block]!
    engine.setState(b.state, clock)
    emit('update:state', b.state)
    nextAt = clock + b.duration
  }
  if (props.follow) aim()
  else release()
  draw(clock)
}

watch(
  () => props.state,
  (id) => {
    if (engine.state !== id) {
      engine.setState(id, clock)
      if (props.frozenAt !== undefined) draw(props.frozenAt)
    }
  }
)
watch(
  () => props.playing,
  (on) => {
    if (!on) {
      nextAt = Infinity
      return
    }
    block = 0
    const b = blocks[0]!
    engine.setState(b.state, clock)
    emit('update:state', b.state)
    nextAt = clock + b.duration
  }
)
watch(expr, (e) => {
  engine.setExpression(e, clock)
  if (props.frozenAt !== undefined) draw(props.frozenAt)
})
watch([() => props.tone, px], () => {
  if (props.frozenAt !== undefined) draw(props.frozenAt)
}, { flush: 'post' })

defineExpose({
  /** Look at a point on the page for a moment, through the same path as following the cursor. */
  lookAt(x: number, y: number, seconds = 1.1) {
    glance = { x, y, until: clock + seconds }
  }
})

onMounted(() => {
  window.addEventListener('pointermove', onMove)
  document.addEventListener('pointerleave', onLeave)
  if (props.frozenAt !== undefined) draw(props.frozenAt)
  else raf = requestAnimationFrame(tick)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  window.removeEventListener('pointermove', onMove)
  document.removeEventListener('pointerleave', onLeave)
})
</script>

<template>
  <canvas
    ref="canvas"
    :width="px"
    :height="px"
    :style="{ width: `${props.size}px`, height: `${props.size}px` }"
    role="img"
    aria-label="Funda avatar"
  />
</template>
