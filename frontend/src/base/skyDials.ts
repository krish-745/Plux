import { proxy } from 'valtio/vanilla'

/** Live sky settings. DialKit writes these. */
export const skyDials = proxy({
  scale: 0.42,
  warp: 0.5,
  wind: 0.4,
  speed: 0.22,
  direction: 'Left',
  noise: 0.012,
  crest: 0.72,
  custom: false,
  colors: ['#0a1020', '#14305f', '#2f66b8', '#a9cdf7']
})
