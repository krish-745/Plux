/// <reference lib="webworker" />
/**
 * Speech to text off the main thread: Parakeet (parakeet.ts) on this device. Audio never leaves it; only the
 * transcript goes to the server, as a `turn`. Every clip passes the guard before and after the model.
 */
import { clipStats, guardAudio, guardText } from './guard'
import { loadParakeet, parakeetText, rewrite } from './parakeet'

const realFetch = self.fetch.bind(self)
self.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
  const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url
  return realFetch(rewrite(url, self.location.origin), init)
}) as typeof fetch

type In = { type: 'load'; device: 'wasm' | 'webgpu' } | { type: 'transcribe'; id: number; audio: Float32Array }

let model: Awaited<ReturnType<typeof loadParakeet>> | null = null
const post = (m: unknown) => (self as unknown as DedicatedWorkerGlobalScope).postMessage(m)

self.onmessage = async (e: MessageEvent<In>) => {
  const m = e.data
  try {
    if (m.type === 'load') {
      model ??= await loadParakeet(m.device, (pct) => post({ type: 'progress', pct }))
      post({ type: 'ready' })
    } else {
      if (!model) throw new Error('speech isn’t loaded')
      const stats = clipStats(m.audio)
      const early = guardAudio(stats)
      if (early) return post({ type: 'transcript', id: m.id, text: '', dropped: early })
      const g = guardText(await parakeetText(model, m.audio), stats)
      post({ type: 'transcript', id: m.id, text: g.text, dropped: g.dropped })
    }
  } catch (err) {
    post({ type: 'error', id: (m as { id?: number }).id ?? null, message: (err as Error).message })
  }
}
