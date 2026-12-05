'use client'
/**
 * The Night desk's living ground: a field of Allo glyphs that drifts like smoke and answers the cursor.
 *
 * One WebGL pass, one triangle, nothing per glyph on the CPU. Each screen cell reads a slow, domain-warped noise
 * and picks a glyph from a ramp set in Allo (a texture atlas painted once, after the font loads). Moving the
 * pointer stirs the field near it; a click sends one ring out. Warm pools of amber come and go where the noise runs high.
 *
 * Glass, done our way (look.ground === 'lens'): every panel marked as a lens ([data-lens], the dock, Studio panels)
 * is a magnifier over the field. Under it the cells grow and the glyphs turn bold (Allo's weight axis as the
 * magnification), and frosted into soft points of light. The edge where the lens meets the field catches light.
 * The frost is drawn here, not with CSS backdrop-filter: a blur over a live full-screen canvas lost the GPU context in Chrome.
 *
 * Costs: one draw per frame on the GPU, rects read once per frame from a short list. It stops drawing when the tab
 * is hidden, and under reduced motion it draws once and holds still (no drift, no stir).
 */
import { useEffect, useRef } from 'react'
import { look } from './look'
import { keptAway } from './placeKeep'

const RAMP = ' ·.:-=+*×#'
const TILE_W = 24
const TILE_H = 36
const LENS_SEL = '[data-lens], .navp-bar, .row-card, .mv-peek-empty, .mv-time-chips, .ds-sec, .t-tabs, .board-meters, .m-meters'
const MAX_LENS = 12

const VERT = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'
const FRAG = `
precision highp float;
uniform vec2 R; uniform float D; uniform float T;
uniform vec2 P; uniform float E; uniform vec3 K;
uniform vec4 L[${MAX_LENS}]; uniform float LN;
uniform sampler2D A; uniform float N;
uniform vec3 INK; uniform vec3 BG; uniform vec3 AMB;
uniform vec2 C;

float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<3;i++){ v+=a*vn(p); p=p*2.03+vec2(1.7,9.2); a*=.5; } return v; }
float sdBox(vec2 p, vec2 c, vec2 b, float r){ vec2 q=abs(p-c)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }

void main(){
  vec2 p = vec2(gl_FragCoord.x, R.y - gl_FragCoord.y) / D;   // CSS px, top-left origin

  /* Lenses: how far inside one we are, and how close to its edge. */
  float inside = 0., rim = 0.;
  for (int i = 0; i < ${MAX_LENS}; i++) {
    if (float(i) >= LN) break;
    vec4 r = L[i];
    float sd = sdBox(p, r.xy + r.zw * .5, r.zw * .5, 22.);
    inside = max(inside, smoothstep(14., -26., sd));
    rim = max(rim, exp(-abs(sd) / 5.) );
  }

  /* The grid: bigger cells under glass, so the field is magnified there. The blend at the edge bends the grid. */
  vec2 cell = mix(C, C * 1.75, inside);
  vec2 id = floor(p / cell);
  vec2 uv = fract(p / cell);
  vec2 ctr = (id + .5) * cell;

  /* The smoke: domain-warped noise drifting slowly up and to the right. */
  vec2 q = ctr / 260.;
  float t = T * .035;
  float w1 = fbm(q + vec2(t, -t * .6));
  vec2 w = vec2(w1, vn(q * 1.7 + vec2(5.2 - t * .7, 1.3 + t)));
  float n = fbm(q * 1.2 + w * 1.6 + vec2(-t * .4, t * .25));
  float d = smoothstep(.27, .78, n);

  /* The stir: the field lifts near the pointer, and a click sends one ring outward. */
  float pd = length(ctr - P);
  d += E * .55 * exp(-pd / 150.) * (.6 + .4 * sin(pd * .07 - T * 5.));
  float ringR = K.z * 620.;
  float kd = length(ctr - K.xy);
  d += .9 * exp(-pow((kd - ringR) / 34., 2.)) * exp(-K.z * 2.2) * step(.0001, K.z);
  d = clamp(d, 0., .999);

  /* Glyph from the atlas: row 0 regular, row 1 bold (under glass). */
  float g = floor(d * N);
  float row = step(.5, inside);
  vec2 auv = vec2((g + uv.x) / N, (row + uv.y) / 2.);
  float a = texture2D(A, auv).a;
  /* Frost, in the shader (a CSS backdrop blur over a live full-screen canvas costs the GPU its context):
     through glass each glyph softens into a point of light whose size follows its density. */
  float dot_ = smoothstep(.16 + d * .3, .02, length(uv - .5));
  a = mix(a, dot_ * .85, inside);

  /* Ink: paper-coloured, warming to amber where a second, slower noise runs high. */
  float warm = smoothstep(.6, .85, vn(q * .6 + vec2(t * .5, 3.1)));
  vec3 ink = mix(INK, AMB, warm * .85);
  float alpha = mix(.09, .42, d) * mix(1., 1.35, inside) + rim * .16;
  vec3 col = mix(BG, BG + vec3(.012, .010, .008), inside);
  col = mix(col, ink, a * alpha);
  col += AMB * rim * .06 * (1. - inside * .5);

  /* A vignette, so the edges of the window sit back. */
  vec2 v = gl_FragCoord.xy / R - .5;
  col *= 1. - dot(v, v) * .4;
  gl_FragColor = vec4(col, 1.);
}`

