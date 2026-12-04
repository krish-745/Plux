// Supertonic 3 (Supertone, OpenRAIL-M weights) in the voice worker, as a second browser voice next to Kokoro (§5.19).
// A typed port of Supertone's browser helper (supertone-oss-archive/supertonic, web/helper.js, MIT; the repo was
// archived in Sept 2026, so fixes will not come from upstream). Changes from it: flat Float32Arrays instead of nested
// arrays, files read from our origin through Cache Storage (one download per browser, like every other model), no
// fetch to any other host, and only the language and voices we ship.
//
// MIT License, Copyright (c) Supertone Inc. Permission is hereby granted, free of charge, to any person obtaining a
// copy of this software and associated documentation files, to deal in the Software without restriction, subject to
// the conditions in the original LICENSE. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.
import * as ort from "onnxruntime-web"

import { SUPERTONIC_ONNX, supertonicFiles } from "./model-files"

const BASE = "/speech/models/"
const CACHE = "transformers-cache" // keyed by URL, the same cache models.ts fills from Admin
export { SUPERTONIC_ONNX, supertonicFiles }

type Cfg = { ae: { sample_rate: number; base_chunk_size: number }; ttl: { chunk_compress_factor: number; latent_dim: number } }
type Style = { ttl: ort.Tensor; dp: ort.Tensor }
export type Supertonic = {
  rate: number
  say: (text: string, opts?: { steps?: number; speed?: number }) => Promise<Float32Array>
}

async function fileBytes(url: string, onBytes?: (n: number, total: number) => void): Promise<Uint8Array> {
  let cache: Cache | null = null
  try {
    cache = await caches.open(CACHE)
    const hit = await cache.match(url)
    if (hit) {
      const b = new Uint8Array(await hit.arrayBuffer())
      onBytes?.(b.length, b.length)
      return b
    }
  } catch {
    cache = null
  }
  const r = await fetch(url)
  if (!r.ok || !r.body) throw new Error(`Couldn't fetch ${url.split("/").pop()} (${r.status}).`)
  const total = Number(r.headers.get("content-length") ?? 0)
  const parts: Uint8Array[] = []
  let got = 0
  const reader = r.body.getReader()
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    parts.push(value)
    got += value.length
    onBytes?.(got, total || got)
  }
  const b = new Uint8Array(await new Blob(parts as BlobPart[]).arrayBuffer())
  try {
    await cache?.put(url, new Response(b as BlobPart, { headers: { "content-length": String(b.length) } }))
  } catch {}
  return b
}
const json = async <T,>(url: string): Promise<T> => JSON.parse(new TextDecoder().decode(await fileBytes(url))) as T

/** Supertone's text clean-up, for English: NFKD, symbols to words or spaces, tidy spacing, end with punctuation. */
export function cleanText(text: string): string {
  let t = text.normalize("NFKD").replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{1F1E6}-\u{1F1FF}]+/gu, "")
  const swaps: [string, string][] = [["–", "-"], ["‑", "-"], ["—", "-"], ["_", " "], ["“", '"'], ["”", '"'],
    ["‘", "'"], ["’", "'"], ["´", "'"], ["`", "'"], ["[", " "], ["]", " "], ["|", " "], ["/", " "], ["#", " "],
    ["→", " "], ["←", " "], ["@", " at "], ["e.g.,", "for example, "], ["i.e.,", "that is, "]]
  for (const [a, b] of swaps) t = t.replaceAll(a, b)
  t = t.replace(/[♥☆♡©\\]/g, "").replace(/ ([,.!?;:'])/g, "$1")
  while (t.includes('""')) t = t.replace('""', '"')
  while (t.includes("''")) t = t.replace("''", "'")
  t = t.replace(/\s+/g, " ").trim()
  if (!/[.!?;:,'"')\]}…]$/.test(t)) t += "."
  return t
}

/** Sentence chunks of at most `max` characters (Supertone's rule: 300 for English). */
export function chunks(text: string, max = 300): string[] {
  const out: string[] = []
  for (const para of text.trim().split(/\n\s*\n+/).map((p) => p.trim()).filter(Boolean)) {
    let cur = ""
    for (const s of para.split(/(?<!Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.|etc\.|e\.g\.|i\.e\.|vs\.)(?<!\b[A-Z]\.)(?<=[.!?])\s+/)) {
      if (cur && cur.length + s.length + 1 > max) {
        out.push(cur)
        cur = s
      } else cur = cur ? `${cur} ${s}` : s
    }
    if (cur) out.push(cur)
  }
  return out
}

function gaussian(n: number): Float32Array {
  const a = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    const u1 = Math.max(1e-4, Math.random())
    a[i] = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * Math.random())
  }
  return a
}

