/**
 * Voice, caption and pointer land together (04b §A.4, lane C). With `funda.voice.synth` every Board line gets a
 * synthetic clip streamed through the real PCM player in 100 ms chunks (the backend's shape), so this runs with no
 * server. `funda.debug.voice` makes the voice log each line's events with the audio position heard at that moment.
 *
 *   FUNDA_E2E_PORT=5192 FUNDA_E2E_REUSE_SERVER=1 pnpm e2e voice-sync
 *
 * Writes the timing log to e2e/out/voice-timing.json and a mid-line shot to e2e/out/voice-sync.png.
 */
import { writeFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

type Ev = { what: string; at: number; t: number; seq: number | null; audio: number | null; n?: number; char?: number; chars?: number; duration?: number; cut?: boolean }

test.use({ launchOptions: { args: ['--autoplay-policy=no-user-gesture-required'] } })

test('caption words and pointer cues sit on the clip’s real duration', async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem('funda.voice.synth', '1')
    localStorage.setItem('funda.debug.voice', '1')
    sessionStorage.setItem('funda-board-intro', '1')
  })
  await page.goto('/mvp#board/bst')
  const log = () => page.evaluate(() => ((window as unknown as { __fundaVoiceLog?: unknown[] }).__fundaVoiceLog ?? []) as Ev[])
  /* The lesson opens with a check; a wrong pick makes Plux teach it, line after line with focus tags. */
  await page.getByRole('button', { name: 'Left of 10', exact: true }).click({ timeout: 60_000 })
  await expect.poll(async () => (await log()).filter((e) => e.what === 'cue' && e.seq !== null).length, { timeout: 60_000 }).toBeGreaterThan(0)
  await page.screenshot({ path: 'e2e/out/voice-sync.png' })
  /* Wait for the first voiced line with a pointer cue to finish. */
  await expect
    .poll(
      async () => {
        const l = await log()
        const cued = new Set(l.filter((e) => e.what === 'cue' && e.seq !== null).map((e) => e.seq))
        return l.some((e) => e.what === 'end' && cued.has(e.seq) && !e.cut)
      },
      { timeout: 90_000 }
    )
    .toBe(true)

  const all = await log()
  writeFileSync('e2e/out/voice-timing.json', JSON.stringify(all, null, 1))
  const ends = all.filter((e) => e.what === 'end' && e.seq !== null && !e.cut)
  const report: string[] = []
  /* Each event's offset: the audio position heard when it happened, less when the real duration says it was due. */
  const wordOff: number[] = []
  const cueOff: number[] = []
  for (const end of ends) {
    const line = all.filter((e) => e.seq === end.seq)
    const D = end.duration!
    const chars = end.chars!
    for (const w of line.filter((e) => e.what === 'word' && (e.n ?? 0) > 1)) wordOff.push(w.audio! - (w.char! / chars) * D)
    for (const c of line.filter((e) => e.what === 'cue' && (e.char ?? 0) > 0)) cueOff.push(c.audio! - ((c.char! / chars) * D - 150))
    const first = line.find((e) => e.what === 'start')!
    report.push(`seq ${end.seq}: ${Math.round(D)} ms clip, ${line.filter((e) => e.what === 'word').length} word steps, ${line.filter((e) => e.what === 'cue').length} cues, line took ${end.t - first.t} ms wall`)
  }
  const stat = (xs: number[]) => {
    const a = xs.map(Math.abs).sort((x, y) => x - y)
    return { n: a.length, median: Math.round(a[Math.floor(a.length / 2)] ?? 0), p95: Math.round(a[Math.floor(a.length * 0.95)] ?? 0), max: Math.round(a.at(-1) ?? 0) }
  }
  const sw = stat(wordOff)
  const sc = stat(cueOff)
  report.push(`words vs their sound: ${JSON.stringify(sw)} ms`, `pointer vs its word less 150 ms: ${JSON.stringify(sc)} ms`)
  writeFileSync('e2e/out/voice-timing.txt', report.join('\n') + '\n')
  console.log(report.join('\n'))
  expect(sw.n).toBeGreaterThan(10)
  expect(sc.n).toBeGreaterThan(0)
  // within lip-sync tolerance (about 45 ms ahead to 125 ms behind is not noticed): one tick plus the duration guess
  // made before audio_end arrives
  expect(sw.p95).toBeLessThanOrEqual(60)
  expect(sw.max).toBeLessThanOrEqual(100)
  expect(sc.max).toBeLessThanOrEqual(100)
})
