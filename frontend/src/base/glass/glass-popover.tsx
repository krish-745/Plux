'use client'
// From Liquid Glass UI (MIT, © 2026 Bilal Abdullah Gürşen, github.com/bilalgursen/liquid-glass; see frontend/LICENSE). Adapted for Funda.

// GlassPopover — a small surface its button unfolds into, right where the button is. The popover
// grows around the button (`over="edge"`: from its edge), thrown a little way by its own weight
// and coming up into place from below (`from="top"`: down from above),
// then settled. The button lets go of its label, its glass gives way to the card and the
// content fades up and comes into focus inside, moving with the glass. The light the press let in grows with it, and its shadow goes
// along. Closing is a calmer motion of its own: the content fades first, the surface slides back
// into the button, slowing as it lands, and the button's label comes back letter by letter
// (GlassPopup with `opening: 'morph'`, `glass-popup.tsx`).
//
//   <GlassPopover>
//     <GlassPopoverTrigger>Remind me</GlassPopoverTrigger>
//     <GlassPopoverContent>
//       <GlassPopoverTitle>Remind me</GlassPopoverTitle>
//       <GlassPopoverClose onClick={() => remind('1h')}>In an hour</GlassPopoverClose>
//       <GlassPopoverClose onClick={() => remind('tomorrow')}>Tomorrow morning</GlassPopoverClose>
//     </GlassPopoverContent>
//   </GlassPopover>
//
// UI SDK owns the behaviour (the top layer, positioning, focus, Escape, the outside press, ARIA);
// the kit's engine owns the material. Needs @ui-sdk/core and @ui-sdk/react.
// Without WebGL2 it is a plain frosted panel.

import { Popover, PopoverClose, PopoverContent, PopoverDescription, PopoverTitle, PopoverTrigger, type PopoverProps } from '@ui-sdk/react/popover'
import { useContext, type ComponentProps, type ReactNode } from 'react'

import { GlassPopupAnchor, GlassPopupContext, GlassPopupSurface, OVER_CENTER, OVER_EDGE, spellLabel, useGlassPopup } from './glass-popup'

export type GlassPopoverProps = PopoverProps & {
  /**
   * Which way the popover comes into place. `bottom` (default): the button is thrown up and the
   * popover comes up from below. `top`: the button is thrown down and it comes down from above.
   */
  from?: 'top' | 'bottom'
}

export type GlassPopoverTriggerProps = { children?: ReactNode; className?: string } & Omit<ComponentProps<typeof PopoverTrigger>, 'children' | 'className' | 'render'>

export type GlassPopoverContentProps = {
  children?: ReactNode
  className?: string
  /**
   * Where the popover lies over its button. `center` (default): around it, the button in its
   * middle. `edge`: from the button's own edge, growing away from it (see `side`).
   */
  over?: 'center' | 'edge'
  /** With `over="edge"`: which way the popover grows from its button, down (`bottom`) or up (`top`). It flips when there is no room. */
  side?: 'top' | 'bottom'
} & Omit<ComponentProps<typeof PopoverContent>, 'children' | 'className' | 'render' | 'side' | 'inline'>

export type GlassPopoverCloseProps = {
  /** `quiet`: a soft button in the popover's own tone. `solid`: the main action. */
  variant?: 'quiet' | 'solid'
  className?: string
} & Omit<ComponentProps<typeof PopoverClose>, 'className' | 'render'>

/**
 * The popover lies over its button, whatever the button's height: UI SDK keeps that height on the
 * content (`--anchor-height`). Edge on edge, it is pulled back by all of it, from whichever side
 * it landed on. Centred, by half of it and then by half of its own height. Always with a
 * transform: UI SDK places the box as if it had none, while a margin it would take for its own
 * error and undo the moment the button moves (a hover's swell), a button's height off.
 */
const OVER = {
  center: OVER_CENTER,
  edge: OVER_EDGE,
}

export function GlassPopover({ children, from = 'bottom', ...options }: GlassPopoverProps) {
  const popup = useGlassPopup({ opening: 'morph', from })
  return (
    <Popover {...options}>
      <GlassPopupContext.Provider value={popup}>{children}</GlassPopupContext.Provider>
    </Popover>
  )
}

