/**
 * The splash light, drawn with plain WebGL 1 (like the Sky) so it runs on any machine: with no GPU the browser falls
 * back to software WebGL, and the field is drawn small and scaled up (it's soft light anyway). PS section 6: no GPU.
 *
 * Four streams of light in the Prism riff's manner (soft rays, square motes running along them) rise from the
 * bottom of the screen, two from the corners and two further in, and curve in towards the point where Plux will
 * be. Each one grows from its root to the point with its own small delay, fast in the middle and braking at the
 * end (`in`). Then the tails run up after the heads and the light drains into the point (`gather`), and the point
 * flares. Colours: the hero sky's blue at the roots, the palette's mint by the point, sparse --warm embers.
 */
import { useEffect, useRef } from 'react'
import type { SplashPhase } from './Splash'

const VERT = `attribute vec2 p; varying vec2 uv; void main() { uv = p * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }`

const FRAG = `precision mediump float;
varying vec2 uv;
uniform float t;
uniform float aspect;
uniform vec2 P;
uniform float grow[4];
uniform float conv;
uniform vec3 near;
uniform vec3 far;
uniform vec3 ember;
float h(float n) { return fract(sin(n * 127.1) * 43758.5453); }
vec3 stream(vec2 q, float x0, float wMax, float seed, float g) {
  float base = 1.1;
  float s = (q.y - P.y) / (base - P.y);
  if (s < 0.0 || s > 1.0) return vec3(0.0);
  float k = 1.7;
  float cx = P.x + (x0 - P.x) * pow(s, k);
  float slope = (x0 - P.x) * k * pow(max(s, 0.001), k - 1.0) / (base - P.y) * aspect;
  float d = (q.x - cx) * aspect / sqrt(1.0 + slope * slope);
  float w = mix(0.004, wMax, pow(s, 0.85));
  float u = d / w;
  float body = smoothstep(1.0, 0.15, abs(u));
  if (body <= 0.0) return vec3(0.0);
  float x = (u * 0.5 + 0.5) * 6.0 + seed;
  float bin = floor(x);
  float rnd = h(bin + seed * 7.0);
  float rnd2 = h(bin * 1.7 + 3.1 + seed);
  float across = 1.0 - abs(fract(x) - 0.5) * 2.0;
  float streak = pow(across, 1.8) * (0.3 + 0.7 * rnd * rnd);
  float ph = fract(s * (5.0 + rnd * 3.0) + t * (0.8 + rnd) + rnd * 9.0);
  float mote = smoothstep(0.0, 0.06, ph) * smoothstep(0.5, 0.1, ph);
  float head = 1.0 - g;
  float tail = mix(1.25, -0.05, conv);
  float show = smoothstep(head, head + 0.07, s) * (1.0 - smoothstep(tail - 0.2, tail, s));
  float tip = exp(-abs(s - head) * 26.0) * step(0.001, g) * (1.0 - step(0.999, g)) * body;
  vec3 tone = mix(near, far, smoothstep(0.1, 0.9, s));
  tone = mix(tone, ember, step(0.88, rnd2));
  return tone * (body * streak * (0.35 + mote) * show * 1.5 + tip * 1.2);
}
void main() {
  vec2 q = vec2(uv.x, 1.0 - uv.y);
  vec3 col = stream(q, -0.1, 0.22, 0.0, grow[0]);
  col += stream(q, 1.1, 0.22, 2.3, grow[1]);
  col += stream(q, 0.2, 0.1, 5.1, grow[2]) * 0.8;
  col += stream(q, 0.8, 0.1, 7.7, grow[3]) * 0.8;
  float r = length((q - P) * vec2(aspect, 1.0));
  float arrive = grow[0] * grow[1] * grow[0] * grow[1];
  col += mix(near, vec3(1.0), 0.55) * exp(-r * 22.0) * (0.5 * arrive + 1.6 * conv * (1.0 - conv * 0.6));
  gl_FragColor = vec4(col, 1.0);
}`

