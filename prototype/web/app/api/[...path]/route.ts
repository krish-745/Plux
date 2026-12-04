import type { NextRequest } from "next/server"

// One hop to our own API service. This is the only place the web app talks to anything; the API in turn
// talks only to Postgres and the model provider (PS section 5).
export const dynamic = "force-dynamic"

const API = process.env.API_URL || "http://127.0.0.1:8000"

async function forward(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params
  const url = `${API}/api/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`
  const init: RequestInit = {
    method: req.method,
    headers: { "content-type": req.headers.get("content-type") ?? "application/json" },
    cache: "no-store",
    // A streamed Professor turn can run as long as a high-effort model call; everything else keeps 90 s.
    signal: AbortSignal.timeout(
      path.join("/") === "professor/turn/stream" || path[path.length - 1] === "tts" ? 180_000 : 90_000
    ),
  }
  if (req.method !== "GET" && req.method !== "HEAD") init.body = await req.text()
  try {
    const r = await fetch(url, init)
    const type = r.headers.get("content-type") ?? "application/json"
    const headers: Record<string, string> = { "content-type": type }
    if (type.startsWith("text/event-stream") || type.startsWith("audio/")) {
      headers["cache-control"] = "no-cache, no-transform" // Part 2 §2.7: pass each sentence through as it comes
      headers["x-accel-buffering"] = "no"
    }
    return new Response(r.body, { status: r.status, headers })
  } catch {
    return Response.json({ detail: "The study engine isn't answering. Is the api service running?" }, { status: 502 })
  }
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE }
