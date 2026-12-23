"""Single source of truth for the 12 Batch 01 master materials.
Writes data/materials.json and specs/material/*.md, then validates every HLSL body with glslang."""
import json, pathlib, re, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent

# input kinds: s=scalar  v=vector  t=texture  m=weather parameter collection  b=built-in node
def M(i, name, cat, domain, blend, shading, inputs, outputs, notes):
    return dict(id=i, name=name, category=cat, domain=domain, blend=blend, shading=shading,
                inputs=[dict(zip(("kind", "name", "default"), x)) for x in inputs],
                outputs=outputs, notes=notes, hlsl=f"shaders/hlsl/{name}.ush")

def b(n): return ("b", n, None)
def o(pin, out, typ): return dict(pin=pin, output=out, type=typ)
def base(pin="BaseColor"): return o(pin, "return", "float3")

MATS = [
 M("FF-SH-001","FF_Skin","Character","surface","opaque","subsurface_profile",
   [b("UV"),("t","MicroTex","T_Skin_Micro"),("t","ThicknessTex","T_Skin_Thickness"),("v","BaseTint",[0.62,0.40,0.31]),("v","Undertone",[0.75,0.38,0.34]),("s","UndertoneAmount",0.35),("s","Melanin",0.1),("s","MicroTiling",6),("s","MicroStrength",0.45),("s","PoreDepth",0.18),("s","RoughnessBase",0.48),("s","OilAmount",0.6),("v","ScatterColor",[0.8,0.18,0.1]),("s","ScatterAmount",0.7),("m","Wetness",0)],
   [base(),o("Roughness","Roughness","float"),o("Specular","Specular","float"),o("Normal","Normal","float3"),o("SubsurfaceColor","Scatter","float3"),o("Opacity","Opacity","float")],
   "Assign a Subsurface Profile asset; Opacity drives scatter thickness. Body morphs share UVs, so no per-shape material."),
 M("FF-SH-002","FF_Eye","Character","surface","opaque","default_lit",
   [b("UV"),b("ViewTS"),("t","IrisTex","T_Eye_IrisFiber"),("v","IrisColor",[0.18,0.30,0.38]),("s","IrisRadius",0.19),("s","IrisDepth",0.06),("s","IOR",1.376),("s","PupilSize",0.32),("s","TearAmount",0.8)],
   [base(),o("Roughness","Roughness","float"),o("Specular","Specular","float")],
   "Parallax cornea refraction on a sphere with planar UVs; tear line is analytic."),
 M("FF-SH-003","FF_Hair","Character","surface","masked","hair",
   [b("UV"),("t","StrandTex","T_Hair_Strand"),("v","RootColor",[0.05,0.03,0.02]),("v","TipColor",[0.24,0.15,0.08]),("s","StrandTiling",3),("s","TangentJitter",0.35),("s","RoughnessBase",0.38),("s","Transmission",0.6),("m","Wetness",0)],
   [base(),o("Normal","Tangent","float3"),o("Roughness","Roughness","float"),o("Specular","Specular","float"),o("Backlit","Backlit","float"),o("OpacityMask","OpacityMask","float")],
   "Card hair. Needs r.HairStrands off for cards; use dithered AA."),
 M("FF-SH-004","FF_Fabric","Character","surface","opaque","cloth",
   [b("UV"),b("NormalWS"),b("CameraVector"),("t","WeaveTex","T_Fabric_Weave"),("v","BaseTint",[0.10,0.13,0.20]),("v","SheenColor",[0.35,0.38,0.5]),("s","SheenPower",3),("s","FuzzAmount",1),("s","WeaveTiling",10),("s","WeaveStrength",0.6),("m","Wetness",0),("m","Snow",0)],
   [base(),o("SubsurfaceColor","FuzzColor","float3"),o("CustomData0","Cloth","float"),o("Roughness","Roughness","float"),o("Normal","Normal","float3")],
   "Cloth shading model: FuzzColor=SubsurfaceColor pin, Cloth=CustomData0."),
 M("FF-SH-005","FF_ForgedMetal","Armor & Weapon","surface","opaque","default_lit",
   [b("UV"),("t","MetalTex","T_Metal_Forged"),("t","CurvatureTex","T_Curvature_Default"),("v","MetalColor",[0.52,0.50,0.47]),("v","GrimeColor",[0.055,0.04,0.028]),("s","Tiling",2),("s","EdgeWear",0.15),("s","GrimeAmount",0.8),("s","RoughnessBase",0.45),("s","HammerStrength",0.5),("m","Wetness",0)],
   [base(),o("Metallic","Metallic","float"),o("Roughness","Roughness","float"),o("Normal","Normal","float3")],
   "CurvatureTex is baked per mesh; the default is flat grey."),
 M("FF-SH-006","FF_RunicBlade","Armor & Weapon","surface","opaque","default_lit",
   [b("UV"),b("Time"),("t","RuneTex","T_Rune_Channel"),("v","SteelColor",[0.42,0.44,0.47]),("v","EnergyColor",[0.25,0.55,0.9]),("s","FlowSpeed",0.45),("s","ChargeLevel",0.6),("s","EmissiveIntensity",4)],
   [base(),o("EmissiveColor","Emissive","float3"),o("Metallic","Metallic","float"),o("Roughness","Roughness","float")],
   "Drive ChargeLevel from the attack (dynamic material instance)."),
 M("FF-SH-007","FF_TerrainSnow","Environment","surface","opaque","default_lit",
   [b("WorldPos"),b("NormalWS"),("t","SoilTex","T_Terrain_Soil"),("t","RockTex","T_Terrain_Rock"),("s","TileSizeCm",256),("s","Footprint",0),("m","Snow",0)],
   [base(),o("Roughness","Roughness","float"),o("(unconnected)","Height","float")],
   "Height-blended soil/rock/snow. Footprint comes from a render target. Height pin is raw 0..1: scale before using as depth offset."),
 M("FF-SH-008","FF_WetPuddle","Weather & Surface","surface","opaque","default_lit",
   [b("WorldPos"),b("NormalWS"),b("Time"),("t","GroundTex","T_Terrain_Soil"),("s","TileSizeCm",256),("s","Porosity",0.8),("m","Wetness",0),("m","PuddleLevel",0),("m","RainIntensity",0)],
   [base(),o("Roughness","Roughness","float"),o("Normal","Normal","float3"),o("Specular","Specular","float")],
   "Drying is handled by the weather controller ramping Wetness/PuddleLevel down at different rates."),
 M("FF-SH-009","FF_Water","Environment","surface","opaque","single_layer_water",
   [b("WorldPos"),b("Time"),b("DepthDiff"),("t","DetailTex","T_Water_Detail"),("v","ScatterColor",[0.05,0.35,0.38]),("v","AbsorbColor",[0.45,0.09,0.05]),("s","WaveStrength",1),("s","FoamWidthCm",60),("m","WindDir",[1,0.3,0])],
   [base(),o("Normal","Normal","float3"),o("Opacity","Opacity","float"),o("Roughness","Roughness","float"),o("WaterScattering","Scattering","float3"),o("WaterAbsorption","Absorption","float3")],
   "Single Layer Water: add a SingleLayerWaterMaterial output node and wire Scattering/Absorption to it (manual step)."),
 M("FF-SH-010","FF_Flame","Magic & Energy","surface","translucent","unlit",
   [b("UV"),b("Time"),("t","FlowTex","T_Flame_Flow"),("s","RiseSpeed",0.9),("s","Turbulence",0.35),("s","LifeAlpha",1),("s","EmissiveIntensity",1.8)],
   [base("EmissiveColor"),o("Opacity","Opacity","float")],
   "Sprite/mesh flame for Niagara. Keep screen coverage small: translucent overdraw."),
 M("FF-SH-011","FF_VoidDistort","Magic & Energy","surface","translucent","unlit",
   [b("UV"),b("Time"),("t","VeinTex","T_Void_Vein"),("v","RimColor",[0.20,0.09,0.28]),("s","SwirlSpeed",0.5),("s","CoreRadius",0.42),("s","DistortStrength",0.35)],
   [base("EmissiveColor"),o("Opacity","Opacity","float"),o("Refraction","Refraction","float2")],
   "Darkness reads by occlusion and lens bend. Refraction pin expects an IOR-style value; tune in engine."),
 M("FF-SH-012","FF_FilmicPost","Post-processing","post_process","opaque","unlit",
   [b("UV"),b("SceneColor"),("v","ShadowTint",[0.86,0.95,1.12]),("v","HighlightTint",[1.08,1.0,0.90]),("s","Saturation",0.92),("s","Vignette",0.22),("s","DamageAmount",0),("s","ImpactFrame",0),("s","FlashIntensity",1)],
   [base("EmissiveColor")],
   "Blendable location: before tonemapping. ImpactFrame is pulsed for 1-2 frames by gameplay cue."),
]

