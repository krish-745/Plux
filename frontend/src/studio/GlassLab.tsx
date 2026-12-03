/*
 * Studio: the Liquid Glass control layer (src/base/glass), every adopted part with its states. Glass is for controls;
 * the section itself is matte card stock, like every card. Hover and press are live; pending, loading and disabled
 * are pinned so they can be compared side by side.
 */
import { useState } from 'react'
import Icon from '@/base/Icon'
import {
  GlassActionButton,
  GlassBadge,
  GlassButton,
  GlassCard,
  GlassCheckbox,
  GlassDialog,
  GlassDialogClose,
  GlassDialogContent,
  GlassDialogDescription,
  GlassDialogFooter,
  GlassDialogTitle,
  GlassDialogTrigger,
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
  GlassSlider,
  GlassSwitch,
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
  const [memory, setMemory] = useState(true)
  const [nudges, setNudges] = useState(false)
  const [fig, setFig] = useState(true)
  const [hours, setHours] = useState(2)
  return (
    <section className="ds-sec gl-lab glass-demo" data-testid="glass-lab">
      <h2>Glass controls</h2>
      <p className="ds-note">
        Liquid Glass (MIT) on our tokens. Glass is for what you press and for what floats over the page for a moment: buttons, switches, toasts, menus, badges, dialogs. The cards, panes and Board you work on
        stay matte. Every <code>.pill</code> in /mvp is glass now; these are the kit&rsquo;s own parts, each with where it lives in the app.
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
        <span className="ds-rung">Switch</span>
        <GlassSwitch size="sm" label="Memory" checked={memory} onChange={setMemory} />
        <GlassSwitch size="sm" label="Nudges" checked={nudges} onChange={setNudges} />
        <GlassSwitch size="sm" label="Disabled" checked disabled />
        <small className="gl-hint">On You: Memory on or paused. Use a switch only where it takes effect at once.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Checkbox</span>
        <GlassCheckbox size="sm" label="Needs a figure only" checked={fig} onChange={setFig} />
        <GlassCheckbox size="sm" shape="circle" label="Round" checked />
        <GlassCheckbox size="sm" label="Disabled" disabled />
        <small className="gl-hint">On Admin: the question bank&rsquo;s filter. For choices that are sent together, not at once.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Slider</span>
        <div className="gl-range">
          <GlassSlider size="sm" min={1} max={6} step={1} value={hours} onChange={setHours} startIcon="none" endIcon="none" showValue label="Hours a day" />
        </div>
        <small className="gl-hint">In the Studio rooms: button height. The thumb turns to glass only while it is held.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Badge</span>
        <span className="gl-badge-host">
          <GlassBadge className="gl-badge">I&rsquo;d pick this</GlassBadge>
        </span>
        <span className="gl-badge-host">
          <GlassBadge flow className="gl-badge">New</GlassBadge>
        </span>
        <small className="gl-hint">On the Fork: the path Plux would pick. Still by default; <code>flow</code> runs the text through the glass, for one badge at most.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Dialog</span>
        <GlassDialog alert>
          <GlassDialogTrigger size="sm">Forget everything</GlassDialogTrigger>
          <GlassDialogContent>
            <GlassDialogTitle>Forget all 12?</GlassDialogTitle>
            <GlassDialogDescription>Out of every chat, summary and plan. This can&rsquo;t be undone.</GlassDialogDescription>
            <div className="gl-slide gl-slide-wide">
              <GlassSlideToConfirm size="sm" fillClassName="fa-slide-fill" successLabel="Forgotten" resetAfter={1600} onConfirm={() => wait(600)}>
                Slide to forget all
              </GlassSlideToConfirm>
            </div>
            <GlassDialogFooter>
              <GlassDialogClose>Keep them</GlassDialogClose>
            </GlassDialogFooter>
          </GlassDialogContent>
        </GlassDialog>
        <GlassDialog>
          <GlassDialogTrigger size="sm">Plain dialog</GlassDialogTrigger>
          <GlassDialogContent>
            <GlassDialogTitle>Move Graphs to Thursday?</GlassDialogTitle>
            <GlassDialogDescription>Your week stays at 10 hours. Recursion moves up a day.</GlassDialogDescription>
            <GlassDialogFooter>
              <GlassDialogClose>Not now</GlassDialogClose>
              <GlassDialogClose variant="solid" onClick={() => toast('Moved to Thursday')}>
                Move it
              </GlassDialogClose>
            </GlassDialogFooter>
          </GlassDialogContent>
        </GlassDialog>
        <small className="gl-hint">On You: Forget everything. Only for what can&rsquo;t be undone; anything undoable stays on the page with Undo.</small>
      </div>

      <div className="ds-row">
        <span className="ds-rung">Card</span>
        <div className="gl-card-stage">
          <GlassCard className="gl-card">
            <b>Floating pane</b>
            <small>The dialog&rsquo;s own glass. For a pane that floats over the page, never a card on the Board.</small>
          </GlassCard>
        </div>
      </div>

      <div className="ds-row gl-where">
        <span className="ds-rung">Confirm</span>
        <div className="gl-where-cols">
          <div>
            <b>On the button</b>
            <small>You pressed it and you&rsquo;re still looking at it: the button says it worked.</small>
            <GlassActionButton size="sm" pendingLabel="Saving" successLabel="Saved" resetAfter={1600} onAction={() => wait(900)}>
              Save marks
            </GlassActionButton>
          </div>
          <div>
            <b>A toast</b>
            <small>The result lands somewhere else, or it can be undone.</small>
            <GlassButton size="sm" onClick={() => toast.success('Bought: a streak freeze', { description: 'Your tier stays where it was.' })}>
              Buy for 40
            </GlassButton>
          </div>
          <div>
            <b>In the page</b>
            <small>It is the content: a verdict, a reply, what changed in your plan.</small>
            <span className="gl-inline">Right. The base case stops it.</span>
          </div>
        </div>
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
          <code>sweepInto(change, opts)</code>: only for the big moments, entering the app and picking your path on the Fork. Ordinary screen changes keep their own fade. Reduced motion or no WebGL2: the page
          just turns.
        </small>
      </div>
    </section>
  )
}
