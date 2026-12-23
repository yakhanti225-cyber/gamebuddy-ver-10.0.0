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
    """A six-fold snow sigil with a clear hierarchy: rim, glyph band, star lattice, one central snow crystal."""
    seg = []
    P = lambda r, t: (r*math.cos(math.radians(t)), r*math.sin(math.radians(t)))
    def line(a, b, w): seg.append((*a, *b, w))
    def path(pts, w):
        for a, b in zip(pts[:-1], pts[1:]): line(a, b, w)
    def circ(r, w, c=(0, 0), a0=0, a1=360, n=180):
        path([(c[0]+P(r, t)[0], c[1]+P(r, t)[1]) for t in np.linspace(a0, a1, n)], w)
    circ(4.00, .026); circ(3.90, .007); circ(3.28, .014); circ(3.20, .005)
    for i in range(144):                                                       # fine graduation on the rim
        t = i*2.5; line(P(4.06, t), P(4.11 if i % 6 else 4.24, t), .005)
    order = [0, 3, 5, 1, 7, 2, 4, 6]
    for i in range(36):                                                        # one line of script
        t = i*10 + 5; c = np.array(P(1, t)); side = np.array([-c[1], c[0]])
        for (a, b), (d, e) in R.GLYPHS[order[(i*5) % 8]]:
            line(tuple(c*(3.40 + b*.38) + side*(a-.5)*.27), tuple(c*(3.40 + e*.38) + side*(d-.5)*.27), .009)
    for k in (0, 60):                                                          # two interlaced triangles, doubled
        for r, w in ((3.18, .011), (2.98, .005)):
            path([P(r, k+90+120*i) for i in range(4)], w)
    for i in range(6):
        t = 30 + i*60; c = P(3.18, t + 0)
        circ(.30, .009, P(2.62, t), n=48); circ(.20, .004, P(2.62, t), n=40)
        for u in range(6):                                                     # a tiny flake in each node
            q = P(2.62, t); e = P(.15, u*60 + t); line(q, (q[0]+e[0], q[1]+e[1]), .006)
    circ(1.95, .010); circ(1.86, .004)
    for i in range(12): circ(1.93*math.tan(math.radians(15)), .0045, P(1.93/math.cos(math.radians(15)), i*30), i*30+105, i*30+255, 40)
    for i in range(6):                                                         # the crystal: six dendrite arms
        t = 90 + i*60; o = np.array(P(1, t))
        line((0, 0), tuple(o*1.78), .019)
        for r, ln, w in ((.55, .34, .011), (.90, .46, .010), (1.25, .34, .008), (1.52, .20, .007)):
            for sd in (60, -60):
                e = np.array(P(ln, t+sd)); base = o*r; tip = base + e; line(tuple(base), tuple(tip), w)
                for f in (.45, .72):
                    m = base + e*f; line(tuple(m), tuple(m + np.array(P(ln*.28*(1-f*.5), t))), .005)
        path([tuple(o*1.78), P(1.62, t+4), P(1.50, t), P(1.62, t-4), tuple(o*1.78)], .007)
    path([P(.42, 60*i) for i in range(7)], .009); path([P(.30, 30+60*i) for i in range(7)], .005)
    return seg

