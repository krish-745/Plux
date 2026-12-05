'use client'
/**
 * Strict live mode (NEXT_PUBLIC_STRICT_LIVE=1, api/client.ts): when a live call fails the page shows this plain card
 * instead of sample data. Mount it once per page; it renders nothing unless strict mode is on and a call has failed.
 *   <LoadError what="your day" onRetry={reload} />
 */
import { useEffect, useId, useState, useSyncExternalStore } from 'react'
import { missed, strictLive } from './client'

const none: readonly string[] = []

/* Some screens render their page more than once (kept pages, shells), so only the first mounted card draws. */
const mounted: string[] = []
const watchers = new Set<() => void>()
const ping = () => watchers.forEach((w) => w())
function useIsFirst(): boolean {
  const id = useId()
  const [first, setFirst] = useState(false)
  useEffect(() => {
    mounted.push(id)
    const check = () => setFirst(mounted[0] === id)
    watchers.add(check)
    ping()
    return () => { mounted.splice(mounted.indexOf(id), 1); watchers.delete(check); ping() }
  }, [id])
  return first
}

export default function LoadError({ what, onRetry }: { what: string; onRetry?: () => void }) {
  const list = useSyncExternalStore(missed.subscribe, missed.get, () => none)
  const first = useIsFirst()
  if (!first || !strictLive() || !list.length) return null
  const retry = () => { missed.clear(); if (onRetry) onRetry(); else location.reload() }
  return (
    <div role="alert" data-load-error
      style={{ position: 'fixed', inset: 0, zIndex: 3000, display: 'grid', placeItems: 'center', background: 'rgba(10,10,14,.6)', padding: 16 }}>
      <div style={{ maxWidth: 420, padding: '20px 22px', borderRadius: 16, background: '#fff', color: '#1d1d22', font: '500 15px/1.45 system-ui, sans-serif', boxShadow: '0 12px 40px rgba(0,0,0,.35)' }}>
        <p style={{ margin: 0 }}>Could not load {what}.</p>
        <p style={{ margin: '6px 0 14px', font: '400 12px/1.4 system-ui, sans-serif', opacity: 0.65 }} data-load-error-labels>{list.join(', ')}</p>
        <button type="button" onClick={retry} style={{ padding: '8px 18px', borderRadius: 999, border: 0, background: '#1d1d22', color: '#fff', font: 'inherit', cursor: 'pointer' }}>Retry</button>
      </div>
    </div>
  )
}
