"use strict";
const $ = (s) => document.querySelector(s);
const cv = $('#c');
const gl = cv.getContext('webgl2', { antialias: true });
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
const norm = (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); };
/* six validation lights: sun dir/colour, sky, ground bounce, two local lights, wetness */
const LIGHTS = {
  'กลางวัน':   { sd: [.45,.75,.5],  sc: [2.6,2.45,2.2], sky: [.42,.52,.68], gnd: [.16,.13,.1],  p1: [0,0,0], p2: [0,0,0], wet: 0, bg: [.16,.19,.24] },
  'กลางคืน':   { sd: [-.4,.6,.55],  sc: [.45,.6,.95],   sky: [.045,.065,.12], gnd: [.012,.012,.018], p1: [0,0,0], p2: [0,0,0], wet: 0, bg: [.008,.012,.026] },
  'พระอาทิตย์ตก': { sd: [-.8,.2,.45], sc: [3.0,1.25,.48], sky: [.3,.17,.2], gnd: [.09,.04,.03], p1: [0,0,0], p2: [0,0,0], wet: 0, bg: [.12,.055,.05] },
  'ในอาคาร':   { sd: [.2,.9,.3],    sc: [.25,.2,.16],   sky: [.09,.07,.055], gnd: [.045,.03,.02], p1: [2.6,1.3,.55], p2: [.5,.3,.16], wet: 0, bg: [.028,.02,.015] },
  'ฝนตก':      { sd: [.15,1,.4],    sc: [.8,.86,.95],   sky: [.3,.34,.4],   gnd: [.08,.085,.09], p1: [0,0,0], p2: [0,0,0], wet: 1, bg: [.11,.125,.145] },
  'แสงเวทมนตร์': { sd: [0,.5,.8],     sc: [.12,.12,.16],  sky: [.035,.03,.06], gnd: [.012,.01,.018], p1: [.25,2.2,2.0], p2: [2.0,.4,1.6], wet: 0, bg: [.012,.008,.022] },
};
const DEFAULT_STATE = { LivingRune: 1, AncientRelic: .25, CelestialMetal: .85, DragonScale: .6, Soulbound: .8, FrozenCrystal: .5, MoltenCore: .55, SpectralArmor: .2,
  CursedMetal: .5, DivineEngraving: .62, AstralFabric: .9, RealityFracture: .62, AncientRestoration: .6, ThinFilm: .4, SilkAniso: 0, GoldThread: .3,
  HeatForged: .65, DimensionalPortal: 1, VoidSurface: .55, ImpactDamage: 1 };
const S = { i: 0, cmp: true, low: false, light: 'พระอาทิตย์ตก', speed: 1, paused: false, t: 0, yaw: .45, pitch: .12, zoom: 1, power: .6, state: .6,
  layers: [1,1,1,1], auto: false, hits: [[.55,.45,.62,1], [-.62,.4,.45,.8], [0,0,0,0], [0,0,0,0]], hitN: 2 };
const sd = () => DATA.shaders[S.i];
const short = () => sd().name.replace('FFS_', '');

