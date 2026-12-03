import type { CSSProperties, ReactElement } from 'react'

/** react-bits Lanyard (JS + CSS build), vendored as `Lanyard.jsx`. Props as its source reads them. */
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
  className?: string
  style?: CSSProperties
}

declare const Lanyard: (props: LanyardProps) => ReactElement
export default Lanyard
