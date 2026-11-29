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
  experimental: { optimizePackageImports: ['kubai-icons-react'] }
}

export default config
