"use strict";
/* Runs the delivered .ush code, translated to GLSL, with a simple preview lighting model. */
function toGLSL(src) {
  return src.replace(/(\w+)\.Sample\(\s*\w+Sampler\s*,/g, 'texture($1,')
    .replace(/\bfloat([234])\b/g, 'vec$1').replace(/\blerp\(/g, 'mix(').replace(/\bfrac\(/g, 'fract(').replace(/\batan2\(/g, 'atan(')
    .replace(/(\w+\([^()]*\)|\b\w+)\.xxx\b/g, 'vec3($1)');
}
const SHAPE = { FF_Skin: 'sphere', FF_Eye: 'sphere', FF_Hair: 'sphere', FF_Fabric: 'sphere', FF_ForgedMetal: 'sphere', FF_RunicBlade: 'blade',
  FF_TerrainSnow: 'plane', FF_WetPuddle: 'plane', FF_Water: 'plane', FF_Flame: 'quad', FF_VoidDistort: 'quad', FF_FilmicPost: 'screen' };
// parameters forced on side A so the key feature is visible by difference
const COMPARE = {
  FF_Skin: ['ไม่มี SSS/รูขุมขน', { MicroStrength: 0, PoreDepth: 0, ScatterAmount: 0, UndertoneAmount: 0, OilAmount: 0 }],
  FF_Eye: ['ไม่หักเหกระจกตา', { IrisDepth: 0, TearAmount: 0 }], FF_Hair: ['ไม่มี anisotropy jitter/ส่องทะลุ', { TangentJitter: 0, Transmission: 0 }],
  FF_Fabric: ['ไม่มี sheen', { FuzzAmount: 0, WeaveStrength: 0 }], FF_ForgedMetal: ['โลหะใหม่เรียบ', { EdgeWear: -1, GrimeAmount: 0, HammerStrength: 0 }],
  FF_RunicBlade: ['ไม่ชาร์จ', { ChargeLevel: 0 }], FF_TerrainSnow: ['ไม่มีหิมะ', { Snow: 0 }], FF_WetPuddle: ['แห้ง', { Wetness: 0, PuddleLevel: 0, RainIntensity: 0 }],
  FF_Water: ['ผิวนิ่งไม่มีฟอง', { WaveStrength: 0, FoamWidthCm: 1 }], FF_Flame: ['ไม่มี turbulence', { Turbulence: 0 }],
  FF_VoidDistort: ['ไม่บิดเบือน', { DistortStrength: 0, SwirlSpeed: 0 }], FF_FilmicPost: ['ภาพดิบ', { ShadowTint: [1,1,1], HighlightTint: [1,1,1], Saturation: 1, Vignette: 0, DamageAmount: 0, ImpactFrame: 0 }],
};
const RANGE = { MicroTiling: [1,12], WeaveTiling: [1,30], Tiling: [1,6], StrandTiling: [1,8], IOR: [1,1.6], IrisRadius: [.1,.3], IrisDepth: [0,.15], SheenPower: [1,8],
  TileSizeCm: [64,512], FoamWidthCm: [1,200], EmissiveIntensity: [0,10], EmissiveIntensity_: [0,10], WaveStrength: [0,3], EdgeWear: [-.5,1], Melanin: [0,1], Saturation: [0,1.5] };
const WEATHER_START = { Wetness: .0, Snow: .0, PuddleLevel: .6, RainIntensity: .7 };
const ST = { i: 0, vals: {}, cmp: true, prog: {}, t0: performance.now() };
const ue = (n) => `vec3((${n}).x, (${n}).z, (${n}).y)`;
function labProgram(m) {
  if (ST.prog[m.name]) return ST.prog[m.name];
  const [funcs, body] = DATA.hlsl[m.name].split('//--BODY--');
  const shape_ = SHAPE[m.name];
  const uni = m.inputs.filter((i) => i.kind !== 'b').map((i) => `uniform ${i.kind === 't' ? 'sampler2D' : Array.isArray(i.default) ? 'vec3' : 'float'} ${i.name};`).join('\n');
  const outs = m.outputs.slice(1).map((o) => `${o.type.replace('float2', 'vec2').replace('float3', 'vec3')} ${o.output};`).join('\n');
  const inits = m.outputs.slice(1).map((o) => `${o.output}=${o.type === 'float' ? '0.' : o.type.replace('float', 'vec') + '(0.)'};`).join(' ');
  const has = (n) => m.outputs.some((o) => o.output === n);
  const pick = (n, d) => (has(n) ? n : d);
  let shade;
  if (shape_ === 'screen') shade = `o = vec4(pow(clamp(base/(1.+base*.25),0.,1.),vec3(1./2.2)),1.);`;
  else if (m.name === 'FF_Flame') shade = `vec3 bg = vec3(.02,.022,.03); o = vec4(pow(mix(bg, base/(1.+base*.35), Opacity),vec3(1./2.2)),1.);`;
  else if (m.name === 'FF_VoidDistort') shade = `vec2 g = vUV*8. + (Refraction-vec2(1.))*12.; float chk = mod(floor(g.x)+floor(g.y),2.); vec3 bg = mix(vec3(.16,.12,.09),vec3(.34,.29,.22),chk); o = vec4(pow(mix(bg, base, Opacity),vec3(1./2.2)),1.);`;
  else shade = `
    vec3 N = normalize(vN), T = normalize(cross(vec3(0,1,0), N) + vec3(1e-4)), B = cross(N, T);
    ${has('Normal') ? (shape_ === 'plane' ? 'N = normalize(vec3(Normal.x, Normal.z, Normal.y));' : 'N = normalize(T*Normal.x + B*Normal.y + N*Normal.z);') : ''}
    vec3 v = normalize(EYE - vP), H = normalize(L+v);
    float nl = max(dot(N,L),0.), nv = max(dot(N,v),1e-3), nh = max(dot(N,H),0.), vh = max(dot(v,H),0.);
    float r = clamp(${pick('Roughness', '.7')}, .04, 1.), metal = ${pick('Metallic', '0.')}, spec = ${pick('Specular', '.5')};
    float a = r*r, a2 = a*a, D = a2/(3.14159*pow(nh*nh*(a2-1.)+1.,2.)), k = a*.5, G = nl/(nl*(1.-k)+k) * nv/(nv*(1.-k)+k);
    vec3 F0 = mix(vec3(.08*spec), base, metal), F = F0 + (1.-F0)*pow(1.-vh,5.);
    vec3 sky = mix(AMB*.35, AMB*2.2, clamp(reflect(-v,N).y*.7+.5,0.,1.));
    vec3 col = base*(1.-metal)*(LC*nl + mix(AMB*.5, AMB*1.3, N.y*.5+.5)) + D*F*G/(4.*nv+1e-3)*LC + sky*F0*(1.-r*.7);
    ${m.name === 'FF_Skin' ? 'col += SubsurfaceTint * LC * Opacity * (max(dot(N,L)*.5+.5,0.)-nl*.6) * .55; col += SubsurfaceTint*Opacity*pow(max(dot(v,-L),0.),3.)*LC*.6;' : ''}
    ${m.name === 'FF_Hair' ? 'if (OpacityMask < .33) discard; vec3 hT = normalize(T*Tangent.x + B*Tangent.y + N*Tangent.z); float th = dot(hT,H); float k1 = pow(sqrt(max(0.,1.-th*th)), mix(300.,20.,r)); col = base*(LC*(nl*.6+.25)+AMB) + k1*nl*LC*.22 + base*LC*pow(max(dot(v,-L),0.),4.)*Backlit*2.5;' : ''}
    ${m.name === 'FF_Fabric' ? 'col += FuzzColor*Cloth*(LC*(nl*.6+.2)+AMB);' : ''}
    ${m.name === 'FF_Water' ? 'float F2 = .02+.98*pow(1.-nv,5.); vec3 bed = vec3(.19,.15,.1)*(LC*.7+AMB) * exp(-AbsorbColor*DepthDiff*.04); vec3 body = mix(bed, ScatterColor*(LC*.12+AMB*.4), Opacity); col = mix(body, sky, F2) + base*(LC*nl+AMB)*smoothstep(.1,.5,base.r) + D*F*G/(4.*nv+1e-3)*LC;' : ''}
    ${has('Emissive') ? 'col += Emissive;' : ''}
    col = col*(2.51*col+.03)/(col*(2.43*col+.59)+.14);
    o = vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);`;
  const fs = `in vec3 vP, vN; in vec2 vUV; out vec4 o; uniform vec3 EYE, L, LC, AMB; uniform float Time;
float DepthDiff;
#define saturate(x) clamp(x, 0.0, 1.0)
${uni}
${outs}
${toGLSL(funcs)}
vec3 sceneColor(vec2 q){ vec3 c = mix(vec3(.12,.16,.24), vec3(.7,.45,.25), smoothstep(.2,.9,q.y));
  c = mix(c, vec3(.03,.035,.04), step(q.y, .34+.12*sin(q.x*9.)*.5)); c = mix(c, vec3(.05,.05,.06), step(length((q-vec2(.5,.36))*vec2(2.6,1.)),.17));
  return c + vec3(3.,1.6,.6)*smoothstep(.07,.0,length(q-vec2(.74,.72))); }
vec3 material(){
  vec2 UV = vUV;
  vec3 NormalWS = ${ue('normalize(vN)')};
  vec3 CameraVector = ${ue('normalize(EYE - vP)')};
  vec3 WorldPos = ${ue('vP')}*100.;
  vec3 ViewTS = normalize(EYE - vP);
  DepthDiff = max(0., (vP.x + 1.) * 70. + sin(vP.z*7.)*9.);
  vec4 SceneColor = vec4(sceneColor(vUV), 1.);
  ${toGLSL(body)}
}
void main(){
  ${inits}
  ${m.name === 'FF_Eye' ? '' : ''}
  vec3 base = material();
  ${m.name === 'FF_Skin' ? 'vec3 SubsurfaceTint = Scatter;' : ''}
  ${shade}
}`;
  const vs = `layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 uv; uniform mat4 VP, M; out vec3 vP, vN; out vec2 vUV;
void main(){ vec4 w = M*vec4(p,1.); vP = w.xyz; vN = mat3(M)*n; vUV = uv; ${shape_ === 'screen' || shape_ === 'quad' ? 'vUV.y = uv.y;' : ''} gl_Position = VP*w; }`;
  // the eye uses planar UVs on the front of the ball
  const vsEye = vs.replace('vUV = uv;', 'vUV = vec2(.5 + p.x*.5, .5 - p.y*.5);');
  return (ST.prog[m.name] = program(m.name === 'FF_Eye' ? vsEye : vs, fs));
}
function matValues(m) {
  if (!ST.vals[m.name]) ST.vals[m.name] = Object.fromEntries(m.inputs.filter((i) => 'svm'.includes(i.kind)).map((i) => [i.name, i.kind === 'm' && i.name in WEATHER_START ? (m.name === 'FF_Fabric' || m.name === 'FF_Skin' || m.name === 'FF_Hair' || m.name === 'FF_ForgedMetal' ? 0 : i.name === 'Wetness' ? (m.name === 'FF_WetPuddle' ? .9 : 0) : i.name === 'Snow' ? (m.name === 'FF_TerrainSnow' ? .35 : 0) : WEATHER_START[i.name]) : i.default]));
  return ST.vals[m.name];
}
function renderLab(time) {
  const m = DATA.materials[ST.i], shape_ = SHAPE[m.name], W = cv.width, H = cv.height, prog = labProgram(m).use(), env_ = LIGHTS[ui.mlight];
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true);
  const sides = ST.cmp ? 2 : 1, vw = W / sides;
  const flat = shape_ === 'screen' || shape_ === 'quad';
  for (let s = 0; s < sides; s++) {
    gl.viewport(s * vw, 0, vw, H); gl.enable(gl.SCISSOR_TEST); gl.scissor(s * vw, 0, vw - (s === 0 && ST.cmp ? 2 : 0), H);
    gl.clearColor(.055, .062, .078, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const asp = vw / H;
    let eye, VP, M = model([1,0,0], [0,1,0], [0,0,1], [0,0,0]);
    if (flat) { eye = [0,0,3]; VP = [1,0,0,0, 0,1,0,0, 0,0,-.1,0, 0,0,0,1]; if (shape_ === 'quad') M = model([Math.min(1, .9/asp*.9),0,0], [0,Math.min(.9, asp*.9),0], [0,0,1], [0,0,0]); }
    else {
      const pitch = shape_ === 'plane' ? Math.max(.25, cam.pitch + .25) : cam.pitch * .8, yaw = cam.yaw - .55 + (shape_ === 'plane' ? 0 : .35);
      const d = (shape_ === 'plane' ? 3.4 : 3.2) * Math.max(1, .95 / asp) * cam.dist / 5.2;
      eye = [d * Math.sin(yaw) * Math.cos(pitch), d * Math.sin(pitch), d * Math.cos(yaw) * Math.cos(pitch)];
      VP = mmul(persp(.75, asp, .1, 30), lookAt(eye, [0,0,0]).m);
      if (shape_ === 'plane') M = model([1.6,0,0], [0,0,-1.6], [0,1,0], [0,0,0]);
    }
    const mesh = shape_ === 'sphere' ? labMesh.sphere : shape_ === 'blade' ? blade : plane;
    const vals = { ...matValues(m), ...(ST.cmp && s === 0 ? COMPARE[m.name][1] : {}) };
    prog.set({ VP, M, EYE: eye, L: env_.dir, LC: V.mul(env_.col, 1.6), AMB: env_.amb, Time: time });
    let unit = 0;
    for (const i of m.inputs) if (i.kind === 't') { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, TEX[i.default]); gl.uniform1i(prog.u(i.name), unit++); }
    prog.set(vals);
    gl.bindVertexArray(mesh.a); gl.drawArrays(gl.TRIANGLES, 0, mesh.n); stats.draws++;
  }
  gl.disable(gl.SCISSOR_TEST); gl.viewport(0, 0, W, H);
}
let labMesh = {};
function initLab() { labMesh.sphere = shape('sphere', 64, 48); }
