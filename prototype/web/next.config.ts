import type { NextConfig } from "next"

// Standalone output keeps the image small (PS section 6: under 5 GB, CPU only).
// The API is reached through app/api/[...path]/route.ts, which reads API_URL at run time.
const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  // Part 5: cross-origin isolation lets onnxruntime-web run WASM on several threads for speech input. Everything the
  // app loads is same-origin already (fonts are bundled, models are under /speech/), so nothing is blocked.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
          { key: "Cross-Origin-Embedder-Policy", value: "require-corp" },
          // Part 5 v4 §5.5 step 3: the second wall behind the TTS worker's fetch rewrite. Nothing the page or its
          // workers fetch may leave this origin (blob: and data: are local: ONNX runtime threads and inline assets).
          // Only connect-src and worker-src are set, so scripts, styles, fonts and images are untouched.
          { key: "Content-Security-Policy", value: "connect-src 'self' blob: data:; worker-src 'self' blob:" },
        ],
      },
    ]
  },
}

export default nextConfig
