/** The colour scheme. DialKit picks the preset; a student can change only the accent, on the You page. Everything colour goes through `paint` below. */
import { proxy, ref, subscribe } from 'valtio/vanilla'
import { TONES } from '@/funda/ink'
import type { MoodId } from './moods'
import { BUTTON_STYLES, PALETTES, rgbOf } from './palettes'

function load() {
  try {
    return localStorage.getItem('funda-accent') ?? 'cornflower'
  } catch {
    return 'cornflower'
  }
}

export interface Cue { beat?: string; look?: Element | null; mood?: MoodId; rest?: MoodId | null; n: number }
export interface Asked { draft?: string; talk?: boolean; n: number }

export const theme = proxy({
  paletteId: PALETTES[0]!.id as string,
  buttonStyle: BUTTON_STYLES[0]! as string,
  accentId: load(),
  /** Lets any screen ask the one mascot in the top bar to react or look at something. Wrapped in `ref` so elements stay unproxied. */
  cue: ref<Cue>({ n: 0 }),
  /** Opens the one prompt at the bottom of the page, from anywhere. */
  asked: ref<Asked>({ n: 0 })
})

const palette = () => PALETTES.find((p) => p.id === theme.paletteId) ?? PALETTES[0]!
export const skyTones = () => palette().sky as string[]

/** The first swatch follows the palette. The others are the student's own pick. */
const OWN = 'cornflower'
export const COLOURS = () => [
  { id: OWN, label: 'Same as the theme', dot: palette().accent, ink: palette().accentInk },
  { id: 'lavender', label: 'Lavender', dot: '#c8b3d3', ink: '#241c2b' },
  { id: 'butter', label: 'Butter', dot: '#f9f2ae', ink: '#33290a' },
  { id: 'pistachio', label: 'Pistachio', dot: '#bed599', ink: '#254b3a' },
  { id: 'marigold', label: 'Marigold', dot: '#c9742a', ink: '#fff6ec' }
]

export function setAccent(id: string) {
  theme.accentId = id
  try {
    localStorage.setItem('funda-accent', id)
  } catch {
    /* The choice still holds for this visit. */
  }
}

export function tell(beat?: string, look?: Element | null) {
  theme.cue = ref({ beat, look, n: theme.cue.n + 1 })
}
/** A passing reaction from the one mascot, named by the moment it answers. */
export function feel(mood: MoodId, look?: Element | null) {
  theme.cue = ref({ mood, look, n: theme.cue.n + 1 })
}
export function askProfessor(o: { draft?: string; talk?: boolean } = {}) {
  theme.asked = ref({ ...o, n: theme.asked.n + 1 })
}
/** The mood the mascot goes back to while this screen is up. */
export function rest(mood: MoodId | null) {
  theme.cue = ref({ rest: mood, n: theme.cue.n + 1 })
}

TONES.Moon!.face = '#1e1e1e'

/** The one place that writes colour tokens. */
function paint() {
  const p = palette()
  const all = COLOURS()
  const c = all.find((x) => x.id === theme.accentId) ?? all[0]!
  const root = document.documentElement
  const d = root.style
  const set = (name: string, v: string) => d.setProperty(name, v)
  const triple = (hex: string) => rgbOf(hex).join(' ')
  p.sky.forEach((v, i) => set(`--sky-${i}`, v))
  set('--veil-rgb', triple(p.sky[0]))
  set('--ground', p.ground)
  set('--ground-rgb', triple(p.ground))
  set('--row', p.stock)
  set('--row-up', p.stockUp)
  /* look-ascii.css reads these for its card stock, so cards stay in the room's hue */
  set('--p-stock', p.stock)
  set('--p-stock-up', p.stockUp)
  set('--p-stock-sunk', p.stockSunk)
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
  root.dataset.btn = theme.buttonStyle
}

let lastPalette = theme.paletteId
let lastPaint = ''
subscribe(
  theme,
  () => {
    /* Picking a new palette hands the accent back to it. */
    if (theme.paletteId !== lastPalette) {
      lastPalette = theme.paletteId
      if (theme.accentId !== OWN) setAccent(OWN)
    }
    const key = `${theme.paletteId}|${theme.buttonStyle}|${theme.accentId}`
    if (key !== lastPaint) {
      lastPaint = key
      paint()
    }
  },
  true
)
lastPaint = `${theme.paletteId}|${theme.buttonStyle}|${theme.accentId}`
paint()
