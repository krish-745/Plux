import type { BotFrame } from '@/bot/engine'
import { STATE_BY_ID } from '@/bot/states'
import { centroid, fitRest, likeness, paint as paintInk, parsePoints, reach, TONES } from './ink'

/**
 * Renders an engine frame as a small physical object in one WebGL2 draw.
 * The engine decides every shape and time. Everything here is a function of that frame,
 * so the cap, face, brows and mouth blend exactly as the engine's morphs do.
 */
const BINS = 128
const MAX_DOTS = 6
const VB = 158

const VERT = `#version 300 es
in vec2 a;
out vec2 vP;
void main() { vP = a * ${(VB / 100).toFixed(2)}; vP.y = -vP.y; gl_Position = vec4(a, 0., 1.); }`

const FRAG = `#version 300 es
precision highp float;
in vec2 vP;
out vec4 o;
#define TAU 6.2831853
uniform float uR[${BINS}];
uniform vec2 uC;
uniform float uB, uBodyA, uPx, uMean, uAmp;
uniform vec4 uDots[${MAX_DOTS}];
uniform int uN;
uniform vec4 uNotif;
uniform mat2 uEyeM[2];
uniform vec2 uEyeT[2];
uniform vec3 uEyeS[2];
uniform float uEyeA[2];
uniform vec4 uPlate, uCap, uMouth, uBrow[2];
uniform float uPlateRot, uSway, uBrowA, uMouthRot, uMouthOpen, uCheek, uFuzz, uKnit, uSpec, uSpeck;
uniform vec3 uBase, uDeep, uGlow, uPlateC, uCapC, uCapD, uCapG, uGold, uGoldD, uGoldG, uInk, uBlush;

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float rad(float th) {
  float a = fract(th / TAU) * float(${BINS});
  int i = int(floor(a));
  float f = a - float(i);
  float p0 = uR[(i + ${BINS - 1}) % ${BINS}], p1 = uR[i], p2 = uR[(i + 1) % ${BINS}], p3 = uR[(i + 2) % ${BINS}];
  return p1 + .5 * f * (p2 - p0 + f * (2. * p0 - 5. * p1 + 4. * p2 - p3 + f * (3. * (p1 - p2) + p3 - p0)));
}
float bodyD(vec2 p) {
  vec2 v = p - uC;
  float rho = length(v), th = atan(v.y, v.x), r = rad(th);
  float dr = (rad(th + .02) - rad(th - .02)) / .04;
  float slope = dr / max(rho, r * .6);
  return (r - rho) / sqrt(1. + slope * slope);
}
float dome(float d, float b) {
  float x = clamp(d / b, 0., 1.);
  return b * sqrt(max(0., 1. - (1. - x) * (1. - x)));
}
float smax(float a, float b, float k) {
  float h = clamp(.5 + .5 * (a - b) / k, 0., 1.);
  return mix(b, a, h) + k * h * (1. - h);
}
float capsule(vec2 p, vec2 a, vec2 b, float r) {
  vec2 pa = p - a, ba = b - a;
  return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0., 1.)) - r;
}
float eyeD(vec2 p, int i) {
  vec2 q = uEyeM[i] * (p - uEyeT[i]);
  vec2 e = abs(q) - uEyeS[i].xy + uEyeS[i].z;
  return length(max(e, 0.)) + min(max(e.x, e.y), 0.) - uEyeS[i].z;
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  vec2 c = vec2(127.1, 311.7);
  float a = fract(sin(dot(i, c)) * 43758.5);
  float b = fract(sin(dot(i + vec2(1, 0), c)) * 43758.5);
  float d = fract(sin(dot(i + vec2(0, 1), c)) * 43758.5);
  float e = fract(sin(dot(i + vec2(1, 1), c)) * 43758.5);
  return mix(mix(a, b, f.x), mix(d, e, f.x), f.y);
}
float notched(vec2 p, float d) {
  if (uNotif.z <= 0.) return d;
  return min(d, length(p - uNotif.xy) - uNotif.w);
}
/* Negative inside. */
float plateS(vec2 p) {
  if (uPlate.z < .002) return 1.;
  vec2 q = rot(-uPlateRot) * (p - uPlate.xy);
  float r = min(uPlate.z, uPlate.w) * .86;
  vec2 e = abs(q) - uPlate.zw + r;
  float d = length(max(e, 0.)) + min(max(e.x, e.y), 0.) - r;
  float dip = length((q - vec2(0., -uPlate.w * 1.04)) * vec2(1., 1.25)) - uPlate.w * .24;
  return smax(d, -dip, .06);
}
float mouthS(vec2 p) {
  vec2 q = rot(-uMouthRot) * (p - uMouth.xy);
  float w = max(uMouth.z, .001), k = uMouth.w;
  float y = k * w * .9 * (1. - q.x * q.x / (w * w));
  float slope = -2. * k * .9 * q.x / w;
  float line = abs(q.y - y) / sqrt(1. + slope * slope);
  float over = abs(q.x) - w;
  if (over > 0.) line = length(vec2(over, q.y));
  float oval = length(q / vec2(w * .72, w * 1.05)) * w - w * .72;
  return mix(line - .022, oval, uMouthOpen);
}
float stitchH(vec2 p) {
  float F = 21.;
  float cell = 1. / (F * uPx);
  float fade = smoothstep(3., 7., cell);
  if (fade <= 0. || uKnit <= 0.) return 0.;
  vec2 q = (p - uC) * F;
  float v = q.y + abs(fract(q.x) - .5) * 1.25;
  return uKnit * fade * .0034 * sin(v * TAU) * (.8 + .4 * noise(p * 9.));
}
float height(vec2 p) {
  float d = notched(p, bodyD(p));
  vec2 v = p - uC;
  float th = atan(v.y, v.x), rs = 0.;
  for (int k = -4; k <= 4; k++) rs += rad(th + float(k) * .13);
  float inward = notched(p, rs / 9. - length(v));
  d = mix(d, max(inward, 0.), smoothstep(.02, .24, d));
  float edge = clamp(dome(d, uB) / uB, 0., 1.);
  float u = min(length(p - uC) / (uMean * 1.32), 1.);
  float h = edge * uAmp * (.5 + .5 * sqrt(1. - u * u));
  float s = plateS(p);
  float inside = smoothstep(.025, -.025, s);
  h -= inside * .03;
  h += stitchH(p) * (1. - inside * .8);
  for (int i = 0; i < uN; i++) {
    float r = uDots[i].z;
    h = smax(h, dome(r - length(p - uDots[i].xy), r), .05);
  }
  if (uNotif.z > 0.) h = max(h, dome(uNotif.z - length(p - uNotif.xy), uNotif.z));
  for (int i = 0; i < 2; i++) {
    if (uEyeA[i] <= 0.) continue;
    float e = eyeD(p, i);
    h -= uEyeA[i] * .016 * exp(-(e * e) / .0064);
  }
  return h + noise(p * 150.) * .0009;
}
vec3 local(vec2 p) {
  vec2 q = rot(-uCap.w) * (p - uCap.xy) / uCap.z;
  return vec3(q, uCap.z);
}
float boardD(vec2 q) { return (1.26 * .27 - abs(q.x) * .27 - abs(q.y) * 1.26) / 1.2886 + .04; }
float crownD(vec2 q) {
  vec2 e = abs(q - vec2(0., .17)) - vec2(.74, .21);
  return -(length(max(e, 0.)) + min(max(e.x, e.y), 0.));
}
float capField(vec2 p) {
  if (uCap.z < .02) return -1.;
  vec3 l = local(p);
  return max(boardD(l.xy), crownD(l.xy)) * l.z;
}
float capH(vec2 p) {
  vec3 l = local(p);
  float b = dome(boardD(l.xy), .05), c = dome(crownD(l.xy), .16) * .75;
  float h = max(boardD(l.xy) > 0. ? .13 + b : 0., c);
  float t = length(l.xy) - .075;
  if (t < 0.) h = max(h, .17 + dome(-t, .075));
  return h * l.z + noise(p * 120.) * .0006 + noise(p * 40.) * uKnit * .0014;
}
/* Negative inside: the cord across the board, the hanging cord, the tassel. */
float tasselS(vec2 p) {
  if (uCap.z < .02) return 1.;
  vec2 q = local(p).xy;
  vec2 a = vec2(1.05, -.02), b = a + vec2(sin(uSway), cos(uSway)) * .36;
  float d = min(capsule(q, vec2(0.), a, .02), capsule(q, a, b, .022));
  return min(d, capsule(q, b, b + vec2(sin(uSway), cos(uSway)) * .19, .06)) * uCap.z;
}
vec3 keyDir() { return normalize(vec3(-.5, -.72, .62)); }
vec3 shade(vec3 n, vec3 deep, vec3 base, vec3 glow, float spec) {
  vec3 key = keyDir();
  float wrap = (dot(n, key) + .42) / 1.42;
  vec3 col = mix(deep, base, smoothstep(0., 1., clamp(wrap, 0., 1.)));
  col = mix(col, glow, pow(clamp(wrap - .62, 0., 1.) / .38, 2.) * .55);
  vec3 hv = normalize(key + vec3(0., 0., 1.));
  float nh = max(dot(n, hv), 0.);
  col += vec3(1., .97, .92) * (pow(nh, 18.) * .1 + pow(nh, 95.) * .55) * spec;
  return col * mix(.72, 1., smoothstep(.0, .55, n.z));
}
vec3 fd(vec2 p, float e, int mode) {
  float x, y;
  if (mode == 0) { x = height(p + vec2(e, 0.)) - height(p - vec2(e, 0.)); y = height(p + vec2(0., e)) - height(p - vec2(0., e)); }
  else if (mode == 1) { x = capH(p + vec2(e, 0.)) - capH(p - vec2(e, 0.)); y = capH(p + vec2(0., e)) - capH(p - vec2(0., e)); }
  else { x = dome(-tasselS(p + vec2(e, 0.)), .05) - dome(-tasselS(p - vec2(e, 0.)), .05); y = dome(-tasselS(p + vec2(0., e)), .05) - dome(-tasselS(p - vec2(0., e)), .05); }
  return normalize(vec3(-x / (2. * e), -y / (2. * e), 1.));
}

void main() {
  vec2 p = vP;
  float aa = uPx * (1.2 + uFuzz * 1.6);
  float fuzz = uFuzz * (noise(p * 62.) - .5) * .05 * smoothstep(1.5, 4., .03 / uPx);
  float field = notched(p, bodyD(p)), alpha = uBodyA;
  for (int i = 0; i < uN; i++) {
    float s = uDots[i].z - length(p - uDots[i].xy);
    if (s > field) alpha = uDots[i].w;
    field = smax(field, s, .05);
  }
  field += fuzz;
  float notifS = uNotif.z > 0. ? uNotif.z - length(p - uNotif.xy) : -1.;
  float cover = smoothstep(-aa, aa, max(field, notifS));

  float capD = capField(p);
  float capCover = smoothstep(-uPx, uPx, capD);
  float tS = tasselS(p);
  float tCover = smoothstep(uPx, -uPx, tS);

  float shadowD = bodyD(p - vec2(0., .13));
  float shadow = smoothstep(.24, -.14, -shadowD) * .24 * uBodyA;

  if (cover <= 0. && capCover <= 0. && tCover <= 0.) { o = vec4(0., 0., 0., shadow); return; }

  float e = uPx * 1.5;
  vec3 n = fd(p, e, 0);
  vec3 col = shade(n, uDeep, uBase, uGlow, uSpec);
  col += uGlow * pow(1. - n.z, 3.) * (.06 + uFuzz * .16);
  col += uBase * clamp(n.y, 0., 1.) * .16;

  if (uSpeck > 0.) {
    float s = smoothstep(.72, .79, noise((p - uC) * 19.)) * .8 + smoothstep(.76, .8, noise((p - uC) * 41.)) * .6;
    col = mix(col, uDeep, clamp(s, 0., 1.) * uSpeck);
  }

  float plate = plateS(p);
  float inPlate = smoothstep(aa, -aa, plate);
  if (inPlate > 0.) {
    vec3 face = shade(n, uPlateC * vec3(.74, .68, .66), uPlateC, vec3(1.), uSpec * .35);
    col = mix(col, face, inPlate);
    if (uKnit > .05 && uPlate.z > .1) {
      vec2 q = rot(-uPlateRot) * (p - uPlate.xy);
      float dash = smoothstep(-.1, .25, sin(atan(q.y / uPlate.w, q.x / uPlate.z) * 26.));
      float ring = smoothstep(.016, .006, abs(plate + .05)) * dash * uKnit;
      col = mix(col, uPlateC * .52, ring * step(4., .03 / uPx));
    }
    for (int i = 0; i < 2; i++) {
      if (uEyeA[i] <= 0.) continue;
      vec2 c = uEyeT[i] + vec2(sign(uEyeT[i].x - uC.x) * .13, .27);
      float blush = exp(-dot((p - c) * vec2(1., 1.6), (p - c) * vec2(1., 1.6)) / .016);
      col = mix(col, uBlush, blush * uCheek * inPlate);
    }
    for (int i = 0; i < 2; i++) {
      float b = capsule(p, uBrow[i].xy, uBrow[i].zw, .03);
      col = mix(col, uInk, smoothstep(aa, -aa, b) * uBrowA * inPlate);
    }
    col = mix(col, uInk * 1.4, smoothstep(aa, -aa, mouthS(p)) * inPlate * smoothstep(.0, .05, uPlate.z));
  }

  if (notifS > 0.) {
    col = shade(n, uGoldD, uGold, uGoldG, .9);
  }
  if (uN > 0 && notifS <= 0.) {
    for (int i = 0; i < uN; i++) {
      float s = uDots[i].z - length(p - uDots[i].xy);
      col = mix(col, shade(n, uGoldD, uGold, uGoldG, max(uSpec, .35)), smoothstep(-aa, aa, s));
    }
  }

  for (int i = 0; i < 2; i++) {
    if (uEyeA[i] <= 0.) continue;
    float s = eyeD(p, i);
    col *= 1. - uEyeA[i] * .28 * exp(-pow(max(s, 0.) / .04, 2.));
    float inside = smoothstep(aa, -aa, s) * uEyeA[i] * step(plate, 0.);
    vec2 q = uEyeM[i] * (p - uEyeT[i]);
    float r = uEyeS[i].z, tall = uEyeS[i].y;
    vec3 ink = mix(vec3(.008, .006, .012), vec3(.1, .06, .16), smoothstep(-tall * .2, tall, q.y));
    vec2 c1 = q - vec2(-r * .3, -tall * .42);
    vec2 c2 = q - vec2(r * .42, tall * .36);
    float glint = smoothstep(r * .4, r * .3, length(c1 * vec2(1., .82))) * smoothstep(.05, .12, tall);
    float glint2 = smoothstep(r * .19, r * .12, length(c2)) * smoothstep(.05, .12, tall);
    ink = mix(ink, vec3(1.), max(glint, glint2 * .6));
    col = mix(col, ink, inside);
  }

  float capShadow = smoothstep(.15, -.02, -capField(p - vec2(0., .075))) * step(capD, 0.);
  col *= 1. - capShadow * .42 * smoothstep(.0, .1, uCap.z);

  if (capCover > 0.) {
    vec3 cn = fd(p, e, 1);
    vec3 cc = shade(cn, uCapD, uCapC, uCapG, max(uSpec * .5, .12));
    vec3 l = local(p);
    float button = smoothstep(uPx * 2., 0., length(l.xy) - .075);
    cc = mix(cc, shade(cn, uGoldD, uGold, uGoldG, .9), button);
    col = mix(col, cc, capCover);
  }
  if (tCover > 0.) {
    vec3 tn = fd(p, e, 2);
    col = mix(col, shade(tn, uGoldD, uGold, uGoldG, uSpec * .5), tCover);
  }

  col = pow(clamp(col, 0., 1.), vec3(1. / 2.2));
  float a = max(max(cover * alpha, capCover * uBodyA), tCover * uBodyA);
  float out_ = a + (1. - a) * shadow;
  o = vec4(col * a, out_);
}`

