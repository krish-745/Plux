# The web app (frontend/, Next.js standalone) for `docker compose up`. Telemetry off; nothing is fetched at run time.
# The /api rewrite in next.config.ts is fixed at build time in a standalone build, so the api's address is a build arg.
FROM node:22-slim AS build
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app
RUN corepack enable
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
# The Board's speech-to-text assets (about 0.66 GB, checked by SHA-256). SPEECH=none builds without them: the mic is
# not offered and typing still works.
ARG SPEECH=parakeet
RUN if [ "$SPEECH" != "none" ]; then apt-get update && apt-get install -y --no-install-recommends curl ca-certificates perl \
      && rm -rf /var/lib/apt/lists/* && sh scripts/fetch-speech.sh; fi
ARG PLUX_API=http://api:8000
# The demo build: a failed live call shows an error instead of sample data, and parts with no backend stay hidden.
ARG NEXT_PUBLIC_STRICT_LIVE=1
ARG NEXT_PUBLIC_DEMO_HIDE_UNBUILT=1
ENV PLUX_API=$PLUX_API NEXT_PUBLIC_STRICT_LIVE=$NEXT_PUBLIC_STRICT_LIVE NEXT_PUBLIC_DEMO_HIDE_UNBUILT=$NEXT_PUBLIC_DEMO_HIDE_UNBUILT
RUN pnpm run build && rm -rf .next/standalone/node_modules/sharp .next/standalone/node_modules/@img

FROM node:22-slim
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
