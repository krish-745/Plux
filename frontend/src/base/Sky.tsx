/** An animated sky: four tones over warped clouds. Our own shader, tuned for a dark app. */
import { useEffect, useRef } from 'react'
import { skyDials } from './skyDials'
import { skyTones } from './theme'
import { look } from './look'
import { useMvp } from '@/mvp/edition'
import { livePaint } from './glass/dom-snapshot'

/** Light to dense, set in Allo: the ramp the ASCII glow picks from (look 'ascii'). */
const RAMP = ' .·:-=+*#%'
const TILE_W = 24
const TILE_H = 36
function glyphAtlas() {
  const c = document.createElement('canvas')
  c.width = TILE_W * RAMP.length
  c.height = TILE_H
  const g = c.getContext('2d')!
  g.fillStyle = '#fff'
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  g.font = '640 26px Allo, ui-sans-serif, sans-serif'
  for (let i = 0; i < RAMP.length; i++) g.fillText(RAMP[i]!, i * TILE_W + TILE_W / 2, TILE_H / 2 + 1)
  return c
}

const VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}'
const FS = `precision highp float;
uniform vec2 R;uniform float T,S,W,G,B;uniform vec2 D;uniform vec3 C0,C1,C2,C3;
uniform float AS;uniform float MV;uniform sampler2D A;uniform float N;uniform vec2 CELL;uniform vec2 P;uniform float E;uniform float TH;uniform float RT;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.52,s=0.;mat2 m=mat2(.8,.6,-.6,.8);for(int i=0;i<4;i++){s+=a*n(p);p=m*p*1.92+11.;a*=.47;}return s*1.08;}
float field(vec2 fc){vec2 uv=fc/R.y;float y=fc.y/R.y;
vec2 p=uv*mix(.9,4.2,S)+D*T;
vec2 q=vec2(fbm(p+.09*T),fbm(p+vec2(5.2,1.3)-.07*T));
float f=fbm(p+W*2.4*q);return f+(y-.55)*.2;}
vec3 tone(float f){vec3 c=mix(C0,C1,smoothstep(.16,.42,f));c=mix(c,C2,smoothstep(.38,.62,f));return mix(c,C3,smoothstep(.56,.86,f)*B);}
void main(){
float f=field(gl_FragCoord.xy);vec3 c=tone(f);
if(AS>0.){
  /* The glow, set in type: the same sky read once per cell, its brightness picking an Allo glyph, lit in the sky's own colour.
     The smooth sky stays underneath, dimmed, so the glow still glows and the type carries its bright parts. */
  vec2 id=floor(gl_FragCoord.xy/CELL);vec2 uv=fract(gl_FragCoord.xy/CELL);
  float fc=field((id+.5)*CELL);
  vec2 cc=(id+.5)*CELL;
  float d=smoothstep(TH,.92,fc);
  /* The pointer raises a soft column of type from the bottom edge, under where the hand is: widest and brightest at
     the floor, thinning as it rises, taller the more the hand moves. Wisps of noise drift up through it, so it reads
     as the glow lifting, not a shape. Only the hand's x matters; nothing rings out from it. */
  float dx=(cc.x-P.x)/(110.+70.*E);
  float lift=smoothstep(0.,.4,E);
  float rise=exp(-cc.y/(R.y*(.12+.36*lift)));
  float wisp=.55+.45*n(vec2(cc.x*.018,cc.y*.012-RT*.9));
  float pd=length(cc-P);
  /* The frozen prototype (/) keeps its ring around the hand; /mvp has the column. */
  float col=MV>.5?lift*exp(-dx*dx)*rise*wisp:0.;
  d+=MV>.5?col:E*.6*exp(-pd/130.)*(.55+.45*sin(pd*.08-RT*6.));
  d=clamp(d,0.,.999);
  /* Twinkle: now and then a cell steps one glyph up or down the ramp, so the glow reads as live type, not a texture. */
  float tw=h(id+floor(RT*2.5+h(id)*7.));
  float g=clamp(floor(d*N+(tw-.5)*1.4*step(.04,d)),0.,N-1.);
  float a=texture2D(A,vec2((g+uv.x)/N,1.-uv.y)).a;
  vec3 lit=tone(fc)*1.9+vec3(.06,.045,.03);
  /* The column is lit in the sky's crest, warm, so it glows even over the dark floor of the sky. */
  lit=mix(lit,C3*1.5+vec3(.08,.06,.04),clamp(col*1.6,0.,1.));
  c=mix(c,c*(.92-.2*d),AS);
  c=mix(c,lit,a*AS*d*(.4+.6*d));
}
c+=(h(gl_FragCoord.xy)-.5)*G;gl_FragColor=vec4(c,1.);}`

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number]
const DIR: Record<string, [number, number]> = { Up: [0, -1], Right: [-1, 0], Down: [0, 1], Left: [1, 0] }

/* The clouds' clock, shared by every sky this page load draws. Each place mounts its own sky (placeNav.ts swaps routes
   in place), and one starting from the same moment snapped the clouds back to the same picture on every move, which
   read as a new page loading. Carried on, the sky under the bar simply keeps drifting. */
let skyClock = 40

