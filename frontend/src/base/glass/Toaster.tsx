'use client'
/*
 * The app's one toast stack: Liquid Glass's toaster on ui-sdk's page queue, so `toast()` from anywhere lands here.
 * Bottom centre, above the dock, where the student's eyes already are; the page leans in as one arrives.
 */
import { GlassToaster } from './glass-toast'
import { GLASS_OPTICS } from './GlassPills'

export { toast } from './glass-toast'

export default function Toaster() {
  return <GlassToaster side="bottom" align="center" offset={84} tint={0.5} optics={GLASS_OPTICS} labels={{ less: 'Show less', clear: 'Clear all' }} className="glass-toasts" />
}
