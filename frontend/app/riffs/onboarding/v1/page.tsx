'use client'
import dynamic from 'next/dynamic'

/* Riff v1, the archive: the onboarding as it stood on /mvp when riffs began (4 Dec 2026). It opens the real
   /mvp app on its onboarding place, so it is exactly what /mvp#welcome shows. Never edit. */
const App = dynamic(
  () => {
    if (typeof window !== 'undefined' && location.hash !== '#welcome') history.replaceState(null, '', '#welcome')
    return import('@/base/App')
  },
  { ssr: false }
)

export default function Page() {
  return <App mvp />
}
