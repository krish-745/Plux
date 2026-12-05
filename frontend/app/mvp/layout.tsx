import type { Metadata } from 'next'
import type { ReactNode } from 'react'

export const metadata: Metadata = { title: 'Funda MVP' }

export default function MvpLayout({ children }: { children: ReactNode }) {
  return children
}
