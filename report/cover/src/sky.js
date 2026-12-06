/* The Plux sky, ported from frontend/src/base/Sky.tsx (v2-final-demo): four tones over warped clouds,
   with the ASCII glow set in Allo. Same shader; this file only mounts it on a canvas for the cover. */
(function () {
  var RAMP = ' .·:-=+*#%';
  var TW = 24, TH_ = 36;
  function atlas(family) {
    var c = document.createElement('canvas');
    c.width = TW * RAMP.length; c.height = TH_;
    var g = c.getContext('2d');
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '26px ' + family + ', ui-sans-serif, sans-serif';
    for (var i = 0; i < RAMP.length; i++) g.fillText(RAMP[i], i * TW + TW / 2, TH_ / 2 + 1);
    return c;
  }
  var VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
  var FS = 'precision highp float;\n' +
    'uniform vec2 R;uniform float T,S,W,G,B;uniform vec2 D;uniform vec3 C0,C1,C2,C3;\n' +
    'uniform float AS;uniform float MV;uniform sampler2D A;uniform float N;uniform vec2 CELL;uniform vec2 P;uniform float E;uniform float TH;uniform float RT;uniform float LOW;\n' +
    'float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}\n' +
    'float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}\n' +
    'float fbm(vec2 p){float a=.52,s=0.;mat2 m=mat2(.8,.6,-.6,.8);for(int i=0;i<4;i++){s+=a*n(p);p=m*p*1.92+11.;a*=.47;}return s*1.08;}\n' +
    'float field(vec2 fc){vec2 uv=fc/R.y;float y=fc.y/R.y;\n' +
    'vec2 p=uv*mix(.9,4.2,S)+D*T;\n' +
    'vec2 q=vec2(fbm(p+.09*T),fbm(p+vec2(5.2,1.3)-.07*T));\n' +
    'float f=fbm(p+W*2.4*q);return f+(y-.55)*.2-LOW*(y-.25);}\n' +
    'vec3 tone(float f){vec3 c=mix(C0,C1,smoothstep(.16,.42,f));c=mix(c,C2,smoothstep(.38,.62,f));return mix(c,C3,smoothstep(.56,.86,f)*B);}\n' +
    'void main(){\n' +
    'float f=field(gl_FragCoord.xy);vec3 c=tone(f);\n' +
    'if(AS>0.){\n' +
    '  vec2 id=floor(gl_FragCoord.xy/CELL);vec2 uv=fract(gl_FragCoord.xy/CELL);\n' +
    '  float fc=field((id+.5)*CELL);\n' +
    '  vec2 cc=(id+.5)*CELL;\n' +
    '  float d=smoothstep(TH,.92,fc);\n' +
    '  float dx=(cc.x-P.x)/(110.+70.*E);\n' +
    '  float lift=smoothstep(0.,.4,E);\n' +
    '  float rise=exp(-cc.y/(R.y*(.12+.36*lift)));\n' +
    '  float wisp=.55+.45*n(vec2(cc.x*.018,cc.y*.012-RT*.9));\n' +
    '  float col=MV>.5?lift*exp(-dx*dx)*rise*wisp:0.;\n' +
    '  d+=col;\n' +
    '  d=clamp(d,0.,.999);\n' +
    '  float tw=h(id+floor(RT*2.5+h(id)*7.));\n' +
    '  float g=clamp(floor(d*N+(tw-.5)*1.4*step(.04,d)),0.,N-1.);\n' +
    '  float a=texture2D(A,vec2((g+uv.x)/N,1.-uv.y)).a;\n' +
    '  vec3 lit=tone(fc)*1.9+vec3(.06,.045,.03);\n' +
    '  lit=mix(lit,C3*1.5+vec3(.08,.06,.04),clamp(col*1.6,0.,1.));\n' +
    '  c=mix(c,c*(.92-.2*d),AS);\n' +
    '  c=mix(c,lit,a*AS*d*(.4+.6*d));\n' +
    '}\n' +
    'c+=(h(gl_FragCoord.xy)-.5)*G;gl_FragColor=vec4(c,1.);}';

  function rgb(hex) { return [1, 3, 5].map(function (i) { return parseInt(hex.slice(i, i + 2), 16) / 255; }); }

  /* opts: tones (4 hex), scale, warp, wind, crest, th (type threshold), cell (css px), low (push clouds down), t0, font */
  window.mountSky = function (canvas, opts) {
    var o = Object.assign({ tones: ['#0a1020', '#14305f', '#2f66b8', '#a9cdf7'], scale: 0.42, warp: 0.5, wind: 0.4,
      speed: 0.22, crest: 0.72, noise: 0.012, th: 0.34, cell: 5, low: 0, t0: 40, font: 'AlloLabel' }, opts || {});
    var g = canvas.getContext('webgl', { antialias: false, alpha: false, preserveDrawingBuffer: true });
    if (!g) { canvas.classList.add('nogl'); return; }
    function sh(type, src) { var s = g.createShader(type); g.shaderSource(s, src); g.compileShader(s); return s; }
    var pr = g.createProgram();
    g.attachShader(pr, sh(g.VERTEX_SHADER, VS)); g.attachShader(pr, sh(g.FRAGMENT_SHADER, FS));
    g.bindAttribLocation(pr, 0, 'a'); g.linkProgram(pr); g.useProgram(pr);
    g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer());
    g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
    g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
    var U = {}; ['R', 'T', 'S', 'W', 'G', 'B', 'D', 'C0', 'C1', 'C2', 'C3', 'AS', 'MV', 'A', 'N', 'CELL', 'P', 'E', 'TH', 'RT', 'LOW']
      .forEach(function (k) { U[k] = g.getUniformLocation(pr, k); });
    var tex = g.createTexture();
    function upload() {
      g.bindTexture(g.TEXTURE_2D, tex);
      g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, atlas(o.font));
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR);
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
      g.uniform1i(U.A, 0); draw(last || 0);
    }
    var cols = o.tones.map(rgb), t = o.t0, last = 0, ptr = { x: -9999, y: -9999, e: 0, gx: -9999 };
    var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    function size() {
      var b = canvas.getBoundingClientRect(), k = Math.min(2, window.devicePixelRatio || 1);
      var w = Math.max(2, Math.round(b.width * k)), h = Math.max(2, Math.round(b.height * k));
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; g.viewport(0, 0, w, h); }
      return k;
    }
    function draw(ms) {
      var k = size(), w = canvas.width, h = canvas.height;
      g.uniform2f(U.R, w, h); g.uniform1f(U.T, t); g.uniform1f(U.S, o.scale); g.uniform1f(U.W, o.warp);
      g.uniform1f(U.G, o.noise); g.uniform1f(U.B, o.crest); g.uniform1f(U.AS, 1); g.uniform1f(U.MV, 1);
      g.uniform1f(U.N, RAMP.length);
      /* Cell size follows the page, so the glyphs keep their size relative to the cover at any scale. */
      var cw = Math.max(4, canvas.getBoundingClientRect().width / 105) * k * (o.cell / 5);
      g.uniform2f(U.CELL, cw, cw * 1.5);
      g.uniform2f(U.P, ptr.gx, ptr.y); g.uniform1f(U.E, ptr.e); g.uniform1f(U.RT, reduced ? 0 : ms / 1000);
      g.uniform1f(U.TH, o.th); g.uniform1f(U.LOW, o.low);
      g.uniform2f(U.D, -o.wind, 0);
      for (var i = 0; i < 4; i++) g.uniform3fv(U['C' + i], cols[i]);
      g.drawArrays(g.TRIANGLES, 0, 3);
    }
    function frame(ms) {
      requestAnimationFrame(frame);
      if (document.hidden || canvas.closest('[hidden]')) return;
      var dt = last ? Math.min((ms - last) / 1000, 0.05) : 0; last = ms;
      if (!reduced) t += dt * o.speed;
      ptr.e *= Math.pow(0.35, dt);
      ptr.gx = ptr.gx < -999 ? ptr.x : ptr.gx + (ptr.x - ptr.gx) * Math.min(1, dt * 6);
      draw(ms);
    }
    if (!reduced) canvas.parentElement.addEventListener('pointermove', function (e) {
      var b = canvas.getBoundingClientRect(), k = canvas.width / b.width;
      var nx = (e.clientX - b.left) * k, ny = (b.height - (e.clientY - b.top)) * k;
      ptr.e = Math.min(1, ptr.e + Math.min(60, Math.hypot(nx - ptr.x, ny - ptr.y)) / 420); ptr.x = nx; ptr.y = ny;
    }, { passive: true });
    upload();
    if (document.fonts) document.fonts.ready.then(upload);
    requestAnimationFrame(frame);
  };
})();
