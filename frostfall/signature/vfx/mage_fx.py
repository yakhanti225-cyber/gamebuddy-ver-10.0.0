"""Grounded frost-mage effects: ground sigil, ice ward, ice-lance attack. The robed figure is only a stand-in.
python mage_fx.py <out_dir> <circle|armor|attack> [--draft]"""
import math, pathlib, sys
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hero")); sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import living_rune_hero as R
from living_rune_hero import OUT, DRAFT, M, mesh, loft, grid_faces, fbm, smooth, area
import cold_vapour
SCENE = sys.argv[2]; rng = np.random.default_rng(9)

def cloth(name, col):
    m = M(name); m.put(m.b.inputs["Base Color"], m.mix(tuple(c*.7 for c in col), tuple(c*1.3 for c in col), m.noise(6)))
    m.put(m.b.inputs["Roughness"], .85); m.b.inputs["Sheen Weight"].default_value = .25
    m.put(m.b.inputs["Normal"], m.bump(m.noise(45, detail=8), .006)); return m.m

def tube(path, radii, mat, n=24):
    path = np.array(path, float); rings = []
    for i, (p, r) in enumerate(zip(path, radii)):
        t = path[min(i+1, len(path)-1)] - path[max(i-1, 0)]; t /= np.linalg.norm(t)
        s = np.cross(t, [0, 1, 0] if abs(t[1]) < .9 else [1, 0, 0]); s /= np.linalg.norm(s); u = np.cross(t, s)
        a = np.linspace(0, 2*math.pi, n, endpoint=False)
        rings.append(p + r*(np.cos(a)[:, None]*s + np.sin(a)[:, None]*u))
    return loft("Limb", np.array(rings), mat)

def mage(x=0.0, y=0.0, z=0.0, cast=(1.0, -.2, .15)):
    """stand-in caster, about 1.75 m (17.5 units -> scaled: 1 unit = 25 cm, 7 units tall)"""
    robe = cloth("Robe", (.012, .016, .028)); trim = cloth("Mantle", (.02, .018, .022)); wood = cloth("Staff", (.04, .022, .012))
    o = np.array([x, y, z]); nz, na = 90, 160; h = np.linspace(0, 4.9, nz); a = np.linspace(0, 2*math.pi, na, endpoint=False)
    H, A = np.meshgrid(h, a, indexing="ij"); base = np.interp(H, [0, 1.2, 2.6, 3.3, 4.2, 4.7, 4.9], [1.15, .86, .55, .60, .78, .45, .26])
    fold = 1 + (.13*np.sin(A*11 + H*.7) + .07*np.sin(A*23 - H*1.9))*smooth(3.0, .2, H) if False else 1 + (.12*np.sin(A*11 + H*.7) + .06*np.sin(A*23 - H*1.9))*(1-smooth(.4, 3.0, H))
    loft("RobeBody", np.stack([o[0] + base*fold*np.cos(A)*.85, o[1] + base*fold*np.sin(A), o[2] + H], -1), robe)
    loft("Mantle", np.stack([o[0] + np.interp(H[:30], [0, 4.9], [1, 1])*0 + np.interp(np.linspace(0, 1, 30), [0, .5, 1], [1.02, .74, .34])[:, None]*np.cos(A[:30])*.82,
                             o[1] + np.interp(np.linspace(0, 1, 30), [0, .5, 1], [1.12, .86, .36])[:, None]*np.sin(A[:30]),
                             o[2] + np.linspace(3.9, 5.1, 30)[:, None] + .08*np.sin(A[:30]*9)*np.linspace(1, 0, 30)[:, None]], -1), trim, cap=False)
    head = o + [0, 0, 5.55]
    tube([head + [0, 0, d] for d in np.linspace(-.52, .78, 20)], [.06 + .50*math.sin(math.pi*min(.94, u*.92+.04))**.6*(1-.55*max(0, u-.6)/.4) for u in np.linspace(0, 1, 20)], trim, 40)
    face = M("Shadow"); face.put(face.b.inputs["Base Color"], (.002, .002, .003)); face.put(face.b.inputs["Roughness"], 1.0)
    f = .40*np.array([math.copysign(1, cast[0]), -.35, 0])
    tube([head + f + [0, 0, d] for d in np.linspace(-.33, .25, 8)], [.02, .20, .27, .28, .27, .22, .12, .02], face.m, 20)
    d = np.array(cast)/np.linalg.norm(cast); sh = o + [0, -.62, 4.35]; el = sh + np.array([d[0]*.75, d[1]*.6 - .15, -.55]); hand = el + d*1.15 + [0, 0, .2]
    tube([sh, (sh+el)/2, el, (el+hand)/2, hand], [.27, .24, .23, .25, .30], robe)
    tube([hand, hand + d*.28], [.12, .07], trim)
    sh2 = o + [0, .65, 4.35]; h2 = o + [.55, 1.15, 3.1]
    tube([sh2, (sh2+h2)/2 + [0, .3, 0], h2], [.27, .23, .24], robe)
    tube([h2 + [.05, .1, -3.1], h2, h2 + [-.05, -.05, 3.2]], [.055, .075, .065], wood, 12)
    return hand + d*.4

