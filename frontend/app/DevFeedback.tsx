'use client'
import dynamic from 'next/dynamic'

/* Agentation: click anything in the running app, leave a note, and Claude Code reads it through the
   agentation MCP server on localhost:4747. Development only: the production build drops this branch,
   so the package never ships and the app makes no extra network call (PS section 5). */
const Agentation = dynamic(() => import('agentation').then((m) => m.Agentation), { ssr: false })

export default function DevFeedback() {
  if (process.env.NODE_ENV !== 'development') return null
  return <Agentation endpoint="http://localhost:4747" appName="Funda prototype" useHashLocation />
}
