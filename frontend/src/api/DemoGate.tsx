'use client'
/**
 * Decision 4 (demoStudents.ts): in the demo build the student's places open only the demo students. Any other student
 * (a ?sid=, the one the admin console or onboarding saved) gets one plain line and a way to the admin view instead of
 * the page, so no page mounts or loads as them. Drawn like <LoadError>. Renders the page untouched when the lock is off.
 */
import { usePathname } from 'next/navigation'
import { useEffect, useState, type ReactNode } from 'react'
import { chosenSid } from './client'
import { demoLocked, isDemoStudent, isStudentPage } from './demoStudents'

/** Exported for tests: is this location blocked for the chosen student? */
export function blockedHere(pathname: string, hash: string, picked: string | null): boolean {
  return demoLocked() && isStudentPage(pathname, hash) && !!picked && !isDemoStudent(picked)
}

export default function DemoGate({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? ''
  const [blocked, setBlocked] = useState(false)
  useEffect(() => {
    if (!demoLocked()) return
    const check = () => setBlocked(blockedHere(location.pathname, location.hash, chosenSid()))
    check()
    window.addEventListener('hashchange', check)
    window.addEventListener('popstate', check)
    return () => { window.removeEventListener('hashchange', check); window.removeEventListener('popstate', check) }
  }, [pathname])
  if (!blocked) return <>{children}</>
  return (
    <div role="alert" data-demo-gate
      style={{ position: 'fixed', inset: 0, zIndex: 3000, display: 'grid', placeItems: 'center', background: '#141418', padding: 16 }}>
      <div style={{ maxWidth: 420, padding: '20px 22px', borderRadius: 16, background: '#fff', color: '#1d1d22', font: '500 15px/1.45 system-ui, sans-serif', boxShadow: '0 12px 40px rgba(0,0,0,.35)' }}>
        <p style={{ margin: '0 0 14px' }}>This student is only in the admin view.</p>
        <a href="/mvp#admin" style={{ display: 'inline-block', padding: '8px 18px', borderRadius: 999, background: '#1d1d22', color: '#fff', font: 'inherit', textDecoration: 'none' }}>Open the admin view</a>
      </div>
    </div>
  )
}
