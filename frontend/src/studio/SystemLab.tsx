'use client'
/**
 * #studio/system: Plux's design system as it stands, on ui-sdk. The tweaks on the left write CSS variables on this
 * page only, so a radius, a press, a curve or a speed can be judged on every part at once before it becomes a token.
 */
import AnswerChoices from '@/base/AnswerChoices'
import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'
import { Button } from '@ui-sdk/react/button'
import { Field, FieldControl, FieldDescription, FieldError, FieldLabel } from '@ui-sdk/react/field'
import { Progress, ProgressIndicator, ProgressLabel, ProgressTrack, ProgressValue } from '@ui-sdk/react/progress'
import {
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
  GlassBadge,
  GlassDropdownMenuTrigger,
  GlassSelect,
  GlassSlider,
  GlassSwitch,
  GlassTabs,
  toast
} from '@/base/glass'
import GlassLab from './GlassLab'
import ChatLab from './ChatLab'
import ChatPartsLab from './ChatPartsLab'
import { Toggle } from '@ui-sdk/react/toggle'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import { HandWrite } from '../base/HandWrite'
import Count from '@/base/Count'
import SwapText from '@/base/SwapText'
import Icon from '@/base/Icon'
import { ActRow, RowGroup } from '@/base/Sheet'
import ArenaNotebookLab from './ArenaNotebookLab'
import LustreLab from './LustreLab'
import BlocksLab from './BlocksLab'

const EASES = {
  out: 'var(--m-out)',
  spring: 'var(--m-spring)',
  'spring-soft': 'var(--m-spring-soft)',
  snap: 'var(--m-snap)',
  settle: 'var(--ease-settle)',
  pop: 'var(--ease-pop)'
} as const
type Ease = keyof typeof EASES

const COLOURS = [
  ['--ground', 'Ground'],
  ['--paper', 'Paper'],
  ['--text', 'Text'],
  ['--soft', 'Soft'],
  ['--faint', 'Faint'],
  ['--brand-amber', 'Brand amber'],
  ['--c-pis', 'Pistachio'],
  ['--c-blue', 'Blue'],
  ['--c-lav', 'Lavender'],
  ['--c-mar', 'Marigold'],
  ['--primary', 'Primary'],
  ['--sky-3', 'Glow (sky)']
] as const

const VOICES = [
  { name: 'Wordmark', css: { fontSize: 40, fontWeight: 760, fontVariationSettings: "'ROND' 75" }, spec: '760 · ROND 75' },
  { name: 'Title', css: { fontSize: 30, fontWeight: 700, fontVariationSettings: 'var(--rond-title)' }, spec: '700 · title roundness' },
  { name: 'Label', css: { fontSize: 15, fontWeight: 640, fontVariationSettings: 'var(--rond-label)' }, spec: '640 · ROND 60' },
  { name: 'Text', css: { fontSize: 17, fontWeight: 420, fontVariationSettings: 'var(--rond-text)' }, spec: '420 · ROND 40' }
]

/** The type ramp and space scale in ui.css. Measured 2026-11-30: Today had 11 sizes and 20 spacing values. */
const RAMP = [
  ['--t-display', 40, 'Page titles'],
  ['--t-h1', 30, 'Screen headings'],
  ['--t-h2', 24, 'Big numbers, card titles'],
  ['--t-title', 20, 'Section and dialog titles'],
  ['--t-lead', 17, 'A lede, a big field'],
  ['--t-body', 15, 'Body, inputs, tabs'],
  ['--t-small', 14, 'Labels, menus, controls'],
  ['--t-caption', 12.5, 'Hints, errors, meta'],
  ['--t-micro', 11, 'Badges, kbd, uppercase labels']
] as const
const SPACE = [2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 56]

