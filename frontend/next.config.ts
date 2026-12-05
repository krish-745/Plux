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
  experimental: { optimizePackageImports: ['kubai-icons-react'] },
  // The Board's live channel (src/live): with BOARD_API set (our own backend, e.g. a local API port), its HTTP routes
  // are served same-origin. The socket connects to NEXT_PUBLIC_BOARD_WS directly. Unset: same-origin as deployed.
  async rewrites() {
    const api = process.env.BOARD_API?.replace(/\/$/, '')
    return api ? [{ source: '/api/board/:path*', destination: `${api}/api/board/:path*` }] : []
  }
}

export default config
