'use client'
// From Liquid Glass UI (MIT, © 2026 Bilal Abdullah Gürşen, github.com/bilalgursen/liquid-glass; see frontend/LICENSE). Adapted for Funda.

// GlassSelect — a select whose list is one body of liquid glass with its trigger: it swells out
// of the whole button, holds on by a neck that thins and snaps, and closes by the same motion
// played backwards (GlassPopup, `glass-popup.tsx`).
//
//   <GlassSelect label="Role" placeholder="Pick a role" options={[{ value: 'admin', label: 'Admin' }]} />
//
// UI SDK owns the behaviour (keyboard, typeahead, focus, the top layer, positioning, ARIA); the
// kit's engine owns the material. Needs @ui-sdk/core and @ui-sdk/react.
// Without WebGL2 it is a plain frosted list.

import Icon from '../Icon'
import { Select, SelectContent, SelectItem, SelectLabel, SelectList, SelectTrigger, SelectValue } from '@ui-sdk/react/select'
import type { CSSProperties, ReactNode } from 'react'

import { GlassPopupAnchor, GlassPopupSurface, useGlassPopup } from './glass-popup'

export type GlassSelectOption = { value: string; label: ReactNode; disabled?: boolean }

export type GlassSelectProps = {
  label: ReactNode
  options: GlassSelectOption[]
  value?: string | null
  defaultValue?: string | null
  onValueChange?: (value: string | null) => void
  placeholder?: string
  disabled?: boolean
  name?: string
  className?: string
}

export function GlassSelect({ label, options, value, defaultValue, onValueChange, placeholder, disabled, name, className = '' }: GlassSelectProps) {
  const popup = useGlassPopup({ matchWidth: true })
  const controlled = value !== undefined ? { value } : {}
  const initial = defaultValue !== undefined ? { defaultValue } : {}

  return (
    <Select
      {...controlled}
      {...initial}
      onValueChange={(next: unknown) => onValueChange?.((next as string | null) ?? null)}
      placeholder={placeholder}
      disabled={disabled}
      name={name}
    >
      <div className={`tw:flex tw:w-64 tw:max-w-full tw:flex-col tw:gap-2 ${className}`}>
        <SelectLabel className="tw:text-sm tw:font-medium tw:text-neutral-900 tw:dark:text-white">{label}</SelectLabel>
        <SelectTrigger
          data-glass-host=""
          className="tw:flex tw:h-12 tw:w-full tw:cursor-pointer tw:items-center tw:justify-between tw:rounded-full tw:border tw:border-black/10 tw:bg-white/60 tw:pr-4 tw:pl-5 tw:text-[15px] tw:font-medium tw:text-neutral-900 tw:outline-none tw:select-none tw:focus-visible:ring-2 tw:focus-visible:ring-(--accent) tw:focus-visible:ring-offset-2 tw:disabled:cursor-not-allowed tw:disabled:opacity-40 tw:dark:border-white/15 tw:dark:bg-white/10 tw:dark:text-white tw:data-[glass-tone=dark]:text-white tw:data-[glass-tone=light]:text-neutral-900"
        >
          <GlassPopupAnchor popup={popup} />
          <SelectValue />
          <Icon name="chev" size={16} className="tw:shrink-0 tw:opacity-60" style={{ rotate: '90deg' }} />
        </SelectTrigger>
      </div>
      <SelectContent
        data-glass-popup=""
        data-glass-skip=""
        sideOffset={12}
        className="tw:rounded-3xl tw:p-1.5 tw:text-[15px] tw:text-neutral-900 tw:outline-none tw:data-[glass-tone=dark]:text-white tw:data-[glass-tone=light]:text-neutral-900"
      >
        <GlassPopupSurface popup={popup} />
        <SelectList className="tw:max-h-72 tw:overflow-y-auto tw:rounded-[18px] tw:outline-none">
          {options.map((o, i) => (
            <SelectItem
              key={o.value}
              value={o.value}
              disabled={o.disabled}
              style={{ '--glass-i': i } as CSSProperties}
              className="tw:relative tw:flex tw:h-10 tw:cursor-pointer tw:items-center tw:rounded-2xl tw:px-3.5 tw:font-medium tw:outline-none tw:select-none tw:data-[disabled]:cursor-not-allowed tw:data-[disabled]:opacity-40 tw:data-[highlighted]:bg-black/8 tw:data-[selected]:font-semibold tw:dark:data-[highlighted]:bg-white/12"
            >
              {o.label}
            </SelectItem>
          ))}
        </SelectList>
      </SelectContent>
    </Select>
  )
}

export default GlassSelect
