'use client'
import dynamic from 'next/dynamic'

/* Riff v1: Plan in the real /mvp shell. The wires' Trail at Today v2's bar: four distances, each scrolled through before a resisted pull steps out to the next; Goals, Exams, Every card and History in side sheets. */
const Plan = dynamic(() => import('@/riffs/plan/v1/Plan'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Plan />
}
