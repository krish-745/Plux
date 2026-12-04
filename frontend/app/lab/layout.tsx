import type { Metadata } from 'next'
import type { ReactNode } from 'react'

export const metadata: Metadata = { title: 'Funda avatar lab' }

export default function LabLayout({ children }: { children: ReactNode }) {
  return children
}
