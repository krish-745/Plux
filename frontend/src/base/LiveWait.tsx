'use client'
/**
 * Strict live mode (api/client.ts strictLive): what a place shows while the chosen student's own data is on its way,
 * in place of the page, so no sample line ever shows first. A failed load is <LoadError>'s to say, over this.
 *   {strictLive() && !loaded ? <LiveWait what="your day" /> : <Page />}
 */
export default function LiveWait({ what, compact }: { what: string; compact?: boolean }) {
  return (
    <div className="live-wait" role="status" aria-live="polite" data-live-wait
      style={{ minHeight: compact ? 96 : '60vh', display: 'grid', placeItems: 'center', color: 'var(--soft, rgba(244,241,236,.55))', font: '500 15px/1.4 var(--f-ui, system-ui), sans-serif' }}>
      Loading {what}
    </div>
  )
}
