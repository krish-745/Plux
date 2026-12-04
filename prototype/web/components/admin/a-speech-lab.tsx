"use client"

import * as React from "react"
import { CopyIcon, MicIcon, PlayIcon, RepeatIcon, SquareIcon, UploadIcon, Volume2Icon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Progress } from "@/components/ui/progress"
import { Textarea } from "@/components/ui/textarea"
import { PageHead, Section, TableBox, msgOf, td, th } from "@/components/admin/a-shared"
import { openMic, recordClip, to16k } from "@/lib/speech/client"
import {
  STT_CHOICES, TTS_CHOICES, canRun, choiceBytes, hasWebgpu, manifest, play, serverLab, serverStatus, sttLab, to16kFrom,
  ttsLab, type Device, type ServerStatus, type SttChoice, type TtsChoice,
} from "@/lib/speech/lab"
import { mb } from "@/lib/speech/models"
import { splitForVoice } from "@/lib/speech/voice-split"

type Load = { state: "idle" } | { state: "loading"; pct: number | null } | { state: "ready"; ms: number } | { state: "error"; msg: string }
type Run = {
  at: string; kind: "speech to text" | "voice"; model: string; audio_s: number; load_s: number | null
  first_s: number | null; total_s: number; rtf: number; text: string; dropped?: string | null
}
type Avail<T> = { c: T; bytes: number | null; runnable: boolean; note?: string } // note: shown instead of the size

const SAMPLES = [
  "Recursion is when a function calls itself, with a smaller piece of the problem each time.",
  "You scored 14 out of 20 on graphs. Let's spend 25 minutes on shortest paths before Friday's quiz.",
  "Good question. A stack overflow happens when the calls never reach the base case.",
]
const DROPPED: Record<string, string> = { // guard.ts's verdicts, in words
  too_short: "Too short to be speech", too_quiet: "Too quiet to hear anything", no_voice: "No voice in it, only noise",
  phantom: "The model heard words that weren't there (a known Whisper habit), so they were dropped",
  empty: "The model heard nothing",
}
const sec = (ms: number) => `${(ms / 1000).toFixed(ms < 10_000 ? 2 : 1)} s`

function LoadLine({ load }: { load: Load }) {
  if (load.state === "idle") return <p className="text-xs text-muted-foreground">Not loaded yet. It loads on first use.</p>
  if (load.state === "error") return <p role="alert" className="text-xs text-destructive">Couldn&apos;t load: {load.msg}</p>
  if (load.state === "ready")
    return <p className="text-xs text-muted-foreground">Ready. Loaded in <span className="tabular-nums">{sec(load.ms)}</span>.</p>
  return (
    <div className="flex flex-col gap-1" aria-live="polite">
      <p className="text-xs text-muted-foreground">
        {load.pct == null ? "Starting the model" : load.pct < 100 ? `Downloading the model, ${Math.round(load.pct)}%` : "Starting the model"}
      </p>
      {load.pct != null && <Progress value={load.pct} className="h-1.5" />}
    </div>
  )
}

function Picker<T extends { name: string }>({ id, label, items, value, onChange, keyOf }: {
  id: string; label: string; items: Avail<T>[]; value: string; onChange: (k: string) => void; keyOf: (c: T) => string
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)}
              className="h-9 rounded-md border bg-background px-2.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
        {items.map(({ c, bytes, runnable, note }) => (
          <option key={keyOf(c)} value={keyOf(c)} disabled={bytes == null || !runnable}>
            {c.name}
            {note ? ` (${note})` : bytes == null ? " (not in this image)" : !runnable ? " (needs WebGPU)" : ` (${mb(bytes)})`}
          </option>
        ))}
      </select>
    </div>
  )
}

const DEV: Record<Device, string> = { wasm: "CPU", webgpu: "GPU" }

/** The device a run uses: what the person picked, unless the model or the browser rules it out. */
function deviceFor(can: "yes" | "only" | "no" | undefined, gpu: boolean, pick: Device): Device {
  if (can === "only") return "webgpu"
  if (can === "no" || !gpu) return "wasm"
  return pick
}

