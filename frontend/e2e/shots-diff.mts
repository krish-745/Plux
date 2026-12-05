/**
 * Which screens changed between two `pnpm shots` runs, side by side.
 *
 *   pnpm shots:diff <before-dir> <after-dir> [--out <dir>]
 *   pnpm shots:diff e2e/out/shots/abc1234 e2e/out/shots/def5678
 *
 * Compares every <screen>-desktop*.png by content hash and lists changed, added and removed screens in
 * changes.txt, with a before/after page (index.html) for the changed ones. No dependencies, no network.
 * Exit code 1 when anything changed, so a script can gate on it. Runs on Node 22's own type stripping.
 */
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const args = process.argv.slice(2)
const outFlag = args.indexOf('--out')
const outDir = resolve(outFlag >= 0 && args[outFlag + 1] ? args[outFlag + 1]! : join(import.meta.dirname, 'out', 'shots-diff'))
const [beforeArg, afterArg] = args.filter((a, i) => !a.startsWith('--') && i !== outFlag + 1)
if (!beforeArg || !afterArg) {
  console.error('usage: pnpm shots:diff <before-dir> <after-dir> [--out <dir>]')
  process.exit(2)
}
const before = resolve(beforeArg)
const after = resolve(afterArg)
for (const d of [before, after]) {
  if (!existsSync(d)) {
    console.error(`not found: ${d}`)
    process.exit(2)
  }
}

/** Every screen PNG under a run, keyed by its path inside the run. Contact sheets are skipped. */
function collect(root: string, dir = root, found = new Map<string, string>()) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    if (entry.isDirectory()) {
      if (entry.name !== 'sheets') collect(root, full, found)
    } else if (entry.name.endsWith('.png')) {
      found.set(relative(root, full), createHash('sha256').update(readFileSync(full)).digest('hex'))
    }
  }
  return found
}

const a = collect(before)
const b = collect(after)
const changed = [...b.keys()].filter((k) => a.has(k) && a.get(k) !== b.get(k)).sort()
const added = [...b.keys()].filter((k) => !a.has(k)).sort()
const removed = [...a.keys()].filter((k) => !b.has(k)).sort()
const same = [...b.keys()].filter((k) => a.get(k) === b.get(k)).length

mkdirSync(outDir, { recursive: true })
const report = [
  `changed (${changed.length}): ${changed.join(', ') || 'none'}`,
  `added (${added.length}): ${added.join(', ') || 'none'}`,
  `removed (${removed.length}): ${removed.join(', ') || 'none'}`,
  `unchanged: ${same}`
].join('\n')
writeFileSync(join(outDir, 'changes.txt'), report + '\n')

const tile = (name: string) => `
  <section>
    <h2>${name}</h2>
    <div class="pair">
      <figure><figcaption>before</figcaption><img src="${pathToFileURL(join(before, name)).href}" loading="lazy"></figure>
      <figure><figcaption>after</figcaption><img src="${pathToFileURL(join(after, name)).href}" loading="lazy"></figure>
    </div>
  </section>`
writeFileSync(
  join(outDir, 'index.html'),
  `<!doctype html><meta charset="utf-8"><title>Screens that changed</title>
<style>
  body { margin: 24px; background: #181410; color: #f3ead8; font: 14px/1.4 system-ui, sans-serif }
  h2 { font-size: 14px; font-weight: 600; margin: 32px 0 8px }
  .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 12px }
  figure { margin: 0 } figcaption { opacity: .6; margin-bottom: 4px }
  img { width: 100%; border-radius: 8px; display: block }
</style>
<p>${changed.length} changed, ${added.length} added, ${removed.length} removed, ${same} unchanged.</p>
${[...changed, ...added].map(tile).join('')}`
)

console.log(report)
console.log(`\nside by side: ${join(outDir, 'index.html')}`)
process.exit(changed.length + added.length + removed.length > 0 ? 1 : 0)