/** The button that unfolds into the popover: Select's button, in Button's glass with its light and shadow. */
export function GlassPopoverTrigger({ children, className = '', ...rest }: GlassPopoverTriggerProps) {
  const popup = useContext(GlassPopupContext)
  return (
    <PopoverTrigger
      data-glass-host=""
      className={`tw:inline-flex tw:h-12 tw:shrink-0 tw:cursor-pointer tw:items-center tw:justify-center tw:gap-2 tw:rounded-full tw:border tw:border-black/10 tw:bg-white/60 tw:px-5 tw:text-[15px] tw:font-medium tw:whitespace-nowrap tw:text-neutral-900 tw:outline-none tw:select-none tw:focus-visible:ring-2 tw:focus-visible:ring-(--accent) tw:focus-visible:ring-offset-2 tw:disabled:cursor-not-allowed tw:disabled:opacity-40 tw:dark:border-white/15 tw:dark:bg-white/10 tw:dark:text-white tw:data-[glass-tone=dark]:text-white tw:data-[glass-tone=light]:text-neutral-900 tw:[&_svg]:size-4 tw:[&_svg]:shrink-0 ${className}`}
      {...rest}
    >
      {popup && <GlassPopupAnchor popup={popup} />}
      {/* One element: the label goes as the glass leaves, and its text comes back letter by letter. */}
      <span className="tw:inline-flex tw:items-center tw:gap-[inherit]">{spellLabel(children)}</span>
    </PopoverTrigger>
  )
}

/** The popover, around its button (`over="edge"`: from its edge) and centred on it unless `align` says otherwise. Its children are yours. Pass `sideOffset` to place it yourself. */
export function GlassPopoverContent({ children, className = '', over = 'center', side = 'bottom', align = 'center', sideOffset, ...rest }: GlassPopoverContentProps) {
  const popup = useContext(GlassPopupContext)
  return (
    <PopoverContent
      data-glass-popup=""
      data-glass-skip=""
      side={over === 'center' ? 'bottom' : side}
      align={align}
      sideOffset={sideOffset ?? 0}
      className={`tw:group/glass tw:w-72 tw:max-w-[calc(100vw-1rem)] tw:rounded-[26px] tw:p-4 tw:text-[15px] tw:text-neutral-900 tw:outline-none tw:data-[glass-tone=dark]:text-white tw:data-[glass-tone=light]:text-neutral-900 ${sideOffset === undefined ? OVER[over] : ''} ${className}`}
      {...rest}
    >
      {popup && <GlassPopupSurface popup={popup} />}
      {/* A group or a menu of your own inside the popover is not this popover's anchor. */}
      <GlassPopupContext.Provider value={null}>
        <div data-glass-list="" className="tw:flex tw:flex-col tw:gap-3">
          {children}
        </div>
      </GlassPopupContext.Provider>
    </PopoverContent>
  )
}

/** Names the popover (an `h2`). */
export function GlassPopoverTitle({ className = '', ...rest }: { className?: string } & Omit<ComponentProps<typeof PopoverTitle>, 'className' | 'render'>) {
  return <PopoverTitle className={`tw:px-1 tw:text-base tw:font-semibold tw:tracking-tight ${className}`} {...rest} />
}

/** Says what the popover is for (a `p`). */
export function GlassPopoverDescription({ className = '', ...rest }: { className?: string } & Omit<ComponentProps<typeof PopoverDescription>, 'className' | 'render'>) {
  return <PopoverDescription className={`tw:-mt-2 tw:px-1 tw:text-sm tw:leading-relaxed tw:opacity-70 ${className}`} {...rest} />
}

/** A button that closes the popover; `onClick` runs as it does. */
export function GlassPopoverClose({ variant = 'quiet', className = '', ...rest }: GlassPopoverCloseProps) {
  const look =
    variant === 'solid'
      ? 'tw:bg-neutral-900 tw:text-white tw:hover:bg-neutral-800 tw:group-data-[glass-tone=dark]/glass:bg-white tw:group-data-[glass-tone=dark]/glass:text-neutral-900 tw:group-data-[glass-tone=dark]/glass:hover:bg-neutral-200'
      : 'tw:bg-current/10 tw:hover:bg-current/15'
  return (
    <PopoverClose
      // A press lights the surface where it lands, as a choice in a menu does.
      data-glass-pick=""
      className={`tw:inline-flex tw:h-10 tw:shrink-0 tw:cursor-pointer tw:items-center tw:justify-center tw:gap-2 tw:rounded-full tw:px-5 tw:text-sm tw:font-semibold tw:whitespace-nowrap tw:outline-none tw:transition-[background-color,scale] tw:duration-150 tw:select-none tw:focus-visible:outline-2 tw:focus-visible:outline-offset-2 tw:focus-visible:outline-(--accent) tw:active:scale-[0.97] tw:[&_svg]:size-4 tw:[&_svg]:shrink-0 ${look} ${className}`}
      {...rest}
    />
  )
}

export default GlassPopover
