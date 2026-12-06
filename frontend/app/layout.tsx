import type { Metadata, Viewport } from 'next'
import type { ReactNode } from 'react'
import DevFeedback from './DevFeedback'
import PlaceNav from './PlaceNav'
import PlacePeek from '@/base/peek/PlacePeek'
import PlaceKeep from './PlaceKeep'
import FallbackBadge from '@/api/FallbackBadge'
import RiffsMount from './RiffsMount'
import DemoGate from '@/api/DemoGate'
import StudentGate from './StudentGate'

export const metadata: Metadata = { title: 'Plux', icons: { icon: '/favicon.svg' } }
export const viewport: Viewport = { width: 'device-width', initialScale: 1 }

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <div id="app">
          <DemoGate><PlaceKeep>{children}</PlaceKeep></DemoGate>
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
