/**
 * The colour schemes DialKit offers. Each one is a room and a light:
 *   the room  — ground, the three card-stock surfaces (stock, stockUp, stockSunk) and the deepest sky tone share one hue at low chroma,
 *               so every page reads as the same room whatever the sky does;
 *   the light — the sky's brighter tones are the glow rising from below; the accent is the one thing that is now.
 * Made in OKLCH (generator: room L .195 / .225 / .285 / .32, the glow and accent by hand), then checked by palettes.test.ts.
 */
export interface Palette {
  id: string
  /** Deepest to brightest. */
  sky: [string, string, string, string]
  ground: string
  /** Card stock: raised cards, the hovered or lifted card, and sunk tracks and wells. */
  stock: string
  stockUp: string
  stockSunk: string
  paper: string
  accent: string
  accentInk: string
  good: string
  note: string
  warm: string
  /** The coloured cards and tiles, as [fill, ink]. The names are slots, not literal colours. */
  cards: Record<'blue' | 'lav' | 'mar' | 'pis', [string, string]>
}

export const PALETTES: Palette[] = [
  {
    /* A walnut desk under a lamp: warm brown room, a parchment glow from below, sea-glass accent so the room is not beige on beige. */
    id: 'Walnut',
    sky: ['#0b0604', '#2f1d11', '#754e2e', '#ddc7a7'],
    ground: '#1a130f', stock: '#2f2924', stockUp: '#38312d', stockSunk: '#211a15', paper: '#f6f1e7',
    accent: '#8eccc1', accentInk: '#042e28', good: '#bad697', note: '#eedea1', warm: '#dd9b5f',
    cards: { blue: ['#9acde2', '#0a2c3e'], lav: ['#cdbbe4', '#2f223d'], mar: ['#e3966a', '#321709'], pis: ['#bbd59d', '#1b2f17'] }
  },
  {
    /* A slate-green board: green-black room, a chalk-mint glow, chalk-yellow accent. */
    id: 'Chalkboard',
    sky: ['#030906', '#0d2a20', '#2d644e', '#acdac0'],
    ground: '#0d1813', stock: '#232d28', stockUp: '#2b3631', stockSunk: '#141e1a', paper: '#f2f5ec',
    accent: '#efdf91', accentInk: '#2e2600', good: '#9bdda8', note: '#aae3ed', warm: '#e79f5c',
    cards: { blue: ['#9acde2', '#0a2c3e'], lav: ['#cdbbe4', '#2f223d'], mar: ['#e3966a', '#321709'], pis: ['#bbd59d', '#1b2f17'] }
  },
  {
    /* Blue-grey slate under a blue sky glow, mint accent. The tidy version of Chalkboard with its own blue sky. */
    id: 'Slate and sky',
    sky: ['#020713', '#0a254d', '#2863ab', '#a8d3f9'],
    ground: '#0e161b', stock: '#242b31', stockUp: '#2c343a', stockSunk: '#151d23', paper: '#f5f3ee',
    accent: '#9ae4bf', accentInk: '#002f1d', good: '#bede97', note: '#f2e7a0', warm: '#e99e5e',
    cards: { blue: ['#9acde2', '#0a2c3e'], lav: ['#cdbbe4', '#2f223d'], mar: ['#e3966a', '#321709'], pis: ['#bbd59d', '#1b2f17'] }
  },
  {
    /* An indigo room with a lavender glow and accent. */
    id: 'Night study',
    sky: ['#060514', '#241e4b', '#5c509d', '#d7c9f3'],
    ground: '#14141e', stock: '#292933', stockUp: '#32323c', stockSunk: '#1b1b25', paper: '#f4f2f9',
    accent: '#d8c7f9', accentInk: '#2a213b', good: '#ace0b6', note: '#f5e5a8', warm: '#eea471',
    cards: { blue: ['#9acde2', '#0a2c3e'], lav: ['#cdbbe4', '#2f223d'], mar: ['#e3966a', '#321709'], pis: ['#bbd59d', '#1b2f17'] }
  },
  {
    /* A cool navy room lit warm from below, peach accent. The glow rising from below, literally. */
    id: 'Dusk',
    sky: ['#030915', '#132946', '#b76849', '#facea9'],
    ground: '#10151b', stock: '#252b30', stockUp: '#2e3339', stockSunk: '#171c22', paper: '#f8f2eb',
    accent: '#f4bd99', accentInk: '#3b1e08', good: '#afdda5', note: '#f2e6a8', warm: '#e99169',
    cards: { blue: ['#9acde2', '#0a2c3e'], lav: ['#cdbbe4', '#2f223d'], mar: ['#e3966a', '#321709'], pis: ['#bbd59d', '#1b2f17'] }
  }
]

export const BUTTON_STYLES = ['Top light', 'Flat', 'Outline', 'Tinted glass']

export const rgbOf = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number]
