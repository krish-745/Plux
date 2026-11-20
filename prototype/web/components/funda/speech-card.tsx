"use client"

import * as React from "react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { COPY } from "@/lib/copy"
import { SPEECH_DOWNLOAD_MB } from "@/lib/speech/client"
import { useSpeech } from "@/lib/speech/use-speech"

const C = COPY.speech

/** Speech on You (Part 5 v3): turn it on (the size shows first), hands-free, and the disclosure that the voice is a
 *  model's, with its credit (CC-BY-4.0). Shown only when the server offers speech and this build carries the model. */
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
              <p>{C.download(SPEECH_DOWNLOAD_MB)}</p>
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
            {s.echo === false && <p className="text-xs text-muted-foreground">{C.handsFreeUnavailable}</p>}
            {!s.voiceUp && <p className="text-xs text-muted-foreground">{C.noVoice}</p>}
            <Button size="sm" variant="ghost" className="self-start" onClick={() => void s.savePrefs({ speech_on: false })}>
              {C.turnOff}
            </Button>
          </div>
        )}
        {s.progress !== null && <Progress value={s.progress * 100} aria-label={C.downloading} />}
        {s.error && <p className="text-xs text-destructive">{s.error}</p>}
        <p className="text-xs text-muted-foreground">
          {C.disclosure} {C.credit}
        </p>
      </CardContent>
    </Card>
  )
}