function atlas(): HTMLCanvasElement {
  const c = document.createElement('canvas')
  c.width = TILE_W * RAMP.length
  c.height = TILE_H * 2
  const g = c.getContext('2d')!
  g.fillStyle = '#fff'
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  ;[460, 820].forEach((wght, row) => {
    g.font = `${wght} 26px Allo, ui-sans-serif, sans-serif`
    for (let i = 0; i < RAMP.length; i++) g.fillText(RAMP[i]!, i * TILE_W + TILE_W / 2, row * TILE_H + TILE_H / 2 + 1)
  })
  return c
}

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number]

export default function AsciiField() {
  const el = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = el.current
    const gl = c?.getContext('webgl', { antialias: false, alpha: false, premultipliedAlpha: false, powerPreference: 'low-power' })
    if (!c || !gl) return
    let raf = 0
    let dead = false
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches

    const sh = (type: number, src: string) => {
      const s = gl.createShader(type)!
      gl.shaderSource(s, src)
      gl.compileShader(s)
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s))
      return s
    }
    /* Everything that lives on the GPU is built here, so a lost context (a GPU reset, a driver update, a hot reload)
       can be rebuilt when the browser hands it back. */
    type Uni = Record<'R' | 'D' | 'T' | 'P' | 'E' | 'K' | 'L' | 'LN' | 'A' | 'N' | 'INK' | 'BG' | 'AMB' | 'C', WebGLUniformLocation | null>
    let u = {} as Uni
    let upload = () => {}
    let ready = false
    const init = () => {
      const pr = gl.createProgram()!
      gl.attachShader(pr, sh(gl.VERTEX_SHADER, VERT))
      gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FRAG))
      gl.linkProgram(pr)
      gl.useProgram(pr)
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
      gl.enableVertexAttribArray(0)
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
      const U = (n: string) => gl.getUniformLocation(pr, n)
      u = { R: U('R'), D: U('D'), T: U('T'), P: U('P'), E: U('E'), K: U('K'), L: U('L'), LN: U('LN'), A: U('A'), N: U('N'), INK: U('INK'), BG: U('BG'), AMB: U('AMB'), C: U('C') }
      gl.uniform3fv(u.INK, rgb('#f6f0e4'))
      gl.uniform3fv(u.BG, rgb('#15110d'))
      gl.uniform3fv(u.AMB, rgb('#d8a25e'))
      gl.uniform2f(u.C, 11, 17)
      gl.uniform1f(u.N, RAMP.length)

      const tex = gl.createTexture()
      upload = () => {
        gl.bindTexture(gl.TEXTURE_2D, tex)
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlas())
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
        gl.uniform1i(u.A, 0)
      }
  upload()
      ready = true
    }
    init()
    document.fonts?.ready.then(() => !dead && ready && upload())
    const onLost = (e: Event) => {
      e.preventDefault()
      ready = false
    }
    const onBack = () => init()
    c.addEventListener('webglcontextlost', onLost)
    c.addEventListener('webglcontextrestored', onBack)

    /* Pointer: where it is, and how much it has moved lately (decays to rest). */
    const ptr = { x: -9999, y: -9999, e: 0, kx: 0, ky: 0, kt: -1 }
    const onMove = (e: PointerEvent) => {
      const dx = e.clientX - ptr.x
      const dy = e.clientY - ptr.y
      ptr.x = e.clientX
      ptr.y = e.clientY
      ptr.e = Math.min(1, ptr.e + Math.min(60, Math.hypot(dx, dy)) / 220)
    }
    const onDown = (e: PointerEvent) => {
      ptr.kx = e.clientX
      ptr.ky = e.clientY
      ptr.kt = 0
    }
    if (!reduced) {
      addEventListener('pointermove', onMove, { passive: true })
      addEventListener('pointerdown', onDown, { passive: true })
    }

    /* Lenses: only in the lens ground. The list is re-queried twice a second; rects are read each frame. */
    let lenses: Element[] = []
    let lastQuery = 0
    const rects = new Float32Array(MAX_LENS * 4)

    let last = 0
    let t = 20
    const frame = (ms: number) => {
      raf = requestAnimationFrame(frame)
      if (document.hidden || !ready) return
      const dt = last ? Math.min((ms - last) / 1000, 0.05) : 0
      last = ms
      const dpr = 1 // the field is soft by design; 1x halves the GPU's work on a retina screen
      const w = Math.round(innerWidth * dpr)
      const h = Math.round(innerHeight * dpr)
      if (c.width !== w || c.height !== h) {
        c.width = w
        c.height = h
        gl.viewport(0, 0, w, h)
      }
      if (!reduced) t += dt
      ptr.e *= Math.pow(0.18, dt)
      if (ptr.kt >= 0) ptr.kt = ptr.kt > 2.5 ? -1 : ptr.kt + dt

      let n = 0
      if (look.ground === 'lens') {
        if (ms - lastQuery > 500) {
          lenses = Array.from(document.querySelectorAll(LENS_SEL)).filter((el) => !keptAway(el)).slice(0, 32)
          lastQuery = ms
        }
        for (const e of lenses) {
          if (n >= MAX_LENS) break
          const r = e.getBoundingClientRect()
          if (r.width < 24 || r.height < 24 || r.bottom < 0 || r.top > innerHeight) continue
          rects.set([r.left, r.top, r.width, r.height], n * 4)
          n++
        }
      }
      gl.uniform2f(u.R, w, h)
      gl.uniform1f(u.D, dpr)
      gl.uniform1f(u.T, t)
      gl.uniform2f(u.P, ptr.x, ptr.y)
      gl.uniform1f(u.E, ptr.e)
      gl.uniform3f(u.K, ptr.kx, ptr.ky, Math.max(0, ptr.kt))
      gl.uniform4fv(u.L, rects)
      gl.uniform1f(u.LN, n)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    }
    raf = requestAnimationFrame(frame)
    return () => {
      dead = true
      cancelAnimationFrame(raf)
      removeEventListener('pointermove', onMove)
      removeEventListener('pointerdown', onDown)
      c.removeEventListener('webglcontextlost', onLost)
      c.removeEventListener('webglcontextrestored', onBack)
      /* No loseContext() here: a hot reload re-runs this effect on the same canvas, and a context we threw away
         comes back lost. The canvas and its context go with the element. */
    }
  }, [])
  return <canvas ref={el} className="ascii-field" aria-hidden="true" />
}
