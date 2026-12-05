'use client'
import dynamic from 'next/dynamic'

/* Riff v1: the cards rethink's sample skill card (proposal, 5 Dec). Pokémon anatomy on Funda's stock, shard foil in the art window, art lifted off the card. */
const Cards = dynamic(() => import('@/riffs/cards/v1/Cards'), { ssr: false, loading: () => <div style={{ position: 'fixed', inset: 0, background: '#121815' }} /> })

export default function Page() {
  return <Cards />
}
