#!/usr/bin/env node
/**
 * ascii-assets: Plux's pipeline around devault's ASCII generator. Dev only; the app never calls devault.
 *
 *   pnpm assets:ascii prep [--icons <dir>]  inputs/*.png from our marks and icons (beige on black); any SVG folder
 *   pnpm assets:ascii todo                  which recipes need a fresh devault export (missing, or older than input)
 *   pnpm assets:ascii all [--icons <dir>]   prep, then build everything that has an export: the one-command rerun
 *   pnpm assets:ascii b64 <input>           base64 of one input, to hand to devault-helper.js
 *   pnpm assets:ascii collect <id>          move the newest devault export from ~/Downloads to exports/<id>.*
 *   pnpm assets:ascii build [ids…] [--concurrency 4]
 *                                           exports/* → public/assets/ascii/: 1x and 2x WebP for stills,
 *                                           a small MP4 and a poster for loops, index.json, size budgets
 *
 * The devault step stays by hand, one export at a time with devault's own controls (its terms forbid automating
 * accounts). `todo` lists exactly which recipes to redo after an input changes.
 *
 * Any recipe whose input is an icon (icon-*.png) is a DRAFT until the icon set is picked: index.json says so,
 * and nothing should wire a draft into the app.
 */
import { createRequire } from 'node:module'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { readFile, writeFile, mkdir, readdir, rename, stat } from 'node:fs/promises'
import { dirname, join, extname } from 'node:path'
import { homedir } from 'node:os'
import { fileURLToPath } from 'node:url'

const run = promisify(execFile)
const here = dirname(fileURLToPath(import.meta.url))
const require = createRequire(createRequire(import.meta.url).resolve('next/package.json'))
const sharp = require('sharp')

const EXPORTS = join(here, 'exports')
const OUT = join(here, '../../public/assets/ascii')
/** Bytes. A still is drawn small and dithered, so it compresses hard; a loop is a few seconds of video. */
export const BUDGET = { still: 48_000, loop: 700_000, poster: 60_000 }

const book = JSON.parse(await readFile(join(here, 'recipes.json'), 'utf8'))
/** Every recipe takes the house style unless it names its own `style` and `set`. */
const recipes = book.recipes.map((r) => ({ ...book.house, ...r, set: r.set ?? book.house?.set }))
/** Icon-based outputs are drafts until the product lead picks an icon set. */
export const isDraft = (r) => r.input.startsWith('icon-')

async function pool(items, n, fn) {
  const out = []
  let i = 0
  const worker = async () => {
    while (i < items.length) {
      const k = i++
      out[k] = await fn(items[k])
    }
  }
  await Promise.all(Array.from({ length: Math.max(1, n) }, worker))
  return out
}

async function find(id) {
  const f = (await readdir(EXPORTS).catch(() => [])).find((x) => x.startsWith(`${id}.`))
  return f ? join(EXPORTS, f) : null
}

/** Dithered and dotted pixels must stay square: scale them by nearest neighbour, never smooth them. */
const kernelFor = (r) => (/Dither|Bricks/.test(r.style) ? 'nearest' : 'lanczos3')

async function still(r, src) {
  const base = sharp(src).trim({ threshold: 4 })
  const files = []
  // Square pixels scale up losslessly; anything smooth is never enlarged past what devault drew.
  const grow = kernelFor(r) === 'nearest'
  for (const [scale, suffix] of [[1, ''], [2, '@2x']]) {
    const file = join(OUT, `${r.id}${suffix}.webp`)
    await base.clone().resize({ width: r.w * scale, kernel: kernelFor(r), withoutEnlargement: !grow })
      .webp({ quality: 80, alphaQuality: 90, effort: 6 }).toFile(file)
    files.push(file)
  }
  return files
}

async function loop(r, src) {
  const mp4 = join(OUT, `${r.id}.mp4`)
  const poster = join(OUT, `${r.id}-poster.webp`)
  // Never wider than devault's own frame: upscaling a video only adds bytes.
  const { stdout } = await run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width', '-of', 'csv=p=0', src])
  // `crop` (ffmpeg's w:h:x:y, in devault's frame) keeps only the part a small surface needs.
  const crop = r.crop ? `crop=${r.crop},` : ''
  const srcW = r.crop ? Number(r.crop.split(':')[0]) : Number(stdout.trim())
  const w = Math.min(r.w * 2, srcW || r.w * 2)
  await run('ffmpeg', ['-y', '-loglevel', 'error', '-i', src, '-t', '6', '-an',
    '-vf', `${crop}scale=${w}:-2:flags=${w < srcW / 2 ? 'area' : 'neighbor'},format=yuv420p`, '-c:v', 'libx264', '-preset', 'slow', '-crf', String(r.crf ?? 30),
    '-movflags', '+faststart', mp4])
  const frame = join(EXPORTS, `${r.id}.poster.png`)
  await run('ffmpeg', ['-y', '-loglevel', 'error', '-ss', '1.5', '-i', src, ...(crop ? ['-vf', crop.slice(0, -1)] : []), '-frames:v', '1', frame])
  await sharp(frame).resize({ width: w, kernel: w < srcW / 2 ? 'lanczos3' : 'nearest' }).webp({ quality: 72 }).toFile(poster)
  return [mp4, poster]
}

