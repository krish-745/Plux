'use client'
import dynamic from 'next/dynamic'

/* Riff v2: the card system on the design system's parts (src/base/cards). */
const Cards = dynamic(() => import('@/riffs/cards/v2/Cards'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Cards />
}