def circle(tree, centre):
    """thin precise lines of light on the stone, with feathery frost creeping out from them"""
    n = 700 if DRAFT else 1500; xs = np.linspace(-4.5, 4.5, n); X, Y = np.meshgrid(xs, xs, indexing="ij")
    dist = np.full(X.shape, 9.0)
    for x0, y0, x1, y1, w in sigil_segments():
        pad = .42; i0, i1 = np.searchsorted(xs, [min(x0, x1)-pad, max(x0, x1)+pad]); j0, j1 = np.searchsorted(xs, [min(y0, y1)-pad, max(y0, y1)+pad])
        x, y = X[i0:i1, j0:j1], Y[i0:i1, j0:j1]; dx, dy = x1-x0, y1-y0; t = np.clip(((x-x0)*dx + (y-y0)*dy)/(dx*dx+dy*dy+1e-9), 0, 1)
        dist[i0:i1, j0:j1] = np.minimum(dist[i0:i1, j0:j1], np.hypot(x-x0-t*dx, y-y0-t*dy) - w)
    core = 1 - smooth(-.004, .007, dist); halo = np.exp(-np.maximum(dist, 0)/.035)
    wx = X + (fbm(X*3, Y*3, 4, 94)-.5)*.35; wy = Y + (fbm(X*3, Y*3, 4, 95)-.5)*.35
    fern = (1 - smooth(.0, .09, np.abs(fbm(wx*7, wy*7, 4, 96)-.5))) * np.exp(-np.maximum(dist, 0)/.11) * smooth(.40, .62, fbm(X*1.3, Y*1.3, 4, 97))
    cover = np.clip(np.maximum(core, fern*.55) + halo*.10, 0, 1)
    used = cover > .02; q = used[:-1, :-1] | used[1:, :-1] | used[:-1, 1:] | used[1:, 1:]
    need = np.zeros(X.shape, bool)
    for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)): need[di:n-1+di, dj:n-1+dj] |= q
    ids = -np.ones(X.shape, int); ids[need] = np.arange(need.sum())
    pts = [(centre[0]+X[i, j], centre[1]+Y[i, j], on_ground(tree, centre[0]+X[i, j], centre[1]+Y[i, j]) + .022) for i, j in zip(*np.nonzero(need))]
    faces = [(ids[i, j], ids[i+1, j], ids[i+1, j+1], ids[i, j+1]) for i, j in zip(*np.nonzero(q))]
    m = M("SigilLight"); c = m.attr("cover"); k = m.attr("core"); h = m.attr("halo")
    m.put(m.b.inputs["Base Color"], (.55, .68, .82)); m.put(m.b.inputs["Roughness"], .4); m.put(m.b.inputs["Alpha"], c)
    m.put(m.b.inputs["Emission Color"], m.mix((.05, .30, .75), (.62, .90, 1.0), k))
    breathe = m.rng(m.noise(.9), .35, .68, .6, 1.25)
    m.put(m.b.inputs["Emission Strength"], m.math("MULTIPLY", m.math("ADD", m.math("MULTIPLY", k, 3.2), m.math("MULTIPLY", h, .9)), breathe))
    mesh("Sigil", pts, faces, m.m, dict(cover=cover[need], core=core[need], halo=halo[need]), 180)
    ii, jj = np.nonzero(fern > .6); pick = rng.choice(len(ii), min(len(ii), 1500 if DRAFT else 7000), replace=False)
    p = np.array([(centre[0]+X[ii[k], jj[k]], centre[1]+Y[ii[k], jj[k]], 0) for k in pick]); p[:, 2] = [on_ground(tree, a, b)+.02 for a, b, _ in p]
    needles(p, np.tile([0, 0, 1.0], (len(p), 1)), .022, rime())

def flat_floor():
    """level dark flagstone so the drawing stays undistorted"""
    n = 260; xs = np.linspace(-14, 14, n); X, Y = np.meshgrid(xs, xs, indexing="ij")
    Z = (fbm(X*.7, Y*.7, 5, 98)-.5)*.03
    mesh("Slab", np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n), R.mat_stone(), dict(frost=np.zeros(X.size)), 60)
    ob = bpy.data.objects["Slab"]; return BVHTree.FromPolygons([v.co for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons])

