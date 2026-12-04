'use client'
import dynamic from 'next/dynamic'

/* Riff v1: Today as one centred column. The day's deck fans into an arc with Plux in its bowl, the picked card plays under it, and the rest of the day sits in two hairline lists. */
const Today = dynamic(() => import('@/riffs/today/v1/Today'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Today />
}
