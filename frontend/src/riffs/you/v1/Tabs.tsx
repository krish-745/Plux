/**
 * Plux's side uses one tab style everywhere (its parts, Record's terms): the design system's text tabs (ui.css
 * .ui-tabs-*) on ui-sdk's Tabs, so the underline slides from tab to tab on the system's stretch, never jumps.
 */
import type { ReactNode } from 'react'
import { Tabs, TabsIndicator, TabsList, TabsTab } from '@ui-sdk/react/tabs'
import { cx } from '@/base/cx'

export interface TabItem<T extends string> { value: T; label: ReactNode; disabled?: boolean; className?: string }

export default function UnderTabs<T extends string>({ items, value, onChange, label, className }: {
  items: TabItem<T>[]
  value: T
  onChange: (v: T) => void
  label: string
  className?: string
}) {
  return (
    <Tabs value={value} onValueChange={(v) => v != null && onChange(v as T)}>
      <TabsList className={cx('ui-tabs-list', className)} aria-label={label}>
        {items.map((t) => (
          <TabsTab key={t.value} value={t.value} disabled={t.disabled} className={cx('ui-tab', t.className)}>{t.label}</TabsTab>
        ))}
        <TabsIndicator className="ui-tabs-ind" />
      </TabsList>
    </Tabs>
  )
}