# ---------- 2. ice ward: clear hexagonal panes joined into one thin wall in front of the player ----------
def wall(tree, x0=1.9):
    """flat-topped hexagons laid on a gently bowed surface facing +X; each pane is thin, bevelled and clear"""
    import bmesh
    R_ = .62; W = 3.35                                            # hex radius, half width of the wall
    def surf(y, z, depth=0.0): return Vector((x0 - .75*(y/W)**2 + depth, y, z))
    clear = M("Pane"); clear.put(clear.b.inputs["Base Color"], (.80, .93, 1.0)); clear.b.inputs["Transmission Weight"].default_value = 1.0
    clear.b.inputs["IOR"].default_value = 1.10
    clear.put(clear.b.inputs["Roughness"], clear.math("ADD", .008, clear.math("MULTIPLY", clear.rng(clear.noise(1.6, detail=8, rough=.7), .55, .72), .16)))
    clear.put(clear.b.inputs["Normal"], clear.bump(clear.noise(1.4, detail=2), .006))
    clear.put(clear.b.inputs["Emission Color"], (.22, .60, .95))
    clear.put(clear.b.inputs["Emission Strength"], clear.rng(clear.n("ShaderNodeLayerWeight").outputs["Facing"], .0, .9, .018, .07))
    glow = M("Seam"); glow.put(glow.b.inputs["Base Color"], (.55, .80, .95)); glow.put(glow.b.inputs["Roughness"], .15)
    glow.put(glow.b.inputs["Emission Color"], (.30, .72, 1.0))
    glow.put(glow.b.inputs["Emission Strength"], glow.rng(glow.noise(.8), .35, .68, .35, 2.2))
    frosty = rime(); foot_pts, foot_n = [], []
    dy, dz = 1.5*R_, math.sqrt(3)*R_
    for col in range(-4, 5):
        y = col*dy
        if abs(y) > W: continue
        for row in range(0, 8):
            z = dz*.5 + row*dz + (dz/2 if col % 2 else 0)
            top = 6.1 - 1.1*(abs(y)/W)**2 + rng.normal(0, .35)
            if z > top + .55: continue
            forming = max(0.0, z - (top - .15))                     # the last panes are still sliding into place
            k = max(.45, 1.0 - forming*.6); lift = forming*.35
            corners = [(y + math.cos(a)*R_*1.0*k, z + lift + math.sin(a)*R_*1.0*k) for a in np.radians(np.arange(0, 360, 60))]
            depth = rng.normal(0, .008) + forming*.06
            front = [surf(cy, cz, depth + .028) for cy, cz in corners]; back = [surf(cy, cz, depth - .028) for cy, cz in corners]
            bm = bmesh.new(); vf = [bm.verts.new(v) for v in front]; vb = [bm.verts.new(v) for v in back]
            bm.faces.new(vf); bm.faces.new(vb[::-1])
            for a in range(6): bm.faces.new([vf[a], vb[a], vb[(a+1) % 6], vf[(a+1) % 6]])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges], offset=.008, segments=2, affect="EDGES")
            me = bpy.data.meshes.new("Hex"); bm.to_mesh(me); bm.free(); me.materials.append(clear.m)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new("Hex", me))
            for a in range(6):                                       # thin lit seam around every pane
                tube([front[a].lerp(front[(a+1) % 6], t) + Vector((.004, 0, 0)) for t in (0, .5, 1)], [.011]*3, glow.m, 6)
            if row == 0:
                for _ in range(150 if DRAFT else 450):
                    u = rng.random()**3.5*.45; yy = y + rng.uniform(-R_, R_)*.95
                    foot_pts.append(np.array(surf(yy, .02 + u*dz*.75, .035))); foot_n.append(np.array([1.0, 0, .2]))
    needles(foot_pts, foot_n, .024, frosty)
    pane = ice("Foot", .06)
    for _ in range(70):
        y = rng.uniform(-W, W); x = x0 - .75*(y/W)**2 + rng.normal(0, .18); L = float(rng.lognormal(-1.25, .45))
        shard((x, y, on_ground(tree, x, y) + L*.28), (rng.normal(0, .35), rng.normal(0, .35), 1), L, L*.13, pane, 6)
    nb = 2500; y = rng.uniform(-W, W, nb)
    src = np.stack([x0 - .75*(y/W)**2 + rng.normal(0, .18, nb), y, rng.uniform(.05, .3, nb)], -1)
    cold_vapour.LO = np.array([x0-3.0, -4.4, -.1]); cold_vapour.HI = np.array([x0+2.2, 4.4, 2.4])
    fog = cold_vapour.Vapour(src, res=72 if DRAFT else 120); fog.domain_mesh(mesh, fog.make_material(M, .45))
    for i in range(18): fog.step()
    fog.upload()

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