HT = {"float": "float", "float2": "float2", "float3": "float3"}
BUILTIN = {"UV": "float2", "ViewTS": "float3", "NormalWS": "float3", "CameraVector": "float3", "Time": "float",
           "WorldPos": "float3", "DepthDiff": "float", "SceneColor": "float4"}

def sections(m):
    src = (ROOT / m["hlsl"]).read_text()
    funcs, body = src.split("//--BODY--")
    return funcs.replace("//--FUNCS--", ""), body

def custom_code(m):
    """Exact text placed in the Unreal Custom node: helpers live in a struct, called through an instance."""
    funcs, body = sections(m)
    for n in re.findall(r"^float[234]?\s+(\w+)\(", funcs, re.M):
        body = re.sub(rf"\b{n}\(", f"F.{n}(", body)
    return f"struct FFFunctions {{{funcs}}};\nFFFunctions F;{body}"

def validate(m):
    """Parse and type-check custom_code with glslang. The code sits directly in the entry point
    (glslang's HLSL front end reports false recursion for struct methods called one level down)."""
    decl, loc = [], []
    for i in m["inputs"]:
        n, k = i["name"], i["kind"]
        if k == "t":
            decl.append(f"Texture2D {n}; SamplerState {n}Sampler;")
        else:
            t = BUILTIN[n] if k == "b" else ("float3" if isinstance(i["default"], list) else "float")
            loc.append(f"{t} {n} = ({t})0.5;")
    loc += [f"{o['type']} {o['output']} = ({o['type']})0;" for o in m["outputs"][1:]]
    code = custom_code(m)
    head, tail = code.split("\nFFFunctions F;")
    body, ret = tail.rsplit("return ", 1)
    src = "\n".join(decl) + "\n" + head + "\nfloat4 main() : SV_Target {\nFFFunctions F;\n" + "\n".join(loc) + \
        body + f"return float4({ret.split(';')[0]}, 1.0);\n}}\n"
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "s.hlsl"; p.write_text(src)
        r = subprocess.run(["glslangValidator", "-D", "-V", "-S", "frag", "-e", "main", "--auto-map-bindings",
                            "--auto-map-locations", "-o", d + "/o.spv", str(p)], capture_output=True, text=True)
        return r.returncode == 0, r.stdout + r.stderr

