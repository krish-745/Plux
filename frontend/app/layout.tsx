import type { Metadata, Viewport } from 'next'
import type { ReactNode } from 'react'
import DevFeedback from './DevFeedback'

export const metadata: Metadata = { title: 'Plux', icons: { icon: '/favicon.svg' } }
export const viewport: Viewport = { width: 'device-width', initialScale: 1 }

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div id="app">{children}</div>
        <DevFeedback />
      </body>
    </html>
  )
}
