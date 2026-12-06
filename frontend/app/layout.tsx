import type { Metadata, Viewport } from 'next'
import type { ReactNode } from 'react'
import DevFeedback from './DevFeedback'
import PlaceNav from './PlaceNav'
import PlacePeek from '@/base/peek/PlacePeek'
import PlaceKeep from './PlaceKeep'
import FallbackBadge from '@/api/FallbackBadge'
import RiffsMount from './RiffsMount'
import StudentGate from './StudentGate'

export const metadata: Metadata = { title: 'Plux', icons: { icon: '/favicon.svg' } }
export const viewport: Viewport = { width: 'device-width', initialScale: 1 }

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div id="app">
          <PlaceKeep>{children}</PlaceKeep>
        </div>
        <DevFeedback />
        <RiffsMount />
        <StudentGate />
        <PlaceNav />
        <PlacePeek />
        <FallbackBadge />
      </body>
    </html>
  )
}
