/**
 * The splash beam, drawn with plain WebGL 1 (like the Sky), so it runs on any machine: with no GPU the browser
 * falls back to software WebGL, and the field is drawn small and scaled up (it's soft light anyway). It replaces the
 * `shaders` package, which needed WebGPU: a judge's browser may not have it (PS section 6: no GPU).
 *
 * The look follows the Prism riff: one point, a fan of soft rays opening away from it, and square motes streaming
 * along the rays INTO the point. Two tones from the palette (the sky's brightest, and --warm for the sparse embers).
 * The fan opens upward here; flow.css turns the box so it opens downward and the light rises into Plux.
 */
import { useEffect, useRef } from 'react'

const VERT = `attribute vec2 p; varying vec2 uv; void main() { uv = p * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }`

const FRAG = `precision mediump float;
varying vec2 uv;
uniform float t;
uniform vec3 beam;
uniform vec3 ember;
float h(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float rays(float a, float r, float k, float speed, float seed, out float pick) {
  float x = a * k + seed;
  float bin = floor(x);
  float rnd = h(bin + seed * 7.0);
  float rnd2 = h(bin * 1.7 + 3.1 + seed);
  pick = rnd2;
  float across = 1.0 - abs(fract(x) - 0.5) * 2.0;
  float streak = pow(across, 2.6) * (0.25 + 0.75 * rnd * rnd);
  float ph = fract(r * (2.2 + rnd * 1.6) + t * speed * (0.55 + rnd) + rnd * 9.0);
  float mote = smoothstep(0.0, 0.08, ph) * smoothstep(0.75, 0.12, ph);
  return streak * (0.35 + 0.95 * mote);
}
void main() {
  vec2 q = (uv - 0.5) * 2.0;
  float r = length(q);
  float a = atan(q.x, q.y);
  float fan = smoothstep(1.35, 0.55, abs(a));
  float near = smoothstep(0.0, 0.05, r);
  float far = 1.0 - smoothstep(0.35, 1.0, r);
  float pa, pb;
  float l1 = rays(a, r, 9.0, 0.55, 0.0, pa);
  float l2 = rays(a, r, 17.0, 0.8, 3.7, pb);
  vec3 c1 = mix(beam, ember, step(0.86, pa));
  vec3 c2 = mix(beam, ember, step(0.9, pb));
  vec3 col = (c1 * l1 + c2 * l2 * 0.7) * fan * near * far * 1.35;
  col += mix(beam, vec3(1.0), 0.5) * exp(-r * 14.0) * 0.9 * fan;
  gl_FragColor = vec4(col, 1.0);
}`

export type Rgb = [number, number, number]

/** `scale` is the share of the box's CSS size the canvas draws at. */
export default function Beam({ beam, ember, onReady, scale = 0.32 }: { beam: Rgb; ember: Rgb; onReady: () => void; scale?: number }) {
  const ref = useRef<HTMLCanvasElement>(null)
  const ready = useRef(onReady)
  ready.current = onReady

  useEffect(() => {
    const c = ref.current!
    const gl = c.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' })
    if (!gl) {
      c.dataset.off = ''
      ready.current()
      return
    }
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
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      c.dataset.off = ''
      ready.current()
      return
    }
    gl.useProgram(prog)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
    const loc = gl.getAttribLocation(prog, 'p')
    gl.enableVertexAttribArray(loc)
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0)
    const uT = gl.getUniformLocation(prog, 't')
    gl.uniform3fv(gl.getUniformLocation(prog, 'beam'), beam.map((v) => v / 255))
    gl.uniform3fv(gl.getUniformLocation(prog, 'ember'), ember.map((v) => v / 255))

    const size = () => {
      const w = Math.max(64, Math.round(c.clientWidth * scale))
      if (c.width !== w) (c.width = w), (c.height = w), gl.viewport(0, 0, w, w)
    }
    let raf = 0
    let first = true
    const t0 = performance.now()
    const frame = (now: number) => {
      size()
      gl.uniform1f(uT, (now - t0) / 1000)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
      if (first) {
        first = false
        requestAnimationFrame(() => ready.current())
      }
      raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)
    return () => cancelAnimationFrame(raf)
  }, [beam, ember, scale])

  return <canvas ref={ref} className="v2-beam" />
}
