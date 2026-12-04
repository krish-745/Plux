'use client'
/*
 * The command palette: ⌘K (Ctrl K) opens it inside the chat sidebar, never over the whole page. A search field, the
 * commands in groups, ↑↓ to move, Enter to run, Esc to close. The pane is the design system's GlassDialog, inline:
 * only the sidebar behind it dims and blurs (--scrim-blur); the rest of the page stays as it is and usable.
 * Put it inside the sidebar's positioned box (position: relative).
 *
 *   const [open, setOpen] = useState(false)
 *   useCommandK(setOpen)
 *   <aside className="sidebar" style={{ position: 'relative' }}>
 *     …the conversation…
 *     <CommandPalette open={open} onOpenChange={setOpen} groups={…} onRun={(c) => …} />
 *   </aside>
 */
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { DialogBackdrop } from '@ui-sdk/react/dialog'
import { GlassDialog, GlassDialogContent, GlassDialogTitle } from '@/base/glass'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import type { Command, CommandGroup } from './types'

/** Opens (and closes) the palette on ⌘K / Ctrl K anywhere on the page. */
export function useCommandK(setOpen: (fn: (open: boolean) => boolean) => void) {
  useEffect(() => {
    const on = (e: globalThis.KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen((o) => !o)
      }
    }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
  }, [setOpen])
}

/** The groups with only the commands whose words hold every word typed. */
export function filterCommands(groups: readonly CommandGroup[], query: string): CommandGroup[] {
  const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean)
  if (!words.length) return groups as CommandGroup[]
  return groups
    .map((g) => ({ ...g, items: g.items.filter((c) => words.every((w) => [c.label, ...(c.keywords ?? [])].join(' ').toLowerCase().includes(w))) }))
    .filter((g) => g.items.length)
}

export function CommandPalette({ open, onOpenChange, groups, onRun, placeholder = 'Type a command or search' }: { open: boolean; onOpenChange: (open: boolean) => void; groups: readonly CommandGroup[]; onRun: (c: Command) => void; placeholder?: string }) {
  return (
    <GlassDialog open={open} onOpenChange={(o) => onOpenChange(o)} modal="trap-focus">
      <DialogBackdrop data-glass-skip="" className="cht-pal-scrim" />
      <GlassDialogContent inline dim={0} className="cht-pt cht-pal">
        <GlassDialogTitle className="tw:sr-only">Commands</GlassDialogTitle>
        {open && <PaletteBody groups={groups} placeholder={placeholder} onRun={(c) => (onOpenChange(false), onRun(c))} />}
      </GlassDialogContent>
    </GlassDialog>
  )
}

/** The palette's inside, on its own: the field and the list. Also usable inline (Studio, tests). */
export function PaletteBody({ groups, onRun, placeholder = 'Type a command or search' }: { groups: readonly CommandGroup[]; onRun: (c: Command) => void; placeholder?: string }) {
  const [q, setQ] = useState('')
  const [at, setAt] = useState(0)
  const shown = useMemo(() => filterCommands(groups, q), [groups, q])
  const flat = useMemo(() => shown.flatMap((g) => g.items), [shown])
  const list = useId()
  const listRef = useRef<HTMLDivElement>(null)
  const cur = flat[Math.min(at, flat.length - 1)]
  const optId = (c: Command) => `${list}-${c.id}`

  useEffect(() => setAt(0), [q])
  useEffect(() => {
    if (!cur) return
    const el = listRef.current?.querySelector<HTMLElement>(`[id="${CSS.escape(optId(cur))}"]`)
    el?.scrollIntoView?.({ block: 'nearest' })
  })

  const onKey = (e: KeyboardEvent) => {
    if (!flat.length) return
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      const d = e.key === 'ArrowDown' ? 1 : -1
      setAt((i) => (Math.min(i, flat.length - 1) + d + flat.length) % flat.length)
    } else if (e.key === 'Enter' && cur) {
      e.preventDefault()
      onRun(cur)
    }
  }

  return (
    <div className="cht-pal-body">
      <label className="cht-pal-field">
        <Icon name="magnifier" size={17} />
        <input
          autoFocus
          role="combobox"
          aria-expanded="true"
          aria-controls={list}
          aria-activedescendant={cur ? optId(cur) : undefined}
          aria-label="Search commands"
          placeholder={placeholder}
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={onKey}
        />
      </label>
      <div id={list} ref={listRef} role="listbox" aria-label="Commands" className="cht-pal-list">
        {flat.length === 0 ? (
          <p className="cht-part-empty">No commands match “{q.trim()}”. Try a shorter word.</p>
        ) : (
          shown.map((g) => (
            <div key={g.id} role="group" aria-labelledby={`${list}-${g.id}-label`} className="cht-pal-group">
              <p id={`${list}-${g.id}-label`} className="cht-pal-label">
                {g.label}
              </p>
              {g.items.map((c) => {
                const on = c === cur
                return (
                  <div
                    key={c.id}
                    id={optId(c)}
                    role="option"
                    aria-selected={on}
                    data-highlighted={on ? '' : undefined}
                    className={cx('ui-menu-item cht-pal-item')}
                    onPointerMove={() => setAt(flat.indexOf(c))}
                    onClick={() => onRun(c)}
                  >
                    <Icon name={c.icon} size={16} />
                    <span className="ui-menu-text">{c.label}</span>
                    {c.keys && (
                      <span className="cht-pal-keys" aria-label={`Shortcut ${c.keys.join(' ')}`}>
                        {c.keys.map((k) => (
                          <kbd key={k} className="ui-kbd">
                            {k}
                          </kbd>
                        ))}
                      </span>
                    )}
                  </div>
                )
              })}
            </div>
          ))
        )}
      </div>
      <p className="cht-pal-foot" aria-hidden="true">
        <span>
          <kbd className="ui-kbd">↑</kbd>
          <kbd className="ui-kbd">↓</kbd> to move
        </span>
        <span>
          <kbd className="ui-kbd">Enter</kbd> to run
        </span>
        <span>
          <kbd className="ui-kbd">Esc</kbd> to close
        </span>
      </p>
    </div>
  )
}
