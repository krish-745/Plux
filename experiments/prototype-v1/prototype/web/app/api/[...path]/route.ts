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
    signal: AbortSignal.timeout(150_000), // high reasoning effort can take over a minute (LLM_TIMEOUT_BY_EFFORT)
  }
  if (req.method !== "GET" && req.method !== "HEAD") init.body = await req.text()
  try {
    const r = await fetch(url, init)
    return new Response(r.body, {
      status: r.status,
      headers: { "content-type": r.headers.get("content-type") ?? "application/json" },
    })
  } catch {
    return Response.json({ detail: "The study engine isn't answering. Is the api service running?" }, { status: 502 })
  }
}

export { forward as GET, forward as POST, forward as PATCH, forward as DELETE }
