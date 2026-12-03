/*
 * Studio: the Liquid Glass control layer (src/base/glass), every adopted part with its states. Glass is for controls;
 * the section itself is matte card stock, like every card. Hover and press are live; pending, loading and disabled
 * are pinned so they can be compared side by side.
 */
import { useState } from 'react'
import Icon from '@/base/Icon'
import {
  GlassActionButton,
  GlassButton,
  GlassDropdownMenu,
  GlassDropdownMenuContent,
  GlassDropdownMenuItem,
  GlassDropdownMenuSeparator,
  GlassDropdownMenuTrigger,
  GlassPopover,
  GlassPopoverClose,
  GlassPopoverContent,
  GlassPopoverDescription,
  GlassPopoverTitle,
  GlassPopoverTrigger,
  GlassSelect,
  GlassSlideToConfirm,
  GlassTabs,
  sweepInto,
  toast
} from '@/base/glass'
import './glass-lab.css'

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms))
const TABS = [
  { value: 'today', label: 'Today' },
  { value: 'plan', label: 'Plan' },
  { value: 'you', label: 'You' }
] as const
const HOURS = [
  { value: '1', label: '1 hour a day' },
  { value: '2', label: '2 hours a day' },
  { value: '3', label: '3 hours a day' },
  { value: 'w', label: 'Weekends only' }
]

