'use client'
/**
 * Dev-only corner badge: how many live calls failed (or fell back to sample data) on this page, from the `missed`
 * store in api/client.ts. Mounted once in app/layout.tsx; renders nothing in a production build.
 */
import { usePathname } from 'next/navigation'
import { useEffect, useRef, useSyncExternalStore } from 'react'
import { missed } from './client'
import { hideUnbuilt } from '@/base/demoFlags'

const none: readonly string[] = []

export default function FallbackBadge() {
  const list = useSyncExternalStore(missed.subscribe, missed.get, () => none)
  const path = usePathname()
  /* a client-side move to another page starts from zero (the first load has nothing to forget) */
  const was = useRef(path)
  useEffect(() => { if (was.current !== path) { was.current = path; missed.clear() } }, [path])
  if (process.env.NODE_ENV === 'production' || hideUnbuilt) return null
  return (
    <div data-fallback-badge title={list.length ? `Fallbacks / failed live calls:\n${list.join('\n')}` : 'No fallbacks or failed live calls on this page'}
      style={{ position: 'fixed', right: 8, bottom: 8, zIndex: 2500, minWidth: 22, padding: '2px 7px', borderRadius: 999, textAlign: 'center', background: list.length ? '#b3261e' : 'rgba(30,30,35,.55)', color: '#fff', font: '600 11px/16px system-ui, sans-serif', opacity: list.length ? 1 : 0.6, pointerEvents: 'auto' }}>
      {list.length}
    </div>
  )
}
