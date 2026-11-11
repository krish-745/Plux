'use client'
import dynamic from 'next/dynamic'

/* Client only, like the main app: the avatar draws on a canvas from its first frame. */
const Lab = dynamic(() => import('@/funda/Lab'), { ssr: false })

export default function Page() {
  return <Lab />
}
