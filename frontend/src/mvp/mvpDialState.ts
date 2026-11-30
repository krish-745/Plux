import { proxy } from 'valtio/vanilla'
import type { SurfaceLook } from '@/agent/Surface'
import type { OrbLook } from '@/agent/VoiceRoom'

const SURFACE_LOOKS: SurfaceLook[] = ['frame', 'card', 'push']
const ORB_LOOKS: OrbLook[] = ['face', 'glow', 'ring']
export type PromptLook = 'subtle-rise' | 'orange-beam' | 'halo-sweep'
export const PROMPT_LOOKS: PromptLook[] = ['subtle-rise', 'orange-beam', 'halo-sweep']

function pickFromSearch<T extends string>(param: string, list: readonly T[], fallback: T): T {
  if (typeof location === 'undefined') return fallback
  const n = Number(new URLSearchParams(location.search).get(param))
  return list[n - 1] ?? fallback
}

/** Shared live product dials store, read by Agent, Voice and Lustre components and written by DialKit or proto pickers. */
export const mvpDials = proxy({
  surfaceLook: pickFromSearch('av', SURFACE_LOOKS, 'frame'),
  orbLook: pickFromSearch('ov', ORB_LOOKS, 'face'),
  promptLook: pickFromSearch('pv', PROMPT_LOOKS, 'subtle-rise'),
  talkOrbSize: 176,
  arenaOrbSize: 96,
  beamStrength: 1
})
