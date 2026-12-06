'use client'
import { usePathname } from 'next/navigation'
import { useEffect } from 'react'
import { chosenSid, ONBOARDING_HREF, startsWithoutStudent } from '@/api/client'

/* A student page with nobody chosen starts onboarding, never the dev student (6 Dec, audit). */
export default function StudentGate() {
  const pathname = usePathname()
  useEffect(() => {
    if (startsWithoutStudent(window.location, chosenSid())) window.location.replace(ONBOARDING_HREF)
  }, [pathname])
  return null
}
