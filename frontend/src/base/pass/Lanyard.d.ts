import type { CSSProperties, ReactElement } from 'react'

/** react-bits Lanyard, in the design system since You v1 (5 Dec 2026) (JS + CSS build), vendored as `Lanyard.jsx`. Props as its source reads them. */
export interface LanyardProps {
  frontImage?: string
  backImage?: string
  imageFit?: 'cover' | 'contain'
  cardColor?: string
  orientation?: 'portrait' | 'landscape'
  finish?: 'glossy' | 'matte' | 'holographic' | 'metallic'
  cornerRadius?: number
  size?: number
  anchor?: 'center' | 'left' | 'right'
  strapLength?: number
  strapImage?: string
  strapColor?: string
  strapWidth?: number
  metal?: 'silver' | 'gold' | 'graphite'
  gravity?: number
  damping?: number
  elasticity?: number
  breeze?: number
  interactive?: boolean
  intro?: boolean
  /** Funda: turn the card to its back (true) or front (false), with the same spin a tap gives. */
  turned?: boolean
  /** Funda: called whenever the card turns, by a tap or by `turned`. */
  onTurn?: (turned: boolean) => void
  /** Funda: paint on a window-sized layer so the card can be pulled anywhere on the page; the container still frames where it hangs. */
  roam?: boolean
  className?: string
  style?: CSSProperties
}

declare const Lanyard: (props: LanyardProps) => ReactElement
export default Lanyard
