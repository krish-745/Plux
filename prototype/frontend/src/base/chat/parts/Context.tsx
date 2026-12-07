'use client'
/*
 * Context: what Plux is looking at, as chips above the composer, each removable; and how much room is left in its
 * context as a small ring: no words beside it, they show on hover or focus (and are its accessible name). Removing a
 * chip offers Undo on the line itself.
 */
import type { CSSProperties } from 'react'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { roomWords } from './words'
import type { ContextItem } from './types'

export function ContextChips({ items, removed = [], onRemove, onUndo, canRemove }: { items: readonly ContextItem[]; removed?: readonly ContextItem[]; onRemove?: (c: ContextItem) => void; onUndo?: (c: ContextItem) => void; canRemove?: (c: ContextItem) => boolean }) {
  const last = removed[removed.length - 1]
  return (
    <div className="cht-pt cht-ctx" role="group" aria-label="What Plux can see">
      <span className="cht-ctx-lead">{items.length ? 'Plux can see' : 'Plux sees only this chat'}</span>
      {items.map((c) => (
        <span key={c.id} className="cht-chip cht-ctx-chip" data-kind={c.kind}>
          <Icon name={c.icon} size={13} />
          <span className="cht-ctx-name">{c.label}</span>
          {onRemove && (canRemove?.(c) ?? true) && (
            <button type="button" className="ghost cht-ghost-xs" aria-label={`Stop showing ${c.label}`} onClick={() => onRemove(c)}>
              <Icon name="close" size={11} />
            </button>
          )}
        </span>
      ))}
      {last && onUndo && (
        <button type="button" className="pill small ghosted cht-ctx-undo" onClick={() => onUndo(last)}>
          <Icon name="undo" size={13} />
          Undo
        </button>
      )}
    </div>
  )
}

/** How much of Plux's context this chat uses: a ring that fills. Its words ("About half used") are the hover tip and its name. */
export function ContextMeter({ used, total, className }: { used: number; total: number; className?: string }) {
  const { words, level } = roomWords(used, total)
  const pct = total > 0 ? Math.min(100, Math.round((used / total) * 100)) : 0
  return (
    <Tooltip delay={300}>
      <TooltipTrigger
        render={<span tabIndex={0} />}
        className={cx('cht-pt cht-ring', className)}
        data-level={level}
        role="meter"
        aria-label={`Context used: ${words}`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
        aria-valuetext={words}
        style={{ '--cht-pct': pct } as CSSProperties}
      >
        <i className="cht-ring-band" />
      </TooltipTrigger>
      <TooltipContent className="ui-tip" sideOffset={8}>
        {words}
      </TooltipContent>
    </Tooltip>
  )
}