/** The controls moved to ui-sdk and the ones that retain their own behavior. */
const PORT = [
  { where: 'Tabs.tsx', now: 'GlassTabs on /mvp', to: 'Tabs', note: 'Arrow keys and a single tab stop' },
  { where: 'TimeChips, VoicePick, ForkScreen, YouScreen', now: 'Radio groups', to: 'Radio', note: 'Arrow keys and selected states' },
  { where: 'OnboardingScreen, OutsideStep', now: 'SDK controls', to: 'Radio, Switch, Checkbox', note: 'Keyboard selection and form support' },
  { where: 'CheckSheet, LearnBoard', now: 'SDK dialogs', to: 'Dialog', note: 'The check traps focus. The side question leaves focus in the composer.' },
  { where: 'holo OpenCard, Pack', now: 'SDK dialogs with custom motion', to: 'Dialog', note: 'The card flies home and the pack waits for the tear.' },
  { where: '.pill buttons', now: '<button className="pill">', to: 'Button', note: 'Pending state from a returned promise' },
  { where: 'Dev strip, Studio', now: 'Done', to: 'Menu (switcher)', note: 'Studio tabs stay links: they navigate' }
]

function Arrow() {
  return <Icon name="arrow" size={18} />
}

function Dial({ label, value, min, max, step, onChange }: { label: string; value: number; min: number; max: number; step: number; unit?: string; onChange: (v: number) => void }) {
  return (
    <div className="ds-dial">
      <GlassSlider size="sm" label={label} min={min} max={max} step={step} value={value} onChange={onChange} startIcon="none" endIcon="none" showValue />
    </div>
  )
}

function Seg({ label, items, value }: { label: string; items: string[]; value: string }) {
  const [on, setOn] = useState(value)
  return <GlassTabs aria-label={label} size="sm" options={items.map((m) => ({ value: m, label: m }))} value={on} onValueChange={setOn} />
}

const VIEWS = [
  { value: 'today', label: 'Today', say: 'One card is about to fade.' },
  { value: 'week', label: 'This week', say: 'Four sessions, 2 h 10 min.' },
  { value: 'all', label: 'All cards', say: '29 cards, 2 proven.' }
]

/** Tabs over a panel: the panel's words re-form in the glass letter motion. */
function TabsDemo() {
  const [v, setV] = useState('today')
  return (
    <div className="ds-tabs">
      <GlassTabs aria-label="Example" size="sm" options={VIEWS} value={v} onValueChange={setV} />
      <p className="ui-tabs-panel">
        <SwapText text={VIEWS.find((x) => x.value === v)!.say} />
      </p>
    </div>
  )
}

/** A labelled cell in a state matrix. */
function HandDemo() {
  const [n, setN] = useState(1)
  return (
    <button type="button" className="ds-hand" onClick={() => setN(n + 1)}>
      <HandWrite text={'Recursion: a function that calls itself on a smaller case → until the base case.'} size={30} width={560} seed={n} />
      <span style={{ fontFamily: 'var(--hand)', fontSize: 22 }}>Architects Daughter, static: 7 days left · 82% ready</span>
    </button>
  )
}

function Cell({ name, children }: { name: string; children: ReactNode }) {
  return (
    <figure className="ds-cell">
      <div>{children}</div>
      <figcaption>{name}</figcaption>
    </figure>
  )
}

