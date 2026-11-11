'use client'
/* What base.html's main.ts loaded, in the same order: Funda's face first, then tokens, fonts, styles and the theme. */
import '@/funda/register'
import '@/funda/tokens.css'
import '@fontsource-variable/gabarito'
import '@fontsource-variable/geist'
import '@fontsource-variable/onest'
import '@fontsource/gaegu/400.css'
import '@fontsource/gaegu/700.css'
import '@fontsource/instrument-serif/400.css'
import '@fontsource/patrick-hand/400.css'
import '@fontsource-variable/shantell-sans'
import './dialkit.css'
import './transitions.css'
import './bencho.css'
import './base.css'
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

const SCREENS = [
  { id: 'landing', label: 'Landing', c: LandingScreen },
  { id: 'welcome', label: 'Onboarding', c: OnboardingScreen },
  { id: 'today', label: 'Home', c: HomeScreen },
  { id: 'map', label: 'Plan', c: MapScreen },
  { id: 'you', label: 'You', c: YouScreen },
  { id: 'board', label: 'Board', c: LearnBoard }
]
const read = () => (SCREENS.some((s) => `#${s.id}` === location.hash) ? location.hash.slice(1) : 'landing')

/** The prototype: one page, a screen per hash, as base.html was. */
export default function App() {
  useDials()
  const [screen, setScreen] = useState(read)
  useEffect(() => {
    const sync = () => {
      setScreen(read())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  const Current = SCREENS.find((s) => s.id === screen)!.c
  const inApp = ['today', 'map', 'you'].includes(screen)

  return (
    <>
      {inApp && (
        <div className="app-stage">
          <Sky />
        </div>
      )}
      {inApp && <TopBar screen={screen} />}
      <Transition name="page" mode="out-in">
        <Current key={screen} />
      </Transition>
      <nav className="proto" aria-label="Prototype screens">
        {SCREENS.map((s) => (
          <a key={s.id} href={`#${s.id}`} className={cx({ on: screen === s.id })}>
            {s.label}
          </a>
        ))}
      </nav>
      <DialRoot position="bottom-right" theme="dark" defaultOpen={false} />
    </>
  )
}
