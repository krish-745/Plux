import type { NextConfig } from 'next'

const config: NextConfig = {
  // Stream 7 copies `.next/standalone` into the Docker image (PS section 6, 5 GB cap).
  output: 'standalone',
  // Nothing calls out: no telemetry, no remote images, no Google fonts (PS section 5).
  images: { unoptimized: true },
  poweredByHeader: false,
  // The dev badge would show in review screenshots (G1).
  devIndicators: false,
  // Off: the canvas, WebGL and timer code was written for single mounts (Vue has no double-invoke), and a
  // second dev mount would lose the sky's WebGL context.
  reactStrictMode: false,
  // Kubai's barrel lists 800+ icons; only the few we import should reach the bundle.
  // proxyTimeout: the /api rewrite gives up after 30 s by default, but admin's reset (about 55 s) and a catalogue-wide
  // course change (every affected student re-planned) take longer. The backend finished; the browser saw a hang-up.
  experimental: { optimizePackageImports: ['kubai-icons-react'], proxyTimeout: 180_000 },
  // The pages live at clean routes (/today, /plan, ...). An old /riffs/<place>/vN link still lands on its page.
  async redirects() {
    return [{ source: '/riffs/:place(today|plan|arena|notebook|you|cards|onboarding)/:version', destination: '/:place', permanent: false }]
  },
  // Our own backend (prototype/api, uvicorn on 8000), same origin for the browser. Not an outside call.
  async rewrites() {
    const api = process.env.PLUX_API ?? 'http://127.0.0.1:8000'
    return [
      { source: '/api/:path*', destination: `${api}/api/:path*` },
      // engine2's levels router is mounted without the /api prefix (main.py); You v1 reads /engine2/{sid}/levels.
      { source: '/engine2/:path*', destination: `${api}/engine2/:path*` }
    ]
  }
}

export default config
