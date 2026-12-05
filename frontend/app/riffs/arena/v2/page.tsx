'use client'
import dynamic from 'next/dynamic'

/* Riff v2: Arena in the real /mvp shell, the wires' Pre-match on Arena kit v2. Two cards facing each other, the tape between them, the roster as a rack of cards. */
const Arena = dynamic(() => import('@/riffs/arena/v2/Arena'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Arena />
}
