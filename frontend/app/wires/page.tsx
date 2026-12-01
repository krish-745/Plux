'use client'
import dynamic from 'next/dynamic'

/* The wireframe lab: lo-fi layout experiments for every /mvp screen, behind the prototype picker. Dev only. */
const Lab = dynamic(() => import('@/wires/Lab'), { ssr: false })

export default function Page() {
  if (process.env.NODE_ENV !== 'development') return null
  return <Lab />
}
