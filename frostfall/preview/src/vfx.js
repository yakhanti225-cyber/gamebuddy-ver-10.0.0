"use strict";
const LIGHTS = {
  'กลางวัน': { dir: V.norm([.5,.8,.4]), col: [1.05,.98,.9], amb: [.32,.36,.44], sky: [.34,.42,.52] },
  'แสงจันทร์': { dir: V.norm([-.4,.7,.3]), col: [.34,.44,.68], amb: [.07,.09,.15], sky: [.025,.035,.07] },
  'คบเพลิง': { dir: V.norm([.2,.35,.9]), col: [1.0,.55,.24], amb: [.09,.06,.05], sky: [.035,.022,.018] },
  'ครึ้มฟ้า': { dir: V.norm([.1,1,.1]), col: [.45,.47,.5], amb: [.42,.45,.5], sky: [.32,.34,.37] },
  'ย้อนแสง': { dir: V.norm([-.2,.35,-.92]), col: [1.3,.85,.55], amb: [.12,.12,.18], sky: [.16,.10,.11] },
};
const BGS = { 'ลานหิน': 1, 'ทุ่งหิมะ': 2, 'ดินโคลน': 0, 'ฉากมืดเรียบ': 3, 'ตารางวัดระยะ': 4 };
const TIERS = { Low: { d: .3, cos: false, dist: false, res: .6 }, Medium: { d: .6, cos: true, dist: false, res: .8 }, High: { d: 1, cos: true, dist: true, res: 1 },
  Ultra: { d: 1.4, cos: true, dist: true, res: 1 }, Cinematic: { d: 2, cos: true, dist: true, res: 1 } };
const S = { i: 0, t: 0, speed: 1, playing: true, hidden: new Set(), other: false, tab: 'v' };
const fx = () => DATA.effects[S.i];

const LIT_VS = `layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 uv;
uniform mat4 VP, M; out vec3 wp, wn; out vec2 vuv;
void main(){ vec4 w = M*vec4(p,1.); wp=w.xyz; wn=normalize(mat3(M)*n/vec3(dot(M[0].xyz,M[0].xyz),dot(M[1].xyz,M[1].xyz),dot(M[2].xyz,M[2].xyz))); vuv=uv; gl_Position=VP*w; }`;
const LIT_FS = `in vec3 wp, wn; in vec2 vuv; out vec4 o;
uniform vec3 L, LC, AMB, SKY, EYE, COL; uniform float ALPHA, WET, SNOW, MODE, GROUND, EMIT;
uniform sampler2D soil, rock;
void main(){
  vec3 n = normalize(wn), v = normalize(EYE-wp); vec3 c = COL; float rough = .7;
  if (MODE > .5) {                                   // ground
    vec2 q = wp.xz*.55; vec4 a = texture(soil,q), r = texture(rock,q*.47);
    if (GROUND < .5) c = a.rgb*2.8; else if (GROUND < 1.5) c = r.rgb*2.2; else if (GROUND < 2.5) c = vec3(.62,.67,.74)+(a.a-.5)*.12;
    else if (GROUND < 3.5) c = vec3(.045,.048,.056); else { vec2 g = abs(fract(wp.xz)-.5); c = vec3(.07) + .2*step(.48,max(g.x,g.y)); }
    float puddle = smoothstep(.55,.35,a.a)*smoothstep(.35,.9,WET);
    c *= mix(1., .55, WET); rough = mix(mix(.85,.35,WET), .04, puddle);
    float s = smoothstep(1.-SNOW*1.3, 1.25-SNOW*1.3, a.a)*step(.01,SNOW); c = mix(c, vec3(.72,.76,.83), s); rough = mix(rough,.6,s);
  } else {
    float s = smoothstep(1.-SNOW*.7, 1.08-SNOW*.7, n.y)*step(.01,SNOW);
    c *= mix(1., .62, WET); rough = mix(.68,.2,WET); c = mix(c, vec3(.76,.8,.86), s);
  }
  float d = max(dot(n,L),0.); vec3 h = normalize(L+v);
  float spec = pow(max(dot(n,h),0.), mix(400.,6.,rough)) * (1.-rough)*.8;
  vec3 col = c*(LC*d + AMB) + LC*spec*d + AMB*pow(1.-max(dot(n,v),0.),4.)*(1.-rough) + COL*EMIT;
  col = mix(col, SKY, smoothstep(6.,16.,length(wp-vec3(.8,0,0))));
  if (MODE > 1.5) col = vec3(0.);   // void: absorbs all light, no highlight
  o = vec4(col, ALPHA);
}`;
const FX_VS = `layout(location=0) in vec3 p; layout(location=1) in vec2 uv; layout(location=2) in vec4 c; layout(location=3) in vec3 k; layout(location=4) in float m;
uniform mat4 VP; out vec2 vuv; out vec4 vc; out vec3 vk; flat out float vm; void main(){ vuv=uv; vc=c; vk=k; vm=m; gl_Position=VP*vec4(p,1.); }`;
const FX_FS = `in vec2 vuv; in vec4 vc; in vec3 vk; flat in float vm; out vec4 o; uniform sampler2D atlas, flow; uniform float T;
void main(){
  vec4 c = vc;
  if (vm < .5) c.a *= texture(atlas, vuv).a;
  else {
    float x = vuv.x, y = abs(vuv.y*2.-1.); float a = 1.;
    if (vm < 1.5)      { a = smoothstep(1.,.7,y); float edge = smoothstep(.35,.0,abs(vuv.y-.82)); c.rgb = mix(c.rgb, vk, edge); a *= mix(.35,1.,vuv.y); }   // sharp: hot leading edge
    else if (vm < 2.5) { float n = texture(flow, vec2(vuv.x*1.7, vuv.y*.6)).b; a = smoothstep(.0,.35,n + .55 - y); c.rgb = mix(c.rgb, vk, smoothstep(.45,.8,n)*(1.-y)); } // heavy: torn mass
    else if (vm < 3.5) { a = 1.-y*y; c.rgb = mix(c.rgb, vk, smoothstep(.6,.0,y)); }                                   // thin line
    else if (vm < 4.5) { float n = texture(flow, vec2(vuv.x*2.-T*2.2, vuv.y)).b; a = smoothstep(.1,.6, n*1.3 - y*.75 + .25); c.rgb = mix(c.rgb, vk, smoothstep(.55,.95,n*(1.2-y))); } // flow
    else if (vm < 5.5) { a = smoothstep(1.,.0,y); }                                                                   // soft ring
    else { a = .18 + .82*smoothstep(.7,.95,y); c.rgb = mix(c.rgb, vk, smoothstep(.85,1.,y)); }                        // hex panel
    c.a *= a;
  }
  if (c.a < .004) discard; o = c;
}`;
const POST_FS = `in vec2 q; out vec4 o; uniform sampler2D scene; uniform vec4 D[4]; uniform float ASP, IMPACT, T, WAVER;
void main(){
  vec2 uv = q;
  for (int i=0;i<4;i++){ if (D[i].z <= 0.) continue; vec2 d = (q-D[i].xy)*vec2(ASP,1.); float r = length(d)/D[i].z;
    if (r < 1.) uv += d/(length(d)+1e-4) * sin(r*3.14159) * D[i].w * (1.-r*.4); }
  if (WAVER > 0.) uv.x += sin(q.y*90.+T*14.)*.002*WAVER;
  vec3 c = texture(scene, uv).rgb;
  c = c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
  c = pow(clamp(c,0.,1.), vec3(1./1.9));
  float l = dot(c, vec3(.2126,.7152,.0722));
  c = mix(c, vec3(smoothstep(.2,.42,l)*.9), IMPACT);
  c *= 1. - .25*smoothstep(.35,.8,length(q-.5));
  o = vec4(c,1.);
}`;
const QUAD_VS = `out vec2 q; void main(){ q = vec2((gl_VertexID<<1)&2, gl_VertexID&2); gl_Position = vec4(q*2.-1.,0,1); }`;

