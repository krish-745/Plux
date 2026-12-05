'use client'
import dynamic from 'next/dynamic'

/* Riff v2: You on the design system cards. in the real /mvp shell. The onboarding pass in your hand: its front is what you'd show anyone, its back is Plux's side (the record), and the page turns with it. */
const You = dynamic(() => import('@/riffs/you/v2/You'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <You />
}