def ice(name="Ice", rough=.07, frost=True):
    m = M(name); m.put(m.b.inputs["Base Color"], (.74, .86, .93)); m.b.inputs["Transmission Weight"].default_value = .97; m.b.inputs["IOR"].default_value = 1.31
    n = m.rng(m.noise(3.2, detail=10, rough=.72), .48, .72)
    m.put(m.b.inputs["Roughness"], m.math("ADD", rough, m.math("MULTIPLY", n, .34 if frost else .05)))
    m.put(m.b.inputs["Normal"], m.bump(m.noise(4.5, detail=4), .035, m.bump(m.noise(30), .004))); return m.m

def rime():
    m = M("Rime"); m.put(m.b.inputs["Base Color"], (.70, .78, .86)); m.put(m.b.inputs["Roughness"], .4); m.b.inputs["Transmission Weight"].default_value = .3; return m.m

def needles(points, normals, size, mat, name="Needles"):
    verts, faces = [], []
    for p, n in zip(points, normals):
        d = n + rng.normal(0, .55, 3); d /= np.linalg.norm(d); ln = float(rng.lognormal(math.log(size), .5)); w = ln*.17
        s = np.cross(d, rng.normal(0, 1, 3)); s /= np.linalg.norm(s); t = np.cross(d, s); j = len(verts)
        verts += [p+s*w, p-s*.5*w+t*.87*w, p-s*.5*w-t*.87*w, p+d*ln]; faces += [(j, j+1, j+3), (j+1, j+2, j+3), (j+2, j, j+3)]
    return mesh(name, verts, faces, mat, sharp=1)

def shard(c, axis, length, w, mat, sides=6):
    axis = Vector(axis).normalized(); q = Vector((0, 0, 1)).rotation_difference(axis); c = Vector(c)
    ang = [i/sides*2*math.pi + rng.normal(0, .18) for i in range(sides)]; rr = [w*rng.uniform(.6, 1.25) for _ in ang]
    v = []
    for z, k in ((-.5, .08), (-.34, .8), (.12, 1.0), (.3, .62)):
        v += [c + q @ Vector((math.cos(a)*r*k, math.sin(a)*r*k, z*length + rng.normal(0, .012)*length)) for a, r in zip(ang, rr)]
    v.append(c + q @ Vector((rng.normal(0, w*.2), rng.normal(0, w*.2), .5*length)))
    f = [(i*sides+j, i*sides+(j+1) % sides, (i+1)*sides+(j+1) % sides, (i+1)*sides+j) for i in range(3) for j in range(sides)]
    f += [(3*sides+j, 3*sides+(j+1) % sides, len(v)-1) for j in range(sides)] + [tuple(range(sides))[::-1]]
    return mesh("Shard", v, f, mat, sharp=12)

def ground():
    R.slab(R.mat_stone(), -.02)
    ob = bpy.data.objects["Slab"]; return BVHTree.FromPolygons([v.co for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons])

def on_ground(tree, x, y):
    hit = tree.ray_cast(Vector((float(x), float(y), 6)), Vector((0, 0, -1)))[0]
    return hit.z if hit else 0.0

