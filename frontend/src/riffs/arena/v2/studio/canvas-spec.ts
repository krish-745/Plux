/**
 * Studio Canvas (M12, fix this screen; PRD 03g §2/§3): the screen is a spec our own components draw, never
 * model-written HTML (BT-12). Five planted flaws, each measured by code on the changed spec (STU-01, STU-02):
 *
 *   1 contrast   the body ink on white reads at 4.5:1 or more (WCAG 1.4.3)
 *   2 target     the main button is at least 24 px tall (WCAG 2.5.8)
 *   3 grid       the space between blocks sits on the 8 px grid
 *   4 primary    one primary action: the second one is a link
 *   5 error      the email field says what went wrong when it does
 *
 * The screen is the student's own: a sign-up for the thing their goal's next test needs.
 */
import { ratio } from '@/scenes/components'
import { GRID, INKS } from '@/mvp/studio'
import type { StudioCheck } from '@/base/arena'
import type { GoalId } from '../data'

export { GRID, INKS }
export const BG = '#ffffff'

export interface Spec { bodyInk: string; buttonH: number; gap: number; secondary: 'primary' | 'link'; error: boolean }
export const PLANTED: Spec = { bodyInk: '#a3a3a3', buttonH: 20, gap: 13, secondary: 'primary', error: false }

/** The checks in pin order; each names the layer it lives on, so its pin sits there on the artboard. */
export const CHECKS = [
  { id: 'contrast', layer: 'body', label: 'Body text reads at 4.5 : 1' },
  { id: 'target', layer: 'cta', label: 'The button is 24 px tall or more' },
  { id: 'grid', layer: 'frame', label: `Spacing sits on the ${GRID} px grid` },
  { id: 'primary', layer: 'second', label: 'One primary action' },
  { id: 'error', layer: 'email', label: 'The email field has an error state' },
] as const
export type CheckId = (typeof CHECKS)[number]['id']

export const contrastOf = (ink: string) => Math.round(ratio(ink, BG) * 100) / 100

export function measure(s: Spec, tried: ReadonlySet<CheckId> = new Set(CHECKS.map((c) => c.id))): StudioCheck[] {
  const r = contrastOf(s.bodyInk)
  const pass: Record<CheckId, boolean> = {
    contrast: r >= 4.5,
    target: s.buttonH >= 24,
    grid: s.gap % GRID === 0,
    primary: s.secondary === 'link',
    error: s.error,
  }
  const note: Record<CheckId, string> = {
    contrast: `${r} : 1`,
    target: `${s.buttonH} px`,
    grid: `${s.gap} px`,
    primary: s.secondary === 'link' ? 'Learn more is a link' : 'Two buttons look equally important',
    error: s.error ? 'Says what to fix' : 'A wrong email fails silently',
  }
  return CHECKS.map((c) => ({ id: c.id, label: c.label, pass: pass[c.id], note: note[c.id], tried: tried.has(c.id) || pass[c.id] }))
}

/** The screen's words, per goal: a sign-up for the thing the student's next test needs. */
export const COPY: Record<GoalId, { app: string; title: string; body: string; cta: string; error: string; why: string }> = {
  backend: {
    app: 'OA night',
    title: 'Join OA night',
    body: 'A timed mock every Friday at 9, marked by the morning. Your prep group already signed up.',
    cta: 'Save my seat',
    error: 'Use your college email, the one that ends in .ac.in',
    why: 'your OA is 12 days out, and this is the sign-up your prep group sends round',
  },
  quant: {
    app: 'Sprint league',
    title: 'Join the sprint league',
    body: 'Eighty sums in eight minutes, every Friday. Your best run is the ghost you race.',
    cta: 'Join the league',
    error: 'Use your college email, the one that ends in .ac.in',
    why: 'the Quant test is in January, and this is the league your batch races in',
  },
  founder: {
    app: 'Pitch night',
    title: 'Book a pitch slot',
    body: 'Five minutes in front of two angels, then their questions. Slots go on Monday.',
    cta: 'Book my slot',
    error: 'Use your college email, the one that ends in .ac.in',
    why: 'the incubation interview is in February, and this is how you get in front of the panel',
  },
}

/** The one next step: the first thing still off, said as what to do. */
export function nextStep(checks: StudioCheck[]) {
  const miss = checks.find((c) => !c.pass)
  if (!miss) return 'Every fix measures right. Next, the heuristic critique: name what’s wrong on a screen without the controls.'
  const say: Record<string, string> = {
    contrast: 'Darken the body text until it reads at 4.5 : 1; #595959 is the lightest grey that passes on white.',
    target: 'Make the button at least 24 px tall; 44 px is the comfortable size for a thumb.',
    grid: 'Put the space between blocks on the 8 px grid: 16 or 24.',
    primary: 'Keep one primary action. Make Learn more a link so Save my seat is the obvious next step.',
    error: 'Give the email field an error message that says how to fix it.',
  }
  return say[miss.id] ?? miss.label
}
