'use client'
import dynamic from 'next/dynamic'

/* Riff v1: Notebook in the real /mvp shell, the wires' Shelf + Library. The log of everything kept beside a shelf of books; hover a book and it turns its cover out, click and it opens beside its contents. */
const Notebook = dynamic(() => import('@/riffs/notebook/v1/Notebook'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Notebook />
}
