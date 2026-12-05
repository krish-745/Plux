/**
 * Edits made on the Notebook screen, for the changes tray (NAV-03, T297). A tiny module of its own so a Notebook riff's
 * store can report an edit without importing the whole /mvp notebook facade.
 */
import { proxy } from 'valtio/vanilla'

export interface NbEdit { id: string; block: string; before: string; after: string; state: 'done' | 'undone' }
export const edits = proxy({ list: [] as NbEdit[] })
/** A Notebook screen calls this after the server took an edit, so the tray lists it with Undo. */
export function recordEdit(block: string, before: string, after: string) {
  edits.list.push({ id: `nbe-${block}-${edits.list.length + 1}`, block, before, after, state: 'done' })
}

/** A Notebook screen tells the rest of the app that a block (by its source) was removed or brought back (NB-05). */
type Removal = (src: string, gone: boolean) => void
const watchers = new Set<Removal>()
export const onRemoval = (f: Removal) => (watchers.add(f), () => void watchers.delete(f))
export const noteRemoval = (src: string, gone: boolean) => watchers.forEach((f) => f(src, gone))
