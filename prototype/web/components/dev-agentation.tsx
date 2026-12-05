"use client"

// Dev-only UI annotation toolbar (agentation). Click the icon bottom-right,
// click an element, write a note, then copy the markdown into your agent.
// Never ships: the import sits behind a NODE_ENV check that the production
// build strips. It sends nothing unless NEXT_PUBLIC_AGENTATION_ENDPOINT is set,
// and that must be a localhost MCP server (PS section 5).
import dynamic from "next/dynamic"

const Agentation =
  process.env.NODE_ENV === "development"
    ? dynamic(() => import("agentation").then((m) => m.Agentation), { ssr: false })
    : null

const endpoint = process.env.NEXT_PUBLIC_AGENTATION_ENDPOINT
const localEndpoint = endpoint && /^http:\/\/(localhost|127\.0\.0\.1):\d+\/?$/.test(endpoint) ? endpoint : undefined

export function DevAgentation() {
  if (!Agentation) return null
  return <Agentation endpoint={localEndpoint} />
}
