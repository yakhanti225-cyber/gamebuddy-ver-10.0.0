"""Frostfall hero asset: Living Rune longsword, fully modelled and shaded from code, path traced in Cycles.
Lighting uses the CC0 Poly Haven HDRI bundled with Blender. No generated or downloaded images.
python living_rune_hero.py <out_dir> [--draft]"""
import math, pathlib, sys
import numpy as np, bpy, bmesh
from mathutils import Vector
rng = np.random.default_rng(7)
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); DRAFT = "--draft" in sys.argv

# ---------- noise ----------
def vnoise(x, y, seed=0):
    r = np.random.default_rng(seed).random((256, 256))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x-xi, y-yi
    fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
    g = lambda i, j: r[i % 256, j % 256]
    return (g(xi, yi)*(1-fx) + g(xi+1, yi)*fx)*(1-fy) + (g(xi, yi+1)*(1-fx) + g(xi+1, yi+1)*fx)*fy
def fbm(x, y, o=5, seed=0): return sum(vnoise(x*2**i, y*2**i, seed+i)*.5**(i+1) for i in range(o))
def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

# ---------- Rime Script: hand-listed glyphs, stems and 60-degree branches; (x across 0..1, y along 0..1) ----------
GLYPHS = [
 [((.5,0),(.5,1)), ((.5,.62),(.86,.83)), ((.5,.38),(.14,.17))],
 [((.2,0),(.2,1)), ((.2,1),(.8,.66)), ((.8,.66),(.2,.34))],
 [((.5,0),(.5,1)), ((.5,.5),(.12,.72)), ((.5,.5),(.88,.72)), ((.28,.0),(.72,.0))],
 [((.16,0),(.5,.55)), ((.84,0),(.5,.55)), ((.5,.55),(.5,1)), ((.28,.82),(.72,.82))],
 [((.25,0),(.25,1)), ((.25,.5),(.78,.8)), ((.78,.8),(.78,1)), ((.25,.5),(.78,.2))],
 [((.5,0),(.14,.36)), ((.14,.36),(.5,.72)), ((.5,.72),(.86,.36)), ((.86,.36),(.5,0)), ((.5,.72),(.5,1))],
 [((.8,0),(.8,1)), ((.8,.7),(.2,.36)), ((.2,.36),(.2,.08))],
 [((.5,0),(.5,1)), ((.5,1),(.16,.78)), ((.5,.7),(.84,.48)), ((.5,.3),(.16,.08))],
]
ORDER = [0,3,5,1,7,2,4,6,5,0,2,7]
SEGS = []                                   # (x0, v0, x1, v1, written order 0..1), blade coordinates
for k, g in enumerate(ORDER):
    x0 = .42 + k*.53
    for (a, b), (c, d) in GLYPHS[g]:
        SEGS.append((x0 + b*.37, (a-.5)*.165, x0 + d*.37, (c-.5)*.165, k/len(ORDER)))
def rune_field(X, Y):
    """distance to nearest stroke and that stroke's order"""
    dist, order = np.full(X.shape, 9.0), np.zeros(X.shape)
    for x0, y0, x1, y1, o in SEGS:
        dx, dy = x1-x0, y1-y0; t = np.clip(((X-x0)*dx + (Y-y0)*dy)/(dx*dx+dy*dy), 0, 1)
        d = np.hypot(X-x0-t*dx, Y-y0-t*dy); m = d < dist; dist[m] = d[m]; order[m] = o
    return dist, order

# ---------- helpers ----------
def mesh(name, verts, faces, mat, attrs=None, sharp=35):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    for k, a in (attrs or {}).items():
        at = me.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", np.asarray(a, np.float32).ravel())
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat); return ob
def grid_faces(nu, nv, wrap=False, off=0):
    return [(off+i*nv+j, off+(i+1)*nv+j, off+(i+1)*nv+(j+1) % nv, off+i*nv+(j+1) % nv)
            for i in range(nu-1) for j in range(nv if wrap else nv-1)]
def loft(name, rings, mat, attrs=None, cap=True, sharp=35):
    nu, nv = rings.shape[:2]; verts = list(rings.reshape(-1, 3)); faces = grid_faces(nu, nv, True)
    if cap: faces += [tuple(range(nv))[::-1], tuple(range((nu-1)*nv, nu*nv))]
    return mesh(name, verts, faces, mat, attrs, sharp)

