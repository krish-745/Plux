/** An animated sky: four tones over warped clouds. Our own shader, tuned for a dark app. */
import { useEffect, useRef } from 'react'
import { skyDials } from './skyDials'
import { skyTones } from './theme'

const VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}'
const FS = `precision highp float;
uniform vec2 R;uniform float T,S,W,G,B;uniform vec2 D;uniform vec3 C0,C1,C2,C3;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.52,s=0.;mat2 m=mat2(.8,.6,-.6,.8);for(int i=0;i<4;i++){s+=a*n(p);p=m*p*1.92+11.;a*=.47;}return s*1.08;}
void main(){vec2 uv=gl_FragCoord.xy/R.y;float y=gl_FragCoord.y/R.y;
vec2 p=uv*mix(.9,4.2,S)+D*T;
vec2 q=vec2(fbm(p+.09*T),fbm(p+vec2(5.2,1.3)-.07*T));
float f=fbm(p+W*2.4*q);f+=(y-.55)*.2;
vec3 c=mix(C0,C1,smoothstep(.16,.42,f));c=mix(c,C2,smoothstep(.38,.62,f));c=mix(c,C3,smoothstep(.56,.86,f)*B);
c+=(h(gl_FragCoord.xy)-.5)*G;gl_FragColor=vec4(c,1.);}`

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number]
const DIR: Record<string, [number, number]> = { Up: [0, -1], Right: [-1, 0], Down: [0, 1], Left: [1, 0] }

export default function Sky({ tones, still }: { tones?: string[]; still?: boolean }) {
  const el = useRef<HTMLCanvasElement>(null)
  // The frame loop reads the latest props without restarting.
  const live_ = useRef({ tones, still })
  live_.current = { tones, still }

  useEffect(() => {
    let raf = 0
    let colours: [number, number, number][] = []
    const target = () => {
      if (live_.current.tones) return live_.current.tones
      return skyDials.custom ? skyDials.colors : skyTones()
    }

    const c = el.current!
    const gl = c.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' })
    if (!gl) return
    const g = gl
    const shader = (type: number, src: string) => {
      const s = g.createShader(type)!
      g.shaderSource(s, src)
      g.compileShader(s)
      return s
    }
    const pr = g.createProgram()!
    g.attachShader(pr, shader(g.VERTEX_SHADER, VS))
    g.attachShader(pr, shader(g.FRAGMENT_SHADER, FS))
    g.bindAttribLocation(pr, 0, 'a')
    g.linkProgram(pr)
    g.useProgram(pr)
    g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer())
    g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW)
    g.enableVertexAttribArray(0)
    g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0)
    const u = (name: string) => g.getUniformLocation(pr, name)
    const U = { R: u('R'), T: u('T'), S: u('S'), W: u('W'), G: u('G'), B: u('B'), D: u('D'), C: [u('C0'), u('C1'), u('C2'), u('C3')] }
    colours = target().map(rgb)
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    let t = 40
    let last = 0
    const frame = (ms: number) => {
      raf = requestAnimationFrame(frame)
      if (document.hidden) return
      const dt = last ? Math.min((ms - last) / 1000, 0.05) : 0
      last = ms
      const box = c.getBoundingClientRect()
      const w = Math.max(2, Math.round(box.width / 2))
      const h = Math.max(2, Math.round(box.height / 2))
      if (c.width !== w || c.height !== h) {
        c.width = w
        c.height = h
        g.viewport(0, 0, w, h)
      }
      if (!reduced && !live_.current.still) t += dt * skyDials.speed
      const goal = target().map(rgb)
      colours = colours.map((v, i) => v.map((x, k) => x + (goal[i]![k]! - x) * Math.min(1, dt * 7)) as [number, number, number])
      g.uniform2f(U.R, w, h)
      g.uniform1f(U.T, t)
      g.uniform1f(U.S, skyDials.scale)
      g.uniform1f(U.W, skyDials.warp)
      g.uniform1f(U.G, skyDials.noise)
      g.uniform1f(U.B, skyDials.crest)
      const d = DIR[skyDials.direction] ?? DIR.Left!
      g.uniform2f(U.D, d[0] * skyDials.wind, d[1] * skyDials.wind)
      colours.forEach((v, i) => g.uniform3f(U.C[i]!, v[0], v[1], v[2]))
      g.drawArrays(g.TRIANGLES, 0, 3)
    }
    raf = requestAnimationFrame(frame)

    return () => {
      cancelAnimationFrame(raf)
      gl?.getExtension('WEBGL_lose_context')?.loseContext()
    }
  }, [])

  return <canvas ref={el} className="sky" aria-hidden="true" />
}
