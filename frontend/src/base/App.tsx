'use client'
/* What base.html's main.ts loaded, in the same order: Funda's face first, then tokens, fonts, styles and the theme. */
import { PLACES, placeHref } from './places'
import { ONBOARDING_HREF } from '@/api/client'
import { goPlace } from './placeNav'
import '@/funda/register'
import '@/funda/tokens.css'
import '@fontsource-variable/gabarito'
import '@fontsource-variable/geist'
import '@fontsource-variable/onest'
import '@fontsource/gaegu/400.css'
import '@fontsource/gaegu/700.css'
import '@fontsource/instrument-serif/400.css'
import '@fontsource/patrick-hand/400.css'
import '@fontsource/architects-daughter/400.css'
import '@fontsource-variable/shantell-sans'
import './dialkit.css'
import './transitions.css'
import './bencho.css'
import './base.css'
import './ui.css'
import './look-desk.css'
import './look-ascii.css'
import './assets.css'
import './glass/glass.tw.css'
import './glass/glass.css'
import { look } from './look'
import DeskGround from './DeskGround'
import AsciiField from './AsciiField'
import { useTrack } from './store'
import '@/mvp/mvp.css'
import '@/mvp/holo/holo.css'
import '@/mvp/holo/pack.css'
import './theme'
import { DialRoot } from 'dialkit'
import { useEffect, useState } from 'react'
import HomeScreen from './HomeScreen'
import LandingScreen from './LandingScreen'
import LearnBoard from './LearnBoard'
import MapScreen from './MapScreen'
import OnboardingScreen from './OnboardingScreen'
import Sky from './Sky'
import TopBar from './TopBar'
import YouScreen from './YouScreen'
import { Transition } from './Transition'
import { cx } from './cx'
import { useDials } from './dials'
import AdminScreen from '@/mvp/AdminScreen'
import ForkScreen from '@/mvp/ForkScreen'
import { Mvp } from '@/mvp/edition'
import { edition } from './journey'
import LessonsScreen from '@/scenes/LessonsScreen'
import { startPersist } from '@/mvp/persist'
import OpenCardLayer from '@/mvp/holo/OpenCard'
import PackLayer from '@/mvp/holo/Pack'
import DevScreen from '@/mvp/holo/DevScreen'
import '@/scenes/scenes.css'
import '@/studio/studio.css'
import StudioScreen from '@/studio/StudioScreen'
import TodoScreen from '@/studio/TodoScreen'
import ArenaScreen from '@/mvp/ArenaScreen'
import NotebookScreen from '@/mvp/NotebookScreen'
import Switcher from '@/studio/Switcher'
import AgentLayer from '@/agent/AgentLayer'
import Surface from '@/agent/Surface'
import { closeAgent } from '@/agent/agent'
import { MvpDials, mvpDials } from '@/mvp/mvpDials'
import { GlassPills } from './glass/GlassPills'
import Toaster from './glass/Toaster'

const SCREENS = [
  { id: 'landing', label: 'Landing', c: LandingScreen },
  { id: 'welcome', label: 'Onboarding', c: OnboardingScreen },
  { id: 'today', label: 'Home', c: HomeScreen },
  { id: 'map', label: 'Plan', c: MapScreen },
  { id: 'you', label: 'You', c: YouScreen },
  { id: 'board', label: 'Board', c: LearnBoard }
]
/* Only on /mvp: the generated lessons, the checkpoint screen and the admin page. */
/* On /mvp the Board takes a card (#board/<card>) and plays its lesson; #lessons/<card> is kept as an alias. */
const MVP_SCREENS = [...SCREENS.map((s) => (s.id === 'board' ? { ...s, c: LessonsScreen } : s)), { id: 'arena', label: 'Arena', c: ArenaScreen }, { id: 'notebook', label: 'Notebook', c: NotebookScreen }, { id: 'lessons', label: 'Lessons', c: LessonsScreen }, { id: 'fork', label: 'Fork', c: ForkScreen }, { id: 'admin', label: 'Admin', c: AdminScreen }, { id: 'dev', label: 'Card art', c: DevScreen }, { id: 'studio', label: 'Studio', c: StudioScreen }, { id: 'todo', label: 'To design', c: TodoScreen }]
/** The hash names the screen; anything after a slash is for the screen itself (`#board/bst`). */
/** On /mvp, a bare place hash whose place now lives at a pinned riff (#today, #map, #you…) goes there instead of the
    old hash screen. Returns true when it left. */