# ---------- blade ----------
def blade(mat):
    nx, nv = (900, 141) if DRAFT else (2600, 301)
    xs = np.linspace(0, 8.9, nx); v = np.linspace(-1, 1, nv); X, V = np.meshgrid(xs, v, indexing="ij")
    w = .29 - .085*smooth(0, 7.4, X); point = np.clip((8.9-X)/1.5, 0, 1); w = w*(1-(1-point)**2.0)**.62 + .0008
    nick = sum(s*np.exp(-((X-p)/.035)**2) for p, s in ((2.35, .016), (5.1, .011), (5.22, .008), (6.9, .013)))
    W = w - nick*smooth(.9, 1.0, V*1.0)
    Y = V*W
    t = (.056 - .032*smooth(0, 8.9, X))
    z = .0025 + (t-.0025)*np.clip((1-np.abs(V))/.34, 0, 1)**.85 + t*.16*(1-np.abs(V))
    fw = .105; ful = np.clip(1-(Y/fw)**2, 0, 1)**.5 * smooth(.12, .4, X) * (1-smooth(6.7, 7.2, X))
    z -= .02*ful
    dist, order = rune_field(X, Y)
    jitter = (fbm(X*55, Y*55, 3, 3)-.5)*.004                       # hand-chiselled edge, not a vector line
    groove = 1 - smooth(.008, .0145, dist + jitter)
    z -= .0085*groove
    pit = smooth(.70, .82, fbm(X*26, Y*26, 4, 11)) * (.35 + .65*ful)
    z -= .0014*pit; z += (fbm(X*3.2, Y*9, 4, 5)-.5)*.0018           # hammer unevenness
    edge = smooth(.66, .74, np.abs(V))
    attrs = dict(groove=groove, order=order, edge=edge, fuller=ful, pit=pit)
    top = np.stack([X, Y, z], -1).reshape(-1, 3); bot = np.stack([X, Y, -z], -1).reshape(-1, 3)
    n = nx*nv; verts = np.concatenate([top, bot])
    faces = grid_faces(nx, nv) + [f[::-1] for f in grid_faces(nx, nv, off=n)]
    for j in (0, nv-1):
        faces += [(i*nv+j, (i+1)*nv+j, n+(i+1)*nv+j, n+i*nv+j) for i in range(nx-1)]
    faces += [(j, j+1, n+j+1, n+j) for j in range(nv-1)]
    return mesh("Blade", verts, faces, mat, {k: np.concatenate([a.ravel(), a.ravel()*(0 if k == "groove" else 1)]) for k, a in attrs.items()})

# ---------- hilt ----------
def guard(mat):
    ny, nr = 241, 64; ys = np.linspace(-1.12, 1.12, ny); a = np.linspace(0, 2*math.pi, nr, endpoint=False)
    Y, A = np.meshgrid(ys, a, indexing="ij"); s = np.abs(Y)/1.12
    rx = .15 - .075*s + .075*np.exp(-((s-.93)/.055)**2); rz = .135 - .075*s + .06*np.exp(-((s-.93)/.055)**2)
    rx += .07*np.exp(-(s/.17)**4); rz += .035*np.exp(-(s/.17)**4)
    groove = np.exp(-((s-.83)/.012)**2) + np.exp(-((s-.25)/.012)**2); rx -= .012*groove; rz -= .012*groove
    end = np.clip((1-s)/.025, .02, 1)**.5; rx *= end; rz *= end
    p = .62; c, sn = np.cos(A), np.sin(A)
    X = -.09 + .3*s**2.4 + rx*np.sign(c)*np.abs(c)**p; Z = rz*np.sign(sn)*np.abs(sn)**p
    Z += (fbm(Y*40, A*6, 4, 2)-.5)*.006
    return loft("Guard", np.stack([X, Y, Z], -1), mat, dict(cavity=np.clip(groove, 0, 1).ravel()))
