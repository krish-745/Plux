/** #dev on /mvp holds the review pages: #dev/holo is the holo card, anything else is the card art (#dev/cards). */
import { useEffect, useState } from 'react'
import CardsReview from '@/mvp/CardsReview'
import HoloDemo from './HoloDemo'

const page = () => location.hash.slice(1).split('/')[1] ?? ''

export default function DevScreen() {
  const [at, setAt] = useState(page)
  useEffect(() => {
    /* only while #dev is the screen: leaving it, the out-transition must not swap in the card art (its reveal opens a pack) */
    const on = () => location.hash.startsWith('#dev') && setAt(page())
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  }, [])
  return at === 'holo' ? <HoloDemo /> : <CardsReview />
}
