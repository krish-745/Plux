/** The colour presets DialKit offers. Each one is a whole scheme: the four sky tones matter most, and everything else is chosen to sit on them. */
export interface Palette {
  id: string
  /** Deepest to brightest. */
  sky: [string, string, string, string]
  ground: string
  row: string
  rowUp: string
  paper: string
  accent: string
  accentInk: string
  good: string
  note: string
  warm: string
  /** The coloured cards and tiles, as [fill, ink]. The names are slots, not literal colours. */
  cards: Record<'blue' | 'lav' | 'mar' | 'pis', [string, string]>
  /** Optional. The card stock every surface is cut from, as [stock, raised, sunk]; left out, the look's warm charcoal stays. */
  stock?: [string, string, string]
  /** Optional. The brand colour (logo braces, picked answers, the onboarding city); left out, Plux's amber stays. */
  brand?: string
}

export const PALETTES: Palette[] = [
  {
    id: 'Walnut and beige',
    sky: ['#120e0a', '#2e241a', '#6a5540', '#e6d8c0'],
    ground: '#181410', row: '#25201a', rowUp: '#302a23', paper: '#f6f0e4',
    accent: '#e6d6bb', accentInk: '#2a2016', good: '#c2cf9a', note: '#f3e3b0', warm: '#d8a25e',
    cards: { blue: ['#aebdb8', '#1e2c28'], lav: ['#d0bda6', '#33261a'], mar: ['#a86a3c', '#fdf2e3'], pis: ['#c2cf9a', '#2c3820'] }
  },
  {
    id: 'Blue cloud',
    sky: ['#0a1020', '#14305f', '#2f66b8', '#a9cdf7'],
    ground: '#1e1e1e', row: '#2b2b2a', rowUp: '#333333', paper: '#f4f1ec',
    accent: '#96c5f9', accentInk: '#10264a', good: '#bed599', note: '#f9f2ae', warm: '#e89a3c',
    cards: { blue: ['#96c5f9', '#10264a'], lav: ['#c8b3d3', '#40242b'], mar: ['#c9742a', '#fff6ec'], pis: ['#bed599', '#254b3a'] }
  },
  {
    id: 'Mocha',
    sky: ['#17100c', '#3a281e', '#7d5a43', '#d8b899'],
    ground: '#1f1815', row: '#2c2420', rowUp: '#372d28', paper: '#f4ece2',
    accent: '#d8b08c', accentInk: '#2e1c10', good: '#b9c98a', note: '#f0dfae', warm: '#d98f52',
    cards: { blue: ['#a9b8c4', '#1d2a35'], lav: ['#c9aeb0', '#38222a'], mar: ['#a9643e', '#fff3e6'], pis: ['#b9c98a', '#2e3a1c'] }
  },
  {
    id: 'Chalkboard',
    sky: ['#08130f', '#143128', '#2e6b55', '#aad9bd'],
    ground: '#18201c', row: '#232c27', rowUp: '#2d3731', paper: '#f1f4ea',
    accent: '#a6dcb6', accentInk: '#0f3024', good: '#d6e39a', note: '#f4eeb0', warm: '#e3a64f',
    cards: { blue: ['#9fd0d6', '#0e2f36'], lav: ['#c5bfe0', '#262040'], mar: ['#d98b55', '#2c1405'], pis: ['#b9dc96', '#20391f'] }
  },
  {
    id: 'Night study',
    sky: ['#0b0a1c', '#26225a', '#5a52ad', '#c9c0f5'],
    ground: '#1b1a24', row: '#272631', rowUp: '#32313d', paper: '#f2f0f8',
    accent: '#c2b8f7', accentInk: '#1f1850', good: '#b4dcb0', note: '#f6e7a6', warm: '#f0a56b',
    cards: { blue: ['#a3c4f5', '#132a55'], lav: ['#d2b9ea', '#2f1b49'], mar: ['#e0906b', '#33150a'], pis: ['#b4dcb0', '#1e3a25'] }
  },
  {
    id: 'Exam dawn',
    sky: ['#0e1a26', '#254b63', '#c58260', '#f5d0a9'],
    ground: '#1b1d22', row: '#272a2f', rowUp: '#32353b', paper: '#f7f1e8',
    accent: '#f3c39b', accentInk: '#3a1e0c', good: '#b9d8a8', note: '#fbe7a8', warm: '#ee9a58',
    cards: { blue: ['#9cc6d8', '#10303e'], lav: ['#d4b8c8', '#3a2230'], mar: ['#e08a58', '#351406'], pis: ['#b9d8a8', '#223b22'] }
  },
  {
    id: 'Library',
    sky: ['#140a0d', '#3a1720', '#80393f', '#e6b9a4'],
    ground: '#1f1719', row: '#2c2224', rowUp: '#372c2e', paper: '#f6eee8',
    accent: '#eab9a3', accentInk: '#3b1518', good: '#bcd09a', note: '#f3e2a8', warm: '#dc9455',
    cards: { blue: ['#a8bccd', '#1a2a3a'], lav: ['#d0b0c0', '#38202e'], mar: ['#b0603f', '#fff1e8'], pis: ['#bcd09a', '#27361c'] }
  },
  /* Adobe explorations (lead, 5 Dec): the brief is Adobe's, so three schemes taken from its products' colour.
     Spectrum is Learning Manager's own system (Spectrum 2 greys and accent blue); Red is Acrobat and Creative Cloud;
     Express is the violet-to-pink of Express and Firefly. */
  {
    id: 'Adobe Spectrum',
    sky: ['#0b0f1e', '#1a3278', '#3b63fb', '#b5c8ff'],
    ground: '#1b1b1b', row: '#252525', rowUp: '#2f2f2f', paper: '#f8f8f8',
    accent: '#3b63fb', accentInk: '#ffffff', good: '#6bd6a0', note: '#ffe17a', warm: '#f68511',
    cards: { blue: ['#b5c8ff', '#0f1f5c'], lav: ['#d1c4ff', '#2a1a66'], mar: ['#f68511', '#2a1200'], pis: ['#9fe2bf', '#0e3b28'] },
    stock: ['#262626', '#303030', '#1b1b1b'], brand: '#6e93ff'
  },
  {
    id: 'Adobe Red',
    sky: ['#0e0b0c', '#5a0712', '#eb1000', '#ffb4a3'],
    ground: '#1b1b1b', row: '#262626', rowUp: '#303030', paper: '#fafafa',
    accent: '#eb1000', accentInk: '#ffffff', good: '#7fd49b', note: '#ffe08a', warm: '#ff9a3c',
    cards: { blue: ['#a9c3e8', '#13284a'], lav: ['#d8bde6', '#341a45'], mar: ['#eb1000', '#ffffff'], pis: ['#b8dba0', '#20381a'] },
    stock: ['#272727', '#313131', '#1c1c1c'], brand: '#ff6a4d'
  },
  {
    id: 'Adobe Express',
    sky: ['#0c0718', '#2e1470', '#a63ad8', '#ffa8cf'],
    ground: '#18161d', row: '#24212b', rowUp: '#2e2a36', paper: '#f7f4fb',
    accent: '#c9a8ff', accentInk: '#250a5c', good: '#9be3b9', note: '#ffe6a3', warm: '#ff7a59',
    cards: { blue: ['#9ec8ff', '#0e2a55'], lav: ['#c9a8ff', '#250a5c'], mar: ['#ff6f91', '#3a0716'], pis: ['#a8e3b5', '#173a22'] },
    stock: ['#26232d', '#302b39', '#1c1a22'], brand: '#ff7ab8'
  }
]

export const BUTTON_STYLES = ['Top light', 'Flat', 'Outline', 'Tinted glass']

export const rgbOf = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number]
