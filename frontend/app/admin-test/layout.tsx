import type { Metadata } from 'next'
import type { ReactNode } from 'react'

export const metadata: Metadata = { title: 'Funda testing lab', robots: { index: false } }

export default function AdminTestLayout({ children }: { children: ReactNode }) {
  return children
}