let lit, fxp, post, sphere, cyl, plane, blade, MESH = {}, fxVao, fxBuf, fbo, fboTex, fboDepth, fbw = 0, fbh = 0, floatOK;
const stats = { particles: 0, draws: 0 };
function initVfx() {
  lit = program(LIT_VS, LIT_FS); fxp = program(FX_VS, FX_FS); post = program(QUAD_VS, POST_FS);
  sphere = shape('sphere'); cyl = shape('cyl', 16, 1); plane = shape('plane', 1, 1); blade = shape('blade', 16, 24);
  for (const [k, t] of Object.entries(DATA.meshes)) MESH[k] = objMesh(t);
  fxVao = gl.createVertexArray(); fxBuf = gl.createBuffer(); gl.bindVertexArray(fxVao); gl.bindBuffer(gl.ARRAY_BUFFER, fxBuf);
  [[3,0],[2,3],[4,5],[3,9],[1,12]].forEach(([n, off], i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 52, off*4); });
  gl.bindVertexArray(null);
  floatOK = !!gl.getExtension('EXT_color_buffer_float');
  fbo = gl.createFramebuffer(); fboTex = gl.createTexture(); fboDepth = gl.createRenderbuffer();
}
function resizeFbo(w, h) {
  if (w === fbw && h === fbh) return; fbw = w; fbh = h;
  gl.bindTexture(gl.TEXTURE_2D, fboTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, floatOK ? gl.RGBA16F : gl.RGBA8, w, h, 0, gl.RGBA, floatOK ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, null);
  for (const p of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, p, gl.LINEAR);
  for (const p of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, p, gl.CLAMP_TO_EDGE);
  gl.bindRenderbuffer(gl.RENDERBUFFER, fboDepth); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, fboTex, 0);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, fboDepth);
}
let env, camM, VPm;
function drawMesh(m, M, col, o = {}) {
  lit.set({ M, COL: col, ALPHA: o.alpha ?? 1, MODE: o.ground ? 1 : o.void ? 2 : 0, EMIT: o.emit ?? 0 });
  gl.bindVertexArray(m.a); gl.drawArrays(gl.TRIANGLES, 0, m.n); stats.draws++;
}
// capsule-like limb between two points
function limb(a, b, r, col) {
  const d = V.sub(b, a), y = V.norm(d), x = V.norm(V.cross(y, Math.abs(y[2]) > .9 ? [1,0,0] : [0,0,1])), z = V.cross(x, y);
  drawMesh(cyl, model(V.mul(x, r), d, V.mul(z, r), V.mix(a, b, .5)), col);
  for (const p of [a, b]) drawMesh(sphere, model([r,0,0], [0,r,0], [0,0,r], p), col);
}
/* Placeholder pose driven by the same windup/contact times as the VFX notifies. */
function pose(e, t) {
  const w = smooth(0, e.windup, t), h = smooth(e.windup, e.hit, t), r = smooth(e.hit + .25, e.length, t);
  const K = { rest: [.28, .95, .22] };
  const table = {
    punch: [[-.15,1.25,.3], [.75,1.3,.1]], slam: [[.05,2.0,.2], [.55,.35,.1]], slash: [[-.25,1.75,.4], [.55,.95,-.35]],
    guard: [[.35,1.25,.25], [.55,1.4,.05]], draw: [[.05,1.0,.28], [.75,1.45,-.4]], overhead: [[-.35,2.05,.1], [.7,.55,.1]],
    drag: [[-.45,.6,.35], [.6,1.6,.1]], step: [[.1,1.0,.3], [.6,1.2,.1]], cast: [[.1,1.6,.3], [.62,1.3,.08]],
    toss: [[.45,.85,.2], [.6,1.3,.1]], bow: [[.2,1.4,.15], [.1,1.4,.2]],
  }[e.anim];
  let hand = V.mix(K.rest, table[0], w); hand = V.mix(hand, table[1], h); hand = V.mix(hand, K.rest, r);
  const lean = (e.anim === 'overhead' || e.anim === 'slam') ? (-.1 * w + .3 * h) * (1 - r) : .08 * h * (1 - r);
  const step = e.anim === 'step' ? 2.45 * smooth(e.windup, e.hit, t) : 0;
  return { hand, lean, step };
}
function mannequin(e, t, at = [0,0,0], col = [.20,.19,.2], alpha = 1) {
  const p = pose(e, t), o = V.add(at, [p.step, 0, 0]), P = (x, y, z) => V.add(o, [x, y, z]);
  const ln = p.lean;
  limb(P(-.05, .95, .12), P(.18, .05, .22), .085, col); limb(P(-.05, .95, -.12), P(-.25, .05, -.2), .085, col);
  limb(P(-.05, .95, 0), P(ln, 1.48, 0), .17, col);
  drawMesh(sphere, model([.14,0,0], [0,.16,0], [0,0,.14], P(ln * 1.5, 1.82, 0)), col);
  const hand = V.add(o, p.hand);
  limb(P(ln, 1.48, .22), hand, .065, col);
  const off = e.anim === 'bow' ? P(.5, 1.4, 0) : P(.2 + ln, 1.1, -.3);
  limb(P(ln, 1.48, -.22), off, .065, col);
  if (['slash','draw','overhead','drag','guard'].includes(e.anim)) {
    const dir = V.norm(V.sub(hand, P(ln, 1.35, .05))), big = e.cls === 'Greatsword' ? 1.45 : 1;
    const x = V.norm(V.cross(dir, [0,0,1])), z = V.cross(x, dir), len = .55 * big;
    drawMesh(blade, model(V.mul(x, .13 * big), V.mul(dir, -len), V.mul(z, .3), V.add(hand, V.mul(dir, len))), [.45,.47,.5]);
  }
  if (e.anim === 'bow') for (let i = 0; i < 8; i++) { const a = -1.1 + i * .275, b = a + .275;
    limb([o[0] + .25 + .3*Math.cos(a), 1.4 + .62*Math.sin(a), 0], [o[0] + .25 + .3*Math.cos(b), 1.4 + .62*Math.sin(b), 0], .018, [.22,.13,.07]); }
  if (e.cls === 'Chef') drawMesh(sphere, model([.24,0,0], [0,.07,0], [0,0,.24], [hand[0]+.12, hand[1]-.05, hand[2]]), [.08,.08,.09]);
}