export default function GlassLab() {
  const [tab, setTab] = useState<(typeof TABS)[number]['value']>('today')
  const [say, setSay] = useState('')
  return (
    <section className="ds-sec gl-lab glass-demo" data-testid="glass-lab">
      <h2>Glass controls</h2>
      <p className="ds-note">
        Liquid Glass (MIT) on our tokens. Glass is for things you press: buttons, toasts, tabs, menus, the slide. Cards, panes and the Board stay matte. Every <code>.pill</code> in /mvp is glass now; these are
        the kit&rsquo;s own parts.
      </p>

      <div className="gl-grid">
        <span />
        {['Rest', 'Small', 'Large', 'Loading', 'Disabled'].map((h) => (
          <span key={h} className="ds-head">
            {h}
          </span>
        ))}

        <span className="ds-rung">Key</span>
        <GlassButton material="tinted" className="gl-key" icon={<Icon name="arrow" size={18} />}>
          Start · 10 min
        </GlassButton>
        <GlassButton material="tinted" className="gl-key" size="sm">
          Small
        </GlassButton>
        <GlassButton material="tinted" className="gl-key" size="lg">
          Large
        </GlassButton>
        <GlassButton material="tinted" className="gl-key" aria-busy="true" data-pending="" icon={<span data-glass-spin="" style={{ display: 'inline-flex' }}><Icon name="cycle" size={18} /></span>}>
          Saving
        </GlassButton>
        <GlassButton material="tinted" className="gl-key" disabled>
          Disabled
        </GlassButton>

        <span className="ds-rung">Clear</span>
        <GlassButton>Something else</GlassButton>
        <GlassButton size="sm">Small</GlassButton>
        <GlassButton size="lg">Large</GlassButton>
        <GlassButton aria-busy="true" data-pending="" icon={<span data-glass-spin="" style={{ display: 'inline-flex' }}><Icon name="cycle" size={18} /></span>}>
          Saving
        </GlassButton>
        <GlassButton disabled>Disabled</GlassButton>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Action</span>
        <GlassActionButton material="tinted" className="gl-key" pendingLabel="Saving" successLabel="Saved" resetAfter={1800} onAction={() => wait(1400)}>
          Save the plan
        </GlassActionButton>
        <GlassActionButton pendingLabel="Checking" successLabel="Proven" resetAfter={1800} onAction={() => wait(1000)}>
          Check my answer
        </GlassActionButton>
        <small className="gl-hint">Press: the arrow melts into the glass, spins while it works, and lands as a check.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Slide</span>
        <div className="gl-slide">
          <GlassSlideToConfirm size="sm" fillClassName="fa-slide-fill" successLabel="Forgotten" resetAfter={1600} onConfirm={() => wait(600)}>
            Slide to forget all
          </GlassSlideToConfirm>
        </div>
        <div className="gl-slide">
          <GlassSlideToConfirm size="sm" errorLabel="Didn’t go through" resetAfter={1600} onConfirm={() => wait(600).then(() => Promise.reject(new Error('offline')))}>
            Slide to share (fails)
          </GlassSlideToConfirm>
        </div>
        <div className="gl-slide">
          <GlassSlideToConfirm size="sm" disabled onConfirm={() => {}}>
            Slide (disabled)
          </GlassSlideToConfirm>
        </div>
        <small className="gl-hint">Hold and drag, for what can&rsquo;t be undone. Arrow keys work too.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Tabs</span>
        <GlassTabs aria-label="Place" options={TABS} value={tab} onValueChange={setTab} />
      </div>

      <div className="ds-row">
        <span className="ds-rung">Select</span>
        <div className="gl-select">
          <GlassSelect label="Time each day" options={HOURS} defaultValue="2" />
        </div>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Menu</span>
        <GlassDropdownMenu>
          <GlassDropdownMenuTrigger>
            More <Icon name="chev" size={14} style={{ rotate: '90deg' }} />
          </GlassDropdownMenuTrigger>
          <GlassDropdownMenuContent>
            <GlassDropdownMenuItem onSelect={() => setSay('Moved to next week')}>Move to next week</GlassDropdownMenuItem>
            <GlassDropdownMenuItem onSelect={() => setSay('Marked as known')}>I know this already</GlassDropdownMenuItem>
            <GlassDropdownMenuSeparator />
            <GlassDropdownMenuItem destructive onSelect={() => setSay('Dropped')}>
              Drop this card
            </GlassDropdownMenuItem>
          </GlassDropdownMenuContent>
        </GlassDropdownMenu>
        <span className="ds-rung">Popover</span>
        <GlassPopover>
          <GlassPopoverTrigger>Why this?</GlassPopoverTrigger>
          <GlassPopoverContent>
            <GlassPopoverTitle>Recursion comes first</GlassPopoverTitle>
            <GlassPopoverDescription>Trees and DP both lean on it, and your last check on it was 9 days ago.</GlassPopoverDescription>
            <GlassPopoverClose>Got it</GlassPopoverClose>
          </GlassPopoverContent>
        </GlassPopover>
        {say && (
          <small className="gl-hint" role="status">
            {say}
          </small>
        )}
      </div>

      <div className="ds-row">
        <span className="ds-rung">Toast</span>
        <GlassButton size="sm" onClick={() => toast('Recursion kept fresh', { description: 'Next check in about a week' })}>
          Plain
        </GlassButton>
        <GlassButton size="sm" onClick={() => toast.success('Card proven', { description: 'Backend engineer, now 33%' })}>
          Done
        </GlassButton>
        <GlassButton size="sm" onClick={() => toast('Moved to Thursday', { description: 'Graphs, 25 min', action: { label: 'Undo', onAction: () => toast('Back on Wednesday') } })}>
          With Undo
        </GlassButton>
        <GlassButton size="sm" onClick={() => toast.promise(wait(1600), { loading: 'Making your lesson', success: 'Lesson ready', error: 'Didn’t make it' })}>
          Working
        </GlassButton>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Sweep</span>
        <GlassButton size="sm" onClick={() => sweepInto(() => {})}>
          From below
        </GlassButton>
        <GlassButton size="sm" onClick={(e) => sweepInto(() => {}, { from: e.currentTarget })}>
          Out of this button
        </GlassButton>
        <GlassButton size="sm" onClick={() => sweepInto(() => {}, { from: 'left' })}>
          Hand-over (left)
        </GlassButton>
        <small className="gl-hint">
          <code>sweepInto(change, opts)</code>: the onboarding enters the app with it. Reduced motion or no WebGL2: the page just turns.
        </small>
      </div>
    </section>
  )
}