# ---------- 1. sigil: frost grows along hand-laid strokes on the real stone ----------
def sigil_segments():
    seg = []
    def arc(r, a0, a1, w, n=64):
        a = np.radians(np.linspace(a0, a1, n))
        for i in range(n-1): seg.append((r*math.cos(a[i]), r*math.sin(a[i]), r*math.cos(a[i+1]), r*math.sin(a[i+1]), w))
    arc(3.9, 8, 152, .045); arc(3.9, 166, 281, .045); arc(3.9, 296, 357, .045)          # broken on purpose, three gaps
    arc(3.62, 30, 118, .018); arc(3.62, 190, 340, .018); arc(2.75, -40, 250, .030); arc(1.25, 70, 395, .022)
    order = [0, 3, 5, 1, 7, 2, 4, 6, 5, 0, 2, 7, 1, 4]
    for k, g in enumerate(order):
        t = math.radians(14 + k*25.4 + rng.normal(0, 1.5)); c = np.array([math.cos(t), math.sin(t)]); s = np.array([-c[1], c[0]])
        for (a, b), (d, e) in R.GLYPHS[g]:
            p = c*(2.92 + b*.55) + s*(a-.5)*.42; q = c*(2.92 + e*.55) + s*(d-.5)*.42; seg.append((*p, *q, .020))
    for t, r0, r1 in ((95, 1.25, 2.75), (215, 1.25, 3.62), (335, .4, 2.75)):             # three branching frost boughs
        a = math.radians(t); c = np.array([math.cos(a), math.sin(a)])
        seg.append((*(c*r0), *(c*r1), .030))
        for u in (.3, .55, .78):
            p = c*(r0 + (r1-r0)*u)
            for side in (1, -1):
                b = a + side*math.radians(60); seg.append((*p, *(p + np.array([math.cos(b), math.sin(b)])*(r1-r0)*.22*(1-u*.5)), .016))
    return seg

def circle(tree, centre):
    n = 500 if DRAFT else 1100; xs = np.linspace(-4.2, 4.2, n); X, Y = np.meshgrid(xs, xs, indexing="ij")
    dist = np.full(X.shape, 9.0)
    for x0, y0, x1, y1, w in sigil_segments():
        pad = w + .12; i0, i1 = np.searchsorted(xs, [min(x0, x1)-pad, max(x0, x1)+pad]); j0, j1 = np.searchsorted(xs, [min(y0, y1)-pad, max(y0, y1)+pad])
        x, y = X[i0:i1, j0:j1], Y[i0:i1, j0:j1]; dx, dy = x1-x0, y1-y0; t = np.clip(((x-x0)*dx + (y-y0)*dy)/(dx*dx+dy*dy+1e-9), 0, 1)
        dist[i0:i1, j0:j1] = np.minimum(dist[i0:i1, j0:j1], np.hypot(x-x0-t*dx, y-y0-t*dy) - w)
    ragged = dist + (fbm(X*9, Y*9, 4, 91)-.5)*.10 + (fbm(X*33, Y*33, 3, 92)-.5)*.035
    cover = 1 - smooth(-.012, .045, ragged); core = 1 - smooth(-.022, .004, dist + (fbm(X*20, Y*20, 3, 93)-.5)*.018)
    used = cover > .02
    q = used[:-1, :-1] | used[1:, :-1] | used[:-1, 1:] | used[1:, 1:]
    ids = -np.ones(X.shape, int); need = np.zeros(X.shape, bool)
    for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)): need[di:n-1+di, dj:n-1+dj] |= q
    ids[need] = np.arange(need.sum())
    pts = [(centre[0]+X[i, j], centre[1]+Y[i, j], on_ground(tree, centre[0]+X[i, j], centre[1]+Y[i, j]) + .004 + .018*cover[i, j]) for i, j in zip(*np.nonzero(need))]
    faces = [(ids[i, j], ids[i+1, j], ids[i+1, j+1], ids[i, j+1]) for i, j in zip(*np.nonzero(q))]
    m = M("SigilFrost"); c = m.attr("cover"); k = m.attr("core")
    m.put(m.b.inputs["Base Color"], (.62, .72, .84)); m.put(m.b.inputs["Roughness"], .55)
    m.put(m.b.inputs["Alpha"], m.math("MULTIPLY", c, m.rng(m.noise(28, detail=6), .34, .62, .25, 1.0)))
    m.put(m.b.inputs["Normal"], m.bump(m.noise(40, detail=8), .02))
    m.put(m.b.inputs["Emission Color"], (.10, .48, .85)); m.put(m.b.inputs["Emission Strength"], m.math("MULTIPLY", m.math("MULTIPLY", k, m.rng(m.noise(1.4), .40, .65)), 2.4))
    mesh("Sigil", pts, faces, m.m, dict(cover=cover[need], core=core[need]), 180)
    ii, jj = np.nonzero(cover > .8); pick = rng.choice(len(ii), min(len(ii), 2500 if DRAFT else 14000), replace=False)
    p = np.array([(centre[0]+X[ii[k], jj[k]], centre[1]+Y[ii[k], jj[k]], 0) for k in pick]); p[:, 2] = [on_ground(tree, a, b)+.015 for a, b, _ in p]
    needles(p, np.tile([0, 0, 1.0], (len(p), 1)), .035, rime())

