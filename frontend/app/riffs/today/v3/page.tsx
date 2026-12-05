'use client'
import dynamic from 'next/dynamic'

/* Riff v3: Today on the design system cards (task cards, the restyled pouch). in the real /mvp shell. The deck turns as agentiquette's wheel with Plux on its top card (hold and drag to spin it), the step under it, then Waiting on you, This week and Packs in three columns. */
const Today = dynamic(() => import('@/riffs/today/v3/Today'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Today />
}
