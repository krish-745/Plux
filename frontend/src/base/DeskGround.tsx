'use client'
/**
 * The Night desk's ground: toner grain drawn as ASCII, the way a photocopy shows its dither.
 * One 256 px tile is painted once (it repeats seamlessly: every wave in the density field divides the tile),
 * then CSS drifts it slowly on the compositor (look-desk.css). No frame loop, no shader, nothing per frame.
 */
import { useEffect, useState } from 'react'

const RAMP = ' .·:-=+*' // light to dense toner
const TILE = 256
const CW = 8 // cell width
const CH = 12 // cell height

/** A seamless density field in [0, 1]: a few sine waves whose periods divide the tile, plus seeded speckle. */
function field(x: number, y: number, seed: number) {
  const t = (2 * Math.PI) / TILE
  const v =
    0.5 +
    0.22 * Math.sin(t * (x + 2 * y) + seed) +
    0.16 * Math.sin(t * 3 * (x - y) + seed * 2) +
    0.1 * Math.sin(t * 5 * x + Math.sin(t * 2 * y) * 2)
  const h = Math.sin((x * 12.9898 + y * 78.233 + seed) * 43758.5453) // speckle
  return Math.min(1, Math.max(0, v * 0.8 + (h - Math.floor(h)) * 0.35 - 0.12))
}

export function tonerTile(ink: string, seed = 1.7): string {
  const c = document.createElement('canvas')
  const dpr = Math.min(2, window.devicePixelRatio || 1)
  c.width = c.height = TILE * dpr
  const g = c.getContext('2d')
  if (!g) return ''
  g.scale(dpr, dpr)
  g.font = `600 10px Allo, ui-sans-serif, sans-serif`
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  g.fillStyle = ink
  for (let y = 0; y < TILE; y += CH)
    for (let x = 0; x < TILE; x += CW) {
      const d = field(x, y, seed)
      const ch = RAMP[Math.floor(d * (RAMP.length - 1))]!
      if (ch === ' ') continue
      g.globalAlpha = 0.05 + d * 0.11
      g.fillText(ch, x + CW / 2, y + CH / 2)
    }
  return `url(${c.toDataURL('image/png')})`
}

export default function DeskGround() {
  const [bg, setBg] = useState('')
  useEffect(() => {
    let off = false
    /* Wait for Allo so the grain is set in the brand's own glyphs. */
    const paint = () => !off && setBg(tonerTile('#f6f0e4'))
    if (document.fonts?.ready) document.fonts.ready.then(paint)
    else paint()
    return () => {
      off = true
    }
  }, [])
  return <div className="desk-ground" aria-hidden="true" style={{ ['--toner' as string]: bg || 'none' }} />
}
