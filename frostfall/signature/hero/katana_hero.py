"""Frostfall hero asset: frost katana with a layered spell effect, modelled from code and path traced in Cycles.
python katana_hero.py <out_dir> [--draft]"""
import math, pathlib, sys
import numpy as np, bpy
from mathutils import Vector, Quaternion
from living_rune_hero import OUT, DRAFT, M, mesh, loft, grid_faces, fbm, smooth, area, mat_bronze
rng = np.random.default_rng(3)

# blade runs along +Z, edge towards +X, flat faces +-Y
HABAKI, TIP = 0.0, 7.1
def sori(z):
    """Katana curve: the cutting edge (+X) is the convex side, the tip sweeps back towards the spine.
    The same arc runs on into the grip."""
    return -0.70*(np.clip(z, -3.0, TIP*1.08)/TIP)**2
def half_width(z):
    w = .160 - .050*np.clip(z/TIP, 0, 1)
    k = np.clip((TIP-z)/.42, 0, 1)                                                   # kissaki
    return w*np.where(z > TIP-.42, np.sqrt(np.clip(1-(1-k)**2, 0, 1)), 1.0)

def blade(mat):
    nz, nu = (700, 90) if DRAFT else (1900, 180)
    Z = np.linspace(0, TIP, nz)[:, None]*np.ones((1, nu)); u = np.linspace(0, 1, nu)[None, :]*np.ones((nz, 1))   # 0 spine .. 1 edge
    hw = half_width(Z) + .0006; spine = sori(Z) - (.160 - .050*Z/TIP)
    X = spine + u*2*hw
    T = (.036 - .016*Z/TIP)*np.clip((TIP-Z)/.5, .05, 1)**.5
    ridge = .42
    th = np.where(u < ridge, .72 + .28*smooth(0, ridge, u), np.clip((1-u)/(1-ridge), 0, 1)**.9)
    th = np.where(u < .03, th*(.55+u/.066), th)
    Yt = T*th + .0004
    Yt -= .006*np.exp(-((u-.22)/.07)**2)*smooth(.25, .5, Z)*(1-smooth(5.4, 6.2, Z))  # groove (bohi)
    # hamon: irregular clove-shaped temper line near the edge
    line = .70 + .085*(fbm(Z*3.4, Z*0+1.3, 4, 51)-.5)*2 + .035*np.sin(Z*11 + 4*fbm(Z*1.7, Z*0, 3, 52))
    hamon = smooth(-.035, .05, u-line); misty = np.exp(-((u-line)/.045)**2)
    attrs = dict(hamon=hamon, misty=misty, along=Z/TIP, ji=smooth(ridge-.01, ridge+.01, u))
    top = np.stack([X, Yt, Z], -1).reshape(-1, 3); bot = np.stack([X, -Yt, Z], -1).reshape(-1, 3); n = nz*nu
    faces = grid_faces(nz, nu) + [f[::-1] for f in grid_faces(nz, nu, off=n)]
    for j in (0, nu-1): faces += [(i*nu+j, (i+1)*nu+j, n+(i+1)*nu+j, n+i*nu+j) for i in range(nz-1)]
    for i in (0, nz-1): faces += [(i*nu+j, i*nu+j+1, n+i*nu+j+1, n+i*nu+j) for j in range(nu-1)]
    return mesh("Blade", np.concatenate([top, bot]), faces, mat, {k: np.concatenate([a.ravel()]*2) for k, a in attrs.items()}, 24)