/* The old landing and onboarding screens are archived (6 Dec): a bare /mvp or #landing opens Today, #welcome the current onboarding. */
const OLD: Record<string, () => string> = { '': () => placeHref('today'), landing: () => placeHref('today'), welcome: () => ONBOARDING_HREF }
const toRiff = (first = false) => {
  const id = location.hash.slice(1)
  const href = OLD[id]?.() ?? placeHref(id)
  if (!OLD[id] && (!(PLACES as readonly string[]).includes(id) || href === `/mvp#${id}`)) return false
  if (first) location.replace(href)
  else void goPlace(href)
  return true
}

const Blank = () => null

const read = (list: typeof SCREENS) => {
  const id = location.hash.slice(1).split('/')[0]
  return list.some((s) => s.id === id) ? id! : 'landing'
}

/** The prototype: one page, a screen per hash, as base.html was. With `mvp`, the same screens plus what the PRD's MVP adds. */
export default function App({ mvp = false }: { mvp?: boolean }) {
  edition.mvp = mvp
  useDials(mvp)
  const list = mvp ? MVP_SCREENS : SCREENS
  const [leaving] = useState(() => mvp && toRiff(true))
  const [screen, setScreen] = useState(() => read(list))
  /* The Studio and the briefs draw a different page per sub-hash, so they re-key on the whole hash. */
  const [hash, setHash] = useState(() => location.hash)
  useEffect(() => {
    const sync = () => {
      if (mvp && toRiff()) return
      setScreen(read(list))
      setHash(location.hash)
      window.scrollTo(0, 0)
    }
    /* A change of place into /mvp (goPlace → router.push) can mount this before the router writes the URL: with /mvp's
       code already loaded, a second trip to the Board read no hash and drew the landing. pushState fires no
       hashchange, so read the URL again once mounted. */
    if (location.hash !== hash) sync()
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  /* /mvp's phone layout (mvp.css) is scoped to this, so the prototype at / stays exactly as it was. */
  useEffect(() => {
    document.documentElement.dataset.edition = mvp ? 'mvp' : 'proto'
  }, [mvp])
  /* /mvp remembers what the student entered across reloads (gap 4); / stays a fresh demo every time. */
  useEffect(() => (mvp ? startPersist() : undefined), [mvp])
  /* leaving for a riff: draw nothing while the browser goes */
  const Current = leaving ? Blank : list.find((s) => s.id === screen)!.c
  /* Arena's rooms (#arena/mock, #arena/room/…) are sessions: the sky stays, the top bar and tabs go, as on the Board. */
  const room = screen === 'arena' && !!hash.split('/')[1]
  const inApp = ['today', 'map', 'you', 'fork', 'arena', 'notebook'].includes(screen)
  useEffect(() => {
    document.documentElement.dataset.screen = screen
  }, [screen])
  /* G1: on /mvp the screen strip and the dials are dev tools, shown only with ?dev in the URL. Every screen still opens by its hash. */
  useTrack(look, mvpDials)
  const [dev] = useState(() => {
    if (!mvp) return true
    const q = new URLSearchParams(location.search)
    return q.has('dev') || q.has('dials')
  })
  const [dialsOpen] = useState(() => typeof location !== 'undefined' && new URLSearchParams(location.search).has('dials'))
  /* /mvp: the agent sidebar. Rooms are focused sessions, so it hands the space back when one starts. */
  useEffect(() => {
    if (room) closeAgent()
  }, [room])
  const top = inApp && !room ? <TopBar screen={screen} /> : null
  const page = (
    <Transition name="page" mode="out-in">
      <Current key={screen === 'studio' || screen === 'todo' ? hash : screen} />
    </Transition>
  )

  return (
    <Mvp.Provider value={mvp}>
      {inApp && (
        <div className="app-stage">
          {look.look !== 'desk' ? <Sky /> : look.ground === 'toner' ? <DeskGround /> : <AsciiField />}
        </div>
      )}
      {mvp ? (
        <Surface top={top} look={mvpDials.surfaceLook}>
          {page}
        </Surface>
      ) : (
        <>
          {top}
          {page}
        </>
      )}
      {mvp && <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />}
      {/* /mvp: the open card flies over every screen, so it sits outside the page transition's transformed box */}
      {mvp && <PackLayer />}
      {mvp && <OpenCardLayer />}
      {/* /mvp: Liquid Glass on the controls (every .pill), and the one toast stack. */}
      {mvp && <GlassPills />}
      {mvp && <Toaster />}
      {dev && mvp && <Switcher key={hash} screen={screen} screens={list} />}
      {dev && mvp && <MvpDials />}
      {dev && !mvp && (
        <nav className="proto" aria-label="Prototype screens">
          {list.map((s) => (
            <a key={s.id} href={`#${s.id}`} className={cx({ on: screen === s.id })}>
              {s.label}
            </a>
          ))}
        </nav>
      )}
      {dev && <DialRoot position="bottom-right" theme="dark" defaultOpen={dialsOpen} />}
    </Mvp.Provider>
  )
}