if __name__ == "__main__":
    for m in MATS: m["custom_code"] = custom_code(m)
    (ROOT / "data/materials.json").write_text(json.dumps(MATS, indent=1))
    have = shutil.which("glslangValidator")
    bad = 0
    for m in MATS:
        ok, log = validate(m) if have else (False, "glslang not installed")
        bad += not ok
        print(m["name"], "OK" if ok else "FAIL\n" + log)
        rows = "\n".join(f"| {dict(s='Scalar',v='Vector',t='Texture',m='MPC',b='Node')[i['kind']]} | {i['name']} | {'' if i['default'] is None else i['default']} |" for i in m["inputs"])
        outs = "\n".join(f"| {x['output']} | {x['pin']} | {x['type']} |" for x in m["outputs"])
        (ROOT / f"specs/material/{m['name']}.md").write_text(
            f"# {m['id']} {m['name']}\n\nDomain: {m['domain']} · Blend: {m['blend']} · Shading: {m['shading']}\n\n{m['notes']}\n\n"
            f"Graph: inputs → Custom node (`{m['hlsl']}`) → material pins\n\n| Input | Name | Default |\n|---|---|---|\n{rows}\n\n| Custom output | Material pin | Type |\n|---|---|---|\n{outs}\n")
    sys.exit(1 if bad else 0)
