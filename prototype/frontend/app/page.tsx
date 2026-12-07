'use client'
import { useEffect } from 'react'
import { placeHref } from '@/base/places'
import { ONBOARDING_HREF, sid } from '@/api/client'

/* / always opens onboarding first. Only a link that names a student (/?sid=…) goes straight to that student's Today. */
export default function Page() {
  useEffect(() => {
    const named = new URLSearchParams(location.search).get('sid')
    if (named) sid() // keeps the ?sid=… for the next pages
    location.replace(named ? `${placeHref('today')}${location.search}` : ONBOARDING_HREF)
  }, [])
  return null
}
