'use client'
import { useEffect } from 'react'

/* /board is a short address for the board, which lives in the /mvp shell by its hash. */
export default function Page() {
  useEffect(() => { location.replace(`/mvp${location.search}#board`) }, [])
  return null
}
