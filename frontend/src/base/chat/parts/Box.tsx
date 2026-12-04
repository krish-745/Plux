'use client'
/*
 * The tool-call box's shape (chat/tools.tsx ToolBox, after the reference recording), for the parts that report Plux's
 * work: retrieval and the plan. A bordered 14px box; its head stacks the icons, says what is happening, ends with a
 * meta and a chevron. Open while it works, folded otherwise; once the student taps, their choice wins.
 */
import { useId, useState, type ReactNode } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'

export function PartBox({ icons, title, shine, meta, end, open: auto, label, className, children }: { icons: string[]; title: string; shine?: boolean; meta?: string; end?: ReactNode; open: boolean; label?: string; className?: string; children?: ReactNode }) {
  const [mine, setMine] = useState<boolean | null>(null)
  const open = !!children && (mine ?? auto)
  const body = useId()
  const head = (
    <>
      <span className="cht-pbox-stack" aria-hidden="true">
        {[...new Set(icons)].slice(0, 4).map((i) => (
          <span key={i} className="cht-pbox-chip">
            <Icon name={i} size={12} />
          </span>
        ))}
      </span>
      <span key={title} className={cx('cht-pbox-title', { 'cht-shine': shine })}>
        {title}
      </span>
      <span className="cht-pbox-end">
        {end}
        {meta && <span className="cht-pbox-meta">{meta}</span>}
        {children && <Icon name="chev" size={12} className={cx('cht-pbox-caret', { open })} />}
      </span>
    </>
  )
  return (
    <section className={cx('cht-pt cht-pbox', className)} data-open={open} aria-label={label ?? title} aria-busy={!!shine}>
      {children ? (
        <button type="button" className="cht-pbox-head" aria-expanded={open} aria-controls={body} onClick={() => setMine(!open)}>
          {head}
        </button>
      ) : (
        <div className="cht-pbox-head is-still" role="status">
          {head}
        </div>
      )}
      {children && (
        <div id={body} className="cht-pbox-body" data-open={open} inert={!open}>
          <div>
            <ol className="cht-pbox-rows">{children}</ol>
          </div>
        </div>
      )}
    </section>
  )
}
