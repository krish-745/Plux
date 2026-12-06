/**
 * The Board's ears: one STT worker (stt.worker.ts), loaded on first use. Speech to text is offered only when the
 * image carries Parakeet (`/speech/manifest.json` lists it, as the speech stack's client checks); otherwise the mic
 * stays greyed and typing is the way in.
 *
 * `funda.voice.fakeStt` in this browser's localStorage makes every clip come back as that text: the e2e runs use it,
 * since the model is 0.66 GB and never in git.
 */
import { PARAKEET_MODEL } from './parakeet'

export interface Stt {
  /** True once the model can take a clip. */
  ready(): boolean
  /** Loads the model (once). Rejects when speech to text isn't on this build. */
  load(onProgress?: (pct: number) => void): Promise<void>
  /** A 16 kHz mono clip to text ('' when the guard dropped it). */
  transcribe(audio16k: Float32Array): Promise<string>
}

const fakeText = () => {
  try {
    return localStorage.getItem('funda.voice.fakeStt')
  } catch {
    return null
  }
}

/** Whether this build carries the Parakeet model. */
export async function sttAvailable(): Promise<boolean> {
  if (fakeText()) return true
  try {
    const r = await fetch('/speech/manifest.json', { cache: 'no-store' })
    if (!r.ok) return false
    const m = (await r.json()) as { models?: string[] }
    return !!m.models?.includes(PARAKEET_MODEL)
  } catch {
    return false
  }
}

export function createStt(): Stt {
  let worker: Worker | null = null
  let loading: Promise<void> | null = null
  let ok = false
  let n = 0
  const waiting = new Map<number, { ok: (t: string) => void; no: (e: Error) => void }>()

  function load(onProgress?: (pct: number) => void) {
    if (fakeText()) {
      ok = true
      return Promise.resolve()
    }
    loading ??= new Promise<void>((res, rej) => {
      worker = new Worker(new URL('./stt.worker.ts', import.meta.url), { type: 'module' })
      worker.onmessage = (e: MessageEvent<{ type: string; id?: number; text?: string; pct?: number; message?: string }>) => {
        const m = e.data
        if (m.type === 'progress') onProgress?.(m.pct ?? 0)
        else if (m.type === 'ready') {
          ok = true
          res()
        } else if (m.type === 'transcript' && m.id !== undefined) {
          waiting.get(m.id)?.ok(m.text ?? '')
          waiting.delete(m.id)
        } else if (m.type === 'error') {
          const err = new Error(m.message ?? 'speech to text failed')
          if (m.id === null || m.id === undefined) {
            loading = null
            rej(err)
          } else {
            waiting.get(m.id)?.no(err)
            waiting.delete(m.id)
          }
        }
      }
      const gpu = typeof navigator !== 'undefined' && 'gpu' in navigator
      worker.postMessage({ type: 'load', device: gpu ? 'webgpu' : 'wasm' })
    })
    return loading
  }

  return {
    ready: () => ok,
    load,
    async transcribe(audio) {
      const fake = fakeText()
      if (fake) return fake
      await load()
      const id = ++n
      return new Promise<string>((ok, no) => {
        waiting.set(id, { ok, no })
        worker!.postMessage({ type: 'transcribe', id, audio }, [audio.buffer])
      })
    }
  }
}

/** One model per page: Talk, the Board and the idle warm-up all use this, so the 0.66 GB loads once. */
let shared: Stt | null = null
export const sharedStt = () => (shared ??= createStt())
