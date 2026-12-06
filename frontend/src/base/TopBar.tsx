import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Count from './Count'
import Guide, { type GuideHandle } from './Guide'
import Icon from './Icon'
import Logo from './Logo'
import { GlassBadge } from './glass'
import { warmGather } from './glass/glass-gather'
import { logo } from './logoStore'
import TabBar, { MVP_TABS, placeHref } from './TabBar'
import { goPlace } from './placeNav'
import { cx } from './cx'
import { journey, persona } from './journey'
import { loadTopCounts, top, topicChip } from './topCounts'
import { strictLive } from '@/api/client'
import type { MoodId } from './moods'
import { useTrack } from './store'
import { theme } from './theme'
import { hideUnbuilt } from './demoFlags'
import ChangesTray, { TrayPicker, type TrayLook } from '@/mvp/ChangesTray'
import { useMvp } from '@/mvp/edition'
import { SUBJECT_WORD, dock, readDevFlags, subjectOf, subjectOfText } from '@/mvp/dock'
import { agent, ask, launchedFrom } from '@/agent/agent'
import { waiting } from '@/mvp/tray'
import { log } from '@/mvp/log'
import { notebook } from '@/mvp/notebook'
import { live as liveEl } from './placeKeep'


/* The dock's resting line, per place on /mvp: what the student is most likely to ask here. Other places keep the plain line. */
const RESTING: Record<string, string> = {
  today: 'Ask what’s next',
  map: 'Ask about your plan',
  you: 'Ask about your progress',
}

/* The dock's starters where a place has its own (the persona's are general). You: what Plux holds about you, and why. */
const PLACE_CHIPS: Record<string, string[]> = {
  you: ['What do you think I know?', 'What should I prove next?', 'What do you keep about me?'],
}

/* The dock's general starters. Live: the topic chip is the student's own current topic (Today's step), or left off when
   there is none; never the sample persona's "Explain recursion". The persona's chips only while nothing is live. */
const GENERAL = ['Why this order?', 'Plan my week']
function dockChips(): string[] {
  if (top.status === 'live' || strictLive()) {
    const t = top.status === 'live' ? topicChip(top.topic) : null
    return t ? [t, ...GENERAL] : GENERAL
  }
  return persona().chips
}

