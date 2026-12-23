"""Turns the blockout OBJs into bevelled, detailed models with per-vertex ambient occlusion (line 'va x').
Run after build_assets.py, with a Python that has bpy."""
import math, pathlib, random, bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = pathlib.Path(__file__).resolve().parent.parent
M = ROOT / "meshes"
BEVEL = {"SM_SIG_Sword": (.008, 2), "SM_SIG_Tablet": (.035, 3), "SM_SIG_Crystal": (.014, 2), "SM_SIG_GateFrame": (.03, 3), "SM_SIG_Pauldron": (0, 0), "SM_SIG_Drape": (0, 0), "SM_SIG_Gate": (0, 0)}

def rivet(bm, pos, normal, r):
    """Domed rivet head with a shallow washer."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized())
    rings = [(1.35, 0.0), (1.3, .18), (1.0, .22), (.92, .55), (.6, .85), (.02, .98)]
    loops = [[bm.verts.new(Vector(pos) + q @ Vector((math.cos(i/14*2*math.pi)*r*a, math.sin(i/14*2*math.pi)*r*a, r*h*.8))) for i in range(14)] for a, h in rings]
    for a, b in zip(loops, loops[1:]):
        for i in range(14): bm.faces.new([a[i], a[(i+1) % 14], b[(i+1) % 14], b[i]])

def details(name, bm):
    if name == "SM_SIG_Pauldron":
        for i in range(14):
            a = i/14*2*math.pi + .2
            for rad, th, yoff in ((1.07, 1.57, -.23), (1.12, 1.85, -.30)):
                p = (rad*math.sin(th)*math.cos(a), rad*math.cos(th)*.95 + yoff, rad*math.sin(th)*math.sin(a)*.82)
                rivet(bm, p, (math.cos(a), .1, math.sin(a)/.82), .034)
    if name == "SM_SIG_Sword":
        for side in (-1, 1):
            rivet(bm, (0, -.465, side*.06), (0, 0, side), .026)
            rivet(bm, (0, -1.09, side*.064), (0, 0, side), .03)
        for k in range(11):                                  # leather wrap: raised helical turns
            y0 = -.93 + k*.036
            loops = []
            for j in range(4):
                off, rr = [(0, .050), (.009, .064), (.023, .064), (.032, .050)][j]
                loops.append([bm.verts.new((math.cos(i/16*2*math.pi)*rr, y0 + off + i/16*.018, math.sin(i/16*2*math.pi)*rr*.82)) for i in range(16)])
            for a, b in zip(loops, loops[1:]):
                for i in range(15): bm.faces.new([a[i], b[i], b[i+1], a[i+1]])

def process(path):
    name = path.stem
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(path), up_axis="Z", forward_axis="Y")   # keep coordinates unchanged
    ob = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = ob
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    width, segs = BEVEL[name]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if name not in ("SM_SIG_Drape", "SM_SIG_Gate") else None
    if width:
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(22)]
        bmesh.ops.bevel(bm, geom=sharp, offset=width, segments=segs, profile=.6, affect="EDGES", clamp_overlap=True)
    details(name, bm)
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians(42))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    verts = [v.co.copy() for v in me.vertices]; faces = [list(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    normals = [Vector(cn.vector) for cn in me.corner_normals]
    rng = random.Random(1); samples = []
    for i in range(48):                                      # cosine-weighted hemisphere
        u, v = (i + .5)/48, rng.random(); r = math.sqrt(u); a = 2*math.pi*v
        samples.append(Vector((r*math.cos(a), r*math.sin(a), math.sqrt(1-u))))
    cache, out_v, out_n, out_a, out_f = {}, [], [], [], []
    for p in me.polygons:
        tri = []
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; n = normals[li].normalized()
            key = (vi, round(n.x, 3), round(n.y, 3), round(n.z, 3))
            if key not in cache:
                if name in ("SM_SIG_Gate",): ao = 1.0
                else:
                    q = Vector((0, 0, 1)).rotation_difference(n); hits = 0.0
                    for s in samples:
                        h = tree.ray_cast(verts[vi] + n*.004, q @ s, .55)
                        if h[0] is not None: hits += 1 - h[3]/.55
                    ao = max(.12, 1 - hits/48*1.35)
                    if name == "SM_SIG_Drape": ao = .55 + .45*ao
                cache[key] = len(out_v); out_v.append(verts[vi]); out_n.append(n); out_a.append(ao)
            tri.append(cache[key])
        out_f.append(tri)
    lines = [f"# Frostfall {name} (refined)"] + [f"v {v.x:.4f} {v.y:.4f} {v.z:.4f}" for v in out_v] + [f"vn {n.x:.3f} {n.y:.3f} {n.z:.3f}" for n in out_n]
    lines += [f"va {a:.3f}" for a in out_a] + ["f " + " ".join(f"{i+1}//{i+1}" for i in f) for f in out_f]
    path.write_text("\n".join(lines) + "\n")
    print(name, len(out_f), "tris")

for f in sorted(M.glob("*.obj")): process(f)
