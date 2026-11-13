/**
 * The numbers behind the tilt and the foil, as pure functions so they can be tested. Every constant here is read off
 * the team's own card-pack demo (NOTICE.md); keep them as they are unless the feel is re-tuned on purpose.
 */
import { clamp } from './spring'
import type { Proof } from '@/base/journey'

/** how far a lifted card turns under the pointer, in degrees, at the card's edge */
export const HOVER_RX = 36
export const HOVER_RY = 40
/** how far it comes towards you when lifted, px, and how far it rises */
export const LIFT_Z = 110
export const LIFT_Y = -16
/** the tilt that takes the foil from the middle to its edge */
export const FOIL_SPAN = 24
/** after a card lands the foil waits, then eases in, so it never repaints a card in flight */
export const FOIL_WAIT = 0.2
export const FOIL_RAMP = 0.5
/** a card held with a finger stays up this long after the finger goes */
export const LINGER = 1.1
/** the drift a resting card has, and how long before it stops on its own (ui-craft: nothing moves by itself past 5 s) */
export const DRIFT_FOR = 4

/** where the pointer is on the card, 0..1 each way, to the tilt it asks for */
export function hoverTilt(hx: number, hy: number) {
  return { rx: (0.5 - hy) * HOVER_RX, ry: (hx - 0.5) * HOVER_RY }
}

/** a card moving through air leans with its speed (px/s): it tips back as it rises and turns into a sideways move */
export function lean(vx: number, vy: number) {
  return { rx: -clamp(vy * 0.006, -8, 8), ry: clamp(vx * 0.008, -12, 12) }
}

/** the tilt as drawn to where the light sits on the foil: --px and --py in 0..100, --hyp 0..1, scaled by how far in the foil is */
export function foilAt(rx: number, ry: number, a = 1) {
  const nx = clamp(ry / FOIL_SPAN, -1, 1) * a
  const ny = clamp(rx / FOIL_SPAN, -1, 1) * a
  return { px: 50 + nx * 50, py: 50 - ny * 50, hyp: Math.min(1, Math.hypot(nx, ny)) }
}

/** how far in the foil is, `since` seconds after landing */
export function foilIn(since: number) {
  return clamp((since - FOIL_WAIT) / FOIL_RAMP, 0, 1)
}

/** the drift of a resting card at time w, fading to nothing by DRIFT_FOR seconds after it landed */
export function drift(w: number, since: number) {
  const k = clamp(1 - since / DRIFT_FOR, 0, 1) ** 2
  return { y: Math.sin(w * 1.2) * 5 * k, rx: Math.cos(w * 0.9) * 4 * k, ry: Math.sin(w) * 8 * k }
}

export type Foil = 'full' | 'art' | 'none'
/**
 * A card's foil says how far it has been proven, the way its colour already does: a proven card is foil all over, one
 * being practised shimmers on its picture only, and one only claimed or not started catches the light but has no foil.
 */
export const FOIL: Record<Proof, Foil> = { proven: 'full', practising: 'art', fading: 'art', claimed: 'none', new: 'none' }