async function build(ids, n) {
  await mkdir(OUT, { recursive: true })
  const todo = recipes.filter((r) => !ids.length || ids.includes(r.id))
  const results = await pool(todo, n, async (r) => {
    const src = await find(r.from ?? r.id)
    if (!src) return { id: r.id, missing: true }
    const files = r.kind === 'loop' ? await loop(r, src) : await still(r, src)
    const sizes = Object.fromEntries(await Promise.all(files.map(async (f) => [f.slice(OUT.length + 1), (await stat(f)).size])))
    const over = Object.entries(sizes).filter(([f, s]) => s > (f.endsWith('.mp4') ? BUDGET.loop : f.includes('-poster') ? BUDGET.poster : BUDGET.still))
    return { id: r.id, kind: r.kind, w: r.w, use: r.use, style: r.style, input: r.input, draft: isDraft(r), sizes, over: over.map(([f]) => f) }
  })
  const done = results.filter((x) => !x.missing)
  const index = join(OUT, 'index.json')
  const prev = JSON.parse(await readFile(index, 'utf8').catch(() => '{"assets":[]}'))
  const merged = [...prev.assets.filter((a) => !done.some((d) => d.id === a.id)), ...done]
    .sort((a, b) => recipes.findIndex((r) => r.id === a.id) - recipes.findIndex((r) => r.id === b.id))
  await writeFile(index, JSON.stringify({ assets: merged }, null, 2) + '\n')
  for (const x of results) {
    if (x.missing) console.log(`· ${x.id}: no export yet`)
    else console.log(`${x.over.length ? '✗' : '✓'} ${x.id}${x.draft ? ' [draft]' : ''}: ${Object.entries(x.sizes).map(([f, s]) => `${f} ${(s / 1024).toFixed(1)} KB`).join(', ')}${x.over.length ? ' — over budget' : ''}`)
  }
  if (results.some((x) => x.over?.length)) process.exitCode = 1
}

async function collect(id) {
  const dl = join(homedir(), 'Downloads')
  const files = (await readdir(dl)).filter((f) => f.startsWith('devault-ascii-'))
  if (!files.length) throw new Error('no devault export in Downloads')
  const withTime = await Promise.all(files.map(async (f) => [f, (await stat(join(dl, f))).mtimeMs]))
  const [newest, at] = withTime.sort((a, b) => b[1] - a[1])[0]
  // A stale file means the export never landed; never pass an old one off as this recipe.
  if (Date.now() - at > 5 * 60_000) throw new Error(`newest devault export (${newest}) is over 5 minutes old: export again`)
  await mkdir(EXPORTS, { recursive: true })
  const to = join(EXPORTS, `${id}${extname(newest)}`)
  await rename(join(dl, newest), to)
  console.log(`${newest} → exports/${id}${extname(newest)}`)
}

/** Recipes whose export is missing or older than the input it was made from. */
async function todo() {
  const need = []
  for (const r of recipes.filter((x) => !x.from)) {
    const src = await find(r.id)
    const input = await stat(join(here, 'inputs', r.input)).catch(() => null)
    if (!src) need.push([r, 'no export'])
    else if (input && input.mtimeMs > (await stat(src)).mtimeMs) need.push([r, 'input changed'])
  }
  if (!need.length) return console.log('every recipe has a current export')
  for (const [r, why] of need) {
    const set = Object.entries(r.set ?? {}).map(([k, v]) => `${k} ${v}`).join(', ')
    console.log(`· ${r.id}${isDraft(r) ? ' [draft]' : ''} (${why}): ${r.input} → ${r.style}${set ? `, ${set}` : ''} → ${r.kind === 'loop' ? 'Black, Animate, Download video 720p' : 'Clear, Export image'}`)
  }
}

const [cmd, ...rest] = process.argv.slice(2)
const flag = (name, d) => {
  const i = rest.indexOf(`--${name}`)
  return i < 0 ? d : Number(rest.splice(i, 2)[1])
}
const opt = (name) => {
  const i = rest.indexOf(`--${name}`)
  return i < 0 ? undefined : rest.splice(i, 2)[1]
}
if (cmd === 'prep') await (await import('./prep.mjs')).prep(opt('icons'))
else if (cmd === 'all') { await (await import('./prep.mjs')).prep(opt('icons')); await build([], flag('concurrency', 4)); await todo() }
else if (cmd === 'todo') await todo()
else if (cmd === 'collect') await collect(rest[0])
else if (cmd === 'build') { const n = flag('concurrency', 4); await build(rest, n) }
else console.log('usage: assets:ascii prep [--icons <dir>] | todo | collect <id> | build [ids…] [--concurrency 4] | all [--icons <dir>]')