export default function Sky({ tones, still }: { tones?: string[]; still?: boolean }) {
  const el = useRef<HTMLCanvasElement>(null)
  // The frame loop reads the latest props without restarting.
  const mvp = useMvp()
  const live_ = useRef({ tones, still, mvp })
  live_.current = { tones, still, mvp }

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
    const U = { R: u('R'), T: u('T'), S: u('S'), W: u('W'), G: u('G'), B: u('B'), D: u('D'), C: [u('C0'), u('C1'), u('C2'), u('C3')], AS: u('AS'), MV: u('MV'), A: u('A'), N: u('N'), CELL: u('CELL'), P: u('P'), E: u('E'), TH: u('TH'), RT: u('RT') }
    /* The pointer, in canvas pixels (bottom-left origin), and how much it moved lately. */
    const ptr = { x: -9999, y: -9999, e: 0, gx: -9999 }
    const onMove = (e: PointerEvent) => {
      const b = c.getBoundingClientRect()
      const nx = e.clientX - b.left
      const ny = b.height - (e.clientY - b.top)
      ptr.e = Math.min(1, ptr.e + Math.min(60, Math.hypot(nx - ptr.x, ny - ptr.y)) / (live_.current.mvp ? 420 : 260))
      ptr.x = nx
      ptr.y = ny
    }
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) addEventListener('pointermove', onMove, { passive: true })
    const tex = g.createTexture()
    const upload = () => {
      g.bindTexture(g.TEXTURE_2D, tex)
      g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, glyphAtlas())
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR)
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR)
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE)
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE)
      g.uniform1i(U.A, 0)
      c.dataset.drawn = ''
    }
    upload()
    document.fonts?.ready.then(upload)
    g.uniform1f(U.N, RAMP.length)
    g.uniform2f(U.CELL, 10, 15)
    colours = target().map(rgb)
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    let t = skyClock
    let last = 0
    let lastMs = 0
    let size = c.getBoundingClientRect()
    const sized = new ResizeObserver(() => (size = c.getBoundingClientRect()))
    sized.observe(c)
    const frame = (ms: number) => {
      raf = requestAnimationFrame(frame)
      /* hidden tab, or a full-screen entrance over the page (Entering): nothing of the sky is seen, so it holds still,
         which also leaves the entrance's scrim blur a still picture to blur */
      if (document.hidden || document.documentElement.hasAttribute('data-entering')) return
      lastMs = ms
      draw(ms, false)
    }
    /* `force`: a picture of the page is being taken (the ripple's), and the buffer is empty between frames */
    const draw = (ms: number, force: boolean) => {
      const dt = last ? Math.min((ms - last) / 1000, 0.05) : 0
      last = ms
      /* the size comes from a ResizeObserver: reading the rect every frame forced a layout on every place */
      const box = size
      /* Hidden (the desk look) or settled under reduced motion: nothing changes on screen, so skip the draw. */
      if (box.width === 0 || box.height === 0) return
      /* Half resolution is enough for a soft sky; the ASCII glow needs whole pixels so its glyphs stay crisp. */
      const ascii = look.look === 'ascii'
      const k = ascii ? 1 : 0.5
      const w = Math.max(2, Math.round(box.width * k))
      const h = Math.max(2, Math.round(box.height * k))
      if (c.width !== w || c.height !== h) {
        c.width = w
        c.height = h
        g.viewport(0, 0, w, h)
      }
      if (!reduced && !live_.current.still) skyClock = t += dt * skyDials.speed
      const goal = target().map(rgb)
      const moving = (!reduced && !live_.current.still) || ptr.e > 0.01
      const off = colours.some((v, i) => v.some((x, k) => Math.abs(goal[i]![k]! - x) > 0.002))
      if (!force && !moving && !off && c.dataset.drawn === `${w}x${h}${ascii}`) return
      const drawn = `${w}x${h}${ascii}`
      if (c.dataset.drawn !== drawn) c.dataset.drawn = drawn
      colours = colours.map((v, i) => v.map((x, k) => x + (goal[i]![k]! - x) * Math.min(1, dt * 7)) as [number, number, number])
      g.uniform2f(U.R, w, h)
      g.uniform1f(U.T, t)
      g.uniform1f(U.S, skyDials.scale)
      g.uniform1f(U.W, skyDials.warp)
      g.uniform1f(U.G, skyDials.noise)
      g.uniform1f(U.B, skyDials.crest)
      g.uniform1f(U.AS, ascii ? 1 : 0)
      g.uniform1f(U.MV, live_.current.mvp ? 1 : 0)
      ptr.e *= Math.pow(live_.current.mvp ? 0.35 : 0.2, dt)
      ptr.gx = ptr.gx < -999 ? ptr.x : ptr.gx + (ptr.x - ptr.gx) * Math.min(1, dt * 6)
      g.uniform2f(U.P, live_.current.mvp ? ptr.gx : ptr.x, ptr.y)
      g.uniform1f(U.RT, reduced ? 0 : ms / 1000)
      g.uniform1f(U.E, ptr.e)
      /* Today stays calm (the type only in the brightest clouds); elsewhere the glow carries more type. */
      g.uniform1f(U.TH, document.documentElement.dataset.screen === 'today' ? 0.46 : 0.34)
      const d = DIR[skyDials.direction] ?? DIR.Left!
      g.uniform2f(U.D, d[0] * skyDials.wind, d[1] * skyDials.wind)
      colours.forEach((v, i) => g.uniform3f(U.C[i]!, v[0], v[1], v[2]))
      g.drawArrays(g.TRIANGLES, 0, 3)
    }
    raf = requestAnimationFrame(frame)
    livePaint.set(c, () => draw(lastMs, true))

    return () => {
      cancelAnimationFrame(raf)
      livePaint.delete(c)
      sized.disconnect()
      removeEventListener('pointermove', onMove)
      /* No loseContext(): a hot reload re-runs this effect on the same canvas and would get a dead context back. */
      /* Changing place swaps routes without a reload (placeNav.ts), so a sky that left the page frees its context, or
         a few dozen place changes would run out. A hot reload keeps the canvas in the page and is left alone. */
      setTimeout(() => {
        if (!c.isConnected) g.getExtension('WEBGL_lose_context')?.loseContext()
      }, 0)
    }
  }, [])

  return <canvas ref={el} className="sky" aria-hidden="true" />
}