export default function SystemLab() {
  const [radius, setRadius] = useState(24)
  const [press, setPress] = useState(0.97)
  const [speed, setSpeed] = useState(1)
  const [ease, setEase] = useState<Ease>('out')
  const [run, setRun] = useState(0)
  const [notify, setNotify] = useState(true)
  const [streak, setStreak] = useState(12)
  const [made, setMade] = useState(62)
  const [slash, setSlash] = useState(false)

  /* The `/` keycap goes down while the key is held. */
  useEffect(() => {
    const down = (e: KeyboardEvent) => e.key === '/' && setSlash(true)
    const up = (e: KeyboardEvent) => e.key === '/' && setSlash(false)
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  }, [])

  const vars = {
    '--r-card': `${radius}px`,
    '--ds-press': press,
    '--ds-speed': speed,
    '--ds-ease': EASES[ease]
  } as CSSProperties

  return (
    <div className="ds" style={vars}>
      <h1>Design system</h1>
      <p className="st-lede">Plux&rsquo;s tokens and parts. Controls are Liquid Glass on our tokens; fields, progress and tooltips are ui-sdk in our matte look. Tweak on the left; it changes this page only.</p>

      <div className="ds-cols">
        <aside className="ds-tweaks" aria-label="Tweaks">
          <h2>Tweaks</h2>
          <Dial label="Card radius" value={radius} min={8} max={40} step={1} unit="px" onChange={setRadius} />
          <Dial label="Press scale" value={press} min={0.9} max={1} step={0.01} onChange={setPress} />
          <Dial label="Motion speed" value={speed} min={0.25} max={2} step={0.25} unit="×" onChange={setSpeed} />
          <GlassSelect label="Curve" options={(Object.keys(EASES) as Ease[]).map((e) => ({ value: e, label: e === 'settle' || e === 'pop' ? `--ease-${e}` : `--m-${e}` }))} value={ease} onValueChange={(v) => v && setEase(v as Ease)} />
          <button className="pill small" onClick={() => (setRadius(24), setPress(0.97), setSpeed(1), setEase('out'))}>
            Reset
          </button>
          <p className="ds-hint">Speed scales every --m-* duration on this page, so a part can be watched slowly. Values that feel right go into the tokens.</p>
        </aside>

        <div className="ds-main">
          <BlocksLab />
          <section className="ds-sec">
            <h2>Light</h2>
            <p className="ds-note">One light, from below: the sky&rsquo;s glow catches the lower lip of anything raised. Hover turns the rim up; press tucks the part in and the lip goes dark. Left is the old top-lit rim, right is now.</p>
            <div className="ds-ab">
              <div className="ds-mat ds-mat-top">
                <small>A · top-lit (before)</small>
                <button className="pill">Something else</button>
                <button className="pill accent">
                  Start · 10 min <Arrow />
                </button>
              </div>
              <div className="ds-mat">
                <small>B · lit from below (now)</small>
                <button className="pill">Something else</button>
                <button className="pill accent">
                  Start · 10 min <Arrow />
                </button>
              </div>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Motion</h2>
            <p className="st-note">Each curve over the same distance. Press Play, then change the curve or speed. Toggles and indicators use <code>--m-spring</code>: one overshoot, settled inside 300 ms.</p>
            <div className="ds-curves" data-run={run % 2}>
              {(Object.keys(EASES) as Ease[]).map((e) => (
                <div key={e} className={`ds-lane${e === ease ? ' on' : ''}`}>
                  <small>{e}</small>
                  <i style={{ transitionTimingFunction: EASES[e] }} />
                </div>
              ))}
            </div>
            <button className="pill small" onClick={() => setRun((r) => r + 1)}>
              Play
            </button>
          </section>

          <LustreLab />

          <section className="ds-sec">
            <h2>Buttons</h2>
            <p className="ds-note">A ladder of four. The key is spent once per view; everything else steps down. Hover, press and Tab to see the live states; pending and disabled are fixed here.</p>
            <div className="ds-matrix">
              <span />
              {['Rest', 'Small', 'Press me', 'Pending', 'Disabled'].map((h) => (
                <span key={h} className="ds-head">
                  {h}
                </span>
              ))}
              {(
                [
                  ['Key', 'pill accent', 'Start · 10 min'],
                  ['Secondary', 'pill', 'Something else'],
                  ['Quiet', 'pill ghosted', 'Not now'],
                  ['Danger', 'pill danger', 'Drop this goal']
                ] as const
              ).map(([rung, cls, label]) => (
                <div className="ds-matrix-row" key={rung}>
                  <span className="ds-rung">{rung}</span>
                  <Button className={cls}>
                    {label}
                    {rung === 'Key' && <Arrow />}
                  </Button>
                  <Button className={`${cls} small`}>Small</Button>
                  <Button className={cls} onClick={() => new Promise((r) => setTimeout(r, 1600 * speed))}>
                    Save
                  </Button>
                  <button className={cls} data-pending="" aria-busy="true">
                    Saving
                  </button>
                  <Button className={cls} disabled>
                    Disabled
                  </Button>
                </div>
              ))}
            </div>
            <div className="ds-row">
              <span className="ds-rung">Toggle</span>
              <Toggle className="pill small" defaultPressed>
                On
              </Toggle>
              <Toggle className="pill small">Off</Toggle>
            </div>
          </section>

          <GlassLab />
          <ChatLab />
          <ChatPartsLab />

          <section className="ds-sec">
            <h2>Controls</h2>
            <p className="ds-note">The glass parts with their states. Glass on the control, the page under it matte; each part lifts into glass only while it is held.</p>
            <div className="ds-cells">
              <Cell name="Switch">
                <GlassSwitch size="sm" checked={notify} onChange={setNotify} label="Nudges" />
              </Cell>
              <Cell name="Off, disabled">
                <GlassSwitch size="sm" disabled label="Off" />
              </Cell>
              <Cell name="On, disabled">
                <GlassSwitch size="sm" disabled checked label="On" />
              </Cell>
              <Cell name="Checkbox">
                <GlassCheckbox size="sm" checked label="Done before" />
              </Cell>
              <Cell name="Unchecked">
                <GlassCheckbox size="sm" label="Not yet" />
              </Cell>
              <Cell name="Disabled">
                <GlassCheckbox size="sm" disabled label="Locked" />
              </Cell>
            </div>
            <div className="ds-row">
              <Seg label="Session length" items={['5 min', '10 min', '30 min', 'Other']} value="10 min" />
              <Seg label="Range" items={['Day', 'Week', 'Term']} value="Week" />
            </div>
            <TabsDemo />
            <div className="ds-grid2">
              <Dial label="Daily goal, minutes" value={made} min={0} max={100} step={1} onChange={setMade} />
            </div>
          </section>

          <section className="ds-sec">
            <h2>Fields</h2>
            <p className="ds-note">Wells are sunk into the stock like the time chips. Focus opens a soft ring; an error nudges the well once and says how to fix it.</p>
            <div className="ds-grid2">
              <Field className="ui-field">
                <FieldLabel className="ui-label">Your answer</FieldLabel>
                <FieldControl className="ui-input" placeholder="Say it in your own words" />
                <FieldDescription className="ui-hint">Plux grades it against the rubric, three times.</FieldDescription>
              </Field>
              <Field className="ui-field" invalid>
                <FieldLabel className="ui-label">Course code</FieldLabel>
                <FieldControl className="ui-input" defaultValue="CS 21O" aria-invalid="true" />
                <FieldError className="ui-error" match>
                  That has a letter O. Codes are like CS 210.
                </FieldError>
              </Field>
              <Field className="ui-field" disabled>
                <FieldLabel className="ui-label">Institute</FieldLabel>
                <FieldControl className="ui-input" defaultValue="Set by your admin" disabled />
              </Field>
              <Field className="ui-field">
                <FieldLabel className="ui-label">Note</FieldLabel>
                <FieldControl className="ui-textarea" render={<textarea />} placeholder="Write what you want to remember" />
              </Field>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Progress, loading, status</h2>
            <p className="ds-note">A paper fill revealed by clip-path. Loading is a band of the sky&rsquo;s light crossing a sunk shape. A changing number rolls: each digit is a reel that turns the right way round, and only the digits that changed move (RollingNumber). Words that change in place still re-form out of a blur (GlassTicker).</p>
            <div className="ds-grid2">
              <Progress className="ui-progress" value={made}>
                <ProgressLabel className="ui-progress-label">Making your lesson</ProgressLabel>
                <ProgressValue className="ui-progress-value" />
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
              <Progress className="ui-progress" value={null}>
                <ProgressLabel className="ui-progress-label">Reading your syllabus</ProgressLabel>
                <span className="ui-progress-value">step 2 of 4</span>
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
              <Progress className="ui-progress ui-meter" data-tone="good" value={80}>
                <ProgressLabel className="ui-progress-label">Explains the trade-off</ProgressLabel>
                <ProgressValue className="ui-progress-value" />
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
              <Progress className="ui-progress ui-meter" data-tone="warn" value={40}>
                <ProgressLabel className="ui-progress-label">Uses numbers from the case</ProgressLabel>
                <ProgressValue className="ui-progress-value" />
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
            </div>
            <div className="ds-skel" aria-label="Loading a card" role="status">
              <i className="ui-skeleton" style={{ width: 44, height: 44, borderRadius: 12 }} />
              <div>
                <i className="ui-skeleton" data-glyphs="" style={{ width: '60%', height: 14 }} />
                <i className="ui-skeleton" style={{ width: '38%', height: 12 }} />
              </div>
            </div>
            <div className="ds-row">
              <span className="ui-status" data-state="idle">Not started</span>
              <span className="ui-status" data-state="working">Grading</span>
              <span className="ui-status" data-state="needs">Needs you</span>
              <span className="ui-status" data-state="done">Proven</span>
              <span className="ui-status" data-state="failed">Didn’t save</span>
            </div>
            <div className="ds-row">
              <span className="ds-count" aria-label={`${streak} day streak`}>
                <Count value={streak} />
                <small>day streak</small>
              </span>
              <button className="pill small" onClick={() => setStreak((n) => n + 1)}>
                +1 day
              </button>
              <button className="pill small ghosted" onClick={() => setStreak(9)}>
                Reset
              </button>
              <span className="ds-kbds">
                Ask anything{' '}
                <kbd className="ui-kbd" data-down={slash ? '' : undefined}>
                  /
                </kbd>{' '}
                · places <kbd className="ui-kbd">1</kbd>–<kbd className="ui-kbd">6</kbd>
              </span>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Dock</h2>
            <p className="ds-note">The ask bar on /mvp. A count with a label says what it counts (a glass badge with the word); the place&rsquo;s resting line says what to ask here; the key presses while &ldquo;/&rdquo; is held.</p>
            <div className="ds-row">
              <span className="ds-rung">Count</span>
              <span className="gl-badge-host">
                <GlassBadge className="gl-badge">2 changes</GlassBadge>
              </span>
              <span className="ds-rung">Ask</span>
              <span className="ds-kbds">
                Ask what’s next <kbd className="ui-kbd" data-down={slash ? '' : undefined}>/</kbd>
              </span>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Overlays</h2>
            <p className="ds-note">The menu and dialog are glass, grown from their trigger. Tooltips are labels, so they stay matte, and wait 400 ms for the first; sweep along the row and the next ones open at once. Toasts stack; hover spreads them.</p>
            <div className="ds-row">
              <GlassDropdownMenu>
                <GlassDropdownMenuTrigger>Menu</GlassDropdownMenuTrigger>
                <GlassDropdownMenuContent>
                  <GlassDropdownMenuItem onSelect={() => toast('Swapped')}>Swap this card</GlassDropdownMenuItem>
                  <GlassDropdownMenuItem onSelect={() => toast('Moved to later today')}>Later today</GlassDropdownMenuItem>
                  <GlassDropdownMenuItem disabled>Never (locked by your plan)</GlassDropdownMenuItem>
                  <GlassDropdownMenuSeparator />
                  <GlassDropdownMenuItem destructive onSelect={() => toast('Skipped')}>
                    Skip
                  </GlassDropdownMenuItem>
                </GlassDropdownMenuContent>
              </GlassDropdownMenu>
              <GlassDialog>
                <GlassDialogTrigger>Dialog</GlassDialogTrigger>
                <GlassDialogContent>
                  <GlassDialogTitle>Move the OS sprint?</GlassDialogTitle>
                  <GlassDialogDescription>It shifts to Monday. Your mid-sem is in 19 days, so the plan still fits.</GlassDialogDescription>
                  <GlassDialogFooter>
                    <GlassDialogClose>Not this</GlassDialogClose>
                    <GlassDialogClose variant="solid" onClick={() => toast('Moved to Monday')}>
                      Approve
                    </GlassDialogClose>
                  </GlassDialogFooter>
                </GlassDialogContent>
              </GlassDialog>
              <span className="ds-tips" role="toolbar" aria-label="Tooltip group">
                {(
                  [
                    ['notes', 'Your notebook'],
                    ['board', 'Open the board'],
                    ['flame', 'Streak: 12 days'],
                    ['bell', 'Nudges are on']
                  ] as const
                ).map(([ic, tip]) => (
                  <Tooltip key={ic} delay={400}>
                    <TooltipTrigger className="pill small ds-icon" aria-label={tip}>
                      <Icon name={ic} size={18} />
                    </TooltipTrigger>
                    <TooltipContent className="ui-tip" sideOffset={8}>
                      {tip}
                    </TooltipContent>
                  </Tooltip>
                ))}
              </span>
            </div>
            <div className="ds-row">
              <span className="ds-rung">Toasts</span>
              <button className="pill small" onClick={() => toast('Recursion kept fresh', { description: 'Next check in about a week' })}>
                Plain
              </button>
              <button className="pill small" onClick={() => toast.success('Card proven', { description: 'Backend engineer, now 33%' })}>
                Done
              </button>
              <button className="pill small" onClick={() => toast.warning('Mid-sem in 6 days', { description: 'Two cards are still fading' })}>
                Needs you
              </button>
              <button className="pill small" onClick={() => toast.error('Didn’t save', { description: 'Your note is kept here. Try again.' })}>
                Failed
              </button>
              <button className="pill small" onClick={() => toast.loading('Making your lesson', { description: 'step 2 of 4' })}>
                Working
              </button>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Type and space</h2>
            <p className="st-note">One family, Allo. Nine sizes and eleven spaces, as tokens in ui.css. Today used 11 sizes (12 to 15.5 in half steps) and 20 spacing values before.</p>
            <div className="ds-ramp">
              {RAMP.map(([token, px, use]) => (
                <div key={token}>
                  <span style={{ fontSize: `var(${token})` }}>Keep your Recursion card</span>
                  <small>
                    <code>{token}</code> {px}px · {use}
                  </small>
                </div>
              ))}
            </div>
            <div className="ds-space">
              {SPACE.map((n) => (
                <div key={n}>
                  <i style={{ width: `var(--sp-${n})` }} />
                  <code>--sp-{n}</code>
                </div>
              ))}
            </div>
            <div className="ds-type">
              {VOICES.map((v) => (
                <div key={v.name}>
                  <span style={v.css as CSSProperties}>{v.name === 'Wordmark' ? 'plux' : 'Keep your Recursion card'}</span>
                  <small>
                    {v.name} · {v.spec}
                  </small>
                </div>
              ))}
            </div>
          </section>

          <section className="ds-sec">
            <h2>Handwriting</h2>
            <p className="st-note">Plux's hand. The pen writes each stroke on (EMS Tech, one-line Architects Daughter). The same letters as a normal font are var(--hand), for text that is already there. Click to write it again.</p>
            <HandDemo />
          </section>

          <section className="ds-sec">
            <h2>Colour</h2>
            <div className="ds-swatches">
              {COLOURS.map(([v, name]) => (
                <figure key={v}>
                  <i style={{ background: `var(${v})` }} />
                  <figcaption>
                    {name}
                    <code>{v}</code>
                  </figcaption>
                </figure>
              ))}
            </div>
          </section>

          <section className="ds-sec">
            <h2>Answer choices</h2>
            <p className="ds-note">A question's answers on the board, each drawn as what it is: a numeral in the board's hand, a fraction, a row of cells, a line of text. Chalk tiles, keys 1–4, dealt in. Without onPick it only shows someone's answer, ringed (Plux's in "Catch it?").</p>
            <div style={{ display: 'grid', gap: 20 }}>
              <AnswerChoices choices={[{ id: 'a', label: '6' }, { id: 'b', label: '24' }, { id: 'c', label: '0' }, { id: 'd', label: '25' }]} onPick={() => {}} keys={false} />
              <AnswerChoices choices={[{ id: 'a', label: '3/20' }, { id: 'b', label: '29/100' }, { id: 'c', label: '7/20' }, { id: 'd', label: '7/10' }]} onPick={() => {}} keys={false} />
              <AnswerChoices choices={[{ id: 'a', label: '2, 1, 5, 3, 8, 9' }, { id: 'b', label: '2, 5, 1, 8, 3, 9' }, { id: 'c', label: '2, 5, 8, 1, 9, 3' }, { id: 'd', label: '5, 2, 8, 1, 9, 3' }]} onPick={() => {}} keys={false} />
              <AnswerChoices choices={[{ id: 'a', label: 'Shortest job first' }, { id: 'b', label: 'First come, first served' }]} picked="a" />
            </div>
          </section>

          <section className="ds-sec">
            <h2>Surfaces</h2>
            <p className="ds-note">Three and nothing else: raised (things you use), sunk (things you put something into), paper (the one action).</p>
            <div className="ds-row">
              <div className="ds-shape ui-raised" style={{ borderRadius: 'var(--r-card)', boxShadow: 'var(--raised)' }}>
                Raised
                <small>--raised, the rim</small>
              </div>
              <div className="ds-shape sunk">
                Sunk
                <small>--sunk</small>
              </div>
              <div className="ds-shape paper">
                Paper
                <small>--primary, --key</small>
              </div>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Rows decided in place</h2>
            <p className="ds-note">ActRow in a RowGroup: a tile, one fact, one quiet why, its own actions underneath. The changes tray is made of them. Hover fills the row and moves nothing.</p>
            <div className="ds-row">
              <div className="ui-raised" style={{ borderRadius: 'var(--r-card)', padding: 12, width: 440 }}>
                <RowGroup label="Waiting for you" note={1}>
                  <ActRow icon="map" tint="var(--brand-amber)" title="Start an OS sprint on Monday" meta="The mid-sem is in 19 days. Twenty minutes a day covers it.">
                    <button type="button" className="pill small accent">Accept</button>
                    <button type="button" className="pill small ghosted">Not this</button>
                  </ActRow>
                </RowGroup>
                <RowGroup label="Done" note={1}>
                  <ActRow icon="notes" dim title="Shorter AVL summary" meta="Notebook · you">
                    <button type="button" className="pill small ghosted"><Icon name="undo" size={14} /> Undo</button>
                  </ActRow>
                </RowGroup>
              </div>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Controls on ui-sdk</h2>
            <table className="ds-port">
              <thead>
                <tr>
                  <th>Where</th>
                  <th>Today</th>
                  <th>ui-sdk</th>
                  <th>Why</th>
                </tr>
              </thead>
              <tbody>
                {PORT.map((p) => (
                  <tr key={p.where}>
                    <td>
                      <code>{p.where}</code>
                    </td>
                    <td>{p.now}</td>
                    <td>
                      <b>{p.to}</b>
                    </td>
                    <td>{p.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <ArenaNotebookLab />
        </div>
      </div>

    </div>
  )
}
