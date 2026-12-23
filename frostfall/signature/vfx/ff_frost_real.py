"""Grounded frost effect for a blade: hoarfrost needles, cold vapour that sinks (own fluid solver), a little ice dust.
No glow, no floating shapes: everything is lit by the scene like real ice and fog.

python ff_frost_real.py <out_dir> [--model sword.glb|.fbx|.obj] [--object Blade] [--res 160] [--frames 72]
                        [--stills 72] [--loop 56:72] [--draft]
Model convention: blade object "Blade", Z up, tip towards +Z. Without --model the Frostfall katana stands in."""
import math, pathlib, sys
import numpy as np, bpy
from mathutils import Vector, Matrix
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hero")); sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
from living_rune_hero import OUT, DRAFT, M, mesh, area, mat_bronze
import katana_hero as K
from ff_frost_spell import load_blade
from cold_vapour import Vapour

def arg(n, d=None): return sys.argv[sys.argv.index(n)+1] if n in sys.argv else d
MODEL = arg("--model"); RES = int(arg("--res", 208)); NF = int(arg("--frames", 72))

def build_sword():
    """returns (all objects, blade object), still in model space (Z up)"""
    before = set(bpy.data.objects)
    if MODEL:
        objs, blade, _ = load_blade(MODEL); return objs, blade
    steel = K.mat_blade(); brass = mat_bronze()
    iron = K.flat("Iron", (.045, .04, .038), .45, 1.0, .004); wrap = K.flat("Silk", (.012, .022, .045), .62, 0, .0025, 150)
    skin = K.flat("Rayskin", (.62, .60, .54), .42, 0, .002, 90)
    blade = K.blade(steel); K.tsuba(iron, brass); K.handle(wrap, skin, iron, brass)
    objs = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    for o in objs:
        if o is not blade and not o.name.startswith("Tsuba"):
            for v in o.data.vertices:
                if v.co.z < 0: v.co.x += float(K.sori(v.co.z))
    nt = steel.node_tree                                                  # plain steel: no painted-on magic
    nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
    for l in list(nt.links):
        if l.to_socket.name == "Emission Strength": nt.links.remove(l)
    return objs, blade

def pose(objs, blade):
    """lay the sword almost level, edge down, tip to +X, 7.1 units of blade from x=0"""
    bpy.context.view_layer.update()
    z = np.array([(blade.matrix_world @ v.co).z for v in blade.data.vertices]); k = 7.1/(z.max()-z.min())
    R = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))           # +Z -> +X, +X (edge) -> -Z
    T = Matrix.Rotation(math.radians(-7), 4, "Y") @ R @ Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -z.min()))
    for o in objs:
        o.data = o.data.copy(); o.data.transform(T @ o.matrix_world); o.matrix_world = Matrix(); o.parent = None
    bpy.context.view_layer.update()

def surface_samples(blade, n, rng):
    me = blade.data; me.calc_loop_triangles()
    v = np.array([p.co for p in me.vertices]); t = np.array([lt.vertices for lt in me.loop_triangles])
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; nrm = np.cross(b-a, c-a); area_ = np.linalg.norm(nrm, axis=1)
    nrm /= area_[:, None] + 1e-12
    i = rng.choice(len(t), n, p=area_/area_.sum()); r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
    pts = a[i]*(1-r1)[:, None] + b[i]*(r1*(1-r2))[:, None] + c[i]*(r1*r2)[:, None]
    return pts, nrm[i], v

def frost(blade, mat):
    """hoarfrost: thousands of tiny blades of ice, thick at the guard and along the edge, ragged further out"""
    rng = np.random.default_rng(11); pts, nrm, v = surface_samples(blade, 60000 if DRAFT else 420000, rng)
    x0, x1 = v[:, 0].min(), v[:, 0].max(); u = (pts[:, 0]-x0)/(x1-x0)
    # height within the blade: 0 = lower (cutting) side
    bins = np.linspace(x0, x1, 80); lo = np.array([v[(v[:, 0] >= a-.1) & (v[:, 0] <= a+.1), 2].min() for a in bins])
    hi = np.array([v[(v[:, 0] >= a-.1) & (v[:, 0] <= a+.1), 2].max() for a in bins])
    h = (pts[:, 2]-np.interp(pts[:, 0], bins, lo))/(np.interp(pts[:, 0], bins, hi)-np.interp(pts[:, 0], bins, lo)+1e-6)
    patch = K.fbm(pts[:, 0]*2.2, pts[:, 2]*7, 5, 81)
    cover = np.clip(.85 - u*1.7 + (patch-.5)*2.6, 0, 1) + .55*np.exp(-(h/.12)**2)*np.clip(1-u*1.2, 0, 1)
    cover *= smooth((patch), .36, .56) + .08
    cover = cover*smooth(K.fbm(pts[:, 0]*11, pts[:, 2]*30, 4, 83), .34, .60)   # breaks into small clumps
    keep = rng.random(len(pts)) < np.clip(cover, 0, 1)
    verts, faces = [], []
    for p, n_, cv in zip(pts[keep], nrm[keep], np.clip(cover[keep], 0, 1)):
        d = n_ + rng.normal(0, .55, 3); d /= np.linalg.norm(d)
        ln = float(rng.lognormal(-5.35, .45))*(.5+cv); w = ln*.16
        s = np.cross(d, rng.normal(0, 1, 3)); s /= np.linalg.norm(s); t = np.cross(d, s); j = len(verts)
        verts += [p+s*w, p-s*.5*w+t*.87*w, p-s*.5*w-t*.87*w, p+d*ln]
        faces += [(j, j+1, j+3), (j+1, j+2, j+3), (j+2, j, j+3)]
    ob = mesh("Hoarfrost", verts, faces, mat, sharp=1)
    print("frost crystals", int(keep.sum()), flush=True)
    return ob
