'use client'
import dynamic from 'next/dynamic'

/* The PRD's MVP on the same screens: the prototype plus what the MVP adds (src/mvp/). Client only, like `/`. */
const App = dynamic(() => import('@/base/App'), { ssr: false })

export default function Page() {
  return <App mvp />
}
