<script setup lang="ts">
/** Toast stack, from Bencho (MIT, bencho.dev/licence), ported from React to Vue. framer-motion is replaced by the same spring written out; lucide by mx-icons. */
import { computed, onBeforeUnmount, onMounted, ref, watch, nextTick } from 'vue'
import Icon from './Icon.vue'
import { stillness } from './spring'

/* ══ Toast stack ══════════════════════════════════════════
   Three toasts, always: the newest in front, the two before it
   tucked behind with a sliver of each showing above it, a step
   smaller each and a barely-there grey (the reference's tones). Point at the stack and it
   fans out into a list; move away and it gathers back up.

   ── ONE SPRING, THREE PLACES ────────────────────────────
   A toast's place is worked out from how far back it is and
   whether the stack is open, and Framer springs it there. Opening,
   closing, a toast leaving and the next arriving are all the same
   move — every toast heading for its new place on the same spring,
   a touch under critical so it settles with a hint of give.

   ── HOVER IS THE WHOLE FRAME ────────────────────────────
   The stack opens about its middle, so the front toast moves when
   it opens. Hovering the toasts themselves would let the list slide
   out from under the pointer and close again; the frame is the
   list's own size, so hovering it is hovering the list. Pointer
   over/out with a containment test rather than enter/leave, so the
   wall's demonstration — which dispatches its own pointer events,
   and leaves with no relatedTarget — opens and closes it too (the
   tilt card's note has the long version).

   ── IT NEVER RUNS OUT ───────────────────────────────────
   Dismiss one and it slides away; a new one rises in at the front
   from the pool, so there are always three. Retry on the failed
   payment turns that toast into the payment going through, in
   place. */

type Kind = 'success' | 'info' | 'error' | 'warning'
export interface ToastItem { kind: Kind; title: string; body: string; action?: string; href?: string; then?: Omit<ToastItem, 'then'> }
type Toast = ToastItem & { id: number }

const ICON: Record<Kind, string> = { success: 'check', info: 'spark', error: 'close', warning: 'flag' }

const props = withDefaults(defineProps<{ pool: ToastItem[]; width?: number; peek?: number; gap?: number; corner?: number }>(), { width: 380, peek: 14, gap: 10, corner: 20 })

const H = 64
const SHOWN = 3
/* a touch under critical: it settles with a hint of give, no wobble */
const STIFF = 380
const DAMP = 34

/* front first; ids count up so a returning toast is a new element */
let next = SHOWN
const stack = ref<Toast[]>(props.pool.slice(0, SHOWN).map((t, i) => ({ ...t, id: i })))
const leaving = ref<number | null>(null)
const open = ref(false)
const root = ref<HTMLElement | null>(null)

/* the frame is the open list's size; both states sit in its middle */
const listH = computed(() => SHOWN * H + (SHOWN - 1) * props.gap)
const stackH = computed(() => H + (SHOWN - 1) * props.peek)

function place(k: number) {
  if (open.value) {
    /* the list: front at the bottom, the rest above it */
    return { y: (SHOWN - 1 - k) * (H + props.gap), scale: 1 }
  }
  /* the stack: front at the bottom, each one behind a peek higher
     and a step smaller, hanging from its top edge */
  const top = (listH.value - stackH.value) / 2
  const d = Math.min(k, SHOWN - 1)
  return { y: top + (SHOWN - 1 - d) * props.peek, scale: 1 - d * 0.05 }
}

