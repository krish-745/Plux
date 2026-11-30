#!/usr/bin/env node
/**
 * Step 1 of the asset pipeline: turn our marks and icons into devault-ready inputs.
 * Devault works best on "one glowing subject on black", so every input is the subject in Plux beige
 * on pure black, square, with room around it for drift and sparks.
 *
 *   pnpm assets:ascii prep                      brand marks + icons from the default icon folder
 *   pnpm assets:ascii prep --icons <dir>        icons from any folder of SVGs (one file per icon)
 *
 * Icons are swappable: any folder of SVGs works, so an A/B set (say icons/allo/ vs icons/kubai/) is one flag.
 * Default icon source, first that exists: src/base/icons/ (the new set), else today's src/base/icons.ts.
 * Every input made from an icon is named icon-<name>.png, and recipes built on it are drafts (see cli.mjs).
 *
 * Sharp comes through Next's own install, so the tool adds no dependency.
 */
import { createRequire } from 'node:module'
import { readFile, writeFile, mkdir, readdir, stat } from 'node:fs/promises'
import { dirname, join, basename, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const require = createRequire(createRequire(import.meta.url).resolve('next/package.json'))
const sharp = require('sharp')

const BEIGE = '#f6f0e4'
const SIZE = 512
/** Today's icons that the current draft recipes use. Ignored once a folder of SVGs is the source. */
const LEGACY_ICONS = ['book', 'flag', 'lock', 'play', 'notes']

const exists = (p) => stat(p).then(() => true, () => false)

/** Brand marks: tools/ascii-assets/src/*.svg. Full-bleed backgrounds go, dark ink turns beige. */
async function marks() {
  const src = join(here, 'src')
  const list = []
  for (const f of await readdir(src)) {
    if (!f.endsWith('.svg')) continue
    let svg = await readFile(join(src, f), 'utf8')
    svg = svg.replace(/<rect width="\d+" height="\d+" fill="#[0-9a-f]+"\/>/i, '')
    svg = svg.replaceAll('#2a2016', BEIGE).replaceAll('#181410', BEIGE)
    list.push({ id: basename(f, '.svg').replace(/^\d+[a-z]?_/, ''), svg, fill: f.includes('wordmark') ? 0.86 : 0.62 })
  }
  return list
}

/** Icons from a folder: every *.svg is one icon. currentColor becomes beige; a two-tone set keeps its second tone. */
async function iconsFromDir(dir) {
  // Only the icons a recipe uses: a set has dozens, and every input is a devault export someone makes by hand.
  const book = JSON.parse(await readFile(join(here, 'recipes.json'), 'utf8'))
  const wanted = new Set(book.recipes.map((r) => r.input).filter((i) => i.startsWith('icon-')).map((i) => i.slice(5, -4)))
  const list = []
  for (const f of (await readdir(dir)).sort()) {
    if (!f.endsWith('.svg') || !wanted.has(basename(f, '.svg'))) continue
    const svg = (await readFile(join(dir, f), 'utf8'))
      .replaceAll('currentColor', BEIGE)
      .replace('<svg', `<svg color="${BEIGE}"`)
    list.push({ id: `icon-${basename(f, '.svg')}`, svg, fill: 0.5 })
  }
  return list
}

/** Fallback until the new set lands: the bold variants in src/base/icons.ts. */
async function iconsFromLegacy() {
  const ts = await readFile(join(here, '../../src/base/icons.ts'), 'utf8')
  const icons = JSON.parse(ts.slice(ts.indexOf('= {') + 2, ts.lastIndexOf('}') + 1))
  return LEGACY_ICONS.filter((id) => icons[id]).map((id) => ({
    id: `icon-${id}`,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" color="${BEIGE}">${icons[id].b.replaceAll('currentColor', BEIGE)}</svg>`,
    fill: 0.5,
  }))
}

async function render({ id, svg, fill }) {
  const inner = Math.round(SIZE * fill)
  const subject = await sharp(Buffer.from(svg), { density: 600 }).resize(inner, inner, { fit: 'inside' }).png().toBuffer()
  const out = join(here, 'inputs', `${id}.png`)
  const png = await sharp({ create: { width: SIZE, height: SIZE, channels: 3, background: '#000' } })
    .composite([{ input: subject, gravity: 'centre' }])
    .png({ compressionLevel: 9, palette: true, colours: 16 })
    .toBuffer()
  // Only touch the file when the picture changed, so `todo` flags just the recipes that need a new export.
  const prev = await readFile(out).catch(() => null)
  if (!prev || !prev.equals(png)) await writeFile(out, png)
  return out
}

export async function prep(iconDir) {
  const fallback = join(here, '../../src/base/icons')
  const dir = iconDir ? resolve(iconDir) : (await exists(fallback)) ? fallback : null
  const icons = dir ? await iconsFromDir(dir) : await iconsFromLegacy()
  await mkdir(join(here, 'inputs'), { recursive: true })
  const done = await Promise.all([...(await marks()), ...icons].map(render))
  console.log(`icons from ${dir ? dir.replace(resolve(here, '../..') + '/', '') : 'src/base/icons.ts (legacy)'}`)
  console.log(done.map((p) => basename(p)).join('\n'))
}
