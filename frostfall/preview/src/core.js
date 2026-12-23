"use strict";
const $ = (s) => document.querySelector(s);
const cv = $('#c');
const gl = cv.getContext('webgl2', { antialias: false, preserveDrawingBuffer: false });
if (!gl) $('#err').textContent = 'เบราว์เซอร์นี้ไม่รองรับ WebGL2';
const V = {
  add: (a, b) => [a[0]+b[0], a[1]+b[1], a[2]+b[2]], sub: (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]],
  mul: (a, s) => [a[0]*s, a[1]*s, a[2]*s], dot: (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2],
  cross: (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]],
  len: (a) => Math.hypot(a[0], a[1], a[2]), norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0]/l, a[1]/l, a[2]/l]; },
  mix: (a, b, t) => [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t],
};
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const hash = (a, b = 0) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

function persp(fov, asp, n, f) { const t = 1 / Math.tan(fov / 2); return [t/asp,0,0,0, 0,t,0,0, 0,0,(f+n)/(n-f),-1, 0,0,2*f*n/(n-f),0]; }
function lookAt(e, c) {
  const z = V.norm(V.sub(e, c)), x = V.norm(V.cross([0,1,0], z)), y = V.cross(z, x);
  return { m: [x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0, -V.dot(x,e),-V.dot(y,e),-V.dot(z,e),1], right: x, up: y, fwd: V.mul(z, -1), eye: e };
}
function mmul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3]; return o; }
// basis columns + translation
const model = (x, y, z, p) => [x[0],x[1],x[2],0, y[0],y[1],y[2],0, z[0],z[1],z[2],0, p[0],p[1],p[2],1];

function program(vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type); gl.shaderSource(s, '#version 300 es\nprecision highp float;\n' + src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const cache = {};
  return { p, u: (n) => (n in cache ? cache[n] : (cache[n] = gl.getUniformLocation(p, n))),
    use() { gl.useProgram(p); return this; },
    set(o) { for (const [k, v] of Object.entries(o)) { const l = this.u(k); if (l === null) continue;
      if (typeof v === 'number') gl.uniform1f(l, v); else if (v.length === 16) gl.uniformMatrix4fv(l, false, v);
      else gl['uniform' + v.length + 'fv'](l, v); } return this; } };
}
function vao(arrays) {
  const a = gl.createVertexArray(); gl.bindVertexArray(a);
  arrays.forEach(([data, size], i) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, size, gl.FLOAT, false, 0, 0); });
  gl.bindVertexArray(null);
  return { a, n: arrays[0][0].length / arrays[0][1] };
}
// flat-shaded mesh from the delivered OBJ text (Z up, centimetres) -> Y up, metres
function objMesh(text) {
  const v = [], pos = [], nor = [], uv = [];
  for (const line of text.split('\n')) {
    const t = line.trim().split(/\s+/);
    if (t[0] === 'v') v.push([+t[1] / 100, +t[3] / 100, -t[2] / 100]);
    else if (t[0] === 'f') { const f = t.slice(1).map((s) => v[parseInt(s, 10) - 1]);
      for (let i = 1; i < f.length - 1; i++) { const n = V.norm(V.cross(V.sub(f[i], f[0]), V.sub(f[i+1], f[0])));
        for (const p of [f[0], f[i], f[i+1]]) { pos.push(...p); nor.push(...n); uv.push(p[0], p[1]); } } }
  }
  return vao([[pos, 3], [nor, 3], [uv, 2]]);
}
function shape(kind, seg = 20, ring = 14) {
  const pos = [], nor = [], uv = [];
  const pt = (u, v) => {
    if (kind === 'sphere') { const a = u * Math.PI * 2, b = v * Math.PI; const n = [Math.sin(b)*Math.sin(a), Math.cos(b), Math.sin(b)*Math.cos(a)]; return [n, n]; }
    if (kind === 'cyl') { const a = u * Math.PI * 2; const n = [Math.sin(a), 0, Math.cos(a)]; return [[n[0], v - .5, n[2]], n]; }
    if (kind === 'blade') { const a = u * Math.PI * 2, w = .34 * (v > .82 ? (1 - v) / .18 : 1); const p = [Math.sin(a) * w, 1.1 - v * 2.2, Math.cos(a) * .06];
      return [p, V.norm([Math.sin(a) * .2, 0, Math.cos(a)])]; }
    return [[u * 2 - 1, 1 - v * 2, 0], [0, 0, 1]];
  };
  for (let j = 0; j < ring; j++) for (let i = 0; i < seg; i++) for (const [a, b] of [[0,0],[0,1],[1,1],[0,0],[1,1],[1,0]]) {
    const u = (i + a) / seg, v = (j + b) / ring, [p, n] = pt(u, v); pos.push(...p); nor.push(...n);
    uv.push(kind === 'blade' ? .5 + p[0] : u, kind === 'blade' ? v : v);
  }
  return vao([[pos, 3], [nor, 3], [uv, 2]]);
}
const TEX = {};
async function loadTextures() {
  for (const [name, url] of Object.entries(DATA.textures)) {
    const blob = new Blob([Uint8Array.from(atob(url.split(',')[1]), (c) => c.charCodeAt(0))], { type: 'image/png' });
    const img = await createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    // albedo maps are sRGB (same as the Unreal import settings), data maps stay linear
    gl.texImage2D(gl.TEXTURE_2D, 0, /Terrain/.test(name) ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    TEX[name] = t;
  }
}
// camera orbit, shared by both tabs
const cam = { yaw: .55, pitch: .28, dist: 5.2, target: [.85, 1.05, 0] };
(() => {
  const pts = new Map(); let pinch = 0;
  cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); });
  cv.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId)) return;
    const old = pts.get(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 1) { cam.yaw -= (e.clientX - old[0]) * .01; cam.pitch = clamp(cam.pitch + (e.clientY - old[1]) * .008, -.05, 1.4); }
    else { const [a, b] = [...pts.values()]; const d = Math.hypot(a[0]-b[0], a[1]-b[1]); if (pinch) cam.dist = clamp(cam.dist * pinch / d, 2, 12); pinch = d; }
  });
  const up = (e) => { pts.delete(e.pointerId); pinch = 0; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', (e) => { e.preventDefault(); cam.dist = clamp(cam.dist * (1 + e.deltaY * .001), 2, 12); }, { passive: false });
})();
