"""Frostfall frost-spell VFX only. Attaches to any blade model; renders on pure black (composite with Screen/Add).

python ff_frost_spell.py <out_dir> [--model sword.glb|.fbx|.obj] [--object Blade] [--frames 24] [--draft] [--blend]

Model convention: the blade is one object (default name "Blade"), Z up, tip towards +Z, guard end at the bottom.
Any scale works; the effect is sized from the blade length. Without --model a katana-shaped path is used.
Layers: thick energy ribbons, thin filaments, volumetric frost mist, rising ice shards, fine motes."""
import math, pathlib, sys
import numpy as np, bpy
from mathutils import Vector
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hero")); sys.dont_write_bytecode = True
from living_rune_hero import OUT, DRAFT, M, mesh, loft, grid_faces
from katana_hero import emit_mat

def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
MODEL, OBJ, FRAMES = arg("--model"), arg("--object", "Blade"), int(arg("--frames", 0))
REF = 7.1                                          # reference blade length the effect was designed at

def load_blade(path):
    ext = pathlib.Path(path).suffix.lower(); before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj": bpy.ops.wm.obj_import(filepath=path, up_axis="Z", forward_axis="Y")
    else: raise SystemExit("unsupported model type: " + ext)
    new = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    named = [o for o in new if o.name.lower().startswith(OBJ.lower())]
    if not named:
        raise SystemExit(f'no mesh named "{OBJ}" in the model; meshes found: {[o.name for o in new]}. Use --object.')
    ob = named[0]; bpy.context.view_layer.update()
    pts = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    return new, ob, pts

def centreline(pts):
    """mid line of the blade in slices along Z, fitted with cubics -> works for straight and curved blades"""
    z0, z1 = pts[:, 2].min(), pts[:, 2].max(); edges = np.linspace(z0, z1, 25); zs, xs, ys = [], [], []
    for a, b in zip(edges[:-1], edges[1:]):
        s = pts[(pts[:, 2] >= a) & (pts[:, 2] <= b)]
        if len(s) > 2:
            zs.append((a+b)/2); xs.append((s[:, 0].min()+s[:, 0].max())/2); ys.append((s[:, 1].min()+s[:, 1].max())/2)
    if len(zs) < 4:                                # very low-poly blade: straight line between the ends
        lo, hi = pts[pts[:, 2] < z0 + (z1-z0)*.05].mean(0), pts[pts[:, 2] > z1 - (z1-z0)*.05].mean(0)
        zs, xs, ys = np.linspace(z0, z1, 4), np.linspace(lo[0], hi[0], 4), np.linspace(lo[1], hi[1], 4)
    return z0, z1, np.polyfit(zs, xs, 3), np.polyfit(zs, ys, 3)

class Path:
    def __init__(self, z0, z1, px, py): self.z0, self.z1, self.px, self.py, self.k = z0, z1, px, py, (z1-z0)/REF
    def at(self, z):
        zc = np.clip(z, self.z0, self.z1)
        return np.polyval(self.px, zc), np.polyval(self.py, zc)