def shrink(k, about):
    for o in bpy.data.objects:
        if o.name.startswith(("RobeBody", "Mantle", "Limb")):
            for v in o.data.vertices: v.co = Vector(about) + (v.co - Vector(about))*k

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; tree = flat_floor() if SCENE in ("circle", "armor") else ground()
    if SCENE == "attack": bpy.data.objects.remove(bpy.data.objects["Slab"]); tree = flat_floor()
    if SCENE == "circle":
        circle(tree, (.0, 0)); mage(0, 0, 0, (.8, -.6, -.35)); shrink(.62, (0, 0, 0))
        cam, look, lens = (0, -11.0, 17.0), (0, -.4, .4), 62
    elif SCENE == "armor":
        mage(-.6, 0, 0, (1.0, -.25, .1)); shrink(.92, (-.6, 0, 0)); wall(tree)
        cam, look, lens = (17.0, -8.6, 5.6), (.7, 0, 2.8), 62
    else:
        hand = mage(-5.2, 0, on_ground(tree, -5.2, 0), (1, -.12, .08))
        attack(np.array([hand[0]+.5, -.55, hand[2]]), np.array([5.0, -.4, 3.7]), tree)
        cam, look, lens = (-.4, -20.5, 5.2), (-.3, 0, 3.2), 56
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/night.exr"))
    bg = t.nodes["Background"]; t.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .55
    lp = t.nodes.new("ShaderNodeLightPath"); mix = t.nodes.new("ShaderNodeMixShader"); dark = t.nodes.new("ShaderNodeBackground")
    dark.inputs[0].default_value = (.006, .009, .015, 1); see = t.nodes.new("ShaderNodeMath"); see.operation = "MAXIMUM"; t.links.new(lp.outputs["Is Camera Ray"], see.inputs[0]); t.links.new(lp.outputs["Is Transmission Ray"], see.inputs[1]); t.links.new(see.outputs[0], mix.inputs[0])
    t.links.new(bg.outputs[0], mix.inputs[1]); t.links.new(dark.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], t.nodes["World Output"].inputs["Surface"])
    area("moon", (-7, -6, 12), (0, 0, 2), 2.5, 2300, (.70, .80, 1.0))
    area("back", (6, 8, 7), (0, 0, 3), 3.0, 2600, (.55, .70, 1.0))
    area("lamp", (10, -5, 2.5), (0, 0, 2.5), 1.5, 650, (1.0, .62, .34))
    if SCENE == "armor": area("through", (.6, -5.0, 5.5), (-.6, 0, 3.0), 2.0, 900, (.85, .9, 1.0))
    if SCENE == "armor":
        for lt in [o for o in bpy.data.objects if o.type == "LIGHT"]:          # keep the clear panes free of lamp reflections
            lt.visible_glossy = False; lt.visible_transmission = False
    c = bpy.data.cameras.new("c"); c.lens = lens; o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o
    o.location = cam; o.rotation_euler = (Vector(look)-Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    c.dof.use_dof = True; c.dof.aperture_fstop = 1.6 if SCENE == "attack" else 4.0; c.dof.focus_distance = (Vector(look)-Vector(cam)).length
    sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"; sc.cycles.transparent_max_bounces = 32; sc.cycles.max_bounces = 12
    sc.cycles.samples = 16 if DRAFT else 96; sc.cycles.adaptive_threshold = .02
    sc.render.resolution_x, sc.render.resolution_y = (640, 420) if DRAFT else (1600, 1050)
    sc.render.filepath = str(OUT/f"mage_{SCENE}.png"); bpy.ops.render.render(write_still=True); print("rendered", SCENE, flush=True)

if __name__ == "__main__":
    main()
