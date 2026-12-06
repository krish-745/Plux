'use client'
import { useEffect } from 'react'
import { placeHref } from '@/base/places'
import { chosenSid, ONBOARDING_HREF, sid } from '@/api/client'

/* The old prototype and its landing page are archived (6 Dec 2026, product lead). / opens the current Today for a
   student someone chose (?sid=… or the one onboarding saved), and onboarding for nobody: never the dev student. */
export default function Page() {
  useEffect(() => {
    const who = chosenSid()
    if (who) sid() // keeps a ?sid=… for the next pages
    location.replace(who ? `${placeHref('today')}${location.search}` : ONBOARDING_HREF)
  }, [])
  return null
}
