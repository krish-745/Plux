/** DialKit: one panel tunes every screen, because everything reads these CSS variables. Dev tool only. */
import { useDialKitController } from 'dialkit'
import { useEffect, useRef } from 'react'
import { lesson } from './lesson'
import { LOGO_VARIANTS, logo, type LogoVariant } from './logoStore'
import { BUTTON_STYLES, PALETTES, type Palette } from './palettes'
import { skyDials } from './skyDials'
import { theme } from './theme'

export const BOARD_FONTS: Record<string, string> = {
  /* The look of a Manim scene: TeX-like serif on clean strokes. System faces only, nothing fetched. */
  Manim: "'Latin Modern Roman', 'CMU Serif', 'STIX Two Text', 'Cambria Math', Georgia, serif",
  Virgil: "'Virgil', 'Allo', system-ui, sans-serif",
  'Architects Daughter': "'Architects Daughter', 'Virgil', cursive",
  Gaegu: "'Gaegu', cursive",
  'Instrument Serif': "'Instrument Serif', Georgia, serif",
  Geist: "'Geist Variable', system-ui, sans-serif",
  'Patrick Hand': "'Patrick Hand', cursive",
  'Shantell Sans': "'Shantell Sans Variable', cursive"
}

const UI_FONTS: Record<string, string> = {
  Allo: "'Allo', system-ui, sans-serif",
  Onest: "'Onest Variable', system-ui, sans-serif",
  Gabarito: "'Gabarito Variable', system-ui, sans-serif",
  Geist: "'Geist Variable', system-ui, sans-serif"
}

interface Curve {
  type: string
  duration?: number
  ease?: number[]
}

/** `?palette=adobe-red` (any palette, by its name in kebab case) opens on that scheme with the sky in its colours, for comparing schemes by link. */
const asked = typeof window === 'undefined' ? null : new URLSearchParams(location.search).get('palette')
const pinned = PALETTES.find((p) => p.id.toLowerCase().replace(/\s+/g, '-') === asked?.toLowerCase())?.id

/* The original theme: Chalkboard's colours under the Sky folder's own blue (Use my colours). The others let the sky follow the palette. */
const ORIGINAL = 'Chalkboard'
const start = pinned ?? ORIGINAL
/* What the look uses when a palette brings no stock or brand of its own (look-ascii.css, base.css). */
const STOCK: [string, string, string] = ['#2a2826', '#33302d', '#1e1c1b']
const BRAND = '#d8a25e'
const preset = (id: string) => PALETTES.find((p) => p.id === id) ?? PALETTES[0]!

/** Every colour of a palette, as the Colours folder lays them out. */
const coloursOf = (p: Palette): Record<string, string> => ({
  'Sky deep': p.sky[0], 'Sky mid': p.sky[1], 'Sky bright': p.sky[2], 'Sky cloud': p.sky[3],
  Ground: p.ground, Row: p.row, 'Row up': p.rowUp, Paper: p.paper,
  Accent: p.accent, 'Accent ink': p.accentInk, Good: p.good, Note: p.note, Warm: p.warm,
  'Card blue': p.cards.blue[0], 'Card blue ink': p.cards.blue[1], 'Card lav': p.cards.lav[0], 'Card lav ink': p.cards.lav[1],
  'Card mar': p.cards.mar[0], 'Card mar ink': p.cards.mar[1], 'Card pis': p.cards.pis[0], 'Card pis ink': p.cards.pis[1],
  Stock: (p.stock ?? STOCK)[0], 'Stock up': (p.stock ?? STOCK)[1], 'Stock sunk': (p.stock ?? STOCK)[2], Brand: p.brand ?? BRAND
})
/** The Colours folder back into a palette. Stock and brand stay unset while they match the look's own, so the original is untouched. */
function paletteOf(id: string, c: Record<string, string>): Palette {
  const stock: [string, string, string] = [c.Stock!, c['Stock up']!, c['Stock sunk']!]
  return {
    id,
    sky: [c['Sky deep']!, c['Sky mid']!, c['Sky bright']!, c['Sky cloud']!],
    ground: c.Ground!, row: c.Row!, rowUp: c['Row up']!, paper: c.Paper!,
    accent: c.Accent!, accentInk: c['Accent ink']!, good: c.Good!, note: c.Note!, warm: c.Warm!,
    cards: { blue: [c['Card blue']!, c['Card blue ink']!], lav: [c['Card lav']!, c['Card lav ink']!], mar: [c['Card mar']!, c['Card mar ink']!], pis: [c['Card pis']!, c['Card pis ink']!] },
    ...(stock.join() === STOCK.join() ? {} : { stock }),
    ...(c.Brand?.toLowerCase() === BRAND ? {} : { brand: c.Brand })
  }
}
/** A palette as the code that would add it to palettes.ts. */
function asCode(p: Palette) {
  const q = (x: string) => `'${x}'`
  const pair = ([f, i]: [string, string]) => `[${q(f)}, ${q(i)}]`
  return [
    '  {',
    `    id: ${q(p.id)},`,
    `    sky: [${p.sky.map(q).join(', ')}],`,
    `    ground: ${q(p.ground)}, row: ${q(p.row)}, rowUp: ${q(p.rowUp)}, paper: ${q(p.paper)},`,
    `    accent: ${q(p.accent)}, accentInk: ${q(p.accentInk)}, good: ${q(p.good)}, note: ${q(p.note)}, warm: ${q(p.warm)},`,
    `    cards: { blue: ${pair(p.cards.blue)}, lav: ${pair(p.cards.lav)}, mar: ${pair(p.cards.mar)}, pis: ${pair(p.cards.pis)} }${p.stock || p.brand ? ',' : ''}`,
    ...(p.stock || p.brand ? [`    ${[p.stock && `stock: [${p.stock.map(q).join(', ')}]`, p.brand && `brand: ${q(p.brand)}`].filter(Boolean).join(', ')}`] : []),
    '  },'
  ].join('\n')
}

