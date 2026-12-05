/** The colour scheme. DialKit picks the preset; a student can change only the accent, on the You page. Everything colour goes through `paint` below. */
import { proxy, ref, subscribe } from 'valtio/vanilla'
import { TONES } from '@/funda/ink'
import type { MoodId } from './moods'
import { BUTTON_STYLES, PALETTES, rgbOf, type Palette } from './palettes'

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
  /** DialKit's Colours folder: the picked palette as edited live. Null until the dials mount. */
  override: null as Palette | null,
  buttonStyle: BUTTON_STYLES[0]! as string,
  accentId: load(),
  /** Lets any screen ask the one mascot in the top bar to react or look at something. Wrapped in `ref` so elements stay unproxied. */
  cue: ref<Cue>({ n: 0 }),
  /** Opens the one prompt at the bottom of the page, from anywhere. */
  asked: ref<Asked>({ n: 0 })
})

const palette = () => (theme.override?.id === theme.paletteId ? theme.override : null) ?? PALETTES.find((p) => p.id === theme.paletteId) ?? PALETTES[0]!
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

/** The onboarding drift loop is filmed in amber. A palette with its own brand recolours it: the loop's brightness, lit
 *  in that colour, through the same alpha-from-brightness as `#drift-alpha` (Drift.tsx). No brand, no filter. */
function tintDrift(brand?: string) {
  const root = document.documentElement.style
  if (!brand) return root.removeProperty('--drift-tint')
  let f = document.getElementById('drift-tint')
  if (!f) {
    const box = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    box.setAttribute('aria-hidden', 'true')
    box.setAttribute('style', 'position:absolute;width:0;height:0;overflow:hidden')
    box.innerHTML = '<filter id="drift-tint" color-interpolation-filters="sRGB"><feColorMatrix type="matrix"/></filter>'
    document.body.appendChild(box)
    f = document.getElementById('drift-tint')!
  }
  const row = (c: number) => { const k = (c / 255) * 1.6; return `${0.3 * k} ${0.59 * k} ${0.11 * k} 0 0` }
  const [r, g, b] = rgbOf(brand)
  f.firstElementChild!.setAttribute('values', `${row(r)}  ${row(g)}  ${row(b)}  0.9 0.9 0.9 0 -0.06`)
  root.setProperty('--drift-tint', 'url(#drift-tint)')
}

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
  /* The look declares its stock on body, so a palette's own stock goes there too; a palette without one hands it back. */
  const b = document.body?.style
  const own = (name: string, v?: string) => (v ? b?.setProperty(name, v) : b?.removeProperty(name))
  own('--stock', p.stock?.[0])
  own('--stock-up', p.stock?.[1])
  own('--stock-sunk', p.stock?.[2])
  own('--brand-amber', p.brand)
  tintDrift(p.brand)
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
    const key = `${theme.paletteId}|${theme.buttonStyle}|${theme.accentId}|${JSON.stringify(theme.override)}`
    if (key !== lastPaint) {
      lastPaint = key
      paint()
    }
  },
  true
)
lastPaint = `${theme.paletteId}|${theme.buttonStyle}|${theme.accentId}|${JSON.stringify(theme.override)}`
paint()