/* ---------- effect layers -> vertex batches ---------- */
let BA, BB;                                            // alpha-blended / additive
function tri(add, verts) { const B = add ? BB : BA; for (const v of verts) B.push(...v); }
function quad(add, c, uv, col, a, core = [0,0,0], mode = 0) {
  const u = [[uv[0],uv[1]], [uv[2],uv[1]], [uv[2],uv[3]], [uv[0],uv[3]]];
  tri(add, [0,1,2,0,2,3].map((i) => [...c[i], ...u[i], ...col, a, ...core, mode]));
}
const cell = (n) => { const x = (n % 4) * .25, y = Math.floor(n / 4) * .25, e = .002; return [x+e, y+e, x+.25-e, y+.25-e]; };
function sprite(add, p, sx, sy, spr, col, a, rot = 0, rightV = camM.right, upV = camM.up) {
  const c = Math.cos(rot), s = Math.sin(rot);
  const r = V.add(V.mul(rightV, c), V.mul(upV, s)), u = V.add(V.mul(upV, c), V.mul(rightV, -s));
  const k = (i, j) => V.add(p, V.add(V.mul(r, i * sx), V.mul(u, j * sy)));
  quad(add, [k(-1,1), k(1,1), k(1,-1), k(-1,-1)], cell(spr), col, a);
}
// ribbon through points; width(f) and alpha(f) with f = 0..1 along the strip
function ribbon(add, pts, width, alpha, col, core, mode, u0 = 0, u1 = 1) {
  let prev = null;
  for (let i = 0; i < pts.length; i++) {
    const f = i / (pts.length - 1), tan = V.norm(V.sub(pts[Math.min(i+1, pts.length-1)], pts[Math.max(i-1, 0)]));
    const side = V.norm(V.cross(tan, V.sub(camM.eye, pts[i]))), w = width(f) / 2, u = u0 + (u1 - u0) * f, a = alpha(f);
    const cur = [[...V.add(pts[i], V.mul(side, w)), u, 0, ...col, a, ...core, mode], [...V.sub(pts[i], V.mul(side, w)), u, 1, ...col, a, ...core, mode]];
    if (prev) tri(add, [prev[0], prev[1], cur[1], prev[0], cur[1], cur[0]]);
    prev = cur;
  }
}
function pathPoint(p, f) {
  if (p.type === 'arc') { const a = p.a0 + (p.a1 - p.a0) * f, c = Math.cos(a) * p.r, s = Math.sin(a) * p.r;
    return [p.c[0] + c, p.c[1] + s * Math.sin(p.tilt), p.c[2] + s * Math.cos(p.tilt)]; }
  const q = V.mix(p.a, p.b, f); q[1] += Math.sin(f * Math.PI) * p.bend; q[2] += Math.sin(f * Math.PI * p.waves * 2) * .07; return q;
}
const RING_AXES = { x: [[0,1,0],[0,0,1]], y: [[1,0,0],[0,0,1]] };
function ringPts(c, r, face, n = 40) {
  const [a, b] = RING_AXES[face] || [camM.right, camM.up];
  return Array.from({ length: n + 1 }, (_, i) => { const t = i / n * 6.2832; return V.add(c, V.add(V.mul(a, Math.cos(t) * r), V.mul(b, Math.sin(t) * r))); });
}
function particles(l, li, t, dens) {
  const n = Math.max(1, Math.round(l.count * dens)), col = hex(l.col), col2 = hex(l.col2 || l.col);
  const lifeMax = l.life[1], span = Math.max(l.d - lifeMax, l.s === 'impact' || l.s === 'contact' ? Math.min(l.d * .12, .08) : l.d * .15);
  for (let i = 0; i < n; i++) {
    const R = (k) => hash(i + 1 + li * 977, k);
    const birth = l.t + (l.ordered ? i / n * l.d * .5 : R(1) * span), life = l.life[0] + (l.life[1] - l.life[0]) * R(2), age = t - birth;
    if (age < 0 || age > life) continue;
    const f = age / life, r = l.r || 0, ang = R(3) * 6.2832;
    let p0 = l.at.slice(), rad = [0,0,0];
    if (l.shape === 'sphere') { const z = R(4)*2-1, q = Math.sqrt(1-z*z); rad = [q*Math.cos(ang), z, q*Math.sin(ang)]; p0 = V.add(p0, V.mul(rad, r * (l.implode ? 1 : Math.cbrt(R(5))))); }
    else if (l.shape === 'disc' || l.shape === 'ring') { rad = l.face === 'x' ? [0, Math.sin(ang), Math.cos(ang)] : [Math.cos(ang), 0, Math.sin(ang)]; p0 = V.add(p0, V.mul(rad, r * (l.shape === 'ring' ? 1 : Math.sqrt(R(5))))); }
    else if (l.shape === 'line') p0 = V.mix(l.at, l.to, l.ordered ? i / n : R(5));
    let dir = l.dir ? V.norm(l.dir) : [0,0,0];
    if (l.fan) { const a = i / n * 6.2832 + R(6) * .2; dir = [Math.abs(Math.cos(a)) * .25 - .12, Math.sin(a), Math.cos(a)]; }
    const jit = [R(7)*2-1, R(8)*2-1, R(9)*2-1];
    if (l.radial) dir = V.norm(V.add(V.add(rad, dir), V.mul(jit, .25))); else dir = V.norm(V.add(dir, V.mul(jit, l.cone || 0)));
    const speed = l.speed ? l.speed[0] + (l.speed[1] - l.speed[0]) * R(10) : 0, k = l.drag || 0;
    const posAt = (a) => {
      let p;
      if (l.implode) p = V.mix(l.at, p0, Math.pow(clamp(1 - a / life), 1.6));
      else if (l.attract) p = V.mix(p0, l.attract, Math.pow(a / life, 2));
      else { const d = k ? (1 - Math.exp(-k * a)) / k : a; p = V.add(p0, V.mul(dir, speed * d)); p[1] += .5 * (l.g || 0) * a * a; }
      if (l.swirl) { const s = l.swirl * a, x = p[0]-l.at[0], y = p[1]-l.at[1], z = p[2]-l.at[2];
        if (l.face === 'x') p = [p[0], l.at[1] + y*Math.cos(s) - z*Math.sin(s), l.at[2] + y*Math.sin(s) + z*Math.cos(s)];
        else p = [l.at[0] + x*Math.cos(s) - z*Math.sin(s), p[1], l.at[2] + x*Math.sin(s) + z*Math.cos(s)]; }
      if (l.curl) { const c = l.curl * Math.min(a * 2, 1); p[0] += Math.sin(a*5 + R(11)*9 + p0[1]*3)*c; p[1] += Math.sin(a*4 + R(12)*9)*c*.5; p[2] += Math.cos(a*6 + R(13)*9 + p0[0]*3)*c; }
      if (l.bounce && p[1] < 0) p[1] = -p[1] * l.bounce;
      return p;
    };
    const p = posAt(age), size = (l.size[0] + (l.size[1] - l.size[0]) * f) * (.75 + .5 * R(14));
    const a = (l.alpha ?? 1) * smooth(0, .12, f) * (1 - smooth(.6, 1, f)), c = V.mix(col, col2, f);
    const tint = l.add ? V.mul(c, .9) : V.mul(c, .4 + .6 * clamp(V.dot(env.amb, [1,1,1]) / 2 + .35));
    const spr = l.spr + (l.flip ? Math.min(l.flip - 1, Math.floor(f * l.flip)) : 0);
    stats.particles++;
    if (l.stretch) {
      const vel = V.mul(V.sub(p, posAt(Math.max(0, age - .016))), 1 / .016), sp = V.len(vel), ax = V.norm(vel);
      const side = V.norm(V.cross(ax, V.sub(camM.eye, p))), len = Math.max(size, sp * l.stretch * .5);
      sprite(l.add, p, len, size * 1.4, spr, tint, a, 0, ax, side);
    } else sprite(l.add, p, size, size, spr, tint, a, (R(15) - .5) * 6.28 + (l.spin || 0) * age);
  }
}
let shakeAmp = 0, impact = 0, waver = 0, distorts = [];
function drawLayer(l, li, t, cfg, meshQueue) {
  const age = t - l.t; if (age < 0 || age > l.d) return;
  const f = age / l.d, fade = 1 - smooth(.6, 1, f), col = l.col ? hex(l.col) : [1,1,1], core = l.core ? hex(l.core) : col;
  switch (l.k) {
    case 'particles': particles(l, li, t, cfg.dens * (l.p === 0 ? Math.max(1, cfg.dens) / cfg.dens : 1)); break;
    case 'trail': {
      const head = smooth(0, l.s === 'anticipation' ? .7 : .45, f), tail = smooth(.3, 1, f);
      if (head - tail < .01) break;
      const pts = Array.from({ length: 33 }, (_, i) => pathPoint(l.path, tail + (head - tail) * i / 32));
      const mode = { sharp: 1, heavy: 2, thin: 3, flow: 4, vapor: 5 }[l.style], add = l.style !== 'heavy';
      const taper = l.style === 'heavy' ? (x) => l.width * Math.pow(x, .5) : (x) => l.width * Math.pow(Math.sin(Math.PI * (x * .9 + .05)), .7);
      ribbon(add, pts, taper, (x) => fade * smooth(0, .2, x), col, core, mode, tail, head);
      if (l.style === 'heavy') ribbon(true, pts, (x) => l.width * .12 * x, (x) => fade * x, core, core, 3);
      break; }
    case 'helix': {
      const head = smooth(0, .4, f);
      for (let s = 0; s < l.strands; s++) {
        const dir = V.norm(V.sub(l.b, l.a)), side = V.norm(V.cross(dir, [0,1,0])), up = V.cross(side, dir);
        const pts = Array.from({ length: 49 }, (_, i) => { const x = i / 48 * head, a = x * l.turns * 6.2832 + s / l.strands * 6.2832 + t * 6, r = l.r * (.4 + x);
          return V.add(V.mix(l.a, l.b, x), V.add(V.mul(side, Math.cos(a) * r), V.mul(up, Math.sin(a) * r))); });
        ribbon(true, pts, (x) => l.w * (.3 + x), (x) => fade * x, col, [1,1,1], 3);
      }
      break; }
    case 'threads':
      for (let s = 0; s < l.count; s++) {
        const grow = smooth(s * .05, .35 + s * .05, f);
        const pts = Array.from({ length: 33 }, (_, i) => { const x = i / 32 * grow, env_ = Math.sin(Math.PI * x), p = V.mix(l.a, l.b, x);
          p[1] += env_ * (Math.sin(x * 7 + s * 2.1 + t * 2) * l.amp + (s - 2) * .1); p[2] += env_ * Math.cos(x * 9 + s * 1.3 - t * 1.6) * l.amp; return p; });
        ribbon(false, pts, (x) => .045 * (1 - x * .5), () => fade, col, core, 3);
        ribbon(true, pts, () => .012, (x) => fade * (.4 + .6 * Math.pow(Math.max(0, Math.sin(x * 9 - t * 7)), 4)), core, core, 3);
      }
      break;
    case 'bolt': {
      const seed = Math.floor(t * l.hz) + li * 31;
      const jag = (a, b, n, j, s) => Array.from({ length: n + 1 }, (_, i) => { const x = i / n, p = V.mix(a, b, x), e = (i === 0 || i === n) ? 0 : j;
        return V.add(p, [(hash(s, i) - .5) * e * 2, (hash(s, i + 40) - .5) * e * .6, (hash(s, i + 80) - .5) * e * 2]); });
      const main = jag(l.a, l.b, 14, l.jit, seed), al = () => (1 - f * .5);
      ribbon(true, main, () => l.w * 4, () => (1 - f) * .25, col, col, 5); ribbon(true, main, (x) => l.w * (1 - x * .3), al, col, [1,1,1], 3);
      for (let b = 0; b < l.branches; b++) { const i = 2 + Math.floor(hash(seed, b) * 10), s = main[i];
        const end = V.add(s, [(hash(seed, b+7) - .5) * 1.2, -.2 - hash(seed, b+8) * .6, (hash(seed, b+9) - .5) * 1.2]);
        ribbon(true, jag(s, end, 7, l.jit * .6, seed + b * 13), (x) => l.w * .55 * (1 - x), al, col, [1,1,1], 3); }
      break; }
    case 'ring': {
      const e = 1 - Math.pow(1 - f, 2.5), c = l.drift ? V.add(l.at, V.mul(l.drift, e)) : l.at;
      ribbon(l.face !== 'y' || l.p === 0, ringPts(c, l.r0 + (l.r1 - l.r0) * e, l.face), () => l.w * (1.6 - f), () => 1 - f * f, col, col, 5);
      break; }
    case 'decal': case 'decals': {
      const n = l.k === 'decals' ? l.count : 1;
      for (let i = 0; i < n; i++) {
        const a0 = age - (l.stagger || 0) * i; if (a0 < 0) continue;
        const p = l.k === 'decals' ? V.add(l.at, V.mul(l.step, i)) : l.at.slice(), wall = l.face === 'x';
        const s = l.size / 2 * (l.grow ? .4 + .6 * smooth(0, l.grow, a0) : 1), sp = (l.spin || 0) * age + i;
        if (!wall && p[1] < .1) p[1] = .012 + li * .0005 + i * .0002;
        sprite(!!l.add, p, s * (l.stretchx || 1), s, l.spr, col, smooth(0, .08, a0) * fade * (l.add ? 1 : .9), l.stretchx ? 0 : sp,
          wall ? [0,0,1] : [1,0,0], wall || p[1] > .2 ? [0,1,0] : [0,0,-1]);
      }
      break; }
    case 'flash': { const k = 1 - f; sprite(true, l.at, l.size * (.6 + f * .6), l.size * (.6 + f * .6), l.spr, V.mul(col, 1.3), k * cfg.flash); break; }
    case 'glyphs':
      for (let i = 0; i < l.count; i++) { const a0 = age - l.stagger * i; if (a0 < 0) continue;
        const p = pathPoint(l.path, (i + .5) / l.count); p[1] += a0 * .08;
        sprite(true, p, l.size/2, l.size/2, l.spr[i % l.spr.length], col, smooth(0, .08, a0) * fade,
          l.spr[0] === 12 ? a0 * 2 * (i % 2 ? -1 : 1) : 0, l.face === 'x' ? [0,0,1] : camM.right, l.face === 'x' ? [0,1,0] : camM.up); }
      break;
    case 'pillars':
      for (let i = 0; i < l.count; i++) { const a0 = age - l.stagger * i; if (a0 < 0) continue;
        const a = i / l.count * 6.2832, x = l.at[0] + Math.cos(a) * l.r, z = l.at[2] + Math.sin(a) * l.r, h = l.h * smooth(0, .25, a0) * (1 + .04 * Math.sin(t * 17 + i));
        ribbon(true, [[x, 0, z], [x, h * .5, z], [x, h, z]], (y) => .07 * (1 - y), () => fade * .85, col, [1,1,1], 3);
        sprite(true, [x, h * .9, z], .08, .12, 0, col, fade); }
      break;
    case 'string': {
      const x = l.at[0], amp = l.amp * Math.exp(-Math.max(0, t - .65) * 6) * smooth(0, .3, age);
      for (let g = -1; g <= 1; g++) {
        const pts = Array.from({ length: 21 }, (_, i) => { const u = i / 20; return [x + Math.sin(u * Math.PI) * Math.sin(t * 90 + g) * amp * (g ? .6 : 1), l.at[1] + (u - .5) * l.h, g * .004]; });
        ribbon(true, pts, () => .008, () => fade * (g ? .35 : .9), col, col, 3);
      }
      break; }
    case 'dome': {
      let idx = 0;
      for (let row = 0; row < 5; row++) { const el = .12 + row * .29, cnt = Math.max(3, Math.round(16 * Math.cos(el)));
        for (let i = 0; i < cnt; i++, idx++) {
          const az = (i + (row % 2) * .5) / cnt * 6.2832, n = [Math.cos(el)*Math.cos(az), Math.sin(el), Math.cos(el)*Math.sin(az)];
          const a0 = age - idx * l.stagger * .35; if (a0 < 0) continue;
          const c = V.add(l.at, V.mul(n, l.r)); if (n[1] < 0) continue;
          const tx = V.norm(V.cross(n, [0,1,0])), ty = V.cross(tx, n), s = .17 * smooth(0, .15, a0);
          let hit = 0; for (const h of l.hits) { const d = V.len(V.sub(c, V.mul(h, 1))); const w = t - 1.1; if (w > 0) hit += Math.exp(-w * 5) * Math.exp(-Math.pow((d - w * 3) * 4, 2)); }
          const corner = (k) => V.add(c, V.add(V.mul(tx, Math.cos(k*1.0472)*s), V.mul(ty, Math.sin(k*1.0472)*s)));
          const al = fade * (.25 + .75 * clamp(hit + (1 - smooth(0, .4, a0))));
          for (let k = 0; k < 6; k++) tri(true, [[...c,0,.5,...col,al,1,.95,.8,6], [...corner(k),0,0,...col,al,1,.95,.8,6], [...corner(k+1),0,0,...col,al,1,.95,.8,6]]);
        } }
      break; }
    case 'distort': if (cfg.tier.dist) { distorts.push({ p: l.at, r: l.r1 * (l.waver ? 1 : .2 + .8 * f), s: l.amt * (1 - f) }); if (l.waver) waver = fade; } break;
    case 'shake': shakeAmp = Math.max(shakeAmp, l.amp * (1 - f) * (1 - f) * cfg.shake * (.6 + .8 * cfg.power)); break;
    case 'impactframe': impact = Math.max(impact, cfg.flash); break;
    default: meshQueue.push({ l, li, age, f, fade });
  }
}
function drawSolid(q, t, cfg) {
  const { l, li, age, f } = q, col = l.col ? hex(l.col) : [1,1,1];
  const scaleM = (s, rot, p) => { const c = Math.cos(rot), n = Math.sin(rot); return model([c*s,0,-n*s], [0,s,0], [n*s,0,c*s], p); };
  if (l.k === 'shards') {
    const n = Math.max(3, Math.round(l.count * (l.p === 0 ? 1 : clamp(cfg.dens, .3, 1.5)) * (.7 + .6 * cfg.power)));
    for (let i = 0; i < n; i++) {
      const R = (k) => hash(i + 3 + li * 131, k), a0 = age - (l.stagger || 0) * i; if (a0 < 0) continue;
      const m = l.mesh === 'ice' ? MESH.SM_FF_IceCrystal : MESH['SM_FF_RockShard_0' + (1 + i % 3)];
      const s = l.scale[0] + (l.scale[1] - l.scale[0]) * R(1), a = R(2) * 6.2832;
      const emit = l.mesh === 'ice' ? .22 : 0;
      let p, M;
      if (l.grow) {
        const g = smooth(0, .12, a0), sink = smooth(.8, 1, f);
        p = l.line ? [l.at[0] + l.line[0] * (i + .5) / n, -.02 - sink * .4, l.at[2] + (R(3) - .5) * .25] : [l.at[0] + Math.cos(a) * l.radius * R(3), -.02, l.at[2] + Math.sin(a) * l.radius * R(3)];
        const tilt = V.norm([(R(4) - .5) * .7 + (l.line ? .35 : 0), 1, (R(5) - .5) * .7]), x = V.norm(V.cross(tilt, [0,0,1])), z = V.cross(x, tilt);
        const h = l.mesh === 'ice' ? s : s * (1 - .35 * R(6));
        M = model(V.mul(x, s), V.mul(tilt, h * g * (l.mesh === 'ice' ? 1 : 2.2)), V.mul(z, s), p);
      } else {
        const sp = l.speed[0] + (l.speed[1] - l.speed[0]) * R(3), d = [Math.cos(a) * (1 - l.up * .4), l.up * (.5 + R(4)), Math.sin(a) * (1 - l.up * .4)];
        p = V.add(l.at, V.mul(d, sp * a0)); p[1] += .5 * l.g * a0 * a0; if (p[1] < .03) { p = V.add(l.at, V.mul(d, sp * Math.min(a0, .55))); p[1] = .03; }
        M = scaleM(s * (1 - smooth(.75, 1, f)), a + a0 * 7, p);
      }
      drawMesh(m, M, col, { emit }); stats.particles++;
    }
  } else if (l.k === 'arrow') {
    const x = l.stick ? clamp(age / (l.d * (1 - (l.stick || 0)) * .9 + .02)) : clamp(f / .9);
    const dir = V.norm(V.sub(l.b, l.a)), side = V.norm(V.cross(dir, [0,0,1])), z = V.cross(side, dir), p = V.mix(l.a, l.b, x);
    drawMesh(MESH.SM_FF_ArrowShaft, model(side, dir, z, V.sub(p, V.mul(dir, .7))), [.35,.25,.15]);
  } else if (l.k === 'orb') {
    const r = l.r * smooth(0, .25, f) * (1 - smooth(.82, 1, f));
    drawMesh(sphere, model([r,0,0], [0,r,0], [0,0,r], l.at), [0,0,0], { void: true });
    ribbon(false, ringPts(l.at, r * 1.08 + Math.sin(t * 20) * .01, 'view'), () => .06, () => 1, hex(l.rim), hex(l.rim), 5);
  }
}
function ghosts(e, t, cfg) {
  e.layers.forEach((l, li) => {
    if (l.k !== 'ghost' || !visible(l, li, cfg) || t < l.t || t > l.t + l.d) return;
    const fade = 1 - smooth(.4, 1, (t - l.t) / l.d);
    for (let i = 0; i < l.count; i++) { const at = V.mix([0,0,0], l.to, i / l.count);
      mannequin({ ...e, anim: 'slash' }, e.windup * (i / l.count), at, hex(l.col), .55 * fade * (i + 1) / l.count); }
  });
}
function visible(l, li, cfg) {
  if (S.hidden.has(li)) return false;
  if (l.p === 2 && (!cfg.tier.cos || S.other)) return false;
  if (S.other && (l.k === 'shake' || l.k === 'impactframe')) return false;
  return true;
}
let ui = {};                                           // slider values, filled by app.js
function renderVfx(tierName, t, scissor) {
  const e = fx(), tier = TIERS[tierName];
  const cfg = { tier, dens: tier.d * ui.dens * (S.other ? .35 : 1) * (.7 + .6 * ui.power), shake: ui.shake, flash: ui.flash * (S.other ? .5 : 1), power: ui.power };
  env = LIGHTS[ui.light];
  const W = scissor ? scissor[1] : cv.width, H = cv.height, rw = Math.max(2, Math.round(W * tier.res)), rh = Math.max(2, Math.round(H * tier.res));
  BA = []; BB = []; shakeAmp = 0; impact = 0; waver = 0; distorts = [];
  const asp = W / H, dist = cam.dist * Math.max(1, .95 / asp);
  const eyeOf = () => [cam.target[0] + dist * Math.sin(cam.yaw) * Math.cos(cam.pitch), cam.target[1] + dist * Math.sin(cam.pitch), cam.target[2] + dist * Math.cos(cam.yaw) * Math.cos(cam.pitch)];
  camM = lookAt(eyeOf(), cam.target);
  const meshQueue = [];
  e.layers.forEach((l, li) => { if (visible(l, li, cfg)) drawLayer(l, li, t, cfg, meshQueue); });
  weather(t, cfg);
  const sh = [Math.sin(t * 91) * shakeAmp, Math.cos(t * 73) * shakeAmp, 0];
  const view = lookAt(V.add(camM.eye, sh), V.add(cam.target, sh));
  VPm = mmul(persp(.8, asp, .1, 60), view.m);
  resizeFbo(rw, rh);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.viewport(0, 0, rw, rh); gl.disable(gl.SCISSOR_TEST);
  gl.clearColor(...env.sky, 1); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, TEX.T_Terrain_Soil); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, TEX.T_Terrain_Rock);
  lit.use().set({ VP: VPm, L: env.dir, LC: env.col, AMB: env.amb, SKY: env.sky, EYE: view.eye, WET: ui.wet, SNOW: ui.snow, GROUND: BGS[ui.bg] });
  gl.uniform1i(lit.u('soil'), 0); gl.uniform1i(lit.u('rock'), 1);
  drawMesh(plane, model([20,0,0], [0,0,-20], [0,1,0], [0,0,0]), [0,0,0], { ground: true });
  const step = e.anim === 'step';
  if (!(step && t > e.windup * .9 && t < e.hit)) mannequin(e, t);
  if (!step) { limb([1.75, .08, 0], [1.75, 1.45, 0], .2, [.13,.1,.09]); drawMesh(sphere, model([.17,0,0], [0,.17,0], [0,0,.17], [1.75, 1.72, 0]), [.13,.1,.09]); }
  for (const q of meshQueue) drawSolid(q, t, cfg);
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
  ghosts(e, t, cfg);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, TEX.T_VFX_Atlas_4x4); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, TEX.T_Flame_Flow);
  fxp.use().set({ VP: VPm, T: t }); gl.uniform1i(fxp.u('atlas'), 0); gl.uniform1i(fxp.u('flow'), 1);
  gl.bindVertexArray(fxVao); gl.bindBuffer(gl.ARRAY_BUFFER, fxBuf);
  for (const [buf, dst] of [[BA, gl.ONE_MINUS_SRC_ALPHA], [BB, gl.ONE]]) {
    if (!buf.length) continue; gl.blendFunc(gl.SRC_ALPHA, dst);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(buf), gl.STREAM_DRAW); gl.drawArrays(gl.TRIANGLES, 0, buf.length / 13); stats.draws++;
  }
  gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(scissor ? scissor[0] : 0, 0, W, H);   // compare: each half shows the same framing
  const D = new Float32Array(16);
  distorts.slice(0, 4).forEach((d, i) => {
    const m = VPm, p = d.p, cw = m[3]*p[0] + m[7]*p[1] + m[11]*p[2] + m[15];
    D.set([(m[0]*p[0] + m[4]*p[1] + m[8]*p[2] + m[12]) / cw * .5 + .5, (m[1]*p[0] + m[5]*p[1] + m[9]*p[2] + m[13]) / cw * .5 + .5, d.r / cw * 1.2, d.s], i * 4);
  });
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, fboTex);
  post.use().set({ ASP: asp, IMPACT: impact, T: t, WAVER: waver }); gl.uniform4fv(post.u('D'), D); gl.uniform1i(post.u('scene'), 0);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3); stats.draws++;
}
function weather(t, cfg) {
  const rain = Math.round(420 * ui.rain * cfg.tier.d), snow = Math.round(320 * ui.fall * cfg.tier.d);
  for (let i = 0; i < rain; i++) { const y = 4 - ((t * 9 + hash(i, 2) * 4) % 4), p = [-2 + hash(i, 1) * 6 - (4 - y) * .08, y, -3 + hash(i, 3) * 6];
    ribbon(false, [p, [p[0] + .02, p[1] - .22, p[2]]], () => .008, () => .4, [.62,.7,.8], [.8,.85,.9], 3); }
  for (let i = 0; i < snow; i++) { const y = 3.5 - ((t * .7 + hash(i, 5) * 3.5) % 3.5);
    sprite(false, [-2 + hash(i, 4) * 6 + Math.sin(t * 1.7 + i) * .15, y, -3 + hash(i, 6) * 6], .018, .018, 0, [.92,.95,1], .95); }
  stats.particles += rain + snow;
}
