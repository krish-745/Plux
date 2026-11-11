<script setup lang="ts">
/** Tilt card, from Bencho (MIT, bencho.dev/licence), ported from React to Vue. The picture is a slot: Bencho's own images do not travel. */
import { computed, ref } from 'vue'
import { clamp, mix, stillness, useSpring } from './spring'

/* ══ Tilt ═════════════════════════════════════════════════
   A picture card that gives under the pointer.

   IT SINKS, IT DOES NOT LIFT. Every tilt card on the internet
   rotates TOWARD the cursor: the corner you are nearest rises
   to meet you and the card reads as a slab of glass catching
   the light. This one does the opposite — the point you are
   over goes AWAY, and the far side comes up. The difference
   is one minus sign and it is the whole component: a surface
   that rises to your finger is being displayed to you, and a
   surface that gives under it is being touched.

   Which means the sign is not a detail to get right by
   fiddling. Cursor at the top → the top edge has to go back,
   which is a POSITIVE rotateX; cursor at the right → the
   right edge goes back, which is a positive rotateY. Hence
   `rx = -ny` and `ry = +nx`, the negation of the usual pair.

   THE ROTATION ALONE IS NOT ENOUGH. A rotation about the
   centre is symmetric — the near side down, the far side up
   by the same amount — and on its own it reads as a card
   pivoting, not as one being pressed. What makes it a press
   is that the darkest point tracks the pointer: a depression
   catches shadow at its deepest, and the rim opposite catches
   light. Those two gradients are doing at least as much of
   the work as the transform is, and neither would convince on
   its own.

   ONE PAIR OF NUMBERS IS THE STATE. Two springs hold where
   the pointer is, normalised to -1..1, and the rotation, both
   gradients and the shadow are all read off them. Nothing
   here has a transition of its own — see the note on Sound
   for why that matters, which is the same reason. */

/* Portrait, and the picture is cropped to it by
   scripts/butterfly.sh rather than being fitted at runtime —
   change one and change the other or the crop moves. */
const W = 260;
const H = 320;

/* ── how deep the room is ──────────────────────────────────
   The one number that decides whether this reads as a card
   turning or as a poster being sheared. Perspective is the
   distance from the viewer to the screen, so a small number
   is a face close to the glass: the near corner grows, the
   far corner shrinks, and ten degrees looks like thirty.

   800 against a 320px card is about two and a half card
   heights back — far enough that the foreshortening is a
   suggestion rather than a fisheye, close enough that the
   corners are visibly different sizes. It is not a knob
   because it is not a separate idea from the tilt: both
   answer "how 3D", and two sliders for one feeling is how a
   panel stops meaning anything. */
const DEPTH = 800;

/* how far the whole card retreats while it is being touched.
   Small on purpose — this is the difference between a card
   that tips and a card that is pushed, and at anything past
   about twenty it stops being a press and becomes a zoom. */
const SINK = 14;

const CORNER = 20;
const TILT = 10;
const SHADE = 60;


const props = withDefaults(defineProps<{
  /* the most either axis turns, in degrees */
  tilt?: number
  corner?: number
  /* how dark the dent gets, 0..100 */
  shade?: number
  width?: number
  height?: number
}>(), { tilt: TILT, corner: CORNER, shade: SHADE, width: W, height: H })

const skin = ref<HTMLElement | null>(null)
const pos = ref({ x: 0, y: 0 })
const on = ref(false)
const still = stillness()

/* ── the state, and there is only this ───────────────────
     Where the pointer is, as -1..1 on each axis, sprung. The
     spring is on the POSITION rather than on the rotation, so
     the gradients and the transform can never disagree about
     where the finger is — they are three readings of one
     number instead of three things being animated towards
     the same place.

     Sprung rather than tracked one-to-one because a card with
     no weight follows the cursor exactly and reads as a
     texture pinned to the mouse. The lag is what gives it
     mass, and the settle on the way out is the only reason
     leaving the card feels like anything at all. */
const sx = useSpring(() => (on.value ? pos.value.x : 0), () => 50, still)
const sy = useSpring(() => (on.value ? pos.value.y : 0), () => 50, still)
/* one more for how much of any of this applies, so the
     shadow and the sheen fade rather than cutting */
