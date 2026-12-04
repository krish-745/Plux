'use client'
import { usePathname } from 'next/navigation'
import { useEffect } from 'react'
import { versions } from '@/riffs/versions'

/* visual-riffs: the version pager, bottom left. Development only, like Agentation: the production build drops it,
   so it never ships and makes no network call (PS section 5). Re-runs on route change to keep the marker right. */
export default function RiffsMount() {
  const pathname = usePathname()
  useEffect(() => {
    if (process.env.NODE_ENV !== 'development') return
    let destroy: (() => void) | undefined
    let gone = false
    import('visual-riffs').then(({ riffs }) => {
      if (gone) return
      destroy = riffs({ theme: 'dark', mode: 'popover', search: true, quickLinks: false, showPagination: true, versions }).destroy
    })
    return () => {
      gone = true
      destroy?.()
    }
  }, [pathname])
  return null
}
