# Prototype 1 web: Next.js standalone build. Fonts are bundled; telemetry is off (PS section 5).
FROM node:22-slim AS build
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app
COPY package.json package-lock.json ./
# CPU only: onnxruntime-node would fetch CUDA binaries on x64 (a 404 since its release moved); the CPU build ships in the package
RUN npm_config_onnxruntime_node_install_cuda=skip ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm ci --no-audit --no-fund
COPY . .
# Part 5: speech assets from our own lock files (models checked by SHA-256); SPEECH_MODELS=none builds without them
ARG SPEECH_MODELS=lean
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/* \
    && SPEECH_MODELS=$SPEECH_MODELS sh scripts/fetch-speech-models.sh
RUN npm run build \
    # the bundler copies each speech runtime into static/media too, but the app loads them from /speech/ (worker.ts,
    # tts-worker.ts, parakeet's CDN rewrite), so these copies are never fetched (45 MB). No page uses next/image, so
    # sharp, its image resizer, never runs (46 MB, a third of it builds for other systems).
    && rm -f .next/static/media/ort-wasm-*.wasm \
    && rm -rf .next/standalone/node_modules/sharp .next/standalone/node_modules/@img

FROM node:22-slim
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