function DevicePick({ name, can, gpu, value, onChange }: {
  name: string; can?: "yes" | "only" | "no"; gpu: boolean; value: Device; onChange: (d: Device) => void
}) {
  const why = !gpu ? "This browser has no WebGPU, so models run on the CPU."
    : can === "no" ? "This model runs on the CPU only."
    : can === "only" ? "This model runs on the GPU only." : null
  return (
    <fieldset className="flex flex-col gap-1.5">
      <legend className="mb-1.5 text-sm font-medium">Runs on</legend>
      <div className="flex flex-wrap gap-4 text-sm">
        {(["wasm", "webgpu"] as const).map((d) => {
          const off = d === "webgpu" ? !gpu || can === "no" : can === "only"
          return (
            <label key={d} className={"flex min-h-6 items-center gap-2 " + (off ? "text-muted-foreground" : "cursor-pointer")}>
              <input type="radio" name={name} value={d} checked={value === d} disabled={off} onChange={() => onChange(d)}
                     className="accent-primary" />
              {d === "webgpu" ? "GPU (WebGPU)" : "CPU (WASM)"}
            </label>
          )
        })}
      </div>
      {why && <p className="text-xs text-muted-foreground">{why}</p>}
    </fieldset>
  )
}

/** Admin > Speech: try every speech model this image carries, on this device, and time each one. */
export function SpeechLab() {
  const [stts, setStts] = React.useState<Avail<SttChoice>[] | null>(null)
  const [ttss, setTtss] = React.useState<Avail<TtsChoice>[] | null>(null)
  const [sttKey, setSttKey] = React.useState("")
  const [ttsKey, setTtsKey] = React.useState("")
  const [steps, setSteps] = React.useState(5)
  const [gpu, setGpu] = React.useState(false) // this browser has WebGPU with f16
  const [server, setServer] = React.useState<ServerStatus | null>(null) // the tts container (§5.20)
  const [sttPick, setSttPick] = React.useState<Device>("webgpu")
  const [ttsPick, setTtsPick] = React.useState<Device>("webgpu")
  const [sttLoad, setSttLoad] = React.useState<Load>({ state: "idle" })
  const [ttsLoad, setTtsLoad] = React.useState<Load>({ state: "idle" })
  const [busy, setBusy] = React.useState<null | "recording" | "transcribing" | "speaking">(null)
  const [heard, setHeard] = React.useState<{ text: string; dropped: string | null; ms: number; audio_s: number } | null>(null)
  const [said, setSaid] = React.useState<{ pcm: Float32Array; rate: number; firstMs: number; totalMs: number } | null>(null)
  const [text, setText] = React.useState(SAMPLES[0])
  const [runs, setRuns] = React.useState<Run[]>([])
  const stt = React.useRef<{ key: string; lab: ReturnType<typeof sttLab>; loadMs: number | null } | null>(null)
  const tts = React.useRef<{ key: string; lab: ReturnType<typeof ttsLab>; loadMs: number | null } | null>(null)
  const file = React.useRef<HTMLInputElement>(null)
  const rec = React.useRef<{ stop: () => Promise<Float32Array>; close: () => void } | null>(null)

  React.useEffect(() => {
    let live = true
    void hasWebgpu().then((g) => live && setGpu(g))
    void Promise.all([manifest(), serverStatus()]).then(async ([files, srv]) => {
      const s = await Promise.all(STT_CHOICES.map(async (c) => ({
        c, bytes: choiceBytes(files, c.model, c.files, c.engine !== "parakeet"), runnable: await canRun(c) })))
      const t: Avail<TtsChoice>[] = TTS_CHOICES.map((c) => c.where === "server"
        ? srv.engines[c.engine] ? { c, bytes: 0, runnable: true, note: "nothing to download" }
          : { c, bytes: null, runnable: false, note: "the server voice isn't running" }
        : { c, bytes: choiceBytes(files, c.model, c.files, false), runnable: true })
      if (!live) return
      setServer(srv)
      setStts(s)
      setTtss(t)
      setSttKey(s.find((x) => x.bytes != null && x.runnable)?.c.engine ?? "")
      setTtsKey(t.find((x) => x.bytes != null && x.runnable)?.c.id ?? "")
    })
    return () => {
      live = false
      stt.current?.lab.close()
      tts.current?.lab.close()
      rec.current?.close()
    }
  }, [])

  const sttChoice = stts?.find((x) => x.c.engine === sttKey)?.c
  const ttsChoice = ttss?.find((x) => x.c.id === ttsKey)?.c
  const sttDev = deviceFor(sttChoice?.gpu, gpu, sttPick)
  const ttsDev = deviceFor(ttsChoice?.gpu, gpu, ttsPick)
  const onServer = ttsChoice?.where === "server"
  const engineInfo = onServer && ttsChoice ? server?.engines[ttsChoice.engine] : undefined
  const ttsWhere = onServer ? "server CPU" : DEV[ttsDev]

  async function sttReady() {
    if (!sttChoice) throw new Error("No speech-to-text model in this image.")
    const key = `${sttKey}|${sttDev}`
    if (stt.current?.key !== key) {
      stt.current?.lab.close()
      stt.current = { key, lab: sttLab(sttChoice, sttDev), loadMs: null }
      setSttLoad({ state: "loading", pct: null })
      try {
        const ms = await stt.current.lab.load((pct) => setSttLoad({ state: "loading", pct }))
        stt.current.loadMs = ms
        setSttLoad({ state: "ready", ms })
      } catch (e) {
        stt.current = null
        setSttLoad({ state: "error", msg: msgOf(e) })
        throw e
      }
    }
    return stt.current
  }

  async function ttsReady() {
    if (!ttsChoice) throw new Error("No voice model in this image.")
    const key = `${ttsKey}|${steps}|${onServer ? "server" : ttsDev}`
    if (tts.current?.key !== key) {
      tts.current?.lab.close()
      tts.current = { key, lab: onServer ? serverLab(ttsChoice, steps) : ttsLab(ttsChoice, steps, ttsDev), loadMs: null }
      setTtsLoad({ state: "loading", pct: null })
      try {
        const ms = await tts.current.lab.load((pct) => setTtsLoad({ state: "loading", pct }))
        tts.current.loadMs = ms
        setTtsLoad({ state: "ready", ms })
      } catch (e) {
        tts.current = null
        setTtsLoad({ state: "error", msg: msgOf(e) })
        throw e
      }
    }
    return tts.current
  }

  async function transcribe(audio: Float32Array) {
    setBusy("transcribing")
    try {
      const s = await sttReady()
      const firstLoad = s.loadMs
      s.loadMs = null // the load time is counted once, on the first run after loading
      const r = await s.lab.transcribe(audio)
      const audio_s = audio.length / 16000
      setHeard({ ...r, audio_s })
      setRuns((rs) => [{ at: new Date().toLocaleTimeString(), kind: "speech to text", model: `${sttChoice!.name}, ${DEV[sttDev]}`, audio_s,
        load_s: firstLoad == null ? null : firstLoad / 1000, first_s: null, total_s: r.ms / 1000, rtf: r.ms / 1000 / audio_s,
        text: r.text, dropped: r.dropped }, ...rs])
    } catch (e) {
      toast.error(msgOf(e))
    } finally {
      setBusy(null)
    }
  }

  async function startRecording() {
    if (busy) return
    try {
      void sttReady().catch(() => {}) // load while the student speaks
      const { stream } = await openMic()
      const r = recordClip(stream)
      rec.current = { stop: r.stop, close: () => stream.getTracks().forEach((t) => t.stop()) }
      setBusy("recording")
    } catch (e) {
      toast.error(`The mic didn't open: ${msgOf(e)}`)
    }
  }

  async function stopRecording() {
    const r = rec.current
    if (!r) return
    rec.current = null
    try {
      const audio = await r.stop()
      r.close()
      await transcribe(audio)
    } catch (e) {
      r.close()
      setBusy(null)
      toast.error(msgOf(e))
    }
  }

  async function upload(f: File | undefined) {
    if (!f) return
    try {
      await transcribe(await to16k(f))
    } catch (e) {
      toast.error(`Couldn't read that file: ${msgOf(e)}`)
    }
  }

  async function speak() {
    if (busy || !text.trim()) return
    setBusy("speaking")
    try {
      const t = await ttsReady()
      const firstLoad = t.loadMs
      t.loadMs = null
      const r = await t.lab.say(splitForVoice(text.trim()))
      setSaid(r)
      play(r.pcm, r.rate)
      const audio_s = r.pcm.length / r.rate
      setRuns((rs) => [{ at: new Date().toLocaleTimeString(), kind: "voice",
        model: ttsChoice!.name + (ttsChoice!.engine === "supertonic" ? `, ${steps} steps` : "") + `, ${ttsWhere}`, audio_s,
        // a server voice loaded once, when the container started: no load in this tab
        load_s: firstLoad == null || onServer ? null : firstLoad / 1000, first_s: r.firstMs / 1000, total_s: r.totalMs / 1000,
        rtf: r.totalMs / 1000 / audio_s, text: text.trim() }, ...rs])
    } catch (e) {
      toast.error(msgOf(e))
    } finally {
      setBusy(null)
    }
  }

  function copyRuns() {
    void navigator.clipboard.writeText(JSON.stringify({ device: navigator.userAgent, threads: navigator.hardwareConcurrency, runs }, null, 2))
      .then(() => toast.success(`Copied ${runs.length} runs`), () => toast.error("The browser didn't allow copying."))
  }

  const imageBytes = [...(stts ?? []), ...(ttss ?? []).filter((x) => x.c.where !== "server")]
  return (
    <div className="flex flex-col gap-5">
      <PageHead title="Speech lab"
                line="Try each speech model this image carries, on this device, and time it. Audio and results stay in this tab. Nothing changes what students' Professor uses (that's SPEECH_STT and SPEECH_TTS in .env)." />

      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="Speech to text" hint="Hold the button and talk, or upload a recording. The same checks as the Professor's run on every clip.">
          {stts && <Picker id="lab-stt" label="Model" items={stts} value={sttKey} keyOf={(c) => c.engine}
                           onChange={(k) => { setSttKey(k); setSttLoad({ state: "idle" }); setHeard(null) }} />}
          <DevicePick name="lab-stt-dev" can={sttChoice?.gpu} gpu={gpu} value={sttDev}
                      onChange={(d) => { setSttPick(d); setSttLoad({ state: "idle" }) }} />
          <LoadLine load={sttLoad} />
          <div className="flex flex-wrap gap-2">
            <Button
              onPointerDown={() => void startRecording()} onPointerUp={() => void stopRecording()}
              onPointerLeave={() => busy === "recording" && void stopRecording()}
              onKeyDown={(e) => (e.key === " " || e.key === "Enter") && !e.repeat && busy !== "recording" && void startRecording()}
              onKeyUp={(e) => (e.key === " " || e.key === "Enter") && void stopRecording()}
              disabled={!sttChoice || (busy !== null && busy !== "recording")}
              variant={busy === "recording" ? "destructive" : "default"}>
              {busy === "recording" ? <SquareIcon data-icon="inline-start" /> : <MicIcon data-icon="inline-start" />}
              {busy === "recording" ? "Recording: release to stop" : "Hold to talk"}
            </Button>
            <Button variant="outline" disabled={!sttChoice || busy !== null} onClick={() => file.current?.click()}>
              <UploadIcon data-icon="inline-start" />
              Upload a recording
            </Button>
            <input ref={file} type="file" accept="audio/*" className="sr-only" tabIndex={-1} aria-hidden="true"
                   onChange={(e) => { void upload(e.target.files?.[0]); e.target.value = "" }} />
            <Button variant="outline" disabled={!sttChoice || !said || busy !== null}
                    onClick={() => said && void transcribe(to16kFrom(said.pcm, said.rate))}>
              <RepeatIcon data-icon="inline-start" />
              Transcribe the last voice line
            </Button>
          </div>
          <div aria-live="polite" className="min-h-16 rounded-lg bg-muted/50 p-3 text-sm">
            {busy === "transcribing" ? <p className="text-muted-foreground">Transcribing…</p>
              : !heard ? <p className="text-muted-foreground">The transcript shows here.</p>
              : heard.dropped ? <p><Badge variant="secondary">Dropped</Badge> {DROPPED[heard.dropped] ?? heard.dropped}</p>
              : (
                <div className="flex flex-col gap-1">
                  <p className="text-pretty">&ldquo;{heard.text || "(nothing)"}&rdquo;</p>
                  <p className="text-xs text-muted-foreground tabular-nums">
                    {sec(heard.ms)} for {heard.audio_s.toFixed(1)} s of audio ({(heard.ms / 1000 / heard.audio_s).toFixed(2)}× real time)
                  </p>
                </div>
              )}
          </div>
        </Section>

        <Section title="The Professor's voice" hint="Speaks in the same short pieces the app uses, so 'first sound' is when a student would start hearing it.">
          {ttss && <Picker id="lab-tts" label="Voice" items={ttss} value={ttsKey} keyOf={(c) => c.id}
                           onChange={(k) => { setTtsKey(k); setTtsLoad({ state: "idle" }) }} />}
          {onServer ? (
            <p className="text-sm text-muted-foreground tabular-nums">
              Made on the server&apos;s CPU and streamed a sentence at a time. Nothing downloads to this browser.
              {engineInfo && ` It uses ${engineInfo.threads} threads and loaded once, in ${engineInfo.load_s.toFixed(1)} s, when the container started.`}
            </p>
          ) : (
            <DevicePick name="lab-tts-dev" can={ttsChoice?.gpu} gpu={gpu} value={ttsDev}
                        onChange={(d) => { setTtsPick(d); setTtsLoad({ state: "idle" }) }} />
          )}
          {ttsChoice?.engine === "supertonic" && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lab-steps">Steps: <span className="tabular-nums">{steps}</span> (fewer is faster, more is cleaner)</Label>
              <input id="lab-steps" type="range" min={2} max={10} value={steps} onChange={(e) => setSteps(Number(e.target.value))}
                     className="accent-primary" />
            </div>
          )}
          {!onServer && <LoadLine load={ttsLoad} />}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="lab-text">Text to speak</Label>
            <Textarea id="lab-text" value={text} onChange={(e) => setText(e.target.value)} rows={3} />
            <div className="flex flex-wrap gap-1.5">
              {SAMPLES.map((s, i) => (
                <Button key={i} size="sm" variant="ghost" onClick={() => setText(s)}>Sample {i + 1}</Button>
              ))}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void speak()} disabled={!ttsChoice || busy !== null || !text.trim()}>
              <Volume2Icon data-icon="inline-start" />
              {busy === "speaking" ? "Making the audio…" : "Speak"}
            </Button>
            <Button variant="outline" disabled={!said || busy !== null} onClick={() => said && play(said.pcm, said.rate)}>
              <PlayIcon data-icon="inline-start" />
              Play again
            </Button>
          </div>
          {said && (
            <p className="text-xs text-muted-foreground tabular-nums" aria-live="polite">
              First sound after {sec(said.firstMs)}. The whole line took {sec(said.totalMs)} for{" "}
              {(said.pcm.length / said.rate).toFixed(1)} s of audio ({(said.totalMs / 1000 / (said.pcm.length / said.rate)).toFixed(2)}× real time).
            </p>
          )}
        </Section>
      </div>

      <Section title="Runs" hint="Every try in this tab, newest first. Real-time factor under 1 means faster than the audio itself.">
        {runs.length === 0 ? (
          <p className="text-sm text-muted-foreground">No runs yet. Talk or speak a line above.</p>
        ) : (
          <>
            <div><Button size="sm" variant="outline" onClick={copyRuns}><CopyIcon data-icon="inline-start" />Copy as JSON</Button></div>
            <TableBox>
                <thead><tr>
                  <th className={th}>Time</th><th className={th}>Kind</th><th className={th}>Model</th>
                  <th className={th}>Audio</th><th className={th}>Load</th><th className={th}>First sound</th>
                  <th className={th}>Took</th><th className={th}>Real time</th><th className={th}>Text</th>
                </tr></thead>
                <tbody className="tabular-nums">
                  {runs.map((r, i) => (
                    <tr key={i}>
                      <td className={td}>{r.at}</td><td className={td}>{r.kind}</td><td className={td}>{r.model}</td>
                      <td className={td}>{r.audio_s.toFixed(1)} s</td>
                      <td className={td}>{r.load_s == null ? "loaded" : `${r.load_s.toFixed(1)} s`}</td>
                      <td className={td}>{r.first_s == null ? "n/a" : `${r.first_s.toFixed(2)} s`}</td>
                      <td className={td}>{r.total_s.toFixed(2)} s</td><td className={td}>{r.rtf.toFixed(2)}×</td>
                      <td className={td + " max-w-80 truncate"} title={r.text}>{r.dropped ? `dropped: ${r.dropped}` : r.text}</td>
                    </tr>
                  ))}
                </tbody>
            </TableBox>
          </>
        )}
      </Section>

      <Section title="In this image" hint="Speech model files the web image carries (SPEECH_MODELS at build). A browser downloads only the ones it uses, once.">
        <ul className="grid gap-1 text-sm sm:grid-cols-2">
          {imageBytes.map(({ c, bytes }) => (
            <li key={c.name} className="flex justify-between gap-3 border-b py-1 last:border-0">
              <span>{c.name}</span>
              <span className="text-muted-foreground tabular-nums">{bytes == null ? "not in this image" : mb(bytes)}</span>
            </li>
          ))}
        </ul>
      </Section>
    </div>
  )
}