def smooth(x, a, b):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def ice_mat():
    m = M("Rime"); m.put(m.b.inputs["Base Color"], (.82, .87, .92)); m.put(m.b.inputs["Roughness"], .22)
    m.b.inputs["IOR"].default_value = 1.31; m.b.inputs["Transmission Weight"].default_value = .6
    m.b.inputs["Subsurface Weight"].default_value = 0.0
    return m.m

def ice_dust(blade, mat, frame):
    """sparse flakes that have broken off and fall slowly"""
    rng = np.random.default_rng(5); pts, _, _ = surface_samples(blade, 230, rng)
    verts, faces = [], []
    for p in pts:
        fall = (rng.random() + frame/NF) % 1.0
        q = p + np.array([rng.normal(0, .10) + .12*math.sin(fall*5 + p[0]), rng.normal(0, .18), -fall*rng.uniform(1.4, 2.8)])
        s = float(rng.lognormal(-5.1, .45))*(1-fall*.5); j = len(verts); a = rng.normal(0, 1, (3, 3)); a /= np.linalg.norm(a, axis=1)[:, None]
        verts += [q + a[0]*s, q + a[1]*s, q + a[2]*s, q - a.mean(0)*s]
        faces += [(j, j+1, j+2), (j, j+3, j+1), (j+1, j+3, j+2), (j+2, j+3, j)]
    return mesh("Dust", verts, faces, mat, sharp=1)

def lights_and_camera():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/night.exr"))
    lp = t.nodes.new("ShaderNodeLightPath"); mix = t.nodes.new("ShaderNodeMixShader"); dark = t.nodes.new("ShaderNodeBackground")
    bg = t.nodes["Background"]; t.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .7
    dark.inputs[0].default_value = (.006, .008, .012, 1)
    t.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); t.links.new(bg.outputs[0], mix.inputs[1]); t.links.new(dark.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes["World Output"].inputs["Surface"])
    area("moon", (-1, -3, 5.5), (3, 0, -.5), 1.6, 330, (.78, .86, 1.0))
    area("back", (6, 4.5, 1.5), (3, 0, -.8), 2.5, 420, (.62, .76, 1.0))          # back light makes fog read
    area("warm", (-3, -2, -2), (1, 0, 0), 1.5, 60, (1.0, .66, .4))
    area("soft", (3.5, -7, 1.5), (3, 0, 0), 5.0, 60, (.92, .94, 1.0))
    sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True; sc.cycles.volume_bounces = 1
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    cam = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", cam); sc.collection.objects.link(o); sc.camera = o
    return o

def shot(cam, loc, target, lens, fstop, size, samples, path):
    sc = bpy.context.scene; c = cam.data; c.lens = lens; cam.location = loc
    cam.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(target)-Vector(loc)).length
    sc.render.resolution_x, sc.render.resolution_y = size; sc.cycles.samples = samples
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True); print("rendered", path, flush=True)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    objs, blade = build_sword(); pose(objs, blade)
    ice = ice_mat(); frost(blade, ice)
    rng = np.random.default_rng(2); pts, _, _ = surface_samples(blade, 60000, rng)
    fog = Vapour(pts, res=96 if DRAFT else RES); fog.domain_mesh(mesh, fog.make_material(M))
    cam = lights_and_camera(); done = [0]
    def advance(to):
        while done[0] < to: fog.step(); done[0] += 1
        fog.upload()
    wide = ((2.9, -19.5, .5), (2.85, 0, -.55), 62, 2.8)
    stills = [int(s) for s in arg("--stills", str(NF)).split(",")]
    for f in stills:
        advance(f); d = ice_dust(blade, ice, f)
        shot(cam, *wide, (640, 400) if DRAFT else (1920, 1200), 16 if DRAFT else 96, OUT/f"real_{f}.png")
        shot(cam, (-.2, -4.6, .5), (1.0, 0, -.12), 62, .7, (480, 320) if DRAFT else (1600, 1067), 16 if DRAFT else 128, OUT/f"real_close_{f}.png")
        bpy.data.objects.remove(d)
    if arg("--loop"):
        from PIL import Image
        a, b = map(int, arg("--loop").split(":")); files = []
        for f in range(a, b+1):
            advance(f); d = ice_dust(blade, ice, f); p = OUT/f"loop_{f:03d}.png"
            shot(cam, *wide, (640, 400), 24, p); files.append(p); bpy.data.objects.remove(d)
        ims = [Image.open(p).convert("RGB") for p in files]; n = len(ims); fade = max(2, n//4)
        out = [Image.blend(ims[n-fade+i], ims[i], (i+1)/(fade+1)) if i < fade else ims[i] for i in range(n-fade)]
        out[0].save(OUT/"frost_real_loop.gif", save_all=True, append_images=out[1:], duration=80, loop=0)

if __name__ == "__main__":
    main()
