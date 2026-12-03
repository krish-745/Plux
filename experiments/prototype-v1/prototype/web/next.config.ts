import type { NextConfig } from "next"

// Standalone output keeps the image small (PS section 6: under 5 GB, CPU only).
// The API is reached through app/api/[...path]/route.ts, which reads API_URL at run time.
const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
}

export default nextConfig
