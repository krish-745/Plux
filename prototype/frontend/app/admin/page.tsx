'use client'
import { useEffect } from 'react'

/* /admin is a short address for the admin, which lives in the /mvp shell by its hash. */
export default function Page() {
  useEffect(() => { location.replace(`/mvp${location.search}#admin`) }, [])
  return null
}
