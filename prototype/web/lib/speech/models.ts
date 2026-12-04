// Speech models on this device (Admin > System). The models load in the browser, so "downloaded" means "in this
// browser's Cache Storage", in the same caches the workers read:
//   transformers-cache  Transformers.js keys each file by its local path (/speech/models/<repo>/<file>)
//   kokoro-voices       kokoro-js keys each voice file by its Hugging Face URL, though the file comes from our copy
// Downloading here fills those caches straight from our own origin, with byte-level progress, without starting an
// ONNX session. The Professor then loads from the cache with no download. Remove deletes the same entries.
import { browserVoice, type SpeechConfig } from "@/lib/speech/client"
import { HF_VOICES } from "@/lib/speech/offline-fetch"
import { PARAKEET_FILES } from "@/lib/speech/parakeet"
import { supertonicFiles } from "@/lib/speech/supertonic"

const BASE = "/speech/models/"
const TF_CACHE = "transformers-cache"
const VOICE_CACHE = "kokoro-voices"

type ManifestFile = { repo: string; path: string; bytes: number }
export type ModelFile = { url: string; cache: string; key: string; bytes: number }
export type LocalModel = { id: string; role: "in" | "out"; name: string; repo: string; files: ModelFile[]; bytes: number }

let manifest: Promise<ManifestFile[]> | null = null
function manifestFiles(): Promise<ManifestFile[]> {
  manifest ??= fetch("/speech/manifest.json", { cache: "no-store" })
    .then((r) => (r.ok ? r.json() : { files: [] }))
    .then((j: { files?: ManifestFile[] }) => j.files ?? [])
    .catch(() => [])
  return manifest
}

const STT_NAMES: Record<string, string> = {
  whisper_hinglish: "Whisper-tiny Hinglish",
  whisper_swift: "Whisper-Hindi2Hinglish-Swift (Oriserve)",
  whisper_small_en: "Whisper small.en",
  whisper_turbo: "Whisper large-v3-turbo",
  moonshine: "Moonshine base",
  parakeet: "Parakeet TDT 0.6B v2 (NVIDIA)",
}

/** Transformers.js's file suffix for each dtype we ship (q8 is its "_quantized"; fp32 has none). */
const SUFFIX: Record<string, string> = { q8: "_quantized", q4: "_q4", q4f16: "_q4f16", fp32: "" }
const suffix = (dtype?: string) => SUFFIX[dtype ?? "q8"] ?? "_quantized"
export const sttOnnx = (dtype?: string) => ({
  encoder: `onnx/encoder_model${suffix(dtype)}.onnx`,
  decoder: `onnx/decoder_model_merged${suffix(dtype)}.onnx`,
})
export const kokoroOnnx = (dtype?: string) => `onnx/model${suffix(dtype)}.onnx`

/** The models this configuration uses: speech in always, and the voice when this browser makes it. A server voice
 *  (the tts container, §5.20, or Indus) has nothing to download. */
