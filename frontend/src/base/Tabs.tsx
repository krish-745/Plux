/** A segmented control with the transitions.dev sliding pill, on ui-sdk's SegmentedControl (a radio group: arrow keys, one tab stop). */
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { cx } from './cx'

export default function Tabs({ options, value, onChange, label, quiet }: { options: { id: string; label: string }[]; value: string; onChange: (id: string) => void; label: string; quiet?: boolean }) {
  return (
    <SegmentedControl className={cx('t-tabs', { quiet })} aria-label={label} value={value} onValueChange={(v) => v != null && v !== value && onChange(v)}>
      <SegmentedControlIndicator className="t-tabs-pill" />
      {options.map((o) => (
        <SegmentedControlItem key={o.id} value={o.id} className="t-tab">
          {o.label}
        </SegmentedControlItem>
      ))}
    </SegmentedControl>
  )
}
