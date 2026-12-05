/**
 * Funda's face and body, applied over the upstream catalogue before the engine loads.
 * Import this first. Timing, curves, blinks and gaze drift stay upstream's:
 * only the resting face and the body shape change.
 */
import { EXPRESSIONS } from '@/bot/expressions'
import { SHAPES, SHAPE_BY_ID, type BotShape } from '@/bot/skins'
import { STATES, type EyeCfg, type StateId } from '@/bot/states'
import { PITCH } from '@/ui/gaze'
import { HEAD_LO } from './head'

/** States the product lead cut. The engine keeps them; Funda never plays them. */
/* egg: retired for the hexagon cell (lead, 5 Dec: "that egg thing, i don't like it") */
export const CUT = new Set<StateId>(['play', 'burst', 'comet', 'orbit', 'egg'])

const shape = { id: 'funda-head', radii: HEAD_LO } as unknown as BotShape
SHAPES.push(shape)
SHAPE_BY_ID.set('funda-head', shape)

const pair = (w: number, h: number): [EyeCfg, EyeCfg] => [
  { w, h, open: 1 },
  { w, h, open: 1 }
]

const REST = { gaze: { yaw: 0, pitch: PITCH, roll: 0 }, split: 20, eyes: pair(0.3, 0.44) }

const pose = (id: StateId) => STATES.find((def) => def.id === id)!

pose('idle').pose = ((up) => (t: number) => ({ ...up(t), ...REST }))(pose('idle').pose)

// Wide trims eye height: upstream drew those eyes to fill a ball, here they sit on a face plate.
pose('wide').pose = ((up) => (t: number) => ({ ...up(t), eyes: pair(0.356, 0.58) }))(pose('wide').pose)

const neutral = EXPRESSIONS.find((e) => e.id === 'neutre')!
neutral.gaze = { ...REST.gaze }
neutral.split = REST.split
neutral.eyes = REST.eyes