def ribbon(p, mat, lo, hi, turns, phase, radius, width, t, spin, n=420):
    k = p.k; s = np.linspace(0, 1, n); z = p.z0 + (lo + (hi-lo)*s)*k; cx, cy = p.at(z); tau = 2*math.pi*t*spin
    ang = phase + turns*2*math.pi*s - tau + .5*np.sin(s*9 + phase + tau)
    r = k*radius*(.55 + .75*np.sin(s*math.pi)**.7) * (1 + .22*np.sin(s*23 + phase*3 - tau*2))
    c = np.stack([cx + r*np.cos(ang), cy + r*np.sin(ang)*.8, z], -1)
    tang = np.gradient(c, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    side = np.cross(tang, np.stack([np.cos(ang), np.sin(ang), np.zeros(n)], -1)); side /= np.linalg.norm(side, axis=1)[:, None]
    env = np.sin(s*math.pi)**.8; w = k*width*env*(.45 + .55*np.abs(np.sin(s*13 + phase - tau*2)))
    pts = c[:, None, :] + side[:, None, :]*(w[:, None, None]*np.array([-1, -.45, 0, .45, 1.0])[None, :, None])
    mesh("Ribbon", pts.reshape(-1, 3), grid_faces(n, 5), mat, dict(alpha=(env[:, None]*np.array([0, .35, 1.0, .35, 0])[None, :]).ravel()), 180)

def mist(p, t):
    k = p.k; a = np.linspace(0, 2*math.pi, 24, endpoint=False); zs = np.linspace(p.z0 - .1*k, p.z1 + .5*k, 32)
    rings = np.array([[(p.at(z)[0] + .62*k*math.cos(u), p.at(z)[1] + .5*k*math.sin(u), z) for u in a] for z in zs])
    m = M("Mist"); nt = m.t; nt.nodes.remove(m.b)
    pv = m.n("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.0
    pv.inputs["Emission Color"].default_value = (.08, .42, 1.0, 1)
    sep = m.n("ShaderNodeSeparateXYZ"); m.put(sep.inputs[0], m.co); x, y, z = sep.outputs
    zc = m.math("MAXIMUM", m.math("MINIMUM", z, float(p.z1)), float(p.z0))
    def poly(c):
        v = float(c[0])
        for coef in c[1:]: v = m.math("ADD", m.math("MULTIPLY", v, zc), float(coef))
        return v
    dx, dy = m.math("SUBTRACT", x, poly(p.px)), m.math("SUBTRACT", y, poly(p.py))
    d = m.math("DIVIDE", m.math("SQRT", m.math("ADD", m.math("MULTIPLY", dx, dx), m.math("MULTIPLY", dy, dy))), k)
    zr = m.math("DIVIDE", m.math("SUBTRACT", z, float(p.z0)), k)                   # 0 .. REF along the blade
    # upward-drifting turbulence on a circle in 4D, so frame N wraps exactly to frame 0
    ang = 2*math.pi*t
    sc = m.n("ShaderNodeVectorMath", operation="MULTIPLY"); m.put(sc.inputs[0], m.co); sc.inputs[1].default_value = (4.2/k, 4.2/k, 1.15/k)
    off = m.n("ShaderNodeVectorMath", operation="ADD"); m.put(off.inputs[0], sc.outputs[0]); off.inputs[1].default_value = (0, 0, -1.3*math.cos(ang))
    nz = m.n("ShaderNodeTexNoise", noise_dimensions="4D"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 7
    nz.inputs["Roughness"].default_value = .66; nz.inputs["W"].default_value = 1.3*math.sin(ang); m.put(nz.inputs["Vector"], off.outputs[0])
    dens = m.math("MULTIPLY", m.rng(d, .06, .55, 1.0, 0.0), m.rng(nz.outputs["Fac"], .50, .72))
    dens = m.math("MULTIPLY", dens, m.math("MULTIPLY", m.rng(zr, -.1, .9), m.rng(zr, REF-.6, REF+.45, 1.0, 0.0)))
    m.put(pv.inputs["Emission Strength"], m.math("MULTIPLY", dens, 2.6/k))
    nt.links.new(pv.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    loft("Mist", rings, m.m)

def crystals(p, ice, mote, t):
    k = p.k; rng = np.random.default_rng(3); span = REF + 1.2
    def octa(c, axis, length, w, mat):
        q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
        base = [(0, 0, length*.62), (w, 0, 0), (0, w*.55, 0), (-w*.8, 0, 0), (0, -w*.6, 0), (0, 0, -length*.38)]
        ob = mesh("Shard", [tuple(Vector(c) + q @ Vector(v)) for v in base],
                  [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], mat, sharp=1)
        for f in ob.data.polygons: f.use_smooth = False
    for count, small in ((70, False), (260, True)):
        for i in range(count):
            u = (rng.random() + t) % 1.0; h = -.4 + u*span                        # rises one full span per loop
            fade = min(1.0, u*8, (1-u)*5)                                          # grows in at the guard, shrinks at the tip
            r = (abs(rng.normal(0, .42)) + .08) if small else rng.uniform(.28, .95)
            ang = rng.uniform(0, 6.283) + (0 if small else h*2.3); tilt = rng.normal(0, .3)
            size = float(rng.lognormal(-5.6, .55)) if small else float(rng.lognormal(-2.3, .55))
            z = p.z0 + h*k; cx, cy = p.at(z); c = (cx + r*k*math.cos(ang), cy + r*k*math.sin(ang)*.8, z)
            if fade <= .02: continue
            if small: octa(c, (0, .1, 1), size*3.2*k*fade, size*k*fade, mote)
            else: octa(c, (-math.sin(ang)*.5, math.cos(ang)*.5, 1.0 + tilt), size*k*fade, size*.17*k*fade, ice)

def bloom(path):
    from PIL import Image, ImageFilter, ImageChops
    im = Image.open(path).convert("RGB"); out = im
    a = np.asarray(im, np.float32)/255; lum = a @ np.array([.2, .6, .2])
    src = Image.fromarray((a*np.clip((lum-.35)/.5, 0, 1)[..., None]*255).astype(np.uint8))
    for r, gain in ((im.width*.006, .55), (im.width*.03, .45)):
        out = ImageChops.screen(out, src.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v*gain)))
    out.save(path)

def frame(t, path, size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    if MODEL:
        objs, blade, pts = load_blade(MODEL); p = Path(*centreline(pts))
        holdout = bpy.data.materials.new("Holdout"); holdout.use_nodes = True; nt = holdout.node_tree
        h = nt.nodes.new("ShaderNodeHoldout"); nt.links.new(h.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        for o in objs:                             # the model only masks the effect behind it
            o.data.materials.clear(); o.data.materials.append(holdout)
    else:
        z = np.linspace(0, REF, 40); p = Path(0.0, REF, np.polyfit(z, -.70*(z/REF)**2, 3), np.zeros(4))
    core = emit_mat("Core", (.45, .85, 1.0), 5.0); soft = emit_mat("Soft", (.04, .30, 1.0), 2.4)
    for ph, turns, rad, wd, spin in ((0.3, 2.3, .34, .020, 1), (2.6, 1.7, .46, .012, -1), (4.4, 2.9, .27, .009, 2)):
        ribbon(p, core, -.25, REF+.35, turns, ph, rad, wd, t, spin)
    for ph, turns, rad, wd in ((1.2, 1.5, .40, .13), (3.7, 2.1, .32, .09)): ribbon(p, soft, -.2, REF+.2, turns, ph, rad, wd, t, 1)
    mist(p, t)
    ice = emit_mat("Ice", (.40, .72, 1.0), 1.1, False, False); mote = emit_mat("Mote", (.55, .85, 1.0), 7.0, False, False)
    crystals(p, ice, mote, t)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True; sc.cycles.samples = samples
    sc.cycles.transparent_max_bounces = 24; sc.view_settings.view_transform = "Standard"
    cam = bpy.data.cameras.new("c"); cam.lens = 85; o = bpy.data.objects.new("c", cam); sc.collection.objects.link(o); sc.camera = o
    mid = (p.z0 + p.z1)/2; mx, my = p.at(mid)
    o.location = (mx, my - (p.z1-p.z0)*3.0, mid); o.rotation_euler = (math.pi/2, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.film_transparent = False
    if "--blend" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"ff_frost_spell.blend"))
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True); bloom(path)

def main():
    if FRAMES:
        from PIL import Image
        files = []
        for i in range(FRAMES):
            f = OUT / f"frame_{i:03d}.png"; frame(i/FRAMES, f, (360, 640), 12); files.append(f); print("frame", i, flush=True)
        ims = [Image.open(f).convert("RGB") for f in files]
        ims[0].save(OUT/"frost_spell_loop.gif", save_all=True, append_images=ims[1:], duration=70, loop=0)
        print("rendered", OUT/"frost_spell_loop.gif")
    else:
        frame(0.0, OUT/"frost_spell.png", (360, 640) if DRAFT else (1080, 1920), 24 if DRAFT else 80)
        print("rendered", OUT/"frost_spell.png")

if __name__ == "__main__":
    main()