const lit = useSpring(() => (on.value ? 1 : 0), () => 50, still)

const max = computed(() => clamp(props.tilt, 0, 20))

/* the pointer in the card's own terms, as a PERCENTAGE —
     the wall and the overlay both draw this block at their
     own scale, and a gradient placed in pixels would land
     somewhere else in each of them */
const px = computed(() => ((sx.value + 1) / 2) * 100)
const py = computed(() => ((sy.value + 1) / 2) * 100)
const dark = computed(() => (clamp(props.shade, 0, 100) / 100) * 0.55 * lit.value)
const rim = computed(() => (clamp(props.shade, 0, 100) / 100) * 0.34 * lit.value)

function track(e: PointerEvent) {
  const el = skin.value
  if (!el) return
  /* measured from the FRAME, which never moves. Reading the
       card instead would be asking a rotating object where it
       is, and near the edges it has already turned away from
       the pointer that is asking. */
  const r = el.getBoundingClientRect()
  pos.value = { x: clamp(((e.clientX - r.left) / r.width) * 2 - 1, -1, 1), y: clamp(((e.clientY - r.top) / r.height) * 2 - 1, -1, 1) }
  on.value = true
}
/* ── `out` with a containment test, NOT `leave` ───────
         Which is what leave IS — the browser derives it from
         exactly this event by asking whether the thing you
         moved to is inside the thing you were on — so this is
         not a second mechanism, it is the same one written
         out. What it buys is the case React would not
         synthesise: the rehearsal drives a scripted pointer by
         dispatching `pointerout`, and its final beat walks off
         the card carrying `relatedTarget: null`. Measured, no
         `onPointerLeave` came of it, and every card on the
         wall finished its demo still sunk under a cursor that
         had gone.

         Null counts as outside, which is also the honest
         answer for a real pointer leaving the window. */
function out(e: PointerEvent) {
  const el = skin.value
  const to = e.relatedTarget as Node | null
  if (!el || !to || !el.contains(to)) on.value = false
}

const cardStyle = computed(() => ({
  borderRadius: `${clamp(props.corner, 0, 40)}px`,
  /* translateZ FIRST, so the retreat is measured in
             the room's axes rather than in the card's own —
             after a rotation, the card's z points somewhere
             off to the side and "back" stops meaning back. */
  transform: `translateZ(${-SINK * lit.value}px) rotateX(${-sy.value * max.value}deg) rotateY(${sx.value * max.value}deg)`,
  /* ── the shadow TIGHTENS ────────────────────────
             A thing pressed into a surface has less air under
             it, so the gap closes and the shadow draws in.
             Growing it on hover is the reflex — it is what a
             card that LIFTS would do — and it fights every
             other cue here. */
  boxShadow: `0 ${mix(20, 9, lit.value)}px ${mix(44, 24, lit.value)}px -8px rgba(15, 23, 42, ${mix(0.22, 0.15, lit.value)})`
}))
/* ── the dent, and the rim opposite it ───────────
            The shadow pools where the surface is deepest,
            which is under the pointer, and the light catches
            the far edge that has risen — so the two are
            placed at mirrored points and neither is centred
            on anything. This is the layer that makes the
            transform read as a press. */
const sheen = computed(() => ({
  backgroundImage: `radial-gradient(42% 34% at ${px.value}% ${py.value}%, rgba(9, 14, 28, ${dark.value}) 0%, rgba(9, 14, 28, 0) 100%), radial-gradient(52% 42% at ${100 - px.value}% ${100 - py.value}%, rgba(255, 255, 255, ${rim.value}) 0%, rgba(255, 255, 255, 0) 100%)`
}))
</script>

<template>
  <div ref="skin" class="tlt" :style="{ width: `${width}px`, height: `${height}px`, perspective: `${DEPTH}px` }" @pointermove="track" @pointerout="out" @pointercancel="on = false">
    <div class="tlt-card" :style="cardStyle"><slot /><span class="tlt-sheen" aria-hidden="true" :style="sheen" /></div>
  </div>
</template>