# ---------- 2. ward: irregular ice plates locking together around the caster ----------
def ward(centre):
    mat = ice("Ward", .05)
    bm_seeds = 110; k = np.arange(bm_seeds) + .5; phi = np.arccos(1 - 2*k/bm_seeds); th = math.pi*(1+5**.5)*k
    seeds = np.stack([np.sin(phi)*np.cos(th), np.sin(phi)*np.sin(th), np.cos(phi)], -1) + rng.normal(0, .07, (bm_seeds, 3))
    seeds /= np.linalg.norm(seeds, axis=1)[:, None]
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    verts = np.array([v.co for v in bm.verts]); tris = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    cent = verts[tris].mean(1); cent /= np.linalg.norm(cent, axis=1)[:, None]
    cell = np.argmax(cent @ seeds.T, axis=1)
    radii = np.array([2.35, 2.35, 3.55])
    edge_pts, edge_n = [], []
    for c in range(bm_seeds):
        t = tris[cell == c]
        if len(t) == 0: continue
        used, inv = np.unique(t, return_inverse=True); v = verts[used]; s = seeds[c]
        # plates lock in from the ground up and from the casting side first; the rest are still arriving
        formed = s[2]*.75 - s[0]*.35 - s[1]*.55 + rng.normal(0, .12)
        if s[2] < -.78 or formed > .62: continue
        away = max(0.0, formed - .18)
        v = s + (v - s)*(.93 - away*.25)
        outer = v*radii*(1 + rng.normal(0, .008)) + s*away*1.3
        spin = rng.normal(0, away*.9, 3); o = outer.mean(0)
        outer = o + (outer - o) + np.cross(spin, outer - o)
        normal = s/radii; normal /= np.linalg.norm(normal)
        thick = .075*rng.uniform(.6, 1.3); inner = outer - normal*thick
        n = len(used); faces = [tuple(f) for f in inv.reshape(-1, 3)]
        edges = {}
        for f in faces:
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): edges[(a, b)] = True
        rim = [(a, b) for a, b in edges if (b, a) not in edges]
        faces += [tuple(n+i for i in f[::-1]) for f in faces] + [(b, a, n+a, n+b) for a, b in rim]
        mesh("Plate", np.concatenate([outer, inner]) + centre, faces, mat, sharp=40)
        for a, b in rim:
            for u in rng.random(3):
                p = outer[a]*(1-u) + outer[b]*u + centre; edge_pts.append(p); edge_n.append(normal)
    pick = rng.choice(len(edge_pts), min(len(edge_pts), 9000), replace=False)
    needles(np.array(edge_pts)[pick], np.array(edge_n)[pick], .030, rime())

