'use client'
/**
 * The shared "the server didn't answer" notice. Any screen that loads through liveOr() (api/client.ts) can mount
 * `<OfflineNotice />` once: it shows only while some call has fallen back to sample data, and says so in plain words.
 *   import OfflineNotice from '@/api/OfflineNotice'
 */
import { useSyncExternalStore } from 'react'
import { missed, strictLive } from './client'

const none: readonly string[] = []

export default function OfflineNotice({ className }: { className?: string }) {
  const list = useSyncExternalStore(missed.subscribe, missed.get, () => none)
  if (!list.length || strictLive()) return null // strict: <LoadError> speaks instead
  return (
    <div role="status" className={className} data-offline-notice
      style={className ? undefined : { position: 'fixed', top: 8, left: '50%', transform: 'translateX(-50%)', zIndex: 2000, maxWidth: 'min(92vw, 520px)', padding: '8px 14px', borderRadius: 12, background: '#fff4d6', color: '#5a3d00', border: '1px solid #e8c36a', font: '500 13px/1.35 system-ui, sans-serif', boxShadow: '0 4px 14px rgba(0,0,0,.15)' }}>
      Couldn’t reach the server — showing sample{list.length > 1 ? '' : ` (${list[0]})`}.
      {' '}<button type="button" onClick={() => location.reload()} style={{ all: 'unset', cursor: 'pointer', textDecoration: 'underline' }}>Try again</button>
    </div>
  )
}