function linear(hex: string): [number, number, number] {
  const v = parseInt(hex.slice(1), 16)
  return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255].map((c) => c ** 2.2) as [
    number,
    number,
    number
  ]
}

function compile(gl: WebGL2RenderingContext, type: number, src: string) {
  const s = gl.createShader(type)!
  gl.shaderSource(s, src)
  gl.compileShader(s)
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'shader')
  return s
}

const NUM = /-?\d+(?:\.\d+)?/g

export interface Clay {
  base: string
  deep: string
  glow: string
}

export const CLAYS: Record<string, Clay> = {
  Lavender: { base: '#a98ad0', deep: '#4b3180', glow: '#d9c6f2' },
  Marigold: { base: '#e08a3a', deep: '#8a3a22', glow: '#f9f2ae' },
  Butter: { base: '#f4e38e', deep: '#c9742a', glow: '#fffbe0' },
  Pistachio: { base: '#bed599', deep: '#457958', glow: '#f3f8d8' },
  Cornflower: { base: '#96c5f9', deep: '#254b84', glow: '#ddebf6' },
  Rose: { base: '#d6a79b', deep: '#a96948', glow: '#fbe7dd' },
  Ink: { base: '#34323a', deep: '#0e0d12', glow: '#7d7a88' }
}

export interface Material {
  fuzz: number
  knit: number
  spec: number
}

