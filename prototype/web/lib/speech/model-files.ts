// Which files each speech model reads, and the speech lab's list of models (§5.19). No imports on purpose: the unit
// tests load this file straight into Node (tests/lab.test.mjs).

export type ManifestFile = { repo: string; path: string; bytes: number }

export const PARAKEET_FILES = {
  encoder: "encoder-model.int8.onnx",
  decoder: "decoder_joint-model.int8.onnx",
  vocab: "vocab.txt",
} as const

export const SUPERTONIC_ONNX = ["duration_predictor", "text_encoder", "vector_estimator", "vocoder"] as const
export const supertonicFiles = (voice: string) => [
  ...SUPERTONIC_ONNX.map((n) => `onnx/${n}.onnx`),
  "onnx/tts.json",
  "onnx/unicode_indexer.json",
  `voice_styles/${voice}.json`,
]

/** gpu: whether a choice can run on WebGPU (yes), must (only), or can't (no: Whisper q8 gave garbage there, §5.17;
 *  Kokoro q8 has no WebGPU kernels). Mirrors prototype/api/speech/config.py's STT_MODELS (tests/lab.test.mjs checks the two agree). */
export const STT_CHOICES = [
  { engine: "parakeet", name: "Parakeet TDT 0.6B v2", model: "ysdede/parakeet-tdt-0.6b-v2-onnx", dtype: "int8", device: "wasm", gpu: "yes",
    files: Object.values(PARAKEET_FILES) as string[] },
  { engine: "whisper_small_en", name: "Whisper small.en", model: "onnx-community/whisper-small.en", dtype: "q8", device: "wasm", gpu: "no",
    files: ["onnx/encoder_model_quantized.onnx"] },
  { engine: "whisper_turbo", name: "Whisper large-v3-turbo", model: "onnx-community/whisper-large-v3-turbo", dtype: "q4f16",
    device: "webgpu", gpu: "only", files: ["onnx/encoder_model_q4f16.onnx"] },
  { engine: "whisper_swift", name: "Whisper Hinglish Swift", model: "Hirecentive-D3l/Whisper-Hindi2Hinglish-Swift-ONNX", dtype: "q8",
    device: "wasm", gpu: "no", files: ["onnx/encoder_model_quantized.onnx"] },
  { engine: "whisper_hinglish", name: "Whisper-tiny Hinglish", model: "MaybeSomeone19/whisper-tiny-hinglish-onnx", dtype: "q8",
    device: "wasm", gpu: "no", files: ["onnx/encoder_model_quantized.onnx"] },
  { engine: "moonshine", name: "Moonshine base", model: "onnx-community/moonshine-base-ONNX", dtype: "q8", device: "wasm", gpu: "no",
    files: ["onnx/encoder_model_quantized.onnx"] },
] as const
export type SttChoice = (typeof STT_CHOICES)[number]

/** Mirrors config.py's Kokoro dtypes and Supertonic voices. */
// where: server voices come from the tts container through our API (§5.20): nothing to download, 24 kHz PCM.
export const TTS_CHOICES = [
  { id: "server_supertonic_F1", name: "Supertonic 3, voice F1, on the server", engine: "supertonic", model: "Supertone/supertonic-3",
    dtype: "fp32", gpu: "no", where: "server", voice: "F1", rate: 24000, files: [] },
  { id: "server_supertonic_M1", name: "Supertonic 3, voice M1, on the server", engine: "supertonic", model: "Supertone/supertonic-3",
    dtype: "fp32", gpu: "no", where: "server", voice: "M1", rate: 24000, files: [] },
  { id: "server_kokoro", name: "Kokoro-82M, on the server", engine: "kokoro", model: "onnx-community/Kokoro-82M-v1.0-ONNX",
    dtype: "fp32", gpu: "no", where: "server", voice: "af_heart", rate: 24000, files: [] },
  { id: "kokoro_fp32", name: "Kokoro-82M fp32", engine: "kokoro", model: "onnx-community/Kokoro-82M-v1.0-ONNX", dtype: "fp32", gpu: "yes",
    where: "browser", voice: "af_heart", rate: 24000, files: ["onnx/model.onnx", "voices/af_heart.bin"] },
  { id: "kokoro_q8", name: "Kokoro-82M q8", engine: "kokoro", model: "onnx-community/Kokoro-82M-v1.0-ONNX", dtype: "q8", gpu: "no",
    where: "browser", voice: "af_heart", rate: 24000, files: ["onnx/model_quantized.onnx", "voices/af_heart.bin"] },
  { id: "supertonic_F1", name: "Supertonic 3, voice F1", engine: "supertonic", model: "Supertone/supertonic-3", dtype: "fp32", gpu: "yes",
    where: "browser", voice: "F1", rate: 44100, files: supertonicFiles("F1") },
  { id: "supertonic_M1", name: "Supertonic 3, voice M1", engine: "supertonic", model: "Supertone/supertonic-3", dtype: "fp32", gpu: "yes",
    where: "browser", voice: "M1", rate: 44100, files: supertonicFiles("M1") },
] as const
export type TtsChoice = (typeof TTS_CHOICES)[number]

/** MB this choice downloads, or null when the image doesn't carry it. Whisper rows count the whole repo. */
export function choiceBytes(files: ManifestFile[], model: string, needed: readonly string[], whole: boolean): number | null {
  const mine = files.filter((f) => f.repo === model)
  if (!needed.every((p) => mine.some((f) => f.path === p))) return null
  const take = whole ? mine : mine.filter((f) => needed.includes(f.path) || !/\.(onnx|bin)$/.test(f.path))
  return take.reduce((a, f) => a + f.bytes, 0)
}

/** Linear resample to 16 kHz, for feeding the voice's own output to speech-to-text (a round trip with no mic). */
export function to16kFrom(pcm: Float32Array, rate: number): Float32Array {
  const n = Math.floor((pcm.length * 16000) / rate)
  const out = new Float32Array(n)
  const step = rate / 16000
  for (let i = 0; i < n; i++) {
    const x = i * step
    const j = Math.floor(x)
    const f = x - j
    out[i] = (pcm[j] ?? 0) * (1 - f) + (pcm[j + 1] ?? 0) * f
  }
  return out
}
