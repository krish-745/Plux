'use client'
import dynamic from 'next/dynamic'

/* Riff v5: v4 wired to the onboarding backend. Lanyard talk on the chat layer's own parts (no mascot beside replies, streamed text, native tool calls, times, feedback, the queue). Splash, a guided chat (assistant-ui) with Plux that builds the student's lanyard, then the diagnostic. */
/* While the chunk loads, hold the Chalkboard deep ground so nothing grey or brown shows first. */
const Flow = dynamic(() => import('@/riffs/onboarding/v5/Flow'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Flow />
}
