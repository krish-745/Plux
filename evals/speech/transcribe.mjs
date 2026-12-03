// Part 5 v4 §5.9 V4/V5: transcribe a folder of WAV clips with the browser's own model files and guard, under Node.
// Same lock, same decode options, same guard.ts; only the ONNX runtime differs (onnxruntime-node, not WASM), so treat a
// result within a point of a browser run as the same. Never reaches the network: models load from public/speech/.
//
//   node evals/speech/transcribe.mjs <clips-dir> <out.jsonl> [whisper_hinglish|whisper_swift|whisper_small_en|moonshine]
//
// Clips: 16-bit PCM or 32-bit float WAV, any rate, mono or stereo. Out: one {file, text, dropped, seconds, ms} per clip.
// Then: python -m evals.speech.score stt|confirm <out.jsonl> (see score.py).
import { readdirSync, readFileSync, writeFileSync } from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..")
const WEB = path.join(ROOT, "prototype/web")
const { env, pipeline } = await import(path.join(WEB, "node_modules/@huggingface/transformers/dist/transformers.node.mjs"))
const { clipStats, guardAudio, guardText, RATE } = await import(path.join(WEB, "lib/speech/guard.ts"))

const MODELS = {
  whisper_hinglish: "MaybeSomeone19/whisper-tiny-hinglish-onnx",
  whisper_swift: "Hirecentive-D3l/Whisper-Hindi2Hinglish-Swift-ONNX",
  whisper_small_en: "onnx-community/whisper-small.en",
  moonshine: "onnx-community/moonshine-base-ONNX",
}
const WHISPER_OPTS = { language: "en", task: "transcribe", return_timestamps: false, no_repeat_ngram_size: 3,
                       repetition_penalty: 1.1 } // as web/lib/speech/worker.ts
const EN_ONLY_OPTS = { return_timestamps: false, no_repeat_ngram_size: 3, repetition_penalty: 1.1 }
const OPTS = {
  whisper_hinglish: WHISPER_OPTS,
  whisper_swift: WHISPER_OPTS, // "en", as Oriserve's card says; "hi" garbled English in a side-by-side run
  whisper_small_en: EN_ONLY_OPTS, // an English-only model refuses language and task
  moonshine: null,
}

export function readWav(buf) {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength)
  if (buf.toString("ascii", 0, 4) !== "RIFF" || buf.toString("ascii", 8, 12) !== "WAVE") throw new Error("not a WAV")
  let at = 12, fmt = null, data = null
  while (at + 8 <= buf.length) {
    const id = buf.toString("ascii", at, at + 4), size = dv.getUint32(at + 4, true)
    if (id === "fmt ") fmt = { format: dv.getUint16(at + 8, true), channels: dv.getUint16(at + 10, true),
                               rate: dv.getUint32(at + 12, true), bits: dv.getUint16(at + 22, true) }
    if (id === "data") data = { at: at + 8, size: Math.min(size, buf.length - at - 8) }
    at += 8 + size + (size % 2)
  }
  if (!fmt || !data) throw new Error("WAV without fmt or data")
  const step = fmt.bits / 8, frames = Math.floor(data.size / (step * fmt.channels)), mono = new Float32Array(frames)
  for (let i = 0; i < frames; i++) {
    let s = 0
    for (let c = 0; c < fmt.channels; c++) {
      const o = data.at + (i * fmt.channels + c) * step
      s += fmt.format === 3 ? dv.getFloat32(o, true) : fmt.bits === 16 ? dv.getInt16(o, true) / 32768
        : fmt.bits === 32 ? dv.getInt32(o, true) / 2147483648 : (dv.getUint8(o) - 128) / 128
    }
    mono[i] = s / fmt.channels
  }
  if (fmt.rate === RATE) return mono
  const out = new Float32Array(Math.floor((frames * RATE) / fmt.rate)) // linear resample; fine for speech eval
  for (let i = 0; i < out.length; i++) {
    const x = (i * fmt.rate) / RATE, j = Math.floor(x), f = x - j
    out[i] = mono[j] * (1 - f) + (mono[Math.min(j + 1, frames - 1)] ?? 0) * f
  }
  return out
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [dir, out, engine = "whisper_hinglish"] = process.argv.slice(2)
  if (!dir || !out || !MODELS[engine]) {
    console.error("usage: node evals/speech/transcribe.mjs <clips-dir> <out.jsonl> [whisper_hinglish|whisper_swift|whisper_small_en|moonshine]")
    process.exit(2)
  }
  env.allowLocalModels = true
  env.allowRemoteModels = false
  env.localModelPath = path.join(WEB, "public/speech/models/")
  const asr = await pipeline("automatic-speech-recognition", MODELS[engine], { dtype: "q8" })
  const rows = []
  for (const f of readdirSync(dir).filter((x) => x.toLowerCase().endsWith(".wav")).sort()) {
    const audio = readWav(readFileSync(path.join(dir, f)))
    const stats = clipStats(audio)
    const t0 = performance.now()
    let text = "", dropped = guardAudio(stats)
    if (!dropped) {
      const o = await (OPTS[engine] ? asr(audio, OPTS[engine]) : asr(audio))
      ;({ text, dropped } = guardText(Array.isArray(o) ? o.map((x) => x.text).join(" ") : o.text, stats))
    }
    rows.push({ file: f, engine, text, dropped, seconds: +stats.seconds.toFixed(2), ms: Math.round(performance.now() - t0) })
    console.log(`${f}\t${dropped ?? ""}\t${text}`)
  }
  writeFileSync(out, rows.map((r) => JSON.stringify(r)).join("\n") + "\n")
  console.log(`${rows.length} clips -> ${out}`)
}
