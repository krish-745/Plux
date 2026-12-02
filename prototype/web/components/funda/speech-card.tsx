"use client"

import * as React from "react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { COPY } from "@/lib/copy"
import { browserVoice, downloadMb } from "@/lib/speech/client"
import { useSpeech } from "@/lib/speech/use-speech"

const C = COPY.speech

/** Speech on You (Part 5 v4 §5.5 step 9, v3): turn it on (the size shows first, from the config: speech in plus Kokoro
 *  when it is the voice), hands-free, and the disclosure that the voice is a model's, with the engines' credit from the
 *  config. Shown only when the server offers speech and this build carries the model. */
export function SpeechCard({ sid }: { sid: string }) {
  const s = useSpeech(sid, () => {})
  const [asked, setAsked] = React.useState(false)
  if (!s.available) return null
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{C.title}</CardTitle>
        <CardDescription>{C.blurb}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3 text-sm">
        {!s.prefs?.speech_on ? (
          asked ? (
            <div className="flex flex-col gap-2">
              <p>{s.cfg && C.download(downloadMb(s.cfg))}</p>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={async () => {
                    await s.load()
                    await s.savePrefs({ speech_on: true })
                  }}
                >
                  {C.turnOn}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setAsked(false)}>
                  {C.cancel}
                </Button>
              </div>
            </div>
          ) : (
            <Button size="sm" className="self-start" onClick={() => setAsked(true)}>
              {C.turnOn}
            </Button>
          )
        ) : (
          <div className="flex flex-col gap-2">
            <label className="flex items-start gap-2">
              <input
                type="checkbox"
                className="mt-1"
                checked={s.prefs?.voice_mode === "hands_free"}
                onChange={(e) => void s.setHandsFree(e.target.checked)}
              />
              <span>
                {C.handsFree}
                <span className="block text-xs text-muted-foreground">{C.handsFreeHelp}</span>
              </span>
            </label>
            {s.prefs?.voice_mode === "hands_free" && (
              <label className="flex items-center gap-2 text-sm">
                {C.patience.label}
                <select
                  className="rounded-md border bg-background px-2 py-1 text-sm"
                  value={s.prefs?.voice_patience ?? "normal"}
                  onChange={(e) => void s.savePrefs({ voice_patience: e.target.value as "quick" | "normal" | "patient" })}
                >
                  {(["quick", "normal", "patient"] as const).map((k) => (
                    <option key={k} value={k}>{C.patience[k]}</option>
                  ))}
                </select>
              </label>
            )}
            {s.echo === false && <p className="text-xs text-muted-foreground">{C.handsFreeUnavailable}</p>}
            {!s.voiceUp && (
              <p className="text-xs text-muted-foreground">
                {browserVoice(s.cfg?.tts.engine) ? C.noVoiceDevice : C.noVoice}
              </p>
            )}
            <Button size="sm" variant="ghost" className="self-start" onClick={() => void s.savePrefs({ speech_on: false })}>
              {C.turnOff}
            </Button>
          </div>
        )}
        {s.progress !== null && <Progress value={s.progress * 100} aria-label={C.downloading} />}
        {s.error && <p className="text-xs text-destructive">{s.error}</p>}
        <p className="text-xs text-muted-foreground">
          {s.cfg?.disclosure ?? C.disclosure} {s.cfg?.credit ? `${s.cfg.credit}.` : ""}
        </p>
      </CardContent>
    </Card>
  )
}