/* One spring per toast, stepped together. Physical units, the ones framer's spring takes. */
const still = stillness()
const bodies = new Map<number, { el: HTMLElement; y: number; vy: number; s: number; vs: number }>()
let raf = 0
let prev = 0
function paint(b: { el: HTMLElement; y: number; s: number }) {
  b.el.style.transform = `translateY(${b.y.toFixed(2)}px) scale(${b.s.toFixed(4)})`
}
function frame(t: number) {
  const dt = Math.min(prev ? (t - prev) / 1000 : 1 / 60, 1 / 30)
  prev = t
  let moving = false
  stack.value.forEach((toast, k) => {
    const b = bodies.get(toast.id)
    if (!b) return
    const p = place(k)
    for (let i = 0; i < 4; i++) {
      const h = dt / 4
      b.vy += (STIFF * (p.y - b.y) - DAMP * b.vy) * h
      b.y += b.vy * h
      b.vs += (STIFF * (p.scale - b.s) - DAMP * b.vs) * h
      b.s += b.vs * h
    }
    if (Math.abs(p.y - b.y) > 0.05 || Math.abs(b.vy) > 0.05 || Math.abs(p.scale - b.s) > 0.0005) moving = true
    else { b.y = p.y; b.s = p.scale; b.vy = 0; b.vs = 0 }
    paint(b)
  })
  raf = moving ? requestAnimationFrame(frame) : 0
  if (!moving) prev = 0
}
function kick() {
  if (still) {
    stack.value.forEach((toast, k) => {
      const b = bodies.get(toast.id)
      if (b) { const p = place(k); b.y = p.y; b.s = p.scale; paint(b) }
    })
    return
  }
  if (!raf) raf = requestAnimationFrame(frame)
}
/* a new one rises in from below the front */
function bind(id: number, el: unknown) {
  const node = el as HTMLElement | null
  if (!node) { bodies.delete(id); return }
  if (bodies.has(id)) return
  const y = place(0).y + 24
  const b = { el: node, y, vy: 0, s: 1, vs: 0 }
  bodies.set(id, b)
  paint(b)
  void node.offsetWidth
  node.dataset.in = ''
}
watch([open, stack], () => nextTick(kick), { deep: true })
onMounted(kick)
onBeforeUnmount(() => cancelAnimationFrame(raf))

function dismiss(id: number) {
  if (leaving.value !== null) return
  leaving.value = id
  window.setTimeout(() => {
    const rest = stack.value.filter((t) => t.id !== id)
    const n = next++
    stack.value = [{ ...props.pool[n % props.pool.length]!, id: n }, ...rest]
    leaving.value = null
  }, 220)
}
function act(t: Toast) {
  if (t.href) location.hash = t.href
  else if (t.then) stack.value = stack.value.map((x) => (x.id === t.id ? { ...t.then!, id: t.id } : x))
}
function out(e: PointerEvent) {
  const to = e.relatedTarget as Node | null
  if (!to || !root.value?.contains(to)) open.value = false
}
function blur(e: FocusEvent) {
  if (!root.value?.contains(e.relatedTarget as Node | null)) open.value = false
}
</script>

<template>
  <div ref="root" class="tst" role="region" aria-label="Notes from your professor" :data-open="open || undefined" :style="{ width: `${width}px`, height: `${listH}px`, '--tst-r': `${corner}px` }" @pointerover="open = true" @pointerout="out" @focusin="open = true" @focusout="blur">
    <div v-for="(t, k) in stack" :key="t.id" :ref="(el) => bind(t.id, el)" class="tst-toast" :data-kind="t.kind" :data-front="k === 0 || undefined" :data-out="leaving === t.id || undefined" :style="{ height: `${H}px`, zIndex: SHOWN - k }" :aria-hidden="!open && k !== 0 ? true : undefined">
      <span class="tst-icon"><Icon :name="ICON[t.kind]" :size="18" bold /></span>
      <span class="tst-text"><b>{{ t.title }}</b><span>{{ t.body }}</span></span>
      <button v-if="t.action" type="button" class="tst-act" :tabindex="open || k === 0 ? 0 : -1" @click="act(t)">{{ t.action }}</button>
      <button type="button" class="tst-x" :aria-label="`Dismiss ${t.title}`" :tabindex="open || k === 0 ? 0 : -1" @click="dismiss(t.id)"><Icon name="close" :size="16" /></button>
    </div>
  </div>
</template>
