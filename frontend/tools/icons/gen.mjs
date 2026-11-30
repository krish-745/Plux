// Writes Plux icon sources. usage: node gen.mjs <outdir> <family> <rLarge> <rSmall> [names]
import { roundPolyline } from '../../../.claude/skills/draw-icons/scripts/lib/shape.js'
import { writeFileSync, mkdirSync } from 'node:fs'
const [, , out, fam, RLs, RSs, only] = process.argv
const RL = +RLs, RS = +RSs
const pts = (s) => s.trim().split(/\s+/).map((p) => p.split(',').map(Number))
const poly = (s, r, closed = false) => roundPolyline(pts(s), r, fam, closed)
const P = (d, role) => `<path d="${d}"${role ? ` data-role="${role}"` : ''}/>`
const C = (cx, cy, r, role) => `<circle cx="${cx}" cy="${cy}" r="${r}"${role ? ` data-role="${role}"` : ''}/>`
const rrect = (x, y, w, h, r) => poly(`${x},${y} ${x + w},${y} ${x + w},${y + h} ${x},${y + h}`, r, true)
const f = (n) => +n.toFixed(3)
const arc = (cx, cy, r, a0, a1) => { // degrees, 0 = right, clockwise on screen
  const p = (a) => [f(cx + r * Math.cos((a * Math.PI) / 180)), f(cy + r * Math.sin((a * Math.PI) / 180))]
  const [x0, y0] = p(a0), [x1, y1] = p(a1)
  return `M${x0} ${y0}A${r} ${r} 0 ${Math.abs(a1 - a0) > 180 ? 1 : 0} ${a1 > a0 ? 1 : 0} ${x1} ${y1}`
}
// Allo's dots (i, period) are ~1.25x its stem: a stroked circle of r = 0.3 gives that at stroke 2.5
const dot = (x, y) => C(x, y, 0.3)

// shared parts: same thing, same geometry
const FLAME = 'M13 2.5C14 6.5 18.5 9 18.5 14.5A6.5 6.5 0 0 1 5.5 14.5C5.5 11.4 6 8.6 7.5 6.5C8 9.2 9.2 11.2 10.8 12C10 8.6 11 5.3 13 2.5Z'
const BOLT = '14.5,2 4.5,14 11,14 9.5,22 19.5,10 13,10'
const MIC = rrect(9, 2.5, 6, 11, 3)
const SPEAKER = poly('3,9 7,9 11.5,4.5 11.5,19.5 7,15 3,15', RS, true)
const FRAME = rrect(3, 3, 18, 18, RL)
const SPARK = 'M12 3C12.6 8.4 15.6 11.4 21 12C15.6 12.6 12.6 15.6 12 21C11.4 15.6 8.4 12.6 3 12C8.4 11.4 11.4 8.4 12 3Z'
const CAPSULE_W = 'M4.5 11A7.5 7.5 0 0 0 19.5 11'
const quote = (x) => `M${x + 5.5} 9V11C${x + 5.5} 14.5 ${x + 4} 16.5 ${x + 1} 18`

