/**
 * The side sheet and the row that opens it (taste.md: "a row's detail opens in a side sheet from the right"). Grown out
 * of Today v2's rows (src/riffs/today/v2/Rows.tsx) so Plan, You and the rest share one: right, 480 px (720 when wide),
 * 16 px inset, radius 24, on a scrim; Escape, the scrim or Close leaves. Built on ui-sdk's Drawer.
 *
 *   SideSheet  the sheet alone, for anything that opens one (a link, a card, a trail stop).
 *   SheetRow   one line in a list: an icon tile, its one fact, a short state, at most one quick action beside it
 *              (never inside its button). Pressing it opens its sheet, which holds the evidence and every action, so
 *              the list never reflows. Hover fills the whole row, with no hairlines cutting through it.
 *
 *   ActRow     one line that is not a door: an icon tile, its one fact, a quiet why, and its own actions underneath
 *              (Accept, Undo). For a list whose rows are decided in place, such as the changes tray.
 *   RowGroup   a quiet label over a RowList, so a list reads in two or three groups, not one long stack.
 *
 * No eyebrow over the sheet's title (craft floor): the icon sits beside it instead.
 */
import type { CSSProperties, ReactNode } from 'react'
import { Drawer, DrawerBackdrop, DrawerClose, DrawerContent, DrawerTitle } from '@ui-sdk/react/drawer'
import Icon from './Icon'
import { cx } from './cx'
import './sheet.css'

export interface SideSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: ReactNode
  /** a Plux icon name, drawn in a small tinted tile beside the title */
  icon?: string
  /** any colour token, e.g. var(--c-lav); the icon tile and the row's tile take it */
  tint?: string
  /** 720 px instead of 480, for a sheet that holds a whole view (goals side by side, a paper's topics) */
  wide?: boolean
  children: ReactNode
  /** the sheet's actions, pinned to its foot */
  foot?: ReactNode
  className?: string
}

export function SideSheet({ open, onOpenChange, title, icon, tint, wide, children, foot, className }: SideSheetProps) {
  return (
    <Drawer side="end" open={open} onOpenChange={onOpenChange}>
      <DrawerBackdrop className="ui-sheet-scrim" />
      <DrawerContent className={cx('ui-sheet', wide && 'wide', className)} style={{ '--tint': tint ?? 'var(--soft)' } as CSSProperties}>
        <header className="ui-sheet-head">
          {icon && <span className="ui-sheet-ic" aria-hidden="true"><Icon name={icon} size={18} /></span>}
          <DrawerTitle className="ui-sheet-title">{title}</DrawerTitle>
          <DrawerClose className="ui-sheet-x" aria-label="Close"><Icon name="close" size={18} /></DrawerClose>
        </header>
        <div className="ui-sheet-body">{children}</div>
        {foot && <footer className="ui-sheet-foot">{foot}</footer>}
      </DrawerContent>
    </Drawer>
  )
}

export interface SheetRowProps {
  icon: string
  tint?: string
  title: ReactNode
  meta?: ReactNode
  /** a short state before the meta: On plan, Skipped, Proven (use .ui-dot for a coloured one) */
  status?: ReactNode
  /** the one quick action, beside the row */
  quick?: ReactNode
  dim?: boolean
  open: boolean
  onOpenChange: (open: boolean) => void
  /** the sheet's title; the row's own title when left out */
  heading?: ReactNode
  wide?: boolean
  children: ReactNode
  foot?: ReactNode
}

export function SheetRow({ icon, tint, title, meta, status, quick, dim, open, onOpenChange, heading, wide, children, foot }: SheetRowProps) {
  return (
    <li className={cx('ui-row', open && 'on', dim && 'dim', !!quick && 'has-quick')} style={{ '--tint': tint ?? 'var(--soft)' } as CSSProperties}>
      <button type="button" className="ui-row-main" aria-haspopup="dialog" aria-expanded={open} onClick={() => onOpenChange(true)}>
        <span className="ui-row-ic" aria-hidden="true"><Icon name={icon} size={18} /></span>
        <span className="ui-row-text">
          <span className="ui-row-title">{title}</span>
          {(meta || status) && <span className="ui-row-meta">{status && <span className="ui-row-status">{status}</span>}{meta}</span>}
        </span>
        <Icon name="chev" size={16} className="ui-row-chev" />
      </button>
      {quick && <span className="ui-row-quick">{quick}</span>}
      <SideSheet open={open} onOpenChange={onOpenChange} title={heading ?? title} icon={icon} tint={tint} wide={wide} foot={foot}>{children}</SideSheet>
    </li>
  )
}

/** A list of rows: no hairlines between them, 2 px apart. */
export const RowList = ({ children, className, label }: { children: ReactNode; className?: string; label?: string }) => (
  <ul className={cx('ui-rows', className)} aria-label={label}>{children}</ul>
)

/** A fact in a sheet: a quiet label over its value. Wrap several in <dl className="ui-facts">. */
export const Fact = ({ k, children }: { k: string; children: ReactNode }) => <div className="ui-fact"><dt>{k}</dt><dd>{children}</dd></div>

export interface ActRowProps {
  icon: string
  tint?: string
  title: ReactNode
  /** one quiet line under the title: who did it, or why */
  meta?: ReactNode
  /** the row's own actions, as `.pill.small`s; none leaves the row a plain fact */
  children?: ReactNode
  dim?: boolean
  className?: string
}

/** A row decided in place: its actions sit under its words, always there, so hover only fills the row and nothing moves. */
export function ActRow({ icon, tint, title, meta, children, dim, className }: ActRowProps) {
  return (
    <li className={cx('ui-row ui-act', dim && 'dim', className)} style={{ '--tint': tint ?? 'var(--soft)' } as CSSProperties}>
      <span className="ui-row-ic" aria-hidden="true"><Icon name={icon} size={18} /></span>
      <div className="ui-act-body">
        <span className="ui-act-title">{title}</span>
        {meta && <span className="ui-act-meta">{meta}</span>}
        {children && <div className="ui-act-acts">{children}</div>}
      </div>
    </li>
  )
}

/** A quiet label over a list. It is the list's name, so it takes no eyebrow styling and no number. */
export const RowGroup = ({ label, note, children }: { label: string; note?: ReactNode; children: ReactNode }) => (
  <section className="ui-group" aria-label={label}>
    <h3 className="ui-group-h">{label}{note != null && <span>{note}</span>}</h3>
    <RowList>{children}</RowList>
  </section>
)
