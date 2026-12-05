/** The one "Save to notebook" control (NB-01), the same label and icon on every page. */
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { hideUnbuilt } from '@/base/demoFlags'
import { whyNot } from '@/riffs/notebook/v1/api'
import { isKept, kept, loadKept, saveToNotebook, type NbItem } from './notebookSave'
import { isUnsent, notebook } from '@/mvp/notebook'

/**
 * `locked`: a timed mock or a check is running, so nothing shows (NB-04, NB-06). `sample`: the page is showing sample
 * data, which never posts: hidden in the demo build, disabled with the reason otherwise.
 */
export default function SaveToNotebook({ item, sample, locked, className }: { item: NbItem; sample?: boolean; locked?: boolean; className?: string }) {
  useTrack(kept, notebook)
  const [busy, setBusy] = useState(false)
  useEffect(() => { if (!sample && !locked) void loadKept().catch(() => {}) }, [sample, locked])
  if (locked || (sample && hideUnbuilt)) return null
  const done = !sample && isKept(item.source)
  const waiting = !sample && !done && isUnsent(item.source)
  const go = async () => {
    setBusy(true)
    try {
      const r = await saveToNotebook(item, { sample })
      if (r === 'queued') toast('Not saved yet', { description: 'It is in your notebook here and keeps trying until it is saved.' })
      else if (r === 'saved') toast('Saved to your notebook', { description: item.skill ? `Under ${item.skill}` : 'In Loose, until it has a skill' })
    } catch (e) {
      toast(whyNot(e), { description: 'It is not in your notebook. Try again.' })
    } finally { setBusy(false) }
  }
  return (
    <button type="button" className={cx('pill small ghosted', className)} disabled={sample || busy || done || waiting} aria-live="polite" title={sample ? 'This is sample data, so it can’t be saved' : undefined} onClick={go}>
      <Icon name={done ? 'check' : 'book'} size={14} /> {done ? 'Saved' : waiting ? 'Not saved yet' : 'Save to notebook'}
    </button>
  )
}