def mat_blade():
    m = M("Tamahagane")
    along = m.attr("along"); hamon = m.attr("hamon"); misty = m.attr("misty")
    grain = m.rng(m.noise(1.0, (30, 30, 3.2), 9, .7), .40, .60)                      # hada: folded grain
    col = m.mix((.15, .158, .17), (.25, .26, .275), grain)
    col = m.mix(col, (.40, .405, .41), m.math("SUBTRACT", 1.0, m.attr("ji")))
    col = m.mix(col, (.60, .62, .64), hamon)
    col = m.mix(col, (.80, .82, .85), m.math("MULTIPLY", misty, m.rng(m.noise(70, detail=3), .38, .62)))
    m.put(m.b.inputs["Base Color"], col); m.b.inputs["Metallic"].default_value = 1
    rough = m.rng(hamon, 0, 1, .16, .27); rough = m.math("ADD", rough, m.math("MULTIPLY", misty, .18))
    m.put(m.b.inputs["Roughness"], m.math("ADD", rough, m.rng(m.noise(1.0, (60, 60, 1.4), 2), .55, .7, 0, -.05)))
    m.put(m.b.inputs["Normal"], m.bump(m.noise(1.0, (90, 90, 2.5), 3), .00035))
    # frost creeping up from the guard: crystal cells with a ragged front
    vor = m.n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vor.inputs["Scale"].default_value = 34
    warp = m.n("ShaderNodeVectorMath", operation="MULTIPLY"); m.put(warp.inputs[0], m.co); warp.inputs[1].default_value = (1.5, 1, .42)
    jit = m.n("ShaderNodeVectorMath", operation="ADD"); m.put(jit.inputs[0], warp.outputs[0])
    nzv = m.n("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 7; nzv.inputs["Detail"].default_value = 8; m.put(nzv.inputs["Vector"], m.co)
    off = m.n("ShaderNodeVectorMath", operation="SCALE"); m.put(off.inputs[0], nzv.outputs["Color"]); off.inputs["Scale"].default_value = .22
    m.put(jit.inputs[1], off.outputs[0]); m.put(vor.inputs["Vector"], jit.outputs[0])
    front = m.math("ADD", along, m.math("MULTIPLY", m.math("SUBTRACT", m.noise(3.5, detail=8), .5), .9))
    frost = m.rng(front, .16, .46, 1.0, 0.0)
    vein = m.math("MULTIPLY", m.rng(vor.outputs["Distance"], 0, .028, 1.0, 0.0), m.rng(front, .22, .6, 1.0, 0.0))
    vein = m.math("MULTIPLY", vein, m.rng(m.noise(5.5, detail=4), .45, .65))
    col2 = m.mix(col, (.42, .54, .68), m.math("MULTIPLY", frost, m.rng(m.noise(30, detail=8, rough=.75), .48, .60)))
    m.put(m.b.inputs["Base Color"], col2)
    m.put(m.b.inputs["Emission Color"], (.12, .62, 1.0))
    glow_edge = m.math("MULTIPLY", misty, m.rng(m.noise(5, (1, 1, .5)), .42, .70))
    m.put(m.b.inputs["Emission Strength"], m.math("ADD", m.math("MULTIPLY", vein, 4.0), m.math("MULTIPLY", glow_edge, 1.3)))
    return m.m

def flat(name, color, rough, metal=0.0, bump=0.0, bscale=60):
    m = M(name); m.put(m.b.inputs["Base Color"], m.mix(tuple(c*.7 for c in color), tuple(min(1, c*1.2) for c in color), m.noise(14)))
    m.b.inputs["Metallic"].default_value = metal; m.put(m.b.inputs["Roughness"], m.rng(m.noise(9), .3, .7, rough-.08, rough+.1))
    if bump: m.put(m.b.inputs["Normal"], m.bump(m.noise(bscale, detail=8), bump))
    return m.m

def ring_stack(name, profile, mat, nr=96, sharp=35, off=0.0):
    a = np.linspace(0, 2*math.pi, nr, endpoint=False); c, s = np.cos(a), np.sin(a)
    rings = np.array([np.stack([off + rx*np.sign(c)*np.abs(c)**p, ry*np.sign(s)*np.abs(s)**p, np.full(nr, z)], -1) for z, rx, ry, p in profile])
    return loft(name, rings, mat, sharp=sharp)

def tsuba(iron, brass):
    nr, nrad = 192, 60; a = np.linspace(0, 2*math.pi, nr, endpoint=False); t = np.linspace(0, 1, nrad)
    T, A = np.meshgrid(t, a, indexing="ij")
    R = .385*(1 + .035*np.cos(6*A))                                                   # six-lobed, a snow flower
    inner = .12
    r = inner + (R-inner)*T
    X, Y = r*np.cos(A), r*np.sin(A)*.93
    relief = np.zeros_like(r)
    for k in range(6):                                                               # engraved frost boughs
        d = np.angle(np.exp(1j*(A - k*math.pi/3)))
        relief += np.exp(-((r*d)/.011)**2)*(r > .18)*(r < .335)
        for rr in (.22, .28): relief += np.exp(-(((r-rr) - np.abs(r*d)*.8)/.009)**2)*(np.abs(r*d) < .055)
    relief = np.clip(relief, 0, 1)
    h = .045 + .02*np.exp(-((T-.93)/.045)**2) - .012*relief + (fbm(X*30, Y*30, 4, 61)-.5)*.006
    h = np.where(T > .985, h*.6, h)
    for sign, z0 in ((1, -.09), (-1, -.09)):
        loft_pts = np.stack([X, Y, z0 + sign*h], -1)
        mesh("Tsuba", loft_pts.reshape(-1, 3), grid_faces(nrad, nr, True), iron, sharp=50)
    for idx in (0, nrad-1):
        rim = np.array([np.stack([X[idx], Y[idx], -.09 + s*h[idx]], -1) for s in (-1, 1)])
        mesh("TsubaRim", rim.reshape(-1, 3), grid_faces(2, nr, True), brass if idx else iron, sharp=50)

def handle(wrap, skin, iron, brass):
    ring_stack("Habaki", [(-.045, .186, .058, .5), (.30, .178, .052, .5), (.34, .165, .042, .6)], brass, off=-.004)
    ring_stack("Seppa", [(-.052, .225, .155, .9), (-.036, .225, .155, .9)], brass)
    ring_stack("Seppa2", [(-.146, .225, .155, .9), (-.128, .225, .155, .9)], brass)
    ring_stack("Fuchi", [(-.34, .196, .140, .75), (-.32, .208, .150, .75), (-.165, .208, .150, .75), (-.148, .196, .142, .75)], iron)
    z0, z1 = -2.45, -.34
    nz, nr = 700, 128; z = np.linspace(z0, z1, nz); a = np.linspace(0, 2*math.pi, nr, endpoint=False); Z, A = np.meshgrid(z, a, indexing="ij")
    waist = 1 - .07*np.sin((Z-z0)/(z1-z0)*math.pi)
    c, s = np.cos(A), np.sin(A)
    core = lambda k: np.stack([k*.180*waist*np.sign(c)*np.abs(c)**.8, k*.128*waist*np.sign(s)*np.abs(s)**.8, Z], -1)
    nodes = fbm(Z*60, A*26, 2, 71)
    loft("Samegawa", core(.93 + .07*smooth(.45, .7, nodes)), skin)                  # ray skin under the wrap
    # ito: two crossing flat cords leave diamond windows on the broad faces
    x = .180*np.sign(c)*np.abs(c)**.8; period, band = .34, .118
    k = np.ones_like(Z)*.93
    for sign in (1, -1):
        ph = ((Z + sign*x*np.sign(s+1e-9)*.82)/period) % 1.0; d = np.abs(ph-.5)*period
        cover = 1 - smooth(band*.5-.012, band*.5+.012, d)
        lift = 1.055 + .030*np.sin((Z - sign*x)/period*2*math.pi)*sign + .006*np.sin(d*330)
        k = np.maximum(k, .93 + cover*(lift-.93))
    k = np.where(np.abs(c) > .93, np.maximum(k, 1.05 + .012*np.sin(Z*190)), k)       # solid along the narrow sides
    loft("Ito", core(k), wrap, sharp=55)
    for zc, side in ((-1.02, 1), (-1.72, -1)):                                       # menuki
        ring_stack("Menuki", [(zc-.13, .004, .002, 1), (zc-.07, .034, .018, 1), (zc, .046, .026, 1), (zc+.07, .030, .016, 1), (zc+.13, .004, .002, 1)], brass, 40).location.y = side*.132
    ring_stack("Kashira", [(-2.64, .05, .03, 1), (-2.62, .14, .095, .8), (-2.57, .192, .136, .75), (-2.45, .198, .141, .75), (-2.43, .186, .132, .75)], iron)

# ---------- spell: ribbons, mist, ice shards, motes ----------
def emit_mat(name, color, strength, alpha_attr=True, noise_break=True):
    m = M(name); t = m.t; t.nodes.remove(m.b)
    em = m.n("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1); em.inputs["Strength"].default_value = strength
    tr = m.n("ShaderNodeBsdfTransparent"); mx = m.n("ShaderNodeMixShader")
    a = m.attr("alpha") if alpha_attr else 1.0
    if noise_break: a = m.math("MULTIPLY", a, m.rng(m.noise(2.6, (2.5, 2.5, 1), 6), .40, .66))
    m.put(mx.inputs[0], a); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"]); return m.m

def ribbon(mat, z0, z1, turns, phase, radius, width, n=420):
    s = np.linspace(0, 1, n); z = z0 + (z1-z0)*s
    ang = phase + turns*2*math.pi*s + .5*np.sin(s*9 + phase)
    r = radius*(.55 + .75*np.sin(s*math.pi)**.7) * (1 + .22*np.sin(s*23 + phase*3))
    c = np.stack([sori(z) + r*np.cos(ang), r*np.sin(ang)*.8, z], -1)
    tang = np.gradient(c, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    side = np.cross(tang, np.stack([np.cos(ang), np.sin(ang), np.zeros(n)], -1)); side /= np.linalg.norm(side, axis=1)[:, None]
    env = np.sin(s*math.pi)**.8; w = width*env*(.45 + .55*np.abs(np.sin(s*13 + phase)))
    across = np.array([-1, -.45, 0, .45, 1.0])
    pts = c[:, None, :] + side[:, None, :]*(w[:, None, None]*across[None, :, None])
    alpha = env[:, None]*np.array([0, .35, 1.0, .35, 0])[None, :]
    mesh("Ribbon", pts.reshape(-1, 3), grid_faces(n, 5), mat, dict(alpha=alpha.ravel()), 180)

def mist():
    me_z = np.linspace(-.1, TIP+.5, 24); a = np.linspace(0, 2*math.pi, 24, endpoint=False)
    rings = np.array([[(sori(z) + .62*math.cos(t), .5*math.sin(t), z) for t in a] for z in me_z])
    m = M("Mist"); t = m.t; t.nodes.remove(m.b)
    pv = m.n("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.0
    pv.inputs["Emission Color"].default_value = (.08, .42, 1.0, 1)
    geo = m.n("ShaderNodeSeparateXYZ"); m.put(geo.inputs[0], m.co)
    zt = m.math("DIVIDE", geo.outputs[2], TIP)
    cx = m.math("MULTIPLY", m.math("MULTIPLY", zt, zt), -.70)
    dx = m.math("SUBTRACT", geo.outputs[0], cx)
    d = m.math("SQRT", m.math("ADD", m.math("MULTIPLY", dx, dx), m.math("MULTIPLY", geo.outputs[1], geo.outputs[1])))
    # wisps drawn upwards: stretched turbulence eats into a soft column
    nz = m.noise(1.0, (4.2, 4.2, 1.15), 7, .66)
    dens = m.math("MULTIPLY", m.rng(d, .06, .55, 1.0, 0.0), m.rng(nz, .50, .72))
    dens = m.math("MULTIPLY", dens, m.math("MULTIPLY", m.rng(geo.outputs[2], -.1, .9), m.rng(geo.outputs[2], TIP-.6, TIP+.45, 1.0, 0.0)))
    m.put(pv.inputs["Emission Strength"], m.math("MULTIPLY", dens, 2.6))
    t.links.new(pv.outputs[0], t.nodes["Material Output"].inputs["Volume"])
    loft("MistBox", rings, m.m)

def shards(ice, mote):
    def octa(c, axis, length, w, mat):
        q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
        base = [(0, 0, length*.62), (w, 0, 0), (0, w*.55, 0), (-w*.8, 0, 0), (0, -w*.6, 0), (0, 0, -length*.38)]
        v = [tuple(Vector(c) + q @ Vector(p)) for p in base]
        f = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
        ob = mesh("Shard", v, f, mat, sharp=1)
        for p in ob.data.polygons: p.use_smooth = False
    for i in range(70):                                                              # shards spiral upward
        z = rng.uniform(0, TIP+.3); ang = z*2.3 + rng.normal(0, .5); r = rng.uniform(.28, .95)
        c = (float(sori(z)) + r*math.cos(ang), r*math.sin(ang)*.8, z)
        ln = float(rng.lognormal(-2.3, .55))
        octa(c, (-math.sin(ang)*.5, math.cos(ang)*.5, 1.0 + rng.normal(0, .3)), ln, ln*.17, ice)
    for i in range(260):
        z = rng.uniform(-.4, TIP+.8); r = abs(rng.normal(0, .42))+.08; ang = rng.uniform(0, 6.283)
        c = (float(sori(z)) + r*math.cos(ang), r*math.sin(ang), z); s = float(rng.lognormal(-5.6, .55))
        octa(c, (0, .1, 1), s*3.2, s, mote)

def ice_mat():
    m = M("Ice"); m.put(m.b.inputs["Base Color"], (.55, .80, .95)); m.put(m.b.inputs["Roughness"], .09)
    m.b.inputs["Transmission Weight"].default_value = .92; m.b.inputs["IOR"].default_value = 1.31
    m.put(m.b.inputs["Emission Color"], (.10, .50, 1.0)); m.b.inputs["Emission Strength"].default_value = .35
    return m.m

def camera(loc, target, lens, roll, fstop, focus, w, h, path, samples):
    sc = bpy.context.scene; c = bpy.data.cameras.new("c"); c.lens = lens
    c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus)-Vector(loc)).length
    o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = ((Vector(target)-Vector(loc)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))).to_euler(); sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = (w//3, h//3) if DRAFT else (w, h)
    sc.cycles.samples = 24 if DRAFT else samples; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    print("rendered", path, flush=True)

def bloom(path):
    """soft glow from the bright pixels only, so steel detail stays crisp"""
    from PIL import Image, ImageFilter, ImageChops
    im = Image.open(path).convert("RGB"); a = np.asarray(im, np.float32)/255
    lum = a @ np.array([.2, .6, .2]); blue = np.clip(a[..., 2]-a[..., 0], 0, 1)
    src = a*(smooth(.45, .95, lum)*np.clip(blue*3, 0, 1))[..., None]
    s = Image.fromarray((src*255).astype(np.uint8)); out = im
    for r, k in ((im.width*.006, .55), (im.width*.03, .45)):
        g = s.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v*k))
        out = ImageChops.screen(out, g)
    out.save(path)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    steel = mat_blade(); brass = mat_bronze()
    iron = flat("Iron", (.045, .04, .038), .45, 1.0, .004); wrap = flat("Silk", (.012, .022, .045), .62, 0, .0025, 150)
    skin = flat("Rayskin", (.62, .60, .54), .42, 0, .002, 90)
    blade(steel); tsuba(iron, brass); handle(wrap, skin, iron, brass)
    for ob in bpy.data.objects:                                                      # bend the grip along the blade's arc
        if ob.type == "MESH" and ob.name != "Blade" and not ob.name.startswith("Tsuba"):
            for v in ob.data.vertices:
                if v.co.z < 0: v.co.x += float(sori(v.co.z))
    core = emit_mat("RibbonCore", (.45, .85, 1.0), 5.0); soft = emit_mat("RibbonSoft", (.04, .30, 1.0), 2.4)
    for ph, turns, rad, wd in ((0.3, 2.3, .34, .020), (2.6, 1.7, .46, .012), (4.4, 2.9, .27, .009)): ribbon(core, -.25, TIP+.35, turns, ph, rad, wd)
    for ph, turns, rad, wd in ((1.2, 1.5, .40, .13), (3.7, 2.1, .32, .09)): ribbon(soft, -.2, TIP+.2, turns, ph, rad, wd)
    if "--shape" in sys.argv:
        sc.render.engine = "CYCLES"
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .36, .38, 1)
        area("k", (-4, -6, 6), (0, 0, 2), 3, 500, (1, 1, 1))
        for ob in list(bpy.data.objects):
            if ob.name.startswith("Ribbon"): bpy.data.objects.remove(ob)
        cam = bpy.data.cameras.new("o"); cam.type = "ORTHO"; cam.ortho_scale = 10.6
        o = bpy.data.objects.new("o", cam); sc.collection.objects.link(o); o.location = (2.4, -20, 0); sc.camera = o
        o.rotation_euler = (math.pi/2, 0, 0)
        o.location = (-.1, -20, 2.25); o.rotation_euler = (Quaternion((0, 1, 0), math.radians(90)) @ Quaternion((1, 0, 0), math.pi/2)).to_euler()
        sc.render.resolution_x, sc.render.resolution_y = 1600, 420; sc.cycles.samples = 32
        sc.render.filepath = str(OUT/"katana_shape.png"); bpy.ops.render.render(write_still=True); return
    mist(); shards(ice_mat(), emit_mat("Mote", (.55, .85, 1.0), 7.0, False, False))
    sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = .02
    sc.cycles.transparent_max_bounces = 24; sc.cycles.volume_step_rate = 1.0 if not DRAFT else 2.0
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/night.exr"))
    lp = t.nodes.new("ShaderNodeLightPath"); mix = t.nodes.new("ShaderNodeMixShader"); dark = t.nodes.new("ShaderNodeBackground")
    bg = t.nodes["Background"]; t.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .6
    dark.inputs[0].default_value = (.0022, .0038, .0085, 1)                          # camera sees deep night, steel reflects the HDRI
    t.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); t.links.new(bg.outputs[0], mix.inputs[1]); t.links.new(dark.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes["World Output"].inputs["Surface"])
    area("moon", (-4.5, -5, 7), (0, 0, 3), 1.4, 420, (.62, .76, 1.0))
    area("ember", (4.5, -3, -1.5), (0, 0, .5), 1.6, 190, (1.0, .62, .34))
    area("rim", (2.5, 4, 5), (0, 0, 3), 3.0, 420, (.30, .55, 1.0))
    area("sheet", (1.2, -6, 3.5), (0, 0, 3.5), 5.0, 55, (.85, .9, 1.0))
    for p, out in (((2.0, -23, 3.6), "katana_full.png"), ):
        camera(p, (-.25, 0, 2.45), 74, 27, 2.0, (0, 0, 2.4), 1200, 1600, OUT/out, 80)
    camera((1.9, -5.4, .9), (-.05, 0, .45), 66, 40, .5, (0, -.1, .2), 1600, 1100, OUT/"katana_close.png", 96)
    for n in ("katana_full.png", "katana_close.png"): bloom(OUT/n)

if __name__ == "__main__":
    main()
