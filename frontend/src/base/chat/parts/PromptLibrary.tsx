'use client'
/*
 * Saved prompts: a popover from the composer's bar with a search field and the student's prompts. Picking one fills
 * the composer (it never sends). Inside a ChatProvider, `useFillComposer` writes through assistant-ui's composer.
 */
import { useEffect, useId, useMemo, useState, type KeyboardEvent } from 'react'
import { useAui } from '@assistant-ui/react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import Icon from '@/base/Icon'
import type { SavedPrompt } from './types'

/** Fills assistant-ui's composer with a prompt's text, for `onPick`. */
export function useFillComposer() {
  const aui = useAui()
  return (p: SavedPrompt) => aui.composer().setText(p.text)
}

export function PromptLibrary({ prompts, onPick, label = 'Prompts' }: { prompts: readonly SavedPrompt[]; onPick: (p: SavedPrompt) => void; label?: string }) {
  const [open, setOpen] = useState(false)
  return (
    <Popover open={open} onOpenChange={(o) => setOpen(o)}>
      <PopoverTrigger className="pill small ghosted cht-lib-trigger" aria-label="Saved prompts">
        <Icon name="book" size={15} />
        {label}
      </PopoverTrigger>
      <PopoverContent className="ui-pop cht-pt cht-lib" side="top" align="start" sideOffset={8}>
        {open && <PromptList prompts={prompts} onPick={(p) => (setOpen(false), onPick(p))} />}
      </PopoverContent>
    </Popover>
  )
}

export function PromptList({ prompts, onPick }: { prompts: readonly SavedPrompt[]; onPick: (p: SavedPrompt) => void }) {
  const [q, setQ] = useState('')
  const [at, setAt] = useState(0)
  const list = useId()
  const shown = useMemo(() => {
    const w = q.trim().toLowerCase()
    return w ? prompts.filter((p) => `${p.title} ${p.text} ${p.tag ?? ''}`.toLowerCase().includes(w)) : prompts
  }, [prompts, q])
  useEffect(() => setAt(0), [q])
  const cur = shown[Math.min(at, shown.length - 1)]
  const onKey = (e: KeyboardEvent) => {
    if (!shown.length) return
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      setAt((i) => (Math.min(i, shown.length - 1) + (e.key === 'ArrowDown' ? 1 : -1) + shown.length) % shown.length)
    } else if (e.key === 'Enter' && cur) {
      e.preventDefault()
      onPick(cur)
    }
  }
  return (
    <div className="cht-lib-body">
      <label className="cht-search cht-lib-search">
        <Icon name="magnifier" size={15} />
        <input
          autoFocus
          role="combobox"
          aria-expanded="true"
          aria-controls={list}
          aria-activedescendant={cur ? `${list}-${cur.id}` : undefined}
          aria-label="Search saved prompts"
          placeholder="Search your prompts"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={onKey}
        />
      </label>
      <div id={list} role="listbox" aria-label="Saved prompts" className="cht-lib-list">
        {prompts.length === 0 ? (
          <p className="cht-part-empty">No saved prompts yet. Star a message you send often and it lands here.</p>
        ) : shown.length === 0 ? (
          <p className="cht-part-empty">Nothing matches “{q.trim()}”.</p>
        ) : (
          shown.map((p) => (
            <div
              key={p.id}
              id={`${list}-${p.id}`}
              role="option"
              aria-selected={p === cur}
              data-highlighted={p === cur ? '' : undefined}
              className="ui-menu-item cht-lib-item"
              onPointerMove={() => setAt(shown.indexOf(p))}
              onClick={() => onPick(p)}
            >
              <span className="cht-lib-text">
                <b>{p.title}</b>
                <small>{p.text}</small>
              </span>
              {p.tag && <span className="cht-lib-tag">{p.tag}</span>}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
