/**
 * /mvp#board and #board/<card> (and the older #lessons alias): the Board. With a card, the Board opens that card's lesson (a scene, played
 * through the Board's own loop); without one, it's the Board's new-board screen, which lists the lessons. The routes stay
 * as they were so links and checks keep working.
 */
import { useEffect, useState } from 'react'
import LearnBoard from '@/base/LearnBoard'

const cardOf = () => decodeURIComponent(location.hash.split('/')[1] ?? '')

export default function LessonsScreen() {
  const [card, setCard] = useState(cardOf)
  useEffect(() => {
    const sync = () => setCard(cardOf())
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  return <LearnBoard key={card || 'idle'} card={card || undefined} />
}