export default function TopBar({ screen }: { screen: string }) {
  useTrack(journey, theme, logo, dock, log, notebook, top)
  const counts = top
  /* The student's counts: on arrival, on every change of place (a check may have paid out) and when the tab comes back. */
  useEffect(() => void loadTopCounts(), [screen])
  useEffect(() => {
    const back = () => document.visibilityState === 'visible' && void loadTopCounts()
    document.addEventListener('visibilitychange', back)
    return () => document.removeEventListener('visibilitychange', back)
  }, [])
  const chips = PLACE_CHIPS[screen] ?? dockChips()
  const guide = useRef<GuideHandle>(null)
  const input = useRef<HTMLInputElement>(null)
  const [open, setOpen] = useState(false)
  const [listening, setListening] = useState(false)
  const [draft, setDraft] = useState('')
  /* The keycap presses while the student holds "/" (the key that opens the ask bar). */
  const [slash, setSlash] = useState(false)
  const mvp = useMvp()
  /* Today's subpages (#today/changes…) are their own pages: the professor leaves the centre there (review H2). */
  const subOf = () => (typeof location === 'undefined' ? '' : (location.hash.split('/')[1] ?? ''))
  const [sub, setSub] = useState(subOf)
  useEffect(() => {
    const sync = () => setSub(subOf())
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  const home = screen === 'today' && !(mvp && sub)
  /* On /mvp the dock's answer moves into the agent sidebar (src/agent/). The prototype sends every question to the Board. */
  /* NAV-03: the changes tray opens from the dock. Two directions sit behind the dev picker (?dev&proto=tray). */
  const [tray, setTray] = useState(false)
  const [trayN, setTrayN] = useState(0)
  const proto = typeof location !== 'undefined' && new URLSearchParams(location.search).has('dev') && new URLSearchParams(location.search).get('proto') === 'tray'
  const [trayV, setTrayV] = useState(() => (typeof location !== 'undefined' && new URLSearchParams(location.search).get('v') === '2' ? 1 : 0))
  const trayLook: TrayLook = trayV === 1 ? 'ledger' : 'sheet'
  function pickTray(v: number) {
    setTrayV(v)
    setTray(true)
    setTrayN((n) => n + 1)
    const u = new URL(location.href)
    u.searchParams.set('v', String(v + 1))
    history.replaceState(null, '', u)
  }
  useEffect(() => {
    if (mvp) readDevFlags(location.search)
    if (proto) setTray(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Window listeners read these between renders.
  const live = useRef({ open, draft, listening })
  live.current = { open, draft, listening }
  /* Left alone for a while it nods off, and any movement wakes it. */
  const doze = useRef({ screenMood: null as MoodId | null, asleep: false, timer: 0 })

  // Watch the cue: the one mascot reacts to whatever any screen asked of it.
  const cue = theme.cue
  const lastCue = useRef(cue.n)
  useEffect(() => {
    if (cue.n === lastCue.current) return
    lastCue.current = cue.n
    const g = guide.current
    if (cue.look) g?.lookAt(cue.look, 1.2)
    if (cue.beat) g?.react(cue.beat as 'hop')
    if (cue.mood) g?.feel(cue.mood)
    if (cue.rest !== undefined) {
      doze.current.screenMood = cue.rest
      if (!doze.current.asleep) g?.settle(cue.rest)
    }
  }, [cue])

  /* The ripple's picture of the page is warmed while the page is idle, so pressing / doesn't wait on it. */
  useEffect(() => {
    if (!mvp) return
    const idle = window.requestIdleCallback ?? ((f: () => void) => window.setTimeout(f, 1200))
    const cancel = window.cancelIdleCallback ?? window.clearTimeout
    const id = idle(() => warmGather(), { timeout: 2500 })
    return () => cancel(id)
  }, [mvp])

  // Focus and glance at the field once it is open.
  const [focusN, setFocusN] = useState(0)
  useEffect(() => {
    if (!focusN) return
    guide.current?.lookAt(input.current, 1.6)
    input.current?.focus()
  }, [focusN])

  function reveal() {
    if (!live.current.open) guide.current?.feel('listening', 2400)
    /* NAV-02: highlighted text is what's selected, if there is any. */
    const sel = typeof getSelection === 'function' ? (getSelection()?.toString() ?? '') : ''
    const fromText = sel && subjectOfText(sel)
    if (fromText) dock.subject = fromText
    setTray(false)
    /* the bar just opens: no lean or ripple on the page behind it (lead, 5 Dec) */
    setOpen(true)
    setFocusN((n) => n + 1)
  }
  function conceal() {
    input.current?.blur()
    setListening(false)
    setOpen(false)
  }
  function toggle() {
    if (live.current.open) conceal()
    else reveal()
  }

  const asked = theme.asked
  const lastAsked = useRef(asked.n)
  useEffect(() => {
    if (asked.n === lastAsked.current) return
    lastAsked.current = asked.n
    reveal()
    if (asked.draft) setDraft(asked.draft)
    /* NAV-02: on /mvp, Talk is a mode of the dock that opens Just talk full screen. */
    if (mvp && asked.talk) return void ((agent.talk = true), conceal())
    setListening(!!asked.talk)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [asked])

  const feel_ = (m: MoodId) => guide.current?.feel(m)

  function go() {
    if (!draft.trim()) return
    if (mvp) {
      /* The prompt moves into the agent sidebar: the conversation goes on there while the product makes room. */
      launchedFrom(input.current?.closest('form')?.getBoundingClientRect() ?? null)
      ask(draft)
      setDraft('')
      conceal()
      guide.current?.feel('listening', 1200)
      return
    }
    location.hash = 'board'
  }
  function chip(c: string) {
    guide.current?.react('nod')
    setDraft(c)
    input.current?.focus()
  }

  useEffect(() => {
    const d = doze.current
    const awake = () => {
      if (d.asleep) {
        d.asleep = false
        guide.current?.settle(d.screenMood)
        guide.current?.react('perk')
      }
      clearTimeout(d.timer)
      d.timer = window.setTimeout(() => {
        if (live.current.open) return
        d.asleep = true
        guide.current?.settle('dozing')
      }, 45000)
    }
    /* A click anywhere else closes it, unless something is half typed. */
    const away = (e: PointerEvent) => {
      const l = live.current
      if (!l.open || l.draft.trim() || l.listening) return
      const t = e.target as Element
      if (!t.closest('.navp, .mascot, .mv-reply, .ag-side')) conceal()
    }
    /* NAV-02: the dock reads the page. Whatever the student last touched (a card, a note, a result) is what's selected. */
    const touch = (e: PointerEvent) => {
      const t = e.target as Element
      if (!mvp || t.closest('.navp, .mascot, .mv-reply, .fa-tray, .mv-topnav, [data-dock-keep]')) return
      dock.subject = subjectOf(t)
    }
    const onKey = (e: KeyboardEvent) => {
      /* a part that used the key (a pick's number keys, a mock's answers) has the last word */
      if (e.defaultPrevented) return
      const field = ['INPUT', 'TEXTAREA'].includes((e.target as HTMLElement).tagName)
      const typing = field || (e.target as HTMLElement).isContentEditable
      /* NAV-06: 1 to 6 jump between places. Never with a modifier (Cmd+1 switches browser tabs), never while typing. */
      if (mvp && !typing && !e.metaKey && !e.ctrlKey && !e.altKey && /^[1-6]$/.test(e.key)) {
        goPlace(placeHref(MVP_TABS[Number(e.key) - 1]!.id), 'key')
        return
      }
      if (e.key === '/' && !field) {
        e.preventDefault()
        setSlash(true)
        if (mvp && agent.open) return liveEl('#ag-input')?.focus()
        reveal()
      } else if (e.key === 'v' && !field) {
        reveal()
        setListening((v) => !v)
      } else if (e.key === 'Escape') {
        conceal()
      }
    }
    window.addEventListener('keydown', onKey)
    const onKeyUp = (e: KeyboardEvent) => e.key === '/' && setSlash(false)
    window.addEventListener('keyup', onKeyUp)
    window.addEventListener('pointerdown', away)
    window.addEventListener('pointerdown', touch, { capture: true })
    window.addEventListener('pointermove', awake, { passive: true })
    window.addEventListener('keydown', awake)
    awake()
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('keyup', onKeyUp)
      window.removeEventListener('pointerdown', away)
      window.removeEventListener('pointerdown', touch, { capture: true })
      window.removeEventListener('pointermove', awake)
      window.removeEventListener('keydown', awake)
      clearTimeout(d.timer)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <>
      <header className={cx('top', { 'no-m': home })}>
        <a href={mvp ? placeHref('today') : '#today'} className="mark" aria-label="Funda home">
          {/* /mvp: the vector mark, no drift. On Today the big professor is the mascot, so the mark is the braced word;
              everywhere else the mascot slides in beside the word. A DialKit override still wins. */}
          {mvp ? <Logo variant={logo.override === 'auto' ? (home ? 'braced' : 'lockup') : undefined} /> : <Logo live />}
        </a>
        {mvp && <TabBar screen={screen} top />}
        <div className="meters">
          {/* The student's own counts (src/base/topCounts.ts); none at all until their server answers. */}
          {mvp && counts.has.calendar && counts.exam && (
            <span className="m-exam" tabIndex={0} data-req="EXM-02">
              <Icon name="flag" bold size={18} />
              <Count value={counts.exam.inDays === 0 ? 'Today' : `${counts.exam.inDays}d`} />
              <span className="m-pop">
                <b>{counts.exam.course} exam{counts.exam.inDays === 0 ? ' today' : counts.exam.inDays === 1 ? ' tomorrow' : ` in ${counts.exam.inDays} days`}</b>
                <small className="m-x">{counts.exam.when}</small>
              </span>
            </span>
          )}
          {counts.has.rewards && (
            <span className="m-flame" tabIndex={0} onPointerEnter={() => feel_('proven')}>
              <Icon name="flame" bold size={18} />
              <Count value={counts.weeks} />
              <span className="m-pop">
                <b>{counts.weeks === 1 ? '1 week' : `${counts.weeks} weeks`} in a row</b>
                {counts.thisWeek.target > 0 && (
                  <>
                    <small className="m-x">This week: {counts.thisWeek.done} of {counts.thisWeek.target} proof days</small>
                    <span className="m-week">
                      {Array.from({ length: counts.thisWeek.target }, (_, i) => (
                        <i key={i} className={i < counts.thisWeek.done ? 'on' : undefined} style={{ '--i': i } as CSSProperties} />
                      ))}
                    </span>
                  </>
                )}
              </span>
            </span>
          )}
          {counts.has.rewards && (
            <span title="Points to spend in the shop" onPointerEnter={() => feel_('right')}>
              <Icon name="bolt" bold size={18} />
              <Count value={String(counts.wallet)} />
            </span>
          )}
        </div>
      </header>

      <button className={cx('mascot', { centre: home })} aria-label="Ask Plux" onClick={toggle}>
        <Guide ref={guide} size={132} tone="Moon" wakeGlyph={home ? 5.5 : 8.5} />
      </button>

      {/* After Nexus Loop's veil: a bloom anchored at the bottom centre that rises over the whole page, a band of the palette riding its edge, a little chalk dust going up with it. */}
      {/* closed, it paints nothing: glass on the page leaves it out, or a screen-sized pinned box over every pill made each
          one picture the page again on every frame of a scroll */}
      <div className={cx('veil', { open })} aria-hidden="true" data-glass-skip={open ? undefined : ''}>
        <i className="veil-pool" />
        <i className="veil-tint" />
        <div className="veil-rise">
          <i className="veil-crest" />
          <i className="veil-dust" />
        </div>
        <i className="veil-page" />
      </div>

      <div className={cx('navp', { open, listening })}>
        {mvp && tray && !open && <ChangesTray key={trayN} look={trayLook} onClose={() => setTray(false)} />}
        {mvp && proto && <TrayPicker v={trayV} setV={pickTray} onReplay={() => (setTray(true), setTrayN((n) => n + 1))} />}
        <div className="navp-chips" inert={!open}>
          {mvp && dock.subject && (
            <span className="fa-subject" style={{ '--i': 0 } as CSSProperties}>
              <small>{SUBJECT_WORD[dock.subject.kind]}</small> {dock.subject.label}
              <button type="button" aria-label="Clear selection" onClick={() => (dock.subject = null)}>
                <Icon name="close" size={12} />
              </button>
            </span>
          )}
          {chips.map((c, i) => (
            <button key={c} type="button" style={{ '--i': i } as CSSProperties} onClick={() => chip(c)}>
              {c}
            </button>
          ))}
        </div>
        {/* One capsule the whole way: the tabs spread and blur out as it widens, and the prompt resolves in the same shape. */}
        <form
          className={cx('dock navp-bar', { open })}
          style={{ '--mic-r': `${draft ? 77 : 29}px` } as CSSProperties}
          aria-label="Ask Plux"
          onSubmit={(e) => {
            e.preventDefault()
            go()
          }}
        >
          {mvp ? (
            /* On /mvp the places live in the header, so the dock at rest is the dock: the tray on its left, the ask in the middle. */
            <div className="fa-dock-rest" inert={open}>
              {!hideUnbuilt && <button type="button" className={cx('ghost fa-tray-btn', { on: tray, counted: waiting() > 0 })} aria-label={`Today’s changes${waiting() ? `, ${waiting()} waiting for you` : ''}`} aria-expanded={tray} onClick={() => setTray((x) => !x)}>
                <Icon name="bell" bold size={20} />
                {waiting() > 0 && <GlassBadge className="fa-count">{String(waiting())}</GlassBadge>}
              </button>}
              <button type="button" className="fa-ask" onClick={reveal}>
                {RESTING[screen] ?? 'Ask me anything'}
                <kbd className="ui-kbd" data-down={slash ? '' : undefined}>
                  /
                </kbd>
              </button>
            </div>
          ) : (
            <TabBar screen={screen} inert={open} />
          )}
          <div className="field" inert={!open}>
            <input ref={input} value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="What do you need help with?" aria-label="Your question" />
          </div>
          <button type="button" className="tool" style={{ '--i': 0 } as CSSProperties} aria-label="Add a file" data-tip="Add a file" tabIndex={open ? 0 : -1}>
            <Icon name="plus" bold size={26} />
          </button>
          <button type="button" className="tool" style={{ '--i': 1 } as CSSProperties} aria-label="Add a photo" data-tip="Photo" tabIndex={open ? 0 : -1}>
            <Icon name="snap" bold size={26} />
          </button>
          <button type="button" className="tool" style={{ '--i': 2 } as CSSProperties} aria-label="Close" data-tip="Close" tabIndex={open ? 0 : -1} onClick={conceal}>
            <Icon name="close" bold size={26} />
          </button>
          <button type="button" className="tool" style={{ '--i': 3 } as CSSProperties} aria-label="Talk" data-tip="Talk" tabIndex={open ? 0 : -1} onClick={() => (mvp ? ((agent.talk = true), conceal()) : setListening(!listening))}>
            <Icon name="mic" bold size={26} />
          </button>
          <span className={cx('end', { on: open && !!draft })}>
            <button className={cx('round send', { off: !draft })} aria-label="Send" tabIndex={open && draft ? 0 : -1}>
              <Icon name="send" size={20} />
            </button>
          </span>
          <button type="button" className={cx('listen', { on: listening })} aria-label="Stop listening" tabIndex={listening ? 0 : -1} onClick={() => setListening(false)}>
            <span>Listening</span>
          </button>
        </form>
      </div>
    </>
  )
}