export async function localModels(cfg: SpeechConfig): Promise<LocalModel[]> {
  const files = await manifestFiles()
  const out: LocalModel[] = []
  const tf = (f: ManifestFile): ModelFile => {
    const url = `${BASE}${f.repo}/${f.path}`
    return { url, cache: TF_CACHE, key: url, bytes: f.bytes }
  }
  if (cfg.stt.model && cfg.stt.engine) {
    // only this dtype's ONNX files: the image may carry other builds of the same repo. Parakeet keeps its files at the
    // repo root (parakeet.js's layout), and reads them through the same cache (parakeet.ts).
    const onnx = new Set(Object.values(sttOnnx(cfg.stt.dtype)))
    const keep = (f: ManifestFile) =>
      cfg.stt.engine === "parakeet"
        ? Object.values(PARAKEET_FILES).includes(f.path as never)
        : !f.path.startsWith("onnx/") || onnx.has(f.path)
    const fs = files.filter((f) => f.repo === cfg.stt.model && keep(f)).map(tf)
    out.push({ id: "stt", role: "in", name: STT_NAMES[cfg.stt.engine] ?? cfg.stt.engine, repo: cfg.stt.model, files: fs,
               bytes: fs.reduce((a, f) => a + f.bytes, 0) })
  }
  if (cfg.tts.engine === "kokoro" && cfg.tts.model && browserVoice(cfg.tts)) {
    const fs: ModelFile[] = []
    for (const f of files.filter((x) => x.repo === cfg.tts.model)) {
      if (f.path.startsWith("voices/")) {
        if (f.path !== `voices/${cfg.tts.voice}.bin`) continue // only the voice in use
        fs.push({ url: `${BASE}${f.repo}/${f.path}`, cache: VOICE_CACHE, key: HF_VOICES + f.path.slice(7), bytes: f.bytes })
      } else if (!f.path.startsWith("onnx/") || f.path === kokoroOnnx(cfg.tts.dtype)) fs.push(tf(f))
    }
    out.push({ id: "tts", role: "out", name: `Kokoro-82M, voice ${cfg.tts.voice}`, repo: cfg.tts.model, files: fs,
               bytes: fs.reduce((a, f) => a + f.bytes, 0) })
  }
  if (cfg.tts.engine === "supertonic" && cfg.tts.model && cfg.tts.voice && browserVoice(cfg.tts)) {
    const want = new Set(supertonicFiles(cfg.tts.voice))
    const fs = files.filter((f) => f.repo === cfg.tts.model && want.has(f.path)).map(tf)
    out.push({ id: "tts", role: "out", name: `Supertonic 3, voice ${cfg.tts.voice}`, repo: cfg.tts.model, files: fs,
               bytes: fs.reduce((a, f) => a + f.bytes, 0) })
  }
  return out
}

/** Bytes of this model already in the browser's caches. */
export async function cachedBytes(m: LocalModel): Promise<number> {
  if (typeof caches === "undefined") return 0
  let got = 0
  for (const f of m.files) {
    try {
      const c = await caches.open(f.cache)
      if (await c.match(f.key)) got += f.bytes
    } catch {
      // private mode or storage blocked: counts as not downloaded
    }
  }
  return got
}

/** Download every missing file into the caches. `onBytes` gets the running total, cached files included. */
export async function downloadModel(m: LocalModel, onBytes: (done: number) => void, signal?: AbortSignal) {
  if (typeof caches === "undefined") throw new Error("This browser can't keep models (no Cache Storage).")
  let done = 0
  for (const f of m.files) {
    const c = await caches.open(f.cache)
    if (await c.match(f.key)) {
      done += f.bytes
      onBytes(done)
      continue
    }
    const r = await fetch(f.url, { signal, cache: "no-store" })
    if (!r.ok || !r.body) throw new Error(`Couldn't fetch ${f.url.split("/").pop()} (${r.status}).`)
    const reader = r.body.getReader()
    const parts: Uint8Array[] = []
    for (;;) {
      const { done: end, value } = await reader.read()
      if (end) break
      parts.push(value)
      done += value.length
      onBytes(done)
    }
    const blob = new Blob(parts as BlobPart[], { type: r.headers.get("content-type") ?? "application/octet-stream" })
    await c.put(f.key, new Response(blob, { headers: { "content-type": blob.type, "content-length": String(blob.size) } }))
  }
}

export async function removeModel(m: LocalModel) {
  if (typeof caches === "undefined") return
  for (const f of m.files) {
    try {
      await (await caches.open(f.cache)).delete(f.key)
    } catch {}
  }
}

/** "27 MB" for bytes, the way people read file sizes. */
export function mb(bytes: number): string {
  const v = bytes / 1_000_000
  if (v < 0.05) return "0 MB"
  return `${v < 10 ? v.toFixed(1) : Math.round(v)} MB`
}
