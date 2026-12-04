'use client'
import dynamic from 'next/dynamic'

/* Client only: the screens read localStorage, the window and the pointer from their first line, as the Vite SPA did. */
const App = dynamic(() => import('@/base/App'), { ssr: false })

export default function Page() {
  return <App />
}
