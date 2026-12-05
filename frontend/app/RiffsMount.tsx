'use client'
import { usePathname } from 'next/navigation'
import { useEffect, useState, type ComponentType } from 'react'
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
  /* DialKit, top right, on every riff (the riffs register their dials through useDials but never mounted the panel).
     Development only and loaded on demand, with its stylesheet, so the production build carries neither. */
  const [Dials, setDials] = useState<ComponentType<{ position: 'top-right'; theme: 'dark'; defaultOpen: boolean }> | null>(null)
  useEffect(() => {
    if (process.env.NODE_ENV !== 'development' || !pathname?.startsWith('/riffs/') || Dials) return
    void Promise.all([import('dialkit'), import('@/base/dialkit.css')]).then(([m]) => setDials(() => m.DialRoot))
  }, [pathname, Dials])
  return Dials && pathname?.startsWith('/riffs/') ? <Dials position="top-right" theme="dark" defaultOpen={false} /> : null
}
