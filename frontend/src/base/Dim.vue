<script setup lang="ts">
/** Objects in the mascot's grammar: solid fills, round ends, one accent, no lighting. Placeholders until the product lead's art lands. */
const props = withDefaults(defineProps<{ name: string; size?: number }>(), { size: 96 })

const F = 'currentColor'
const C = 'var(--cut, var(--ink))'
const A = 'var(--dim-a, var(--accent))'
const o = (x: number, y: number, r: number, c = F) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`
const r = (x: number, y: number, w: number, h: number, q: number, c = F, extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${q}" fill="${c}" ${extra}/>`
const p = (d: string, c = F) => `<path d="${d}" fill="${c}"/>`
const l = (d: string, c = C, w = 8) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`

const OBJ: Record<string, string> = {
  // The tree from the lesson, with the new key landing as the one picked-out node.
  tree: l('M60 26L34 64M60 26L86 64M34 64L16 102M34 64L52 102', F, 7) + l('M86 64L104 102', A, 7) + o(60, 24, 15) + o(34, 64, 13) + o(86, 64, 13) + o(16, 102, 11) + o(52, 102, 11) + o(104, 102, 11, A),
  // Process scheduling: jobs on a timeline, the running one picked out.
  schedule: r(12, 18, 58, 22, 11) + r(38, 49, 70, 22, 11, A) + r(12, 80, 34, 22, 11) + r(62, 80, 46, 22, 11),
  stack: r(18, 22, 84, 24, 12) + r(28, 50, 64, 24, 12, A) + r(40, 78, 40, 24, 12),
  cap: p('M60 24L114 48 60 72 6 48z') + p('M32 66v18c0 9 56 9 56 0V66L60 78z') + l('M104 50v26', A, 5) + o(104, 82, 7, A),
  book: p('M12 30c16-8 32-8 46 2v66c-14-10-30-10-46-2z') + p('M108 30c-16-8-32-8-46 2v66c14-10 30-10 46-2z') + l('M26 48c8-3 16-3 22 1M26 64c8-3 16-3 22 1', C, 5),
  flame: p('M60 8c6 22 36 34 36 66a36 36 0 0 1-72 0c0-16 10-24 16-30 0 12 6 18 12 18 6-18-2-36 8-54z', A) + p('M60 62c4 10 15 14 15 28a15 15 0 0 1-30 0c0-12 11-16 15-28z'),
  bolt: p('M68 6L22 68h30l-8 46 54-66H64z'),
  shield: p('M60 8l42 14v34c0 28-20 46-42 56-22-10-42-28-42-56V22z') + l('M40 58l14 14 26-30', C, 9),
  cards: r(22, 26, 56, 78, 13, A, 'transform="rotate(-12 50 65)"') + r(38, 20, 58, 82, 13),
  exam: r(24, 12, 72, 96, 14) + l('M40 38h40M40 58h40M40 78h20', C, 7),
  code: r(10, 20, 100, 80, 20) + l('M46 48L30 62l16 14M74 48l16 14-16 14', C, 8) + o(60, 86, 0),
  chart: r(14, 66, 24, 38, 12) + r(48, 42, 24, 62, 12, A) + r(82, 16, 24, 88, 12),
  globe: o(60, 60, 46) + l('M16 56c22 12 66 12 88 0M60 14c-20 26-20 66 0 92M60 14c20 26 20 66 0 92', C, 5),
  pillar: r(14, 94, 92, 16, 8) + r(22, 14, 76, 16, 8) + r(32, 36, 14, 52, 7) + r(53, 36, 14, 52, 7) + r(74, 36, 14, 52, 7),
  query: o(60, 60, 46) + l('M44 48c2-16 32-16 32 2 0 12-16 12-16 24', C, 9) + o(60, 90, 5.5, C),
  bus: r(10, 20, 100, 76, 22) + r(22, 34, 34, 26, 9, C) + r(64, 34, 34, 26, 9, C) + o(34, 98, 12, A) + o(86, 98, 12, A),
  chai: r(24, 40, 62, 68, 18) + l('M86 58c20-4 20 28 0 28', F, 8) + l('M42 28c-6-7 6-11 0-18M66 28c-6-7 6-11 0-18', A, 6),
  bell: p('M60 12c24 0 34 20 34 44 0 16 10 24 14 34H12c4-10 14-18 14-34 0-24 10-44 34-44z') + o(60, 102, 11, A),
  lamp: r(26, 100, 68, 12, 6) + l('M60 100V58L42 34', F, 7) + p('M18 44L52 12l26 26-20 8c-8-10-26-10-40-2z', A),
  sprout: l('M60 106V56', F, 9) + p('M60 62C36 62 20 48 18 22c26 0 42 14 42 40z') + p('M60 50c4-22 20-34 44-34 0 24-16 36-44 34z', A),
  loop: l('M92 42A38 38 0 1 0 98 74', F, 14) + p('M100 16l6 38-36-12z', A),
  pencil: r(46, 8, 28, 84, 10, F, 'transform="rotate(28 60 60)"') + p('M34 92l26 13-29 11z', A)
}
</script>

<template>
  <svg class="dim" :width="props.size" :height="props.size" viewBox="0 0 120 120" aria-hidden="true" v-html="OBJ[props.name]" />
</template>