def grip(leather, bronze):
    nx, nr = 420, 96; xs = np.linspace(-2.05, -.2, nx); a = np.linspace(0, 2*math.pi, nr, endpoint=False)
    X, A = np.meshgrid(xs, a, indexing="ij"); u = (X+2.05)/1.85
    swell = 1 + .09*np.sin(u*math.pi)
    phase = (X*9.0 + A/(2*math.pi)) % 1.0
    wrap = np.clip(np.sin(phase*math.pi), 0, 1)**.35
    r = 1 + .085*(wrap-.7) + (fbm(X*14, A*5, 4, 9)-.5)*.035
    Y = np.cos(A)*.135*swell*r; Z = np.sin(A)*.112*swell*r
    loft("Grip", np.stack([X, Y, Z], -1), leather, dict(cavity=(1-wrap).ravel()), sharp=50)
    for x0, rad in ((-.23, 1.0), (-2.02, .97)):
        prof = [(-.075, .146), (-.06, .166), (-.035, .162), (-.025, .150), (.025, .150), (.035, .162), (.06, .166), (.075, .146)]
        rings = np.array([[(x0+dx, math.cos(t)*rr*rad, math.sin(t)*rr*rad*.84) for t in np.linspace(0, 2*math.pi, 96, endpoint=False)] for dx, rr in prof])
        loft("Ferrule", rings, bronze)
def pommel(bronze, steel):
    cx = -2.42; nr = 128; a = np.linspace(0, 2*math.pi, nr, endpoint=False)
    prof = [(.02, -.15), (.09, -.148), (.13, -.135), (.15, -.108), (.20, -.10), (.23, -.125), (.29, -.122), (.325, -.085), (.34, 0),
            (.325, .085), (.29, .122), (.23, .125), (.20, .10), (.15, .108), (.13, .135), (.09, .148), (.02, .15)]
    rings = np.array([[(cx + math.cos(t)*r, math.sin(t)*r, z) for t in a] for r, z in prof])
    loft("Pommel", rings, bronze)
    for sign in (1, -1):                                       # peen block
        pass
    rings = np.array([[(x, math.cos(t)*rr, math.sin(t)*rr) for t in a] for x, rr in ((-2.84, .012), (-2.83, .05), (-2.79, .07), (-2.74, .085))])
    loft("Peen", rings, steel)