export type Rgb = [number, number, number]

/** Each stream's head runs root to point over `GROW` ms, after its own delay. */
const GROW = 900
const DELAY = [0, 70, 150, 210]
const CONVERGE = 420
/** Fast in the middle, braking hard onto the point. */
const inOut = (p: number) => (p < 0.5 ? 16 * p ** 5 : 1 - (-2 * p + 2) ** 5 / 2) * 0.35 + (1 - (1 - p) ** 3) * 0.65
const clamp = (v: number) => Math.min(1, Math.max(0, v))

/** The whole of `in`, so Flow can time what follows. */
export const BEAM_IN = GROW + DELAY[3]!
export const BEAM_GATHER = CONVERGE

export default function Beam({ near, far, ember, point, phase, onReady, scale = 0.42 }: {
  near: Rgb
  far: Rgb
  ember: Rgb
  /** Where the light converges, as a share of the viewport. */
  point: { x: number; y: number }
  phase: SplashPhase
  onReady: () => void
  scale?: number
}) {
  const ref = useRef<HTMLCanvasElement>(null)
  const ready = useRef(onReady)
  ready.current = onReady
  /* When each phase began, read by the frame loop. */
  const clock = useRef({ inAt: -1, gatherAt: -1 })
  useEffect(() => {
    const now = performance.now()
    if (phase === 'in' && clock.current.inAt < 0) clock.current.inAt = now
    if (phase === 'gather' && clock.current.gatherAt < 0) clock.current.gatherAt = now
  }, [phase])

  useEffect(() => {
    const c = ref.current!
    const gl = c.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' })
    const fail = () => ((c.dataset.off = ''), ready.current())
    if (!gl) return fail()
    const sh = (type: number, src: string) => {
      const s = gl.createShader(type)!
      gl.shaderSource(s, src)
      gl.compileShader(s)
      return s
    }
    const prog = gl.createProgram()!
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT))
    gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG))
    gl.linkProgram(prog)
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return fail()
    gl.useProgram(prog)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
    const loc = gl.getAttribLocation(prog, 'p')
    gl.enableVertexAttribArray(loc)
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0)
    const u = (n: string) => gl.getUniformLocation(prog, n)
    const [uT, uAspect, uGrow, uConv] = [u('t'), u('aspect'), u('grow'), u('conv')]
    gl.uniform2f(u('P'), point.x, point.y)
    gl.uniform3fv(u('near'), near.map((v) => v / 255))
    gl.uniform3fv(u('far'), far.map((v) => v / 255))
    gl.uniform3fv(u('ember'), ember.map((v) => v / 255))

    const size = () => {
      const w = Math.max(64, Math.round(c.clientWidth * scale))
      const hgt = Math.max(64, Math.round(c.clientHeight * scale))
      if (c.width !== w || c.height !== hgt) (c.width = w), (c.height = hgt), gl.viewport(0, 0, w, hgt)
      gl.uniform1f(uAspect, c.clientWidth / Math.max(1, c.clientHeight))
    }
    let raf = 0
    let first = true
    const t0 = performance.now()
    const frame = (now: number) => {
      size()
      const { inAt, gatherAt } = clock.current
      const grow = DELAY.map((d) => (inAt < 0 ? 0 : inOut(clamp((now - inAt - d) / GROW))))
      const conv = gatherAt < 0 ? 0 : clamp((now - gatherAt) / CONVERGE) ** 2.2
      gl.uniform1f(uT, (now - t0) / 1000)
      gl.uniform1fv(uGrow, grow)
      gl.uniform1f(uConv, conv)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
      if (first) {
        first = false
        requestAnimationFrame(() => ready.current())
      }
      raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)
    return () => cancelAnimationFrame(raf)
  }, [near, far, ember, point, scale])

  return <canvas ref={ref} className="v2-beam" />
}
