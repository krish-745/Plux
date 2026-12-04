'use client'
import { useRouter } from 'next/navigation'
import { useEffect } from 'react'
import { bindRouter, goPlace, notePlace, placeClick, prefetchPlace } from '@/base/placeNav'

/* Changing place between /mvp and its riffs without a reload (src/base/placeNav.ts). Only acts on a link from one
   place to another, so the prototype at /, onboarding and the lab keep their plain links. */
export default function PlaceNav() {
  const router = useRouter()
  useEffect(() => {
    bindRouter(router)
    /* The browser's back and forward change place too: keep count of what was seen. */
    const onMove = () => notePlace(new URL(location.href))
    onMove()
    const onClick = (e: MouseEvent) => {
      const href = placeClick(e)
      if (!href) return
      e.preventDefault()
      goPlace(href)
    }
    /* Pointing at a nav tile fetches that place's route, so the held frame is short. */
    const onOver = (e: PointerEvent) => {
      const a = (e.target as Element | null)?.closest?.('.mv-topnav a[href]') as HTMLAnchorElement | null
      if (a) prefetchPlace(a.href)
    }
    document.addEventListener('click', onClick)
    document.addEventListener('pointerover', onOver)
    addEventListener('popstate', onMove)
    addEventListener('hashchange', onMove)
    return () => {
      removeEventListener('popstate', onMove)
      removeEventListener('hashchange', onMove)
      document.removeEventListener('click', onClick)
      document.removeEventListener('pointerover', onOver)
      bindRouter(null)
    }
  }, [router])
  return null
}
