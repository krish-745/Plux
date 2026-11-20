// Hands-free (Part 5 v3 §5.8): voice-activity detection in the browser with @ricky0123/vad-web (ISC) and the Silero
// model (MIT upstream). Its worklet, model and runtime load from /speech/vad/ on our own origin, never a CDN. It uses
// our own mic stream (echo cancellation on), so the Professor's voice is removed before the detector hears it.
// Opt-in, and offered only where the browser reports echo cancellation on; hold-to-talk stays the default.

export type HandsFree = { stop: () => Promise<void> }

export async function startHandsFree(opts: {
  stream: MediaStream
  silenceMs: number
  onStart: () => void // speech began (barge-in if the Professor is talking)
  onClip: (audio: Float32Array) => void // 16 kHz mono, the utterance
}): Promise<HandsFree> {
  const { MicVAD } = await import("@ricky0123/vad-web")
  const vad = await MicVAD.new({
    model: "v5",
    baseAssetPath: "/speech/vad/",
    onnxWASMBasePath: "/speech/vad/ort/",
    getStream: async () => opts.stream,
    pauseStream: async () => {},
    resumeStream: async (s) => s,
    redemptionMs: opts.silenceMs, // the end-of-turn silence
    minSpeechMs: 250, // shorter sounds are not speech: a cough doesn't stop the Professor
    preSpeechPadMs: 200,
    onSpeechRealStart: () => opts.onStart(),
    onSpeechEnd: (audio: Float32Array) => {
      opts.onClip(audio.length > 16000 * 30 ? audio.slice(0, 16000 * 30) : audio) // clips are capped at 30 s
    },
    startOnLoad: true,
  })
  return { stop: () => vad.destroy() }
}