/** Load Supertonic 3. `onProgress` gets 0..100 over the four ONNX files' bytes. */
export async function loadSupertonic(model: string, voice: string, device: "wasm" | "webgpu",
                                     onProgress: (pct: number) => void): Promise<Supertonic> {
  const dir = `${BASE}${model}/`
  const seen = new Map<string, [number, number]>()
  const report = () => {
    let d = 0, t = 0
    for (const [n, tot] of seen.values()) {
      d += n
      t += tot
    }
    if (t) onProgress(Math.min(100, (d / t) * 100))
  }
  const [cfg, indexer, styleJson, ...bytes] = await Promise.all([
    json<Cfg>(`${dir}onnx/tts.json`),
    json<number[]>(`${dir}onnx/unicode_indexer.json`),
    json<{ style_ttl: { dims: number[]; data: unknown[] }; style_dp: { dims: number[]; data: unknown[] } }>(
      `${dir}voice_styles/${voice}.json`),
    ...SUPERTONIC_ONNX.map((n) => fileBytes(`${dir}onnx/${n}.onnx`, (got, tot) => (seen.set(n, [got, tot]), report()))),
  ])
  const opts: ort.InferenceSession.SessionOptions = {
    executionProviders: device === "webgpu" ? ["webgpu", "wasm"] : ["wasm"], graphOptimizationLevel: "all" }
  const [dp, enc, est, voc] = await Promise.all(bytes.map((b) => ort.InferenceSession.create(b, opts)))
  const flat = (d: unknown[]) => Float32Array.from((d as number[]).flat(Infinity as 1) as number[])
  const style: Style = {
    ttl: new ort.Tensor("float32", flat(styleJson.style_ttl.data), styleJson.style_ttl.dims),
    dp: new ort.Tensor("float32", flat(styleJson.style_dp.data), styleJson.style_dp.dims),
  }
  const rate = cfg.ae.sample_rate
  const chunkSize = cfg.ae.base_chunk_size * cfg.ttl.chunk_compress_factor
  const latentDim = cfg.ttl.latent_dim * cfg.ttl.chunk_compress_factor

  async function one(text: string, steps: number, speed: number): Promise<Float32Array> {
    const s = `<en>${cleanText(text)}</en>`
    const ids = new BigInt64Array(s.length)
    for (let j = 0; j < s.length; j++) {
      const cp = s.codePointAt(j) ?? 0
      ids[j] = BigInt(cp < indexer.length ? indexer[cp] : -1)
    }
    const textIds = new ort.Tensor("int64", ids, [1, s.length])
    const textMask = new ort.Tensor("float32", new Float32Array(s.length).fill(1), [1, 1, s.length])
    const { duration } = await dp.run({ text_ids: textIds, style_dp: style.dp, text_mask: textMask })
    const seconds = (duration.data as Float32Array)[0] / speed
    const { text_emb } = await enc.run({ text_ids: textIds, style_ttl: style.ttl, text_mask: textMask })
    const len = Math.max(1, Math.ceil(Math.floor(seconds * rate) / chunkSize))
    const latentMask = new ort.Tensor("float32", new Float32Array(len).fill(1), [1, 1, len])
    let xt = gaussian(latentDim * len)
    const total = new ort.Tensor("float32", new Float32Array([steps]), [1])
    for (let step = 0; step < steps; step++) {
      const out = await est.run({
        noisy_latent: new ort.Tensor("float32", xt, [1, latentDim, len]), text_emb, style_ttl: style.ttl,
        latent_mask: latentMask, text_mask: textMask, current_step: new ort.Tensor("float32", new Float32Array([step]), [1]),
        total_step: total,
      })
      xt = out.denoised_latent.data as Float32Array
    }
    const { wav_tts } = await voc.run({ latent: new ort.Tensor("float32", xt, [1, latentDim, len]) })
    const wav = wav_tts.data as Float32Array
    return wav.subarray(0, Math.min(wav.length, Math.floor(seconds * rate)))
  }

  return {
    rate,
    async say(text, o = {}) {
      const steps = o.steps ?? 5
      const speed = o.speed ?? 1.05
      const parts: Float32Array[] = []
      const gap = new Float32Array(Math.floor(0.3 * rate))
      for (const c of chunks(text)) {
        if (parts.length) parts.push(gap)
        parts.push(await one(c, steps, speed))
      }
      const out = new Float32Array(parts.reduce((a, p) => a + p.length, 0))
      let at = 0
      for (const p of parts) {
        out.set(p, at)
        at += p.length
      }
      return out
    },
  }
}