const OFFAXIS = { angle: 'this object is drawn with off-axis lines on purpose' }
const I = {
  home: { a: 'house today', el: [P(poly('3,11 12,2 21,11 21,21 3,21', RL, true)), P(poly('9.5,21 9.5,15 14.5,15 14.5,21', RS))] },
  flame: { a: 'streak', el: [P(FLAME)], waive: { gap: 'the notch beside the flick is narrow by nature', kink: 'the flick tip and notch are real corners of a flame' } },
  'flame-filled': { f: true, a: 'streak active', el: [P(FLAME, 'silhouette'), P(FLAME)], waive: { gap: 'the notch beside the flick is narrow by nature', kink: 'the flick tip and notch are real corners of a flame' } },
  bolt: { a: 'xp energy', el: [P(poly(BOLT, RS / 2, true))], waive: { ...OFFAXIS, gap: 'the waist of a bolt is narrow by nature' } },
  'bolt-filled': { f: true, a: 'xp energy', el: [P(poly(BOLT, RS / 2, true), 'silhouette')], waive: OFFAXIS },
  book: { a: 'lessons notes reading', el: [P('M12 6.5C10 5 7 4.5 3 5V18.5C7 18 10 18.5 12 20C14 18.5 17 18 21 18.5V5C17 4.5 14 5 12 6.5Z'), P('M12 6.5V20')] },
  clock: { a: 'time minutes', el: [C(12, 12, 9.75), P(poly('12,7 12,12 15.5,15.5', RS))] },
  board: { a: 'lesson board whiteboard', el: [P(rrect(2.5, 3.5, 19, 13.5, RL)), P(poly('6.5,12.5 9.5,9.5 12.5,12.5 16,9 17.5,10.5', RS)), P('M7 17V21'), P('M17 17V21')] },
  panel: { a: 'sidebar collapse', el: [P(FRAME), P('M9 3V21'), P(poly('15.5,9.5 13,12 15.5,14.5', RS))] },
  pen: { a: 'edit write', el: [P(poly('4,20 4,16 15,5 19,9 8,20', RS, true)), P('M12 8L16 12')] },
  sound: { a: 'audio voice on', el: [P(SPEAKER), P(arc(12, 12, 5.5, -40, 40)), P(arc(12, 12, 9.5, -45, 45))] },
  mute: { a: 'audio off', el: [P(SPEAKER), P('M16 9.5L21 14.5'), P('M21 9.5L16 14.5')] },
  flag: { a: 'goal milestone report', el: [P(poly('5,21 5,3.5 19,3.5 14.5,8 19,12.5 5,12.5', RS))], waive: { gap: 'the hem of the flag closes back onto its own pole' } },
  list: { a: 'plan steps', el: [dot(4, 6), dot(4, 12), dot(4, 18), P('M8.5 6H20'), P('M8.5 12H20'), P('M8.5 18H20')] },
  notes: { a: 'document notes', el: [P(rrect(4, 2.5, 16, 19, RL)), P('M8 8H16'), P('M8 12H16'), P('M8 16H13')] },
  exit: { a: 'leave log out', el: [P(poly('10,3 4,3 4,21 10,21', RL)), P('M10 12H20.5'), P(poly('16.5,8 20.5,12 16.5,16', RS))] },
  camera: { a: 'photo', el: [P(poly('2.5,6 7.5,6 10.5,3 13.5,3 16.5,6 21.5,6 21.5,21 2.5,21', [RL, RS, RS, RS, RS, RL, RL, RL], true)), C(12, 13.5, 3.5)] },
  keyboard: { waive: { gap: 'keys sit exactly 4 apart; the .01 dot nub is a cap trick' }, a: 'type', el: [P(rrect(2.5, 5, 19, 14, RL)), dot(7, 9.5), dot(12, 9.5), dot(17, 9.5), P('M8 15H16')] },
  mic: { a: 'voice speak', el: [P(MIC), P(CAPSULE_W), P('M12 18.5V21.5')] },
  'mic-filled': { f: true, a: 'voice speak active', el: [P(MIC, 'silhouette'), P(CAPSULE_W), P('M12 18.5V21.5')] },
  pause: { a: '', el: [P('M8.5 5V19'), P('M15.5 5V19')] },
  play: { a: 'start', el: [P(poly('7.5,4 20,12 7.5,20', RS, true))], waive: OFFAXIS },
  lock: { a: 'locked private', el: [P(rrect(4.5, 10.5, 15, 11, RL)), P('M8 10.5V7.5A4 4 0 0 1 16 7.5V10.5'), dot(12, 16)] },
  plus: { a: 'add new', el: [P('M5 12H19'), P('M12 5V19')] },
  check: { a: 'done saved', el: [P(poly('4.5,12.5 9.5,17.5 19.5,7.5', RS))] },
  arrow: { a: 'next go', el: [P('M4 12H20'), P(poly('14,6 20,12 14,18', RS))] },
  send: { a: 'arrow up submit', el: [P('M12 20.5V4'), P(poly('6,10 12,4 18,10', RS))] },
  chevron: { a: 'arrow down', el: [P('M12 3.5V20'), P(poly('6,14 12,20 18,14', RS))] },
  chev: { a: 'chevron right more open', el: [P(poly('9,5.5 15.5,12 9,18.5', RS))] },
  spark: { a: 'plux ai magic suggestion', el: [P(SPARK)], waive: { kink: 'the four points of a sparkle are corners' } },
  map: { a: 'plan route journey', el: [P(poly('3,6 9,3.5 15,6 21,3.5 21,18 15,20.5 9,18 3,20.5', RS, true)), P('M9 3.5V18'), P('M15 6V20.5')], waive: OFFAXIS },
  undo: { a: 'back revert', el: [P(poly('8.5,3.5 4,8 8.5,12.5', RS)), P('M4 8H14.5A5.5 5.5 0 0 1 14.5 19H10')] },
  trash: { a: 'delete remove', el: [P(poly('3.5,6 9,6 9,3 15,3 15,6 20.5,6', [0, 0, RS, RS, 0, 0])), P(poly('5.5,6 5.5,21 18.5,21 18.5,6', RL)), P('M10 10.5V16.5'), P('M14 10.5V16.5')] },
  bus: { a: 'commute travel', el: [P(rrect(4, 3, 16, 16, RL)), P('M4 10H20'), dot(8.75, 14.5), dot(15.25, 14.5), P('M7.5 19V21.5'), P('M16.5 19V21.5')] },
  close: { a: 'x dismiss cancel', el: [P('M6 6L18 18'), P('M18 6L6 18')] },
  user: { a: 'you profile person', el: [C(12, 7, 4), P('M4 21C4 17.7 7.6 15 12 15C16.4 15 20 17.7 20 21')] },
  bell: { a: 'notifications reminder', el: [P('M6 16.5V11A6 6 0 0 1 18 11V16.5'), P('M4 16.5H20'), P('M10 20.5H14'), P('M12 5V3')] },
  snap: { a: 'photo of notes image upload', el: [P(poly('11,3 3,3 3,21 21,21 21,13', RL)), C(8.5, 8.5, 1.5), P(poly('21,16 16.5,11.5 7,21', RS)), P('M18 2.5V8'), P('M15.25 5.25H20.75')] },
  // Rethought for what the UI means, not the old metaphor
  sunrise: { a: 'today day', el: [P('M2.5 18H21.5'), P(arc(12, 18, 5.5, 180, 360)), P('M12 4V7'), P('M5 11L3.5 9.5'), P('M19 11L20.5 9.5')] },
  route: { waive: { radius: 'the two U-turns are true half circles, like a road' }, a: 'plan path journey', el: [C(5.5, 18, 2.5), P('M8 18H15.5A3.25 3.25 0 0 0 15.5 11.5H8.5A3.25 3.25 0 0 1 8.5 5H16'), C(18.5, 5, 2.5)] },
  scan: { a: 'snap notes photo of notes', el: [P(poly('3,8 3,3 8,3', RS)), P(poly('16,3 21,3 21,8', RS)), P(poly('21,16 21,21 16,21', RS)), P(poly('8,21 3,21 3,16', RS)), P('M8 9.5H16'), P('M8 14.5H13')] },
  plux: { a: 'ai helper mascot ask', el: [P(poly('3,5.5 12,2.5 21,5.5 12,8.5', RS, true)), P(rrect(5.5, 12.5, 13, 9, RL)), P('M10 16.5V17.5'), P('M14 16.5V17.5')], waive: { angle: 'the mortarboard is a flat diamond, not 45 degrees' } },
  quotes: { a: 'quote said', el: [C(7, 9, 2.5), P(quote(4)), C(17, 9, 2.5), P(quote(14))], waive: { gap: 'a quote mark is a dot with a tail hugging it' } },
}
mkdirSync(out, { recursive: true })
for (const [name, ic] of Object.entries(I)) {
  if (only && !only.split(',').includes(name)) continue
  const w = Object.entries(ic.waive ?? {}).map(([k, v]) => ` data-waive-${k}="${v}"`).join('')
  writeFileSync(`${out}/${name}.svg`, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"${ic.a ? ` data-aliases="${ic.a}"` : ''}${ic.f ? ' data-style="filled"' : ''}${w}>\n  ${ic.el.join('\n  ')}\n</svg>\n`)
}
