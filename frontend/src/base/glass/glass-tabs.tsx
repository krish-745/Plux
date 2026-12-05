'use client'
// From Liquid Glass UI (MIT, © 2026 Bilal Abdullah Gürşen, github.com/bilalgursen/liquid-glass; see frontend/LICENSE). Adapted for Funda.

// GlassTabs — a segmented control whose selection slides as a liquid glass lens.
//
//   const [view, setView] = useState('week')
//   <GlassTabs
//     aria-label="Range"
//     value={view}
//     onValueChange={setView}
//     options={[{ value: 'day', label: 'Day' }, { value: 'week', label: 'Week' }, { value: 'month', label: 'Month' }]}
//   />
//
// Behaviour comes from UI SDK's segmented control: a radiogroup with one tab stop, arrow
// keys that move the selection, and a hidden radio per option so `name` submits with a
// form. Needs @ui-sdk/core and @ui-sdk/react. Colours come from the classes below:
// change `highlightClassName` to recolour the lens. COPY VERBATIM. MIT.

import { SegmentedControl, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import type { ReactNode } from 'react'

import { GlassLens } from './glass-lens'

export type GlassTabOption<T extends string> = { value: T; label: ReactNode; icon?: ReactNode; 'aria-label'?: string }

export type GlassTabsProps<T extends string> = {
  options: readonly GlassTabOption<T>[]
  value: T | null
  onValueChange: (value: T) => void
  'aria-label': string
  /** Submits the selected value under this name with the form around it. */
  name?: string
  size?: 'sm' | 'md' | 'lg'
  /** Classes of the selected (resting) pill; its background colour is the lens colour. */
  highlightClassName?: string
  className?: string
}

const sizes = {
  sm: 'tw:h-7 tw:px-3 tw:text-xs tw:gap-1.5 tw:[&_svg]:size-3.5',
  md: 'tw:h-8 tw:px-3.5 tw:text-[13px] tw:gap-1.5 tw:[&_svg]:size-4',
  lg: 'tw:h-10 tw:px-4 tw:text-sm tw:gap-2 tw:[&_svg]:size-4',
}

export function GlassTabs<T extends string>({
  options,
  value,
  onValueChange,
  name,
  size = 'md',
  highlightClassName = 'tw:bg-white tw:dark:bg-neutral-700',
  className = '',
  ...aria
}: GlassTabsProps<T>) {
  return (
    <SegmentedControl<T>
      aria-label={aria['aria-label']}
      value={value}
      onValueChange={(next) => {
        if (next !== null) onValueChange(next)
      }}
      name={name}
      data-glass-host=""
      className={`tw:relative tw:isolate tw:inline-flex tw:items-center tw:gap-1 tw:rounded-full tw:bg-black/[0.05] tw:p-1 tw:dark:bg-white/[0.08] ${className}`}
    >
      <GlassLens value={value} />
      {options.map((o) => {
        const selected = o.value === value
        return (
          <SegmentedControlItem
            key={o.value}
            value={o.value}
            aria-label={o['aria-label']}
            className={`tw:relative tw:inline-flex tw:cursor-pointer tw:items-center tw:justify-center tw:rounded-full tw:font-semibold tw:whitespace-nowrap tw:transition-colors tw:duration-200 tw:outline-none tw:[[data-glass-moving]_&]:transition-none tw:select-none tw:focus-visible:ring-2 tw:focus-visible:ring-(--accent) tw:[&_svg]:shrink-0 ${sizes[size]} ${
              selected
                ? 'tw:text-neutral-900 tw:dark:text-white tw:[[data-glass-traveling]_&]:text-neutral-500 tw:dark:[[data-glass-traveling]_&]:text-neutral-400'
                : 'tw:text-neutral-500 tw:hover:text-neutral-900 tw:dark:text-neutral-400 tw:dark:hover:text-white'
            }`}
          >
            {selected && (
              <span
                aria-hidden
                data-glass-highlight=""
                className={`tw:absolute tw:inset-0 tw:rounded-full tw:[[data-glass-moving]_&]:opacity-0 ${highlightClassName}`}
              />
            )}
            {o.icon && <span className="tw:relative tw:z-20 tw:flex">{o.icon}</span>}
            {o.label !== undefined && o.label !== null && o.label !== '' && <span className="tw:relative tw:z-20">{o.label}</span>}
          </SegmentedControlItem>
        )
      })}
    </SegmentedControl>
  )
}

export default GlassTabs