# ---------- materials ----------
class M:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree
        self.b = self.t.nodes["Principled BSDF"]; self.co = self.n("ShaderNodeTexCoord").outputs["Object"]
    def n(self, k, **kw):
        x = self.t.nodes.new(k)
        for a, b in kw.items(): setattr(x, a, b)
        return x
    def put(self, s, v):
        if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
        elif isinstance(v, tuple): s.default_value = (*v, 1) if len(s.default_value) == 4 else v
        else: s.default_value = v
    def attr(self, name): return self.n("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]
    def math(self, op, a, b=0.0):
        x = self.n("ShaderNodeMath", operation=op); self.put(x.inputs[0], a); self.put(x.inputs[1], b); return x.outputs[0]
    def mix(self, a, b, f):
        x = self.n("ShaderNodeMix", data_type="RGBA"); self.put(x.inputs[0], f); self.put(x.inputs[6], a); self.put(x.inputs[7], b); return x.outputs[2]
    def rng(self, x, lo, hi, a=0.0, b=1.0):
        r = self.n("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        self.put(r.inputs["Value"], x); r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi
        r.inputs["To Min"].default_value = a; r.inputs["To Max"].default_value = b; return r.outputs["Result"]
    def noise(self, scale, stretch=(1, 1, 1), detail=6.0, rough=.6):
        v = self.n("ShaderNodeVectorMath", operation="MULTIPLY"); self.put(v.inputs[0], self.co); v.inputs[1].default_value = stretch
        x = self.n("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail
        x.inputs["Roughness"].default_value = rough; self.put(x.inputs["Vector"], v.outputs[0]); return x.outputs["Fac"]
    def bump(self, height, dist, base=None):
        x = self.n("ShaderNodeBump"); x.inputs["Distance"].default_value = dist; self.put(x.inputs["Height"], height)
        if base is not None: self.put(x.inputs["Normal"], base)
        return x.outputs[0]

def mat_blade():
    m = M("Steel")
    scratch = m.math("MAXIMUM", m.rng(m.noise(1.0, (1.5, 260, 1), 2), .60, .72), m.rng(m.noise(1.0, (45, 160, 1), 1), .66, .74))
    layers = m.rng(m.noise(1.0, (.9, 16, 1), 8, .72), .42, .58)          # faint folded-steel grain
    stain = m.rng(m.noise(2.6, detail=10, rough=.72), .52, .72)
    grime = m.math("MAXIMUM", m.math("MULTIPLY", stain, m.rng(m.attr("edge"), 0, 1, .85, .15)), m.attr("pit"))
    col = m.mix((.19, .197, .205), (.34, .343, .345), layers)
    col = m.mix(col, (.115, .085, .062), m.math("MULTIPLY", grime, .8))
    col = m.mix(col, (.56, .575, .59), m.attr("edge"))
    groove = m.attr("groove"); col = m.mix(col, (.010, .012, .016), groove)
    m.put(m.b.inputs["Base Color"], col); m.b.inputs["Metallic"].default_value = 1
    rough = m.math("ADD", m.rng(m.attr("edge"), 0, 1, .33, .17), m.math("MULTIPLY", grime, .25))
    rough = m.math("ADD", rough, m.math("ADD", m.math("MULTIPLY", scratch, -.09), m.math("MULTIPLY", groove, .22)))
    m.put(m.b.inputs["Roughness"], m.math("ADD", rough, m.rng(m.noise(9), .3, .7, -.05, .06)))
    m.b.inputs["Anisotropic"].default_value = .45
    tan = m.n("ShaderNodeCombineXYZ"); tan.inputs[0].default_value = 1; m.put(m.b.inputs["Tangent"], tan.outputs[0])
    m.put(m.b.inputs["Normal"], m.bump(scratch, -.0006, m.bump(m.noise(48), .0012)))
    # living energy: fills the letters from the guard outwards, liquid and uneven, fading at the writing tip
    written = m.rng(m.attr("order"), .66, .9, 1.0, 0.0)
    flow = m.rng(m.noise(7.5, (1, 2.4, 1), 5), .38, .68, .12, 1.0)
    core = m.math("POWER", groove, 3.0)
    e = m.math("MULTIPLY", m.math("MULTIPLY", core, written), flow)
    m.put(m.b.inputs["Emission Color"], m.mix((.015, .22, .42), (.22, .80, 1.0), m.rng(e, .55, 1.0)))
    m.put(m.b.inputs["Emission Strength"], m.math("MULTIPLY", e, 9.0))
    return m.m
def mat_bronze():
    m = M("Bronze")
    wear = m.rng(m.n("ShaderNodeNewGeometry").outputs["Pointiness"], .49, .56)
    pat = m.math("MAXIMUM", m.rng(m.noise(5, detail=12, rough=.7), .47, .66), m.attr("cavity"))
    pat = m.math("MULTIPLY", pat, m.rng(wear, 0, 1, 1.0, .15))
    col = m.mix(m.mix((.20, .115, .05), (.56, .38, .17), wear), (.035, .042, .03), pat)
    m.put(m.b.inputs["Base Color"], col); m.put(m.b.inputs["Metallic"], m.rng(pat, 0, 1, 1.0, .25))
    m.put(m.b.inputs["Roughness"], m.math("ADD", m.rng(pat, 0, 1, .27, .68), m.rng(m.noise(26), .3, .7, -.07, .08)))
    m.put(m.b.inputs["Normal"], m.bump(m.noise(22, detail=8), .006, m.bump(m.noise(90), .0015)))
    return m.m
def mat_leather():
    m = M("Leather")
    vor = m.n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vor.inputs["Scale"].default_value = 42; m.put(vor.inputs["Vector"], m.co)
    grain = m.rng(vor.outputs["Distance"], 0, .12)
    worn = m.math("MULTIPLY", m.rng(m.attr("cavity"), 0, .35, 1.0, 0.0), m.rng(m.noise(3.5), .45, .65))
    col = m.mix(m.mix((.030, .013, .007), (.075, .032, .015), m.noise(11)), (.17, .085, .040), worn)
    col = m.mix(col, (.008, .005, .004), m.rng(m.attr("cavity"), .3, .8))
    m.put(m.b.inputs["Base Color"], col); m.put(m.b.inputs["Roughness"], m.rng(worn, 0, 1, .58, .34))
    m.put(m.b.inputs["Normal"], m.bump(grain, .0045, m.bump(m.noise(70), .002)))
    return m.m
def mat_stone():
    m = M("Slate")
    col = m.mix((.006, .007, .009), (.034, .036, .040), m.rng(m.noise(1.3, detail=12, rough=.7), .35, .68))
    col = m.mix(col, (.11, .105, .095), m.rng(m.noise(34), .66, .74))
    frost = m.math("MULTIPLY", m.attr("frost"), m.rng(m.noise(38, detail=6, rough=.75), .52, .72))
    col = m.mix(col, (.46, .52, .60), frost)
    m.put(m.b.inputs["Base Color"], col); m.put(m.b.inputs["Roughness"], m.rng(m.noise(3), .35, .65, .52, .82))
    m.put(m.b.inputs["Normal"], m.bump(m.noise(4.5, detail=15, rough=.70), .10, m.bump(frost, .012)))
    return m.m

def slab(mat, z0):
    n = 240 if DRAFT else 560
    xs, ys = np.linspace(-9, 15, n), np.linspace(-11, 11, n); X, Y = np.meshgrid(xs, ys, indexing="ij")
    h = fbm(X*.33+3, Y*.33, 6, 21)
    steps = np.floor(h*11)/11; h2 = h*.35 + steps*.65                          # layered cleavage of slate
    Z = z0 + (h2-.5)*1.25 - .05
    crack = 1-smooth(0, .012, np.abs(fbm(X*.5, Y*.5, 5, 31)-.5)); Z -= .05*crack
    near = np.exp(-((Y/1.3)**2)) * smooth(-4, -2.5, X) * (1-smooth(9, 11, X))
    Z = Z*(1-near*.75) + (z0-.05 + (h2-.5)*.1 - .05*crack)*near*.75          # flatter where the sword lies
    frost = smooth(.60, .86, fbm(X*.9, Y*.9, 6, 41)) * smooth(.45, .75, fbm(X*7, Y*7, 4, 43))*.8
    mesh("Slab", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n), mat, dict(frost=frost.ravel()), 50)

def area(name, loc, target, size, power, color):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = power; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o)

def camera(loc, target, lens, roll, fstop, focus, w, h, path, samples):
    sc = bpy.context.scene; c = bpy.data.cameras.new("c"); c.lens = lens; c.sensor_fit = "AUTO"
    c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus)-Vector(loc)).length
    o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); o.location = loc
    q = (Vector(target)-Vector(loc)).to_track_quat("-Z", "Y")
    from mathutils import Quaternion
    o.rotation_euler = (q @ Quaternion((0, 0, 1), math.radians(roll))).to_euler(); sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = (w//3, h//3) if DRAFT else (w, h)
    sc.cycles.samples = 24 if DRAFT else samples; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    print("rendered", path, flush=True)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    steel, bronze, leather = mat_blade(), mat_bronze(), mat_leather()
    blade(steel); guard(bronze); grip(leather, bronze); pommel(bronze, bronze)
    slab(mat_stone(), -.30)
    sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -.25
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/interior.exr"))
    mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(110)); tc = t.nodes.new("ShaderNodeTexCoord")
    t.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); t.links.new(mp.outputs[0], env.inputs["Vector"])
    bg = t.nodes["Background"]; t.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .42
    area("key", (7.5, 5.5, 3.6), (2.5, 0, 0), 1.8, 470, (1.0, .76, .52))       # low warm key rakes across the relief
    area("fill", (-4, -5, 6), (2, 0, 0), 7, 170, (.45, .66, 1.0))
    area("strip", (3, 3.2, 5.2), (3, 0, 0), 1.0, 55, (.85, .9, 1.0))
    # full sword, portrait: the blade runs from lower left to upper right
    camera((3.0, -5.0, 24.0), (3.05, 0, 0), 76, -61, 2.8, (3.0, 0, .05), 1200, 1600, OUT/"living_rune_full.png", 72)
    camera((-1.5, -3.6, 3.9), (.75, 0, 0), 62, -24, .55, (.6, -.05, .1), 1600, 1100, OUT/"living_rune_close.png", 96)

if __name__ == "__main__":
    main()