export const MATERIALS: Record<string, Material> = {
  Plush: { fuzz: 1, knit: 1, spec: 0 },
  Blend: { fuzz: 0.5, knit: 0.55, spec: 0.5 },
  Miniature: { fuzz: 0, knit: 0, spec: 1 }
}

const EGG: Clay = { base: '#f1e6cf', deep: '#b98f6a', glow: '#fffaea' }
const HONEY: Clay = { base: '#f0c75e', deep: '#c9742a', glow: '#fff3c2' }

const likeEgg = likeness(STATE_BY_ID.get('egg')!.pose(1).sil.radii)
const likeHex = likeness(STATE_BY_ID.get('hexagon')!.pose(1).sil.radii)

const smooth = (v: number) => {
  const x = Math.min(1, Math.max(0, v))
  return x * x * (3 - 2 * x)
}

const blend = (a: [number, number, number], b: [number, number, number], t: number) =>
  a.map((v, i) => v + (b[i]! - v) * t) as [number, number, number]

class Renderer {
  readonly canvas = document.createElement('canvas')
  private gl: WebGL2RenderingContext
  private u = new Map<string, WebGLUniformLocation | null>()
  private radii = new Float32Array(BINS)

  constructor() {
    const gl = this.canvas.getContext('webgl2', { premultipliedAlpha: true, antialias: false })
    if (!gl) throw new Error('WebGL2 unavailable')
    this.gl = gl
    const program = gl.createProgram()!
    gl.attachShader(program, compile(gl, gl.VERTEX_SHADER, VERT))
    gl.attachShader(program, compile(gl, gl.FRAGMENT_SHADER, FRAG))
    gl.bindAttribLocation(program, 0, 'a')
    gl.linkProgram(program)
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) ?? 'link')
    gl.useProgram(program)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
    gl.enableVertexAttribArray(0)
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
    const count = gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS) as number
    for (let i = 0; i < count; i++) {
      const name = gl.getActiveUniform(program, i)!.name.replace('[0]', '')
      this.u.set(name, gl.getUniformLocation(program, name))
    }
  }

  private loc(name: string) {
    return this.u.get(name) ?? null
  }

  private colour(name: string, value: [number, number, number]) {
    this.gl.uniform3fv(this.loc(name), value)
  }

  draw(frame: BotFrame, px: number, clay: Clay, material: Material) {
    const gl = this.gl
    if (this.canvas.width !== px) {
      this.canvas.width = px
      this.canvas.height = px
      gl.viewport(0, 0, px, px)
    }

    const pts = parsePoints(frame.bodyPath)
    const count = pts.length
    const [cx100, cy100] = centroid(pts)
    const cx = cx100 / 100
    const cy = cy100 / 100

    const raw = new Float32Array(BINS)
    for (let b = 0; b < BINS; b++) {
      const th = (b / BINS) * Math.PI * 2
      const dx = Math.cos(th)
      const dy = Math.sin(th)
      let best = 0
      for (let i = 0; i < count; i++) {
        const j = (i + 1) % count
        const ax = pts[i]![0] / 100 - cx
        const ay = pts[i]![1] / 100 - cy
        const ex = (pts[j]![0] - pts[i]![0]) / 100
        const ey = (pts[j]![1] - pts[i]![1]) / 100
        const den = dx * ey - dy * ex
        if (Math.abs(den) < 1e-9) continue
        const t = (ax * ey - ay * ex) / den
        const u = (ax * dy - ay * dx) / den
        if (t > best && u >= 0 && u <= 1) best = t
      }
      raw[b] = best
    }
    let inner = Infinity
    for (let b = 0; b < BINS; b++) {
      this.radii[b] = (raw[(b + BINS - 1) % BINS]! + 2 * raw[b]! + raw[(b + 1) % BINS]!) / 4
      inner = Math.min(inner, this.radii[b]!)
    }
    gl.uniform1fv(this.loc('uR'), this.radii)
    gl.uniform2f(this.loc('uC'), cx, cy)
    const mean = this.radii.reduce((a, b) => a + b, 0) / BINS
    gl.uniform1f(this.loc('uB'), Math.max(0.04, Math.min(inner * 0.94, 0.5)))
    gl.uniform1f(this.loc('uMean'), Math.max(0.04, mean))
    gl.uniform1f(this.loc('uAmp'), Math.max(0.04, Math.min(mean * 0.92, 0.9)))
    gl.uniform1f(this.loc('uBodyA'), frame.bodyAlpha)
    const pxSize = (VB * 2) / 100 / px
    gl.uniform1f(this.loc('uPx'), pxSize)

    const dots = new Float32Array(MAX_DOTS * 4)
    const used = frame.dots.slice(0, MAX_DOTS)
    used.forEach((d, i) => dots.set([d.x / 100, d.y / 100, d.r / 100, d.opacity], i * 4))
    gl.uniform4fv(this.loc('uDots'), dots)
    gl.uniform1i(this.loc('uN'), used.length)

    const nf = frame.notif
    const notch = frame.notch
    gl.uniform4f(this.loc('uNotif'), (nf?.x ?? 0) / 100, (nf?.y ?? 0) / 100, (nf?.r ?? 0) / 100, (notch?.r ?? 0) / 100)

    const mats = new Float32Array(8)
    const trans = new Float32Array(4)
    const sizes = new Float32Array(6)
    const alphas = new Float32Array(2)
    const eyes = frame.eyes.slice(0, 2).map((eye, i) => {
      const [a, b, c, d, e, f] = eye.matrix.match(NUM)!.map(Number) as [number, number, number, number, number, number]
      const det = a * d - b * c || 1e-4
      mats.set([d / det, -b / det, -c / det, a / det], i * 4)
      trans.set([e / 100, f / 100], i * 2)
      const s = eye.d.match(NUM)!.map(Number)
      const hw = -s[0]!
      const r = s[2]!
      const hh = r - s[1]!
      sizes.set([hw / 100, hh / 100, r / 100], i * 3)
      alphas[i] = eye.alpha
      return { a, b, c, d, e, f, hw, hh, alpha: eye.alpha }
    })
    gl.uniformMatrix2fv(this.loc('uEyeM'), false, mats)
    gl.uniform2fv(this.loc('uEyeT'), trans)
    gl.uniform3fv(this.loc('uEyeS'), sizes)
    gl.uniform1fv(this.loc('uEyeA'), alphas)

    // --- what the frame implies for the face ----------------------------------
    const fit = fitRest(pts)
    const [hx, hy] = reach(pts, [cx100, cy100])
    let top = hy
    for (const p of pts) {
      const dx = Math.abs(p[0] - cx100)
      const dy = cy100 - p[1]
      if (dy > 0 && dx < dy * 0.2) top = Math.min(top, dy)
    }

    const ordered = [...eyes].sort((p, q) => p.e - q.e)
    const pair = ordered.length === 2
    const tilt = pair ? Math.atan2(ordered[1]!.f - ordered[0]!.f, ordered[1]!.e - ordered[0]!.e) : 0
    const midX = eyes.length ? eyes.reduce((s, e) => s + e.e, 0) / eyes.length : cx100
    const midY = eyes.length ? eyes.reduce((s, e) => s + e.f, 0) / eyes.length : cy100
    const alpha = eyes.length ? Math.max(...eyes.map((e) => e.alpha)) : 0
    const open = alpha * alpha * (3 - 2 * alpha)

    const plateX = cx100 + (midX - cx100) * 0.55 + fit.fx[1]! * 0.09 * fit.near
    const plateY = cy100 + (midY - cy100) * 0.5 + fit.fy[1]! * 0.09 * fit.near
    const plateW = hx * (0.58 + 0.13 * fit.near) * open
    const plateH = hy * (0.46 + 0.08 * fit.near) * open
    gl.uniform4f(this.loc('uPlate'), plateX / 100, plateY / 100, plateW / 100, plateH / 100)
    gl.uniform1f(this.loc('uPlateRot'), tilt)

    const aspect = eyes.length ? eyes.reduce((s, e) => s + e.hh / Math.max(e.hw, 0.01), 0) / eyes.length : 1.4
    const area = eyes.length ? eyes.reduce((s, e) => s + e.hw * e.hh, 0) / eyes.length : 300
    const angle = (e: (typeof eyes)[number]) => Math.atan2(e.b, e.a) - tilt
    const inward = pair ? (angle(ordered[0]!) - angle(ordered[1]!)) / 2 : 0
    // Eyes gently shut is asleep, not grinning: no smile, and the cap slumps.
    const slump = pair ? smooth((0.25 - aspect) / 0.06) : 0
    const smile = smooth((0.85 - aspect) / 0.5) * (1 - slump)
    const frown = smooth(Math.abs(inward) / 0.4)
    const wideOpen = smooth((area - 430) / 260)
    const raised = smooth((area - 430) / 180)

    if (pair) {
      const brows = new Float32Array(8)
      ordered.forEach((e, i) => {
        const up = Math.hypot(e.c, e.d) || 1
        const lift = e.hh + 10 + raised * 7
        const bx = e.e - (e.c / up) * lift
        const by = e.f - (e.d / up) * lift
        const across = Math.hypot(e.a, e.b) || 1
        const ux = (e.a / across) * 15
        const uy = (e.b / across) * 15
        brows.set([(bx - ux) / 100, (by - uy) / 100, (bx + ux) / 100, (by + uy) / 100], i * 4)
      })
      gl.uniform4fv(this.loc('uBrow'), brows)
    }
    gl.uniform1f(this.loc('uBrowA'), pair ? open * Math.min(1, smooth(Math.abs(inward) / 0.28) + raised) : 0)

    const curve = 0.34 + smile * 0.6 - frown * 1.05
    const mouthW = 15 * (hx / 100) + 6 * smile
    const drop = plateH * 0.62
    gl.uniform4f(
      this.loc('uMouth'),
      (plateX - Math.sin(tilt) * drop + (midX - plateX) * 0.3) / 100,
      (plateY + Math.cos(tilt) * drop) / 100,
      mouthW / 100,
      curve
    )
    gl.uniform1f(this.loc('uMouthRot'), tilt)
    gl.uniform1f(this.loc('uMouthOpen'), wideOpen * 0.85)
    gl.uniform1f(this.loc('uCheek'), 0.22 + smile * 0.5)

    const scale = (hx / 100) * smooth((hx / 100 - 0.35) / 0.25)
    gl.uniform4f(
      this.loc('uCap'),
      cx,
      cy - (top * 0.935) / 100 + slump * 0.03,
      scale,
      (-5 * Math.PI) / 180 + tilt * 0.6 + (slump * 9 * Math.PI) / 180
    )
    gl.uniform1f(this.loc('uSway'), -((midX - cx100) / 100) * 0.7 + slump * 0.2)

    // --- material and colour ---------------------------------------------------
    gl.uniform1f(this.loc('uFuzz'), material.fuzz)
    gl.uniform1f(this.loc('uKnit'), material.knit)
    gl.uniform1f(this.loc('uSpec'), material.spec)

    const egg = likeEgg(pts)
    const hex = likeHex(pts) * (1 - egg)
    gl.uniform1f(this.loc('uSpeck'), egg * 0.85)
    const mixed = (key: keyof Clay) => blend(blend(linear(clay[key]), linear(EGG[key]), egg), linear(HONEY[key]), hex)
    this.colour('uBase', mixed('base'))
    this.colour('uDeep', mixed('deep'))
    this.colour('uGlow', mixed('glow'))
    this.colour('uPlateC', linear('#f4f1ec'))
    this.colour('uCapC', linear('#40242b'))
    this.colour('uCapD', linear('#170b10'))
    this.colour('uCapG', linear('#8a5c6c'))
    this.colour('uGold', linear('#d98a35'))
    this.colour('uGoldD', linear('#7a3f12'))
    this.colour('uGoldG', linear('#f9f2ae'))
    this.colour('uInk', linear('#1e1e1e'))
    this.colour('uBlush', linear('#e8988c'))

    gl.clearColor(0, 0, 0, 0)
    gl.clear(gl.COLOR_BUFFER_BIT)
    gl.drawArrays(gl.TRIANGLES, 0, 3)
  }
}

let shared: Renderer | null | undefined

/** One frame onto a 2D canvas. Without WebGL2 the flat ink renderer takes over. */
export function paint(ctx: CanvasRenderingContext2D, frame: BotFrame, px: number, clay: Clay, material: Material) {
  if (shared === undefined) {
    try {
      shared = new Renderer()
    } catch (error) {
      console.error(error)
      shared = null
    }
  }
  if (!shared) {
    paintInk(ctx, frame, px, TONES.Ink!)
    return
  }
  shared.draw(frame, px, clay, material)
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.clearRect(0, 0, px, px)
  ctx.drawImage(shared.canvas, 0, 0)
}
