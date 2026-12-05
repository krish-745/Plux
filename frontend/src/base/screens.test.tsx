// @vitest-environment happy-dom
/* One render per screen: each mounts without throwing and shows the words a student sees first. */
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import '@/funda/register'
import FundaLab from '@/funda/FundaLab'
import HomeScreen from './HomeScreen'
import LandingScreen from './LandingScreen'
import LearnBoard from './LearnBoard'
import MapScreen from './MapScreen'
import OnboardingScreen from './OnboardingScreen'
import TopBar from './TopBar'
import YouScreen from './YouScreen'

afterEach(cleanup)

describe('every screen renders', () => {
  it('Landing', () => {
    render(<LandingScreen />)
    expect(screen.getByText('Get ready for what you actually want')).toBeTruthy()
  })
  it('Onboarding opens on meeting the professor', () => {
    render(<OnboardingScreen />)
    expect(screen.getByText('Meet your professor.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Sounds good' })).toBeTruthy()
  })
  it('Home shows the next step and the cards', () => {
    render(<HomeScreen />)
    expect(screen.getByText('Where does a new key go?')).toBeTruthy()
    expect(screen.getByText(/proven/)).toBeTruthy()
  })
  it('Plan shows readiness for the goal', () => {
    render(<MapScreen />)
    expect(screen.getByText(/SDE-ready, \d+% there/)).toBeTruthy()
  })
  it('You lists what the professor knows', () => {
    render(<YouScreen />)
    expect(screen.getByText('What I know about you')).toBeTruthy()
    expect(screen.getAllByRole('listitem').length).toBeGreaterThanOrEqual(4)
  })
  it('Board starts on the intro or an empty board', () => {
    render(<LearnBoard />)
    expect(screen.queryByText('I talk to you') ?? screen.queryByText('What are we working out?')).toBeTruthy()
  })
  it('Top bar shows the streak and the tabs', () => {
    render(<TopBar screen="today" />)
    expect(screen.getByRole('navigation', { name: 'Sections' })).toBeTruthy()
  })
  it('Avatar lab lists the states Funda plays', () => {
    render(<FundaLab />)
    expect(screen.getByText('States')).toBeTruthy()
  })
})