# ---------- 3. attack: ice lances, their cold trails, and the hit ----------
def attack(start, target, tree):
    lance = ice("Lance", .09); frosty = rime()
    stone = R.mat_stone()
    n = 40; h = np.linspace(-.1, 5.0, n); a = np.linspace(0, 2*math.pi, 48, endpoint=False); H, A = np.meshgrid(h, a, indexing="ij")
    r = .78*(1 - .12*H/5)*(1 + .16*(fbm(A*2.2, H*1.7, 4, 95)-.5)*2)
    loft("Pillar", np.stack([target[0]+.75 + r*np.cos(A), target[1] + r*np.sin(A), H], -1), stone, dict(frost=(np.exp(-((H-target[2])/1.0)**2)*(np.cos(A) < -.3)).ravel()), sharp=30)
    d = target - start; d /= np.linalg.norm(d); trail = []
    for u, off in ((.74, (0, 0, 0)), (.55, (0, -.55, .55)), (.40, (0, .65, -.35)), (.26, (0, -.2, -.65))):
        c = start + (target-start)*u + np.array(off)
        shard(c, d + rng.normal(0, .012, 3), 1.7*rng.uniform(.85, 1.1), .15, lance, 7)
        for _ in range(3): shard(c - d*rng.uniform(.5, 1.0) + rng.normal(0, .14, 3), d + rng.normal(0, .15, 3), rng.uniform(.15, .4), .035, lance, 5)
        s = np.linspace(0, 1, 1500)[:, None]; trail.append(c - d*.8 - d*s*2.1 + rng.normal(0, .07, (1500, 3))*(1+s*1.5))
    hit = target.copy()
    for _ in range(230):                                                             # burst: fragments thrown back and out
        v = rng.normal(0, 1, 3); v /= np.linalg.norm(v); v[0] = -abs(v[0])*.8
        r = rng.lognormal(-.35, .55); p = hit + v*r + [0, 0, -.25*r*r]
        if p[2] < .1: continue
        L = float(rng.lognormal(-2.2, .6)); shard(p, v + rng.normal(0, .3, 3), L, L*.2, lance if L > .08 else frosty, 5)
    for k in range(7):                                                               # broken stumps embedded at the point of impact
        v = np.array([-1, rng.normal(0, .7), rng.normal(0, .7)]); v /= np.linalg.norm(v)
        shard(hit + v*.3, -v, rng.uniform(.5, .9), .10, lance, 6)
    p = hit + rng.normal(0, 1, (7000, 3))*[.06, .28, .34]; needles(p, np.tile([-1.0, 0, 0], (len(p), 1)), .07, frosty)
    cold_vapour.LO = np.array([start[0]-.6, -1.9, start[2]-2.6]); cold_vapour.HI = np.array([target[0]+.5, 1.9, start[2]+2.0])
    burst = hit + rng.normal(0, 1, (2500, 3))*[.2, .4, .45] - [.35, 0, 0]
    fog = cold_vapour.Vapour(np.concatenate(trail + [burst]), res=110 if DRAFT else 190)
    fog.domain_mesh(mesh, fog.make_material(M, 2.6))
    for i in range(14): fog.step()
    fog.upload()

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; tree = ground()
    if SCENE == "circle":
        circle(tree, (.0, 0)); mage(0, 0, on_ground(tree, 0, 0), (.8, -.6, -.35))
        cam, look, lens = (5.0, -14.5, 11.5), (0, -.2, 1.1), 52
    elif SCENE == "armor":
        mage(0, 0, on_ground(tree, 0, 0), (1.0, -.5, .1)); ward(np.array([0.1, 0, 3.0]))
        cam, look, lens = (7.0, -17.0, 6.0), (0, 0, 3.0), 60
    else:
        hand = mage(-5.2, 0, on_ground(tree, -5.2, 0), (1, -.12, .08))
        attack(np.array([hand[0]+.5, -.55, hand[2]]), np.array([5.0, -.4, 3.7]), tree)
        cam, look, lens = (-.4, -20.5, 5.2), (-.3, 0, 3.2), 56
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/night.exr"))
    bg = t.nodes["Background"]; t.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .55
    lp = t.nodes.new("ShaderNodeLightPath"); mix = t.nodes.new("ShaderNodeMixShader"); dark = t.nodes.new("ShaderNodeBackground")
    dark.inputs[0].default_value = (.006, .009, .015, 1); t.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    t.links.new(bg.outputs[0], mix.inputs[1]); t.links.new(dark.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], t.nodes["World Output"].inputs["Surface"])
    area("moon", (-7, -6, 12), (0, 0, 2), 2.5, 2300, (.70, .80, 1.0))
    area("back", (6, 8, 7), (0, 0, 3), 3.0, 2600, (.55, .70, 1.0))
    area("lamp", (10, -5, 2.5), (0, 0, 2.5), 1.5, 650, (1.0, .62, .34))
    c = bpy.data.cameras.new("c"); c.lens = lens; o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o
    o.location = cam; o.rotation_euler = (Vector(look)-Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    c.dof.use_dof = True; c.dof.aperture_fstop = 1.6; c.dof.focus_distance = (Vector(look)-Vector(cam)).length
    sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"; sc.cycles.transparent_max_bounces = 32; sc.cycles.max_bounces = 12
    sc.cycles.samples = 16 if DRAFT else 96; sc.cycles.adaptive_threshold = .02
    sc.render.resolution_x, sc.render.resolution_y = (640, 420) if DRAFT else (1600, 1050)
    sc.render.filepath = str(OUT/f"mage_{SCENE}.png"); bpy.ops.render.render(write_still=True); print("rendered", SCENE, flush=True)

if __name__ == "__main__":
    main()