function toGLSL(src) {
  return src.replace(/(\w+)\.Sample\(\s*\w+Sampler\s*,/g, 'texture($1,').replace(/\bfloat([234])\b/g, 'vec$1')
    .replace(/\blerp\(/g, 'mix(').replace(/\bfrac\(/g, 'fract(').replace(/\batan2\(/g, 'atan(');
}
const VS = `layout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform mat4 VP; uniform vec3 OFF; out vec3 wp, wn;
void main(){ wp = p; wn = n; gl_Position = VP*vec4(p + OFF,1.); }`;
const LIGHTING = `
uniform vec3 EYE, SD, SC, SKY, GND, P1, P2; uniform float WET, Time;
vec3 envMap(vec3 r, float rough){
  vec3 c = mix(GND, SKY, smoothstep(-.35-rough, .35+rough, r.y));
  float w = mix(.985, .35, rough);                                  // soft boxes give metal something to reflect
  c += SC*.55*pow(max(dot(r, normalize(SD)),0.), mix(90.,3.,rough));
  c += (SKY*1.6 + SC*.12)*smoothstep(w-.25, w, dot(r, normalize(vec3(-.75,.25,.6))))*(1.-rough*.7);
  c += (SKY + P1*.35 + P2*.2)*smoothstep(w-.2, w, dot(r, normalize(vec3(.8,.05,-.6))));
  return c;
}
vec3 direct(vec3 N, vec3 v, vec3 l, vec3 lc, vec3 base, float rough, float metal, vec3 F0){
  float nl = max(dot(N,l),0.); if (nl <= 0.) return vec3(0.);
  vec3 H = normalize(l+v); float nh = max(dot(N,H),0.), nv = max(dot(N,v),1e-3), vh = max(dot(v,H),0.);
  float a = max(rough*rough, .003), a2 = a*a, d = nh*nh*(a2-1.)+1., D = a2/(3.14159*d*d), k = a*.5;
  float G = nl/(nl*(1.-k)+k) * nv/(nv*(1.-k)+k); vec3 F = F0 + (1.-F0)*pow(1.-vh,5.);
  return (base*(1.-metal)*.9 + D*F*G/(4.*nv*nl+1e-3)) * lc * nl;
}
vec3 shade(vec3 wp, vec3 N, vec3 base, float metal, float rough, float coat, vec3 sheen, vec3 emissive){
  vec3 v = normalize(EYE - wp); float nv = max(dot(N,v),1e-3);
  float wet = WET*.8; base *= mix(1., .7, wet*(1.-metal)); rough = mix(rough, rough*.35, wet); coat = coat < 0. ? coat : max(coat, wet);
  float kill = 1. + min(coat, 0.);
  vec3 F0 = mix(vec3(.04), base, metal) * kill;
  vec3 col = direct(N,v,normalize(SD),SC,base,rough,metal,F0);
  vec3 a = vec3(2.2*cos(Time*.7), 1.1, 2.2*sin(Time*.7)) , b = vec3(-1.9, -.3, 1.4);
  vec3 da = a - wp, db = b - wp;
  col += direct(N,v,normalize(da),P1*4./(1.+dot(da,da)),base,rough,metal,F0);
  col += direct(N,v,normalize(db),P2*4./(1.+dot(db,db)),base,rough,metal,F0);
  vec3 Fr = F0 + (max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);
  col += base*(1.-metal)*mix(GND,SKY,N.y*.5+.5)*.85 + envMap(reflect(-v,N), rough)*Fr*kill*(1.-rough*.55);
  if (coat > 0.) col += coat*(envMap(reflect(-v,N), .06)*(.04+.96*pow(1.-nv,5.)) + direct(N,v,normalize(SD),SC,vec3(0.),.08,0.,vec3(.04)));
  col += sheen*(SC*(max(dot(N,normalize(SD)),0.)*.6+.15) + SKY + P1*.2 + P2*.2);
  col += emissive;
  col = col*(2.51*col+.03)/(col*(2.43*col+.59)+.14);
  return pow(clamp(col,0.,1.), vec3(1./2.2));
}
vec3 bumpNormal(vec3 wp, vec3 n, float h){
  vec3 dx = dFdx(wp), dy = dFdy(wp), r1 = cross(dy,n), r2 = cross(n,dx); float det = dot(dx,r1);
  vec3 g = sign(det)*(dFdx(h)*r1 + dFdy(h)*r2);
  return normalize(abs(det)*n - g);
}`;
const ORD_FS = `in vec3 wp, wn; out vec4 o; uniform vec3 BASE; uniform float METAL, ROUGH; ${LIGHTING}
float g(vec3 p){ return fract(sin(dot(floor(p), vec3(12.9,78.2,37.7)))*43758.5); }
void main(){ vec3 n = normalize(wn); if (!gl_FrontFacing) n = -n; float h = g(wp*60.)*.0006;
  o = vec4(shade(wp, bumpNormal(wp,n,h), BASE*(.92+.16*g(wp*25.)), METAL, ROUGH, 0., vec3(0.), vec3(0.)), 1.); }`;
const cache = new Map();
function compile(vs, fs) {
  const p = gl.createProgram();
  for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(t); gl.shaderSource(s, '#version 300 es\nprecision highp float;\nprecision highp int;\n' + src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}; return { p, u: (n) => (n in u ? u[n] : (u[n] = gl.getUniformLocation(p, n))) };
}
function program(i, low) {
  const key = i + ':' + low; if (cache.has(key)) return cache.get(key);
  const s = DATA.shaders[i];
  const fs = `#define FF_LOW ${low ? 1 : 0}
#define saturate(x) clamp(x, 0.0, 1.0)
in vec3 wp, wn; out vec4 o; uniform sampler2D Motif; uniform float Power, State; uniform vec4 Layers, Hit0, Hit1, Hit2, Hit3; ${LIGHTING}
${toGLSL(DATA.motif_defs + DATA.common)}
void main(){
  vec3 P = wp, N = normalize(wn), V = normalize(EYE - wp); if (!gl_FrontFacing) N = -N;
  vec2 UV = P.xy;
  vec3 Base = vec3(.5), Emissive = vec3(0.), Sheen = vec3(0.); float Metallic = 0., Roughness = .5, Height = 0., Opacity = 1., Coat = 0.;
${toGLSL(s.body)}
  if (Opacity < .01) discard;
  vec3 n2 = bumpNormal(wp, N, Height);
  o = vec4(shade(wp, n2, Base, saturate(Metallic), clamp(Roughness,.03,1.), Coat, Sheen, Emissive), Opacity);
}`;
  const prog = compile(VS, fs); cache.set(key, prog); return prog;
}
const MESH = {};
function loadMesh(name, text) {
  const v = [], n = [], pos = [], nor = [];
  for (const line of text.split('\n')) {
    const t = line.split(' ');
    if (t[0] === 'v') v.push([+t[1], +t[2], +t[3]]); else if (t[0] === 'vn') n.push([+t[1], +t[2], +t[3]]);
    else if (t[0] === 'f') for (let k = 1; k < 4; k++) { const [a, , c] = t[k].split('/'); pos.push(...v[a - 1]); nor.push(...n[c - 1]); }
  }
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  [pos, nor].forEach((d, i) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.STATIC_DRAW); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 0, 0); });
  MESH[name] = { vao, n: pos.length / 3, pos };
}
let ord, motifTex;
function camera(aspect) {
  const d = 4.6 * S.zoom * Math.max(1, .8 / aspect);
  const eye = [d*Math.sin(S.yaw)*Math.cos(S.pitch), d*Math.sin(S.pitch), d*Math.cos(S.yaw)*Math.cos(S.pitch)];
  const z = norm(eye), x = norm(cross([0,1,0], z)), y = cross(z, x), f = 1/Math.tan(.6/2), n = .1, far = 60;
  const view = [x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0, -dot(x,eye),-dot(y,eye),-dot(z,eye),1];
  const pr = [f/aspect,0,0,0, 0,f,0,0, 0,0,(far+n)/(n-far),-1, 0,0,2*far*n/(n-far),0];
  const vp = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) vp[c*4+r] = pr[r]*view[c*4] + pr[4+r]*view[c*4+1] + pr[8+r]*view[c*4+2] + pr[12+r]*view[c*4+3];
  return { eye, vp, x, y, z, f, aspect };
}
function common(pr, cam, L) {
  gl.useProgram(pr.p);
  gl.uniformMatrix4fv(pr.u('VP'), false, cam.vp); gl.uniform3fv(pr.u('EYE'), cam.eye); gl.uniform3f(pr.u('OFF'), 0, 0, 0);
  for (const k of ['sd','sc','sky','gnd','p1','p2']) gl.uniform3fv(pr.u(k.toUpperCase()), L[k]);
  gl.uniform1f(pr.u('WET'), L.wet); gl.uniform1f(pr.u('Time'), S.t);
}
function drawMesh(name) { const m = MESH[name]; gl.bindVertexArray(m.vao); gl.drawArrays(gl.TRIANGLES, 0, m.n); }
function drawOrdinary(cam, L, name, mat) {
  common(ord, cam, L); gl.uniform3f(ord.u('BASE'), mat[0], mat[1], mat[2]); gl.uniform1f(ord.u('METAL'), mat[3]); gl.uniform1f(ord.u('ROUGH'), mat[4]); drawMesh(name);
}
let lastCam;
function render() {
  const dpr = Math.min(devicePixelRatio || 1, 2), W = Math.round(cv.clientWidth * dpr) & ~1, H = Math.round(cv.clientHeight * dpr);
  if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const L = LIGHTS[S.light], s = sd(), sides = S.cmp ? 2 : 1, w = W / sides;
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.SCISSOR_TEST);
  for (let side = 0; side < sides; side++) {
    gl.viewport(side*w, 0, w, H); gl.scissor(side*w, 0, w - (side === 0 && S.cmp ? 2 : 0), H);
    gl.clearColor(L.bg[0]**.45, L.bg[1]**.45, L.bg[2]**.45, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const cam = camera(w / H); lastCam = cam;
    const gate = s.model === 'SM_SIG_Gate';
    gl.disable(gl.BLEND);
    if (gate) drawOrdinary(cam, L, 'SM_SIG_GateFrame', [.09,.085,.08,0,.85]);
    if (S.cmp && side === 0) { drawOrdinary(cam, L, s.model, s.ordinary); continue; }
    const pr = program(S.i, S.low); common(pr, cam, L);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, motifTex); gl.uniform1i(pr.u('Motif'), 0);
    gl.uniform1f(pr.u('Power'), S.power); gl.uniform1f(pr.u('State'), S.state); gl.uniform4fv(pr.u('Layers'), S.layers);
    S.hits.forEach((h, i) => gl.uniform4fv(pr.u('Hit' + i), h));
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    drawMesh(s.model);
  }
  gl.disable(gl.SCISSOR_TEST);
}
/* tap the model to add damage where the ray hits (Moller-Trumbore) */
function tap(cx, cy) {
  if (short() !== 'ImpactDamage') return;
  const rect = cv.getBoundingClientRect(); let u = (cx - rect.left) / rect.width; const v = (cy - rect.top) / rect.height;
  if (S.cmp) { if (u < .5) return; u = (u - .5) * 2; } 
  const c = lastCam, nx = u*2-1, ny = 1-v*2;
  const dir = norm([0,1,2].map((k) => -c.z[k] + c.x[k]*nx*c.aspect/c.f + c.y[k]*ny/c.f));
  const p = MESH[sd().model].pos; let best = 1e9;
  for (let i = 0; i < p.length; i += 9) {
    const a = [p[i],p[i+1],p[i+2]], e1 = sub([p[i+3],p[i+4],p[i+5]], a), e2 = sub([p[i+6],p[i+7],p[i+8]], a);
    const pv = cross(dir, e2), det = dot(e1, pv); if (Math.abs(det) < 1e-9) continue;
    const tv = sub(c.eye, a), bu = dot(tv, pv) / det; if (bu < 0 || bu > 1) continue;
    const q = cross(tv, e1), bv = dot(dir, q) / det; if (bv < 0 || bu + bv > 1) continue;
    const t = dot(e2, q) / det; if (t > 0 && t < best) best = t;
  }
  if (best < 1e9) { S.hits[S.hitN % 4] = [...c.eye.map((e, k) => e + dir[k]*best), 1]; S.hitN++; if (S.state < .5) { S.state = 1; $('#state').value = 1; } }
}
(() => {
  const pts = new Map(); let pinch = 0, moved = 0;
  cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); if (pts.size === 1) moved = 0; });
  cv.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId)) return; const o = pts.get(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
    moved += Math.abs(e.clientX - o[0]) + Math.abs(e.clientY - o[1]);
    if (pts.size === 1) { S.yaw -= (e.clientX - o[0]) * .01; S.pitch = clamp(S.pitch + (e.clientY - o[1]) * .008, -1.2, 1.3); }
    else { const [a, b] = [...pts.values()], d = Math.hypot(a[0]-b[0], a[1]-b[1]); if (pinch) S.zoom = clamp(S.zoom * pinch / d, .35, 3.5); pinch = d; }
  });
  const up = (e) => { if (pts.size === 1 && moved < 8 && e.type === 'pointerup') tap(e.clientX, e.clientY); pts.delete(e.pointerId); pinch = 0; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', (e) => { e.preventDefault(); S.zoom = clamp(S.zoom * (1 + e.deltaY*.001), .35, 3.5); }, { passive: false });
})();
function select(i) {
  S.i = (i + DATA.shaders.length) % DATA.shaders.length; const s = sd(); $('#sh').value = S.i;
  S.state = DEFAULT_STATE[short()]; $('#state').value = S.state; S.layers = [1,1,1,1]; $('#stateName').textContent = s.state;
  $('#layers').innerHTML = s.layers.map((n, k) => `<button class="on" data-l="${k}">${n}</button>`).join('');
  $('#info').innerHTML = `<b>${s.name} · ${s.th}</b><br><i>วัสดุอ้างอิง</i> ${s.material_ref}<br><i>สิ่งที่สังเกตเป็นแบบ</i> ${s.visual_ref}<br><i>เหตุผลการออกแบบ</i> ${s.why}
    <br><i>สถานะ</i> Prototype · Preview ทดสอบในเบราว์เซอร์ · Unreal ยังไม่คอมไพล์ · Gameplay ยังไม่ทดสอบ
    <br><i>คำสั่ง SPIR-V (นับแบบคงที่ ไม่ใช่เวลา GPU)</i> เต็ม ${s.spirv_full} · ประหยัด ${s.spirv_low}`;
}
let last = 0, fps = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(.1, (now - (last || now)) / 1000); last = now; if (dt > 0) fps = fps ? fps*.93 + .07/dt : 1/dt;
  if (!S.paused) { S.t += dt * S.speed; if (S.auto) { S.state = .5 - .5*Math.cos(S.t * .7); $('#state').value = S.state; } }
  render();
  $('#hud').textContent = `เครื่องนี้ (WebGL) FPS ${fps.toFixed(0)}` + (short() === 'ImpactDamage' ? '\nแตะโมเดลฝั่งขวาเพื่อสร้างรอย' : '');
  $('#abl').innerHTML = S.cmp ? '<span>ธรรมดา</span><span>ตำนาน</span>' : '';
}
(async () => {
  try {
    if (!gl) throw new Error('เบราว์เซอร์นี้ไม่รองรับ WebGL2');
    const bytes = Uint8Array.from(atob(DATA.motif), (c) => c.charCodeAt(0));
    const img = await createImageBitmap(new Blob([bytes], { type: 'image/png' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    motifTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, motifTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.generateMipmap(gl.TEXTURE_2D);
    for (const [k, t] of Object.entries(DATA.meshes)) loadMesh(k, t);
    ord = compile(VS, ORD_FS);
    $('#sh').innerHTML = DATA.shaders.map((s, i) => `<option value="${i}">${i + 1}. ${s.th}</option>`).join('');
    $('#light').innerHTML = Object.keys(LIGHTS).map((k) => `<option>${k}</option>`).join(''); $('#light').value = S.light;
    $('#sh').onchange = (e) => select(+e.target.value); $('#prev').onclick = () => select(S.i - 1); $('#next').onclick = () => select(S.i + 1);
    const toggle = (id, key) => { $(id).onclick = () => { S[key] = !S[key]; $(id).classList.toggle('on', S[key]); }; };
    toggle('#cmp', 'cmp'); toggle('#low', 'low'); toggle('#auto', 'auto');
    $('#pause').onclick = () => { S.paused = !S.paused; $('#pause').textContent = S.paused ? '▶' : '⏸'; };
    $('#light').onchange = (e) => { S.light = e.target.value; }; $('#speed').onchange = (e) => { S.speed = +e.target.value; };
    $('#power').oninput = (e) => { S.power = +e.target.value; };
    $('#state').oninput = (e) => { S.state = +e.target.value; S.auto = false; $('#auto').classList.remove('on'); };
    $('#layers').onclick = (e) => { const k = e.target.dataset.l; if (k === undefined) return; S.layers[k] = S.layers[k] ? 0 : 1; e.target.classList.toggle('on', !!S.layers[k]); };
    document.querySelectorAll('[data-d]').forEach((b) => { b.onclick = () => { S.zoom = +b.dataset.d; }; });
    select(0);
    window.FFS = { S, select, program, render, LIGHTS, ready: true };
    requestAnimationFrame(frame);
  } catch (err) { $('#err').textContent = 'เกิดข้อผิดพลาด: ' + err.message; console.error(err); }
})();
