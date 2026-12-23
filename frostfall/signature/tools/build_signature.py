"""Reads hlsl/FFS_*.ush, writes signature.json (single source for preview, Blender list and Unreal import),
builds motif mask and meshes, validates every shader (full and FF_LOW) with glslang and counts SPIR-V instructions."""
import json, pathlib, re, struct, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
INPUTS = [("P","float3"),("N","float3"),("V","float3"),("UV","float2"),("Time","float"),("Power","float"),("State","float"),
          ("Layers","float4"),("Hit0","float4"),("Hit1","float4"),("Hit2","float4"),("Hit3","float4")]
OUTPUTS = [("Base","float3","float3(0.5,0.5,0.5)"),("Metallic","float","0.0"),("Roughness","float","0.5"),("Height","float","0.0"),
           ("Emissive","float3","float3(0.0,0.0,0.0)"),("Opacity","float","1.0"),("Coat","float","0.0"),("Sheen","float3","float3(0.0,0.0,0.0)")]
MOTIF_DEFS = ("#define MOTIF(uv) Motif.Sample(MotifSampler, uv)\n"
    "#define TRIPLANAR(p, n) ((MOTIF((p).zy)*abs((n).x) + MOTIF((p).xz)*abs((n).y) + MOTIF((p).xy)*abs((n).z)) / (abs((n).x)+abs((n).y)+abs((n).z)))\n")
MODELS = ["SM_SIG_Sword","SM_SIG_Tablet","SM_SIG_Pauldron","SM_SIG_Crystal","SM_SIG_Drape","SM_SIG_Gate"]

def load():
    out = []
    for f in sorted((ROOT / "hlsl").glob("FFS_*.ush")):
        meta, body = {}, []
        for line in f.read_text().splitlines():
            m = re.match(r"//@(\w+) (.*)", line)
            if m: meta[m[1]] = m[2]
            else: body.append(line)
        meta["layers"] = meta["layers"].split("|"); meta["ordinary"] = [float(v) for v in meta["ordinary"].split(",")]
        assert meta["model"] in MODELS and len(meta["layers"]) == 4, f.name
        out.append(dict(name=f.stem, body="\n".join(body), **meta))
    return out

def validation_source(common, s, low):
    decl = "Texture2D Motif; SamplerState MotifSampler;\n" + MOTIF_DEFS
    loc = [f"{t} {n} = ({t})0.5;" for n, t in INPUTS] + [f"{t} {n} = {v};" for n, t, v in OUTPUTS]
    return (f"#define FF_LOW {int(low)}\n#define saturate_ saturate\n" + decl + common + "\nfloat4 main() : SV_Target {\n" + "\n".join(loc) + "\n" +
            s["body"] + "\nreturn float4(Base + Emissive + Sheen + float3(Metallic, Roughness, Height) * Opacity + float3(Coat,0.0,0.0), 1.0);\n}\n")

def instructions(spv):
    words = struct.unpack(f"<{len(spv)//4}I", spv); i, n = 5, 0
    while i < len(words): i += words[i] >> 16; n += 1
    return n

def validate(common, s, low):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "s.hlsl"; p.write_text(validation_source(common, s, low))
        r = subprocess.run(["glslangValidator","-D","-V","-S","frag","-e","main","--auto-map-bindings","--auto-map-locations","-o",d+"/o.spv",str(p)], capture_output=True, text=True)
        if r.returncode: return None, r.stdout
        return instructions((pathlib.Path(d) / "o.spv").read_bytes()), ""

def main():
    common = (ROOT / "hlsl/FF_Common.ush").read_text(); shaders = load(); bad = 0
    for s in shaders:
        hi, e1 = validate(common, s, False); lo, e2 = validate(common, s, True)
        if hi is None or lo is None: bad += 1; print(s["name"], "FAIL", e1[:700], e2[:700]); continue
        s["spirv_full"], s["spirv_low"] = hi, lo
        print(f"{s['name']:28s} OK  full={hi:5d}  low={lo:5d}")
    if bad: sys.exit(1)
    (ROOT / "signature.json").write_text(json.dumps(dict(common=common, motif_defs=MOTIF_DEFS, shaders=shaders), ensure_ascii=False, indent=1))
    print(len(shaders), "shaders validated")

if __name__ == "__main__":
    main()
