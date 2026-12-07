'use client'
import { usePathname } from 'next/navigation'
import { useEffect } from 'react'
import { chosenSid, ONBOARDING_HREF, startsWithoutStudent } from '@/api/client'
import { demoLocked } from '@/api/demoStudents'

/* A student page with nobody chosen starts onboarding, never the dev student (6 Dec, audit). With the demo lock on, the
   demo's gate (DemoGate) decides instead: the judges' build opens on the first demo student (demo CONTRACT, merge rules). */
export default function StudentGate() {
  const pathname = usePathname()
  useEffect(() => {
    if (demoLocked()) return
    if (startsWithoutStudent(window.location, chosenSid())) window.location.replace(ONBOARDING_HREF)
  }, [pathname])
  return null
}