export function useDials(defaultCollapsed = false) {
  const ctl = useDialKitController(
    'Funda',
    {
    Theme: {
      Palette: { type: 'select', options: PALETTES.map((p) => p.id), default: start },
      'Button style': { type: 'select', options: BUTTON_STYLES, default: 'Top light' }
    },
    /* Every colour of the palette picked above, refilled whenever the pick changes. Edits show live; nothing is saved. */
    Colours: {
      ...(Object.fromEntries(Object.entries(coloursOf(preset(start))).map(([k, c]) => [k, { type: 'color', default: c }])) as Record<string, { type: 'color'; default: string }>),
      'Back to the preset': { type: 'action' },
      'Copy as palette code': { type: 'action' }
    },
    Sky: {
      Scale: [0.67, 0, 1, 0.01],
      Warp: [0.55, 0, 1.4, 0.01],
      Wind: [0.48, 0, 1, 0.01],
      Speed: [0.36, 0, 1, 0.01],
      Direction: { type: 'select', options: ['Left', 'Right', 'Up', 'Down'], default: 'Up' },
      Noise: [0.022, 0, 0.14, 0.002],
      Soften: [0, 0, 40, 1],
      Crest: [0.72, 0, 1, 0.01],
      'Home strength': [1, 0, 1, 0.01],
      'Onboarding hint': [0.9, 0, 1, 0.01],
      'Use my colours': start === ORIGINAL,
      Deep: { type: 'color', default: '#0a1020' },
      Mid: { type: 'color', default: '#14305f' },
      Bright: { type: 'color', default: '#2f66b8' },
      Cloud: { type: 'color', default: '#a9cdf7' }
    },
    Motion: {
      'Fade up': { type: 'easing', duration: 0.5, ease: [0.12, 0.23, 0.5, 1] },
      Pop: { type: 'easing', duration: 0.4, ease: [0.12, 0.8, 0.35, 1.2] },
      Settle: { type: 'easing', duration: 0.38, ease: [0.22, 1, 0.36, 1] },
      Stagger: [100, 0, 240, 5],
      Press: [150, 60, 320, 10]
    },
    Avatar: {
      'Reaction size': [1, 0, 2.4, 0.05],
      'Talk bob': [1, 0, 3, 0.1],
      'Idle beats': true,
      'Wake follow': [0.8, 0.1, 1, 0.05],
      'Wake delay (ms)': [50, 0, 600, 10],
      'Wake fade in (ms)': [100, 0, 600, 10],
      'Wake fade out (ms)': [100, 0, 600, 10],
      'Wake width': [92, 0, 100, 1],
      'Wake trail (s)': [1.4, 0.2, 4, 0.1]
    },
    'Prompt bar': {
      'Morph (ms)': [460, 160, 900, 10],
      'Inner glow': [0.2, 0, 0.6, 0.01],
      'Bloom (ms)': [1000, 300, 2000, 20],
      'Bloom strength': [0.5, 0, 1, 0.01],
      'Bloom blur': [6, 0, 28, 1]
    },
    Type: {
      'UI font': { type: 'select', options: Object.keys(UI_FONTS), default: 'Allo' }
    },
    Surfaces: {
      Radius: [24, 8, 44, 1],
      'Logo height': [26, 16, 44, 1],
      Logo: { type: 'select', options: LOGO_VARIANTS, default: 'auto' },
      'Button top light': [0.25, 0, 0.5, 0.01]
    },
    Board: {
      Font: { type: 'select', options: Object.keys(BOARD_FONTS), default: 'Virgil' },
      'Text size': [0.86, 0.8, 1.6, 0.02],
      'Word gap': [0, -0.4, 0.2, 0.01],
      'Letter gap': [0, -0.06, 0.06, 0.002],
      'Line wobble': [1, 0, 2.4, 0.1]
    }
    }, {
    defaultCollapsed,
    onAction: (a) => {
      const id = ctl.getValues().Theme.Palette as string
      if (a.endsWith('Back to the preset')) ctl.setValues({ Colours: coloursOf(preset(id)) })
      if (a.endsWith('Copy as palette code')) {
        const code = asCode(paletteOf(`${id} (edited)`, ctl.getValues().Colours as unknown as Record<string, string>))
        console.log(code)
        void navigator.clipboard?.writeText(code).catch(() => {})
      }
    }
  })
  const v = ctl.values

  /* Picking a palette is picking a whole theme: its colours fill the folder, and only the original keeps the Sky folder's blue. */
  const shown = useRef(v.Theme.Palette as string)
  useEffect(() => {
    const id = v.Theme.Palette as string
    if (id === shown.current) return
    shown.current = id
    ctl.setValues({ Colours: coloursOf(preset(id)), Sky: { 'Use my colours': id === ORIGINAL } })
  }, [v.Theme.Palette])

  useEffect(() => {
    const s = document.documentElement.style
    const d = v
    theme.paletteId = d.Theme.Palette as string
    theme.override = paletteOf(theme.paletteId, d.Colours as unknown as Record<string, string>)
    theme.buttonStyle = d.Theme['Button style'] as string
    const k = d.Sky
    Object.assign(skyDials, { scale: k.Scale, warp: k.Warp, wind: k.Wind, speed: k.Speed, direction: k.Direction, noise: k.Noise, crest: k.Crest, custom: k['Use my colours'], colors: [k.Deep, k.Mid, k.Bright, k.Cloud] })
    s.setProperty('--sky-soften', `${k.Soften}px`)
    s.setProperty('--sky-home', String(k['Home strength']))
    s.setProperty('--sky-hint', String(k['Onboarding hint']))
    const curve = (name: string, c: Curve) => {
      if (c.type !== 'easing' || !c.ease) return
      s.setProperty(`--dur-${name}`, `${Math.round((c.duration ?? 0.4) * 1000)}ms`)
      s.setProperty(`--ease-${name}`, `cubic-bezier(${c.ease.join(',')})`)
    }
    curve('up', d.Motion['Fade up'] as Curve)
    curve('pop', d.Motion.Pop as Curve)
    curve('settle', d.Motion.Settle as Curve)
    s.setProperty('--stagger', `${d.Motion.Stagger}ms`)
    s.setProperty('--press', `${d.Motion.Press}ms`)
    s.setProperty('--amp', String(d.Avatar['Reaction size']))
    s.setProperty('--bob', String(d.Avatar['Talk bob']))
    s.setProperty('--idle-beats', d.Avatar['Idle beats'] ? '1' : '0')
    s.setProperty('--wake-follow', String(d.Avatar['Wake follow']))
    s.setProperty('--wake-lag', String(d.Avatar['Wake delay (ms)']))
    s.setProperty('--wake-in', `${d.Avatar['Wake fade in (ms)']}ms`)
    s.setProperty('--wake-out', `${d.Avatar['Wake fade out (ms)']}ms`)
    s.setProperty('--wake-reach', String(d.Avatar['Wake width']))
    s.setProperty('--wake-trail', String(d.Avatar['Wake trail (s)']))
    s.setProperty('--morph', `${d['Prompt bar']['Morph (ms)']}ms`)
    s.setProperty('--prompt-glow', String(d['Prompt bar']['Inner glow']))
    s.setProperty('--bloom', `${d['Prompt bar']['Bloom (ms)']}ms`)
    s.setProperty('--bloom-amt', String(d['Prompt bar']['Bloom strength']))
    s.setProperty('--bloom-blur', `${d['Prompt bar']['Bloom blur']}px`)
    s.setProperty('--logo-h', `${d.Surfaces['Logo height']}px`)
    logo.override = d.Surfaces.Logo as LogoVariant
    s.setProperty('--ui', UI_FONTS[d.Type['UI font'] as string] ?? UI_FONTS.Allo!)
    s.setProperty('--r-card', `${d.Surfaces.Radius}px`)
    s.setProperty('--hi', String(d.Surfaces['Button top light']))
    s.setProperty('--board', BOARD_FONTS[d.Board.Font as string] ?? BOARD_FONTS.Virgil!)
    s.setProperty('--board-scale', String(d.Board['Text size']))
    s.setProperty('--board-word', `${d.Board['Word gap']}em`)
    s.setProperty('--board-letter', `${d.Board['Letter gap']}em`)
    lesson.lineWobble = d.Board['Line wobble'] as number
  }, [v])
}
