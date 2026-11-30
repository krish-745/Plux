---
id: D011
type: decision
date: 2026-11-12
owner: product-lead
status: agreed
evidence: branch wbs/1.1-ui-prototype (commit 334291d); docs/PS.md section 5
---

# D011: The frontend is Next.js

**Decision.** `frontend/` is a Next.js app: App Router, React and TypeScript, with exact versions and a committed lockfile. The Vue/Vite prototype was ported on `wbs/1.1-ui-prototype` before anything reached main.

**Why.** The product lead chose Next.js for the product's frontend.

**What it holds us to.**
- `output: "standalone"` in `next.config.ts`, so stream 7 can copy `.next/standalone` into the image under the 5 GB cap (about 40 MB today). The standalone folder leaves out `public/` and `.next/static/`: copy them in beside `server.js`, or the page loads without styles, fonts or icons.
- No outbound calls (PS section 5). Fonts are bundled from `@fontsource`, never `next/font/google`. `NEXT_TELEMETRY_DISABLED=1` is set in every script, and the image should set it too. No CDN assets.
- The bot engine (`frontend/src/bot`) is bloub's and stays under its MIT licence (`frontend/LICENSE`).

**Scope.** The port kept Funda's screens and the bot engine and dropped bloub's own studio (timeline, video and GIF export), which no Funda screen used.
