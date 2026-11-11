/** The colour scheme. DialKit picks the preset; a student can change only the accent, on the You page. Everything colour goes through `paint` below. */
import { computed, ref, shallowRef, watch, watchEffect } from 'vue'
import { TONES } from '@/funda/ink'
import type { MoodId } from './moods'
import { BUTTON_STYLES, PALETTES, rgbOf } from './palettes'

export const paletteId = ref(PALETTES[0]!.id)
export const buttonStyle = ref(BUTTON_STYLES[0]!)
const palette = computed(() => PALETTES.find((p) => p.id === paletteId.value) ?? PALETTES[0]!)
export const skyTones = computed(() => palette.value.sky as string[])

/** The first swatch follows the palette. The others are the student's own pick. */
const OWN = 'cornflower'
export const COLOURS = computed(() => [
  { id: OWN, label: 'Same as the theme', dot: palette.value.accent, ink: palette.value.accentInk },
  { id: 'lavender', label: 'Lavender', dot: '#c8b3d3', ink: '#241c2b' },
  { id: 'butter', label: 'Butter', dot: '#f9f2ae', ink: '#33290a' },
  { id: 'pistachio', label: 'Pistachio', dot: '#bed599', ink: '#254b3a' },
  { id: 'marigold', label: 'Marigold', dot: '#c9742a', ink: '#fff6ec' }
])

function load() {
  try {
    return localStorage.getItem('funda-accent') ?? 'cornflower'
  } catch {
    return 'cornflower'
  }
}

export const accentId = ref(load())

export function setAccent(id: string) {
  accentId.value = id
  try {
    localStorage.setItem('funda-accent', id)
  } catch {
    /* The choice still holds for this visit. */
  }
}

/** Lets any screen ask the one mascot in the top bar to react or look at something. */
export const cue = shallowRef<{ beat?: string; look?: Element | null; mood?: MoodId; rest?: MoodId | null; n: number }>({ n: 0 })
export function tell(beat?: string, look?: Element | null) {
  cue.value = { beat, look, n: cue.value.n + 1 }
}
/** A passing reaction from the one mascot, named by the moment it answers. */
export function feel(mood: MoodId, look?: Element | null) {
  cue.value = { mood, look, n: cue.value.n + 1 }
}
/** Opens the one prompt at the bottom of the page, from anywhere. */
export const asked = shallowRef<{ draft?: string; talk?: boolean; n: number }>({ n: 0 })
export function askProfessor(o: { draft?: string; talk?: boolean } = {}) {
  asked.value = { ...o, n: asked.value.n + 1 }
}
/** The mood the mascot goes back to while this screen is up. */
export function rest(mood: MoodId | null) {
  cue.value = { rest: mood, n: cue.value.n + 1 }
}

TONES.Moon!.face = '#1e1e1e'

/* Picking a new palette hands the accent back to it. */
watch(paletteId, () => setAccent(OWN))

/** The one place that writes colour tokens. */
watchEffect(() => {
  const p = palette.value
  const c = COLOURS.value.find((x) => x.id === accentId.value) ?? COLOURS.value[0]!
  const root = document.documentElement
  const d = root.style
  const set = (name: string, v: string) => d.setProperty(name, v)
  const triple = (hex: string) => rgbOf(hex).join(' ')
  p.sky.forEach((v, i) => set(`--sky-${i}`, v))
  set('--veil-rgb', triple(p.sky[0]))
  set('--ground', p.ground)
  set('--ground-rgb', triple(p.ground))
  set('--row', p.row)
  set('--row-up', p.rowUp)
  set('--paper', p.paper)
  set('--paper-rgb', triple(p.paper))
  set('--paper-c', rgbOf(p.paper).join(', '))
  set('--good', p.good)
  set('--note', p.note)
  set('--warm', p.warm)
  for (const [slot, [fill, ink]] of Object.entries(p.cards)) {
    set(`--c-${slot}`, fill)
    set(`--c-${slot}-ink`, ink)
  }
  set('--accent', c.dot)
  set('--accent-ink', c.ink)
  root.dataset.btn = buttonStyle.value
})
