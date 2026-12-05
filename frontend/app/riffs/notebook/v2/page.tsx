'use client'
import dynamic from 'next/dynamic'

/* Riff v2: Notebook v1 aligned with PRD v2 §3.15 (T298): remove asks first, units, closed during checks, Not saved yet, one proposal from the dock, Download my notebook. */
const Notebook = dynamic(() => import('@/riffs/notebook/v2/Notebook'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Notebook />
}
