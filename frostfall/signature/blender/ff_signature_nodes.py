"""Frostfall Signature: editable Blender shader node materials for the 20 prototypes.
In Blender: open this file in the Text Editor and Run Script (creates materials FF_<name> and a preview object each).
Headless render test:  python ff_signature_nodes.py --render <out_dir>   (needs the bpy module)
Each material exposes two Value nodes named "State" and "Power". These graphs are Blender approximations of the
HLSL prototypes (same art intent and masks), not a pixel match."""
import math, pathlib, sys
import bpy
ROOT = pathlib.Path(__file__).resolve().parent.parent

class G:
    """Tiny node-graph builder. Every method returns an output socket."""
    def __init__(self, name, state):
        self.m = bpy.data.materials.new("FF_" + name); self.m.use_nodes = True
        self.t = self.m.node_tree; self.t.nodes.clear()
        self.bsdf = self.node("ShaderNodeBsdfPrincipled")
        self.link(self.bsdf.outputs[0], self.node("ShaderNodeOutputMaterial").inputs["Surface"])
        self.P = self.node("ShaderNodeTexCoord").outputs["Object"]
        self.state = self.value("State", state); self.power = self.value("Power", 0.6)
    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        return n
    def link(self, a, b): self.t.links.new(a, b)
    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket): self.link(v, sock)
        elif isinstance(v, (tuple, list)) and len(sock.default_value) == 4: sock.default_value = (*v[:3], 1.0)
        else: sock.default_value = v
    def value(self, name, v):
        n = self.node("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = v; return n.outputs[0]
    def math(self, op, a, b=0.0):
        n = self.node("ShaderNodeMath", operation=op); self.put(n.inputs[0], a); self.put(n.inputs[1], b); return n.outputs[0]
    def add(s, a, b): return s.math("ADD", a, b)
    def sub(s, a, b): return s.math("SUBTRACT", a, b)
    def mul(s, a, b): return s.math("MULTIPLY", a, b)
    def vec(self, op, a, b):
        n = self.node("ShaderNodeVectorMath", operation=op); self.put(n.inputs[0], a); self.put(n.inputs[1], b); return n.outputs[0]
    def step(self, lo, hi, x):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        if not any(isinstance(v, bpy.types.NodeSocket) for v in (lo, hi)) and lo > hi:
            self.put(n.inputs["From Min"], hi); self.put(n.inputs["From Max"], lo); n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = 1.0, 0.0
        else:
            self.put(n.inputs["From Min"], lo); self.put(n.inputs["From Max"], hi)
        self.put(n.inputs["Value"], x); return n.outputs["Result"]
    def mix(self, a, b, f):
        n = self.node("ShaderNodeMix", data_type="RGBA")
        self.put(n.inputs[0], f); self.put(n.inputs[6], a); self.put(n.inputs[7], b); return n.outputs[2]
    def noise(self, scale, stretch=(1,1,1), detail=2.0, offset=0.0):
        n = self.node("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        self.link(self.vec("ADD", self.vec("MULTIPLY", self.P, stretch), (offset,)*3), n.inputs["Vector"]); return n.outputs["Fac"]
    def voronoi(self, scale, feature="DISTANCE_TO_EDGE", stretch=(1,1,1), output="Distance"):
        n = self.node("ShaderNodeTexVoronoi", feature=feature); n.inputs["Scale"].default_value = scale
        self.link(self.vec("MULTIPLY", self.P, stretch), n.inputs["Vector"]); return n.outputs[output]
    def axis(self, i):
        n = self.node("ShaderNodeSeparateXYZ"); self.link(self.P, n.inputs[0]); return n.outputs[i]
    def facing(self):
        n = self.node("ShaderNodeLayerWeight"); n.inputs["Blend"].default_value = 0.4; return n.outputs["Facing"]
    def motif(self, channel, scale, offset=(0,0,0), planar=False):
        n = self.node("ShaderNodeTexImage", projection="FLAT" if planar else "BOX")
        n.image = bpy.data.images.load(str(ROOT / "textures/T_SIG_Motif.png"), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color"; n.image.alpha_mode = "CHANNEL_PACKED"
        self.link(self.vec("ADD", self.vec("MULTIPLY", self.P, (scale,)*3), offset), n.inputs["Vector"])
        s = self.node("ShaderNodeSeparateColor"); self.link(n.outputs["Color"], s.inputs[0]); return s.outputs[channel]
    def out(self, base, metal, rough, height=None, emit=None, emit_strength=1.0, alpha=None, coat=None, sheen=None, film=None):
        i = self.bsdf.inputs
        self.put(i["Base Color"], base); self.put(i["Metallic"], metal); self.put(i["Roughness"], rough)
        if height is not None:
            b = self.node("ShaderNodeBump"); b.inputs["Distance"].default_value = 1.0; b.inputs["Strength"].default_value = 1.0
            self.put(b.inputs["Height"], height); self.link(b.outputs[0], i["Normal"])
        if emit is not None:
            self.put(i["Emission Color"], emit); self.put(i["Emission Strength"], emit_strength)
        if alpha is not None: self.put(i["Alpha"], alpha)
        if coat is not None: self.put(i["Coat Weight"], coat)
        if sheen is not None:
            self.put(i["Sheen Weight"], 1.0); self.put(i["Sheen Tint"], sheen)
        if film is not None:
            self.put(i["Thin Film Thickness"], film); i["Thin Film IOR"].default_value = 1.8

def living_rune(g):
    u = g.vec("ADD", g.vec("MULTIPLY", g.P, (0.95, 0.0, 0.48)), (0.5, 0.5, 0))
    n = g.node("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(ROOT/"textures/T_SIG_Motif.png"), check_existing=True)
    n.image.colorspace_settings.name = "Non-Color"; n.image.alpha_mode = "CHANNEL_PACKED"
    xz = g.node("ShaderNodeCombineXYZ"); g.link(g.add(g.mul(g.axis(0), .95), .5), xz.inputs[0]); g.link(g.mul(g.axis(2), .48), xz.inputs[1]); g.link(xz.outputs[0], n.inputs["Vector"])
    s = g.node("ShaderNodeSeparateColor"); g.link(n.outputs["Color"], s.inputs[0])
    groove = g.mul(s.outputs[2], g.math("LESS_THAN", g.math("ABSOLUTE", g.axis(0)), .14))
    written = g.math("LESS_THAN", n.outputs["Alpha"], g.state)
    g.out(g.mix((.085,.088,.095), (.32,.34,.36), groove), 1.0, g.add(.38, g.mul(g.noise(9), .14)), g.mul(groove, -.012),
          (.12,.5,.6), g.mul(g.mul(groove, written), g.add(.6, g.mul(g.power, 3))))
def ancient_relic(g):
    carve = g.motif(0, .9); patina = g.step(.42, .7, g.add(g.noise(3.2), g.mul(carve, .25)))
    gold = g.mul(carve, g.step(.45, .62, g.noise(5, offset=7)))
    base = g.mix(g.mix((.26,.15,.065), (.11,.24,.19), patina), (1,.66,.26), gold)
    g.out(base, g.sub(1, patina), g.mix((.34,)*3, (.82,)*3, patina), g.mul(carve, -.014))
def celestial(g):
    fold = g.step(.4, .6, g.noise(5, (3, 1, .7), 6))
    bands = g.math("MAXIMUM", g.step(.9, .97, g.math("FRACT", g.add(g.mul(g.axis(0), 9), g.mul(g.axis(2), 5)))), g.step(.9, .97, g.math("FRACT", g.sub(g.mul(g.axis(0), 9), g.mul(g.axis(2), 5)))))
    base = g.mix(g.mix((.34,.36,.4), (.62,.62,.6), fold), (.8,.78,.72), g.mul(bands, g.state))
    g.out(base, 1.0, g.sub(.36, g.mul(fold, .16)), g.mul(fold, .0016), (.55,.7,1.0), g.mul(g.step(.74, .78, g.noise(70)), g.add(.15, g.power)))
def dragon_scale(g):
    scale = g.voronoi(9, "F1", (1, 1, 1.9)); edge = g.voronoi(9, "DISTANCE_TO_EDGE", (1, 1, 1.9))
    body = g.step(.0, .12, edge)
    g.out(g.mix((.012,.01,.01), (.05,.04,.03), body), .55, g.add(.28, g.mul(g.sub(1, body), .45)), g.mul(g.sub(body, scale), .025),
          (1.0,.22,.01), g.mul(g.sub(1, body), g.mul(g.state, g.add(.3, g.power))), film=g.add(250, g.mul(g.noise(3), 260)))
def soulbound(g):
    vein = g.step(.05, .0, g.voronoi(6, stretch=(1, 1, .4)))
    bone = g.step(-.36, -.46, g.axis(2))
    base = g.mix(g.mix((.2,.21,.23), (.42,.37,.28), bone), (.1,.012,.02), vein)
    g.out(base, g.sub(1, bone), g.add(.3, g.mul(bone, .3)), g.mul(vein, .006), (.85,.08,.12), g.mul(vein, g.mul(g.state, g.add(.4, g.power))))
def frozen_crystal(g):
    crack = g.step(.035, .0, g.voronoi(3.2))
    body = g.mix((.015,.075,.12), (.16,.42,.48), g.facing())
    frost = g.step(g.sub(1.0, g.mul(g.state, .7)), g.sub(1.12, g.mul(g.state, .7)), g.add(g.noise(6, detail=6), g.mul(g.facing(), .3)))
    base = g.mix(g.mix(body, (.62,.68,.7), g.mul(crack, .55)), (.66,.74,.8), frost)
    g.out(base, 0.0, g.mix((.05,)*3, (.72,)*3, frost), g.mul(frost, .008), (.05,.28,.36), g.mul(g.power, .35))
def molten_core(g):
    gap = g.step(g.add(.012, g.mul(g.state, .07)), .0, g.voronoi(3.6))
    ramp = g.mix((.6,.05,0), (1.0,.5,.08), g.noise(7))
    g.out(g.mix((.028,.024,.022), (.02,.008,.004), gap), 0.0, g.add(.62, g.mul(g.noise(19), .25)),
          g.mul(g.sub(1, gap), g.add(.02, g.mul(g.noise(19), .01))), ramp, g.mul(gap, g.add(1.5, g.mul(g.power, 2))))
def spectral(g):
    rim = g.math("POWER", g.facing(), 2.0); lines = g.motif(0, 1.1)
    hem = g.step(-.55, .35, g.add(g.axis(2), g.sub(g.noise(5, (1,1,.45)), .5)))
    alpha = g.mul(g.math("MINIMUM", g.add(g.add(g.mul(rim, 1.3), g.mul(lines, .75)), g.state), 1.0), hem)
    g.out(g.mix((.02,.05,.07), (.2,.21,.23), g.state), g.state, .4, g.mul(lines, -.01), (.18,.48,.55),
          g.mul(g.add(rim, g.mul(lines, .35)), g.sub(1, g.state)), alpha=alpha)
def cursed(g):
    reach = g.add(-1.1, g.mul(g.state, 3.4)); front = g.add(g.axis(2), g.sub(g.mul(g.noise(5), 1.1), .55))
    c = g.step(front, g.add(front, .12), reach); pit = g.mul(g.step(.42, .0, g.voronoi(24, "F1")), c)
    barb = g.mul(g.step(.36, .05, g.voronoi(11, "F1", (1,1,.45))), c)
    edge = g.step(.13, .0, g.math("ABSOLUTE", g.sub(front, reach)))
    g.out(g.mix(g.mix((.46,.46,.47), (.028,.018,.03), c), (.16,.02,.2), barb), g.sub(1, g.mul(c, .55)), g.mix((.24,)*3, (.55,)*3, c),
          g.sub(g.mul(barb, .03), g.mul(pit, .012)), (.38,.06,.5), g.mul(edge, g.add(.3, g.power)))
def divine(g):
    line = g.motif(0, .8); gild = g.mul(line, g.step(.44, .46, g.noise(2.3))); hidden = g.motif(2, .9, (.31,.31,.31))
    dist = g.math("POWER", g.add(g.math("POWER", g.add(g.axis(0), .3), 2), g.math("POWER", g.sub(g.axis(2), .2), 2)), .5)
    show = g.mul(hidden, g.math("LESS_THAN", dist, g.mul(g.state, 2.2)))
    base = g.mix(g.mix((.56,.55,.52), (1,.68,.28), gild), (1,.75,.34), show)
    g.out(base, 1.0, g.add(.24, g.mul(line, .12)), g.sub(g.mul(line, -.011), g.mul(show, .008)), (1,.72,.34), g.mul(show, g.mul(g.power, .4)))
def astral(g):
    thread = g.motif(1, .75, planar=False); neb = g.step(.42, .85, g.noise(2.2))
    star = g.step(.09, .0, g.voronoi(22, "F1"))
    g.out(g.mix((.012,.016,.045), (.62,.64,.7), thread), thread, g.mix((.88,)*3, (.3,)*3, thread), g.mul(thread, .008),
          g.mix(g.mix((0,0,0), (.05,.035,.11), neb), (.75,.82,1.0), star), g.mul(g.state, g.add(.5, g.power)), sheen=(.10,.14,.34))
def fracture(g):
    edge = g.voronoi(3.0); cell = g.voronoi(3.0, "F1", output="Color")
    s = g.node("ShaderNodeSeparateColor"); g.link(cell, s.inputs[0])
    dist = g.math("POWER", g.add(g.math("POWER", g.sub(g.axis(0), .18), 2), g.math("POWER", g.add(g.axis(2), .1), 2)), .5)
    opened = g.math("LESS_THAN", dist, g.mul(g.state, 1.7))
    hole = g.mul(opened, g.math("GREATER_THAN", s.outputs[0], .42)); crack = g.mul(g.step(.03, .0, edge), g.math("LESS_THAN", dist, g.add(g.mul(g.state, 1.9), .2)))
    world = g.mix((.11,.035,.07), (.006,.008,.026), g.step(-1, 1, g.axis(2)))
    g.out(g.mix((.14,.135,.13), (0,0,0), hole), 0.0, g.add(.82, g.mul(hole, .18)), g.mul(g.noise(13), .01),
          g.mix(g.mix((0,0,0), world, hole), (.5,.45,.62), g.mul(crack, g.sub(1, hole))), g.add(.35, g.power))
def restoration(g):
    crack = g.step(.035, .0, g.voronoi(2.4)); h = g.add(g.axis(2), g.add(1.15, g.mul(g.noise(3), .35)))
    gold = g.mul(crack, g.math("LESS_THAN", h, g.mul(g.state, 2.7)))
    g.out(g.mix(g.mix((.018,.017,.019), (.16,.12,.09), crack), (1,.7,.29), gold), gold, g.mix((.12,)*3, (.32,)*3, gold),
          g.add(g.mul(crack, -.014), g.mul(gold, .026)), coat=g.sub(1, crack))
def thin_film(g):
    flow = g.noise(2.1, detail=4)
    g.out((.42,.42,.44), 1.0, g.add(.14, g.mul(g.step(.55, .72, g.noise(6)), .24)), g.mul(g.noise(70), .0006),
          film=g.add(g.add(180, g.mul(g.state, 420)), g.mul(g.sub(flow, .5), 700)))
def silk(g):
    figure = g.motif(1, 1.1)
    g.out((.16,.012,.028), 0.0, g.mix((.42,)*3, (.12,)*3, g.state), g.add(g.mul(figure, .003), g.mul(g.noise(8, (30,30,1.5)), .002)), sheen=(.75,.2,.22))
    g.bsdf.inputs["Anisotropic"].default_value = 0.85
def gold_thread(g):
    t = g.motif(1, .8, (.13,.07,0)); tw = g.math("SINE", g.mul(g.add(g.mul(g.axis(0), 1.7), g.axis(2)), 190))
    tarnish = g.step(g.sub(.75, g.mul(g.state, .5)), g.sub(.95, g.mul(g.state, .5)), g.noise(5.5))
    g.out(g.mix((.012,.05,.045), g.mix((1,.69,.25), (.2,.13,.06), tarnish), t), t, g.mix((.92,)*3, (.3,)*3, t),
          g.mul(t, g.add(.011, g.mul(tw, .0017))), sheen=(.04,.11,.1))
def heat_forged(g):
    t = g.math("MAXIMUM", g.sub(g.mul(g.state, 1.65), g.mul(g.sub(1.25, g.axis(2)), .34)), 0.0)
    r = g.node("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].color = (.5,.5,.51,1); e[1].position = 1.0; e[1].color = (.08,.17,.42,1)
    for pos, col in ((.02,(.5,.5,.51,1)), (.25,(.62,.48,.2,1)), (.5,(.42,.2,.12,1)), (.75,(.24,.1,.3,1))):
        r.color_ramp.elements.new(pos).color = col
    g.link(g.mul(t, 1.9), r.inputs[0]); glow = g.step(.55, 1.0, t)
    g.out(r.outputs[0], 1.0, g.add(.3, g.mul(g.noise(60, (1,1,.07)), .08)), None, g.mix((.5,.03,0), (1,.6,.2), glow), g.mul(glow, g.add(1.0, g.power)))
def portal(g):
    # depth is faked with parallax of three noise walls along the view direction
    geo = g.node("ShaderNodeNewGeometry").outputs["Incoming"]; wall = (0,0,0); r = g.math("POWER", g.add(g.math("POWER", g.axis(0), 2), g.math("POWER", g.axis(2), 2)), .5)
    for i, depth in enumerate((.3, .8, 1.6)):
        n = g.node("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.0 + i
        g.link(g.vec("SUBTRACT", g.P, g.vec("MULTIPLY", geo, (depth,)*3)), n.inputs["Vector"])
        wall = g.mix(wall, ((.09,.2,.24), (.05,.11,.15), (.02,.05,.09))[i], g.step(.45, .7, n.outputs["Fac"]))
    torn = g.step(.12, .0, g.math("ABSOLUTE", g.sub(r, g.mul(g.state, .92))))
    g.out((0,0,0), 0.0, 1.0, None, g.mix(wall, (.35,.7,.75), torn), g.add(.8, g.power), alpha=g.math("LESS_THAN", r, g.add(g.mul(g.state, .92), .06)))
    g.bsdf.inputs["Specular IOR Level"].default_value = 0.0
def void_surface(g):
    n = g.noise(3.0, detail=3); eat = g.math("LESS_THAN", n, g.add(.2, g.mul(g.state, .55)))
    mote = g.mul(g.step(.07, .0, g.voronoi(20, "F1")), eat)
    lip = g.step(.03, .0, g.math("ABSOLUTE", g.sub(n, g.add(.2, g.mul(g.state, .55)))))
    g.out(g.mix((.24,.23,.22), (0,0,0), eat), g.sub(1, eat), g.add(.36, g.mul(eat, .64)), None,
          g.mix((.085,.04,.15), (.4,.35,.6), mote), g.add(g.mul(mote, g.add(.3, g.power)), lip))
    g.put(g.bsdf.inputs["Specular IOR Level"], g.mul(g.sub(1, eat), .5))
def impact(g):
    d = g.node("ShaderNodeVectorMath", operation="DISTANCE"); g.link(g.P, d.inputs[0]); d.inputs[1].default_value = (.55, -.62, .45)
    dist = g.add(d.outputs["Value"], g.mul(g.sub(g.noise(16), .5), .09))
    dent = g.mul(g.step(.24, .0, dist), g.state); chip = g.mul(g.step(.2, .14, dist), g.state)
    crack = g.mul(g.mul(g.step(.02, .0, g.voronoi(11)), g.step(.46, .1, dist)), g.sub(1, chip))
    g.out(g.mix(g.mix((.025,.07,.085), (.36,.36,.37), chip), (.008,)*3, crack), chip, g.add(.34, g.mul(chip, .1)),
          g.sub(g.mul(dent, -.07), g.mul(crack, .008)), coat=g.mul(g.sub(1, chip), .4))

BUILD = {  # name: (builder, model, default state)
 "LivingRune": (living_rune,"SM_SIG_Sword",1.0), "AncientRelic": (ancient_relic,"SM_SIG_Tablet",.25), "CelestialMetal": (celestial,"SM_SIG_Sword",.85),
 "DragonScale": (dragon_scale,"SM_SIG_Pauldron",.6), "Soulbound": (soulbound,"SM_SIG_Sword",.8), "FrozenCrystal": (frozen_crystal,"SM_SIG_Crystal",.5),
 "MoltenCore": (molten_core,"SM_SIG_Pauldron",.55), "SpectralArmor": (spectral,"SM_SIG_Pauldron",.2), "CursedMetal": (cursed,"SM_SIG_Sword",.5),
 "DivineEngraving": (divine,"SM_SIG_Tablet",.62), "AstralFabric": (astral,"SM_SIG_Drape",.9), "RealityFracture": (fracture,"SM_SIG_Tablet",.62),
 "AncientRestoration": (restoration,"SM_SIG_Tablet",.6), "ThinFilm": (thin_film,"SM_SIG_Pauldron",.4), "SilkAniso": (silk,"SM_SIG_Drape",0.0),
 "GoldThread": (gold_thread,"SM_SIG_Drape",.3), "HeatForged": (heat_forged,"SM_SIG_Sword",.65), "DimensionalPortal": (portal,"SM_SIG_Gate",1.0),
 "VoidSurface": (void_surface,"SM_SIG_Pauldron",.55), "ImpactDamage": (impact,"SM_SIG_Pauldron",1.0)}

def load(model):
    """OBJ is Y up; rotate the object, keep mesh coordinates so object-space textures match up."""
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(ROOT / f"meshes/{model}.obj"), up_axis="Y", forward_axis="NEGATIVE_Z")
    ob = (set(bpy.data.objects) - before).pop()
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.transform_apply(rotation=True)      # object space is now Z up
    ob.select_set(False); return ob

def build_all():
    made = {}
    for i, (name, (fn, model, state)) in enumerate(BUILD.items()):
        g = G(name, state); fn(g)
        ob = load(model); ob.name = "PV_" + name; ob.data.materials.clear(); ob.data.materials.append(g.m)
        ob.location = ((i % 5) * 3.2, (i // 5) * 3.2, 0); made[name] = ob
    return made

def render(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = build_all(); sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = 300; sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.16,.17,.2,1); bg.inputs[1].default_value = 1.0
    for rot, col, strength in (((50,0,35), (1,.9,.78), 3.5), ((65,0,-120), (.55,.68,1), 2.0)):
        l = bpy.data.lights.new("s", "SUN"); l.energy = strength; l.color = col
        o = bpy.data.objects.new("s", l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
    cam = bpy.data.cameras.new("c"); cam.lens = 70; c = bpy.data.objects.new("c", cam); sc.collection.objects.link(c); sc.camera = c
    pathlib.Path(out).mkdir(parents=True, exist_ok=True)
    for name, ob in made.items():
        for other in made.values(): other.hide_render = other is not ob
        d, yaw = 6.0, math.radians(25)
        c.location = (ob.location.x + d*math.sin(yaw), ob.location.y - d*math.cos(yaw), .5)
        c.rotation_euler = (math.radians(90 - 4.8), 0, yaw)
        sc.render.filepath = str(pathlib.Path(out) / f"{name}.png"); bpy.ops.render.render(write_still=True)
        print("rendered", name, flush=True)

if __name__ == "__main__":
    if "--render" in sys.argv: render(sys.argv[sys.argv.index("--render") + 1])
    else: build_all()
