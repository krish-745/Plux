/* The product's own sky (prototype/frontend/src/base/Sky.tsx), run behind every slide.
   Shader source is copied unchanged; only the driver is new: one WebGL canvas renders, each slide shows a copy.
   Eras use the product's palettes (palettes.ts): Then = Chalkboard, Now = Walnut and beige, Next = Darkroom: near-black,
   lit only by the product's ASCII toner in paper light, as if the future is still developing (Develop.tsx). No dawn.
   A slide near the end of its era carries the next era's sky in from the right edge (--pull 0..1).
   Live in the browser (only the slide on screen moves); one still frame per slide when printed. */
(function () {
  window.__plxStill = (s) => s.classList.contains('appx') || s.dataset.n === '30';   // the appendix and its divider never move
  const RAMP = ' .·:-=+*#%';
  const TILE_W = 24, TILE_H = 36;
  const PAL = {
    then: ['#08130f', '#143128', '#2e6b55', '#aad9bd'],
    now: ['#120e0a', '#2e241a', '#6a5540', '#e6d8c0'],
    next: ['#0b0a09', '#121110', '#2b2825', '#efe8da'],
    appx: ['#0d100f', '#0f1211', '#141917', '#4b5751']
  };
  const ERA_DIAL = { next: { crest: 0.5, TH: 0.5, scale: 0.4, warp: 0.6 }, appx: { crest: 0.35, TH: 0.62, scale: 0.5 } };
  const BASE_DIAL = { scale: 0.42, warp: 0.5, wind: 0.4, speed: 0.22, noise: 0.012, crest: 0.72, TH: 0.4 };
  function glyphAtlas() {
    const c = document.createElement('canvas'); c.width = TILE_W * RAMP.length; c.height = TILE_H;
    const g = c.getContext('2d'); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '640 26px Allo, ui-sans-serif, sans-serif';
    for (let i = 0; i < RAMP.length; i++) g.fillText(RAMP[i], i * TILE_W + TILE_W / 2, TILE_H / 2 + 1);
    return c;
  }
  const VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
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
  vec2 id=floor(gl_FragCoord.xy/CELL);vec2 uv=fract(gl_FragCoord.xy/CELL);
  float fc=field((id+.5)*CELL);
  vec2 cc=(id+.5)*CELL;
  float d=smoothstep(TH,.92,fc);
  float dx=(cc.x-P.x)/(110.+70.*E);
  float lift=smoothstep(0.,.4,E);
  float rise=exp(-cc.y/(R.y*(.12+.36*lift)));
  float wisp=.55+.45*n(vec2(cc.x*.018,cc.y*.012-RT*.9));
  float pd=length(cc-P);
  float col=MV>.5?lift*exp(-dx*dx)*rise*wisp:0.;
  d+=MV>.5?col:E*.6*exp(-pd/130.)*(.55+.45*sin(pd*.08-RT*6.));
  d*=smoothstep(150.,330.,cc.y);   /* calm ground band: no toner under the footer nav and bottom captions */
  d=clamp(d,0.,.999);
  float tw=h(id+floor(RT*2.5+h(id)*7.));
  float g=clamp(floor(d*N+(tw-.5)*1.4*step(.04,d)),0.,N-1.);
  float a=texture2D(A,vec2((g+uv.x)/N,1.-uv.y)).a;
  vec3 lit=tone(fc)*1.9+vec3(.06,.045,.03);
  lit=mix(lit,C3*1.5+vec3(.08,.06,.04),clamp(col*1.6,0.,1.));
  c=mix(c,c*(.92-.2*d),AS);
  c=mix(c,lit,a*AS*d*(.4+.6*d));
}
c+=(h(gl_FragCoord.xy)-.5)*G;gl_FragColor=vec4(c,1.);}`;
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);

  const W = 1920, H = 1080;
  const gc = document.createElement('canvas'); gc.width = W; gc.height = H;
  const g = gc.getContext('webgl', { antialias: false, alpha: false, preserveDrawingBuffer: true });
  if (!g) return;
  const sh = (t, s) => { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); return x; };
  const pr = g.createProgram(); g.attachShader(pr, sh(g.VERTEX_SHADER, VS)); g.attachShader(pr, sh(g.FRAGMENT_SHADER, FS));
  g.bindAttribLocation(pr, 0, 'a'); g.linkProgram(pr); g.useProgram(pr);
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
  g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0); g.viewport(0, 0, W, H);
  const u = (n) => g.getUniformLocation(pr, n);
  const tex = g.createTexture();
  const upload = () => {
    g.bindTexture(g.TEXTURE_2D, tex); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, glyphAtlas());
    [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER].forEach((p) => g.texParameteri(g.TEXTURE_2D, p, g.LINEAR));
    [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T].forEach((p) => g.texParameteri(g.TEXTURE_2D, p, g.CLAMP_TO_EDGE));
    g.uniform1i(u('A'), 0);
  };
  g.uniform1f(u('N'), RAMP.length); g.uniform2f(u('CELL'), 10, 15);

  /* data-sky on a slide (build/tone.py): its own four stops plus crest and threshold, so the ground drifts slide by slide */
  function render(era, t, rt, own) {
    const c = (own ? own.slice(0, 4) : PAL[era]).map(rgb); const DIAL = Object.assign({}, BASE_DIAL, ERA_DIAL[era] || {});
    if (own) { DIAL.crest = parseFloat(own[4]); DIAL.TH = parseFloat(own[5]); }
    g.uniform2f(u('R'), W, H); g.uniform1f(u('T'), t); g.uniform1f(u('S'), DIAL.scale); g.uniform1f(u('W'), DIAL.warp);
    g.uniform1f(u('G'), DIAL.noise); g.uniform1f(u('B'), DIAL.crest); g.uniform1f(u('AS'), 1); g.uniform1f(u('MV'), 1);
    g.uniform2f(u('P'), -9999, -9999); g.uniform1f(u('RT'), rt); g.uniform1f(u('E'), 0); g.uniform1f(u('TH'), DIAL.TH);
    g.uniform2f(u('D'), DIAL.wind, 0);
    ['C0', 'C1', 'C2', 'C3'].forEach((k, i) => g.uniform3f(u(k), ...c[i]));
    g.drawArrays(g.TRIANGLES, 0, 3);
  }
  const tmp = document.createElement('canvas'); tmp.width = W; tmp.height = H; const tg = tmp.getContext('2d');
  /* Paint one slide: its own era's sky, then the next era's sky leaking in from the right edge, thin at first. */
  function paint(s, t, rt) {
    const cv = s.querySelector(':scope > canvas.sky'); if (!cv) return;
    const x = cv.getContext('2d');
    const own = !s.classList.contains('appx') && s.dataset.sky ? s.dataset.sky.split(',') : null;
    render(s.classList.contains('appx') ? 'appx' : s.dataset.era, t, rt, own); x.globalAlpha = 1; x.drawImage(gc, 0, 0);   // appendix: the quiet desk
    const pull = parseFloat(s.style.getPropertyValue('--pull') || '0'), to = s.dataset.to;
    if (pull > 0 && to) {
      render(to, t, rt);
      tg.globalCompositeOperation = 'source-over'; tg.clearRect(0, 0, W, H); tg.drawImage(gc, 0, 0);
      tg.globalCompositeOperation = 'destination-in';
      const reach = W * (0.12 + 0.38 * pull);
      const gr = tg.createLinearGradient(W, 0, W - reach, 0);
      gr.addColorStop(0, `rgba(0,0,0,${0.55 + 0.45 * pull})`); gr.addColorStop(0.35, `rgba(0,0,0,${0.35 * pull})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
      tg.fillStyle = gr; tg.fillRect(0, 0, W, H);
      x.drawImage(tmp, 0, 0);
    }
  }
  const slidesEl = () => [...document.querySelectorAll('section.slide[data-era]')];
  function setup() {
    upload();
    const all = slidesEl();
    all.forEach((s, i) => {
      if (!s.querySelector(':scope > canvas.sky')) { const c = document.createElement('canvas'); c.className = 'sky'; c.width = W; c.height = H; s.prepend(c); }
      paint(s, 40 + i * 0.7, 0);   // a different moment of the same sky per slide, so no two stills repeat
    });
    if (matchMedia('print').matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    /* Live: only slides on screen move. */
    const on = new Set();
    const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting ? on.add(e.target) : on.delete(e.target)), { threshold: 0.2 });
    all.forEach((s) => io.observe(s));
    let t = 40, last = 0, acc = 0;
    window.__plxSky = (sl) => paint(sl, t, performance.now() / 1000);   // motion.js: paint the incoming slide at the cut, on the shared clock
    const frame = (ms) => {
      requestAnimationFrame(frame);
      const dt = last ? Math.min((ms - last) / 1000, 0.05) : 0; last = ms;
      if (document.documentElement.classList.contains('hold')) return;   // the cover waits, still
      t += dt * BASE_DIAL.speed; acc += dt;
      if (acc < 1 / 30) return; acc = 0;
      if (window.__plxSeam) return;   // a seam is moving the content: give it the frame budget
      const P = document.documentElement.classList.contains('present');   // presenting: one shared clock, so the ground never jumps at a cut
      on.forEach((s) => window.__plxStill(s) || paint(s, t + (P ? 0 : all.indexOf(s) * 0.7), ms / 1000));
    };
    requestAnimationFrame(frame);
  }
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(setup);
})();
