"""Builds shader/VFX manifests (JSON+CSV), Niagara specs and preview data from the data folder."""
import csv, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
from effects_batch01 import EFFECTS
MATS = json.loads((ROOT / "data/materials.json").read_text())
SRC = "Original; authored or script-generated for Frostfall"; LIC = "Project-owned; no third-party assets"
FIELDS = ["asset_id","name","category","behaviour","batch","dependencies","source","license","parameters","quality_tier",
          "preview_status","unreal_import_status","performance_test_status","animation_ref","material_library_ref"]

def rec(**kw):
    r = dict(batch="planned", dependencies="", source="", license="", parameters="", quality_tier="TBD", behaviour="",
             preview_status="Not started", unreal_import_status="Not imported", performance_test_status="Not tested",
             animation_ref="UNMAPPED", material_library_ref="UNMAPPED"); r.update(kw); return r

def sections(path):
    out, cur = [], None
    for l in (ROOT / path).read_text().splitlines():
        if l.startswith("#") or not l.strip(): continue
        m = re.match(r"\[(.+):(\d+)\]$", l)
        if m: cur = (m[1], int(m[2]), []); out.append(cur)
        else: cur[2].append(l)
    return out

def shaders():
    rows, n, by = [], 12, {m["name"]: m for m in MATS}
    for cat, want, lines in sections("data/catalog_shaders.txt"):
        assert len(lines) == want, (cat, len(lines))
        for l in lines:
            name, beh = l.split("|"); star = name.endswith("*"); name = name.rstrip("*")
            if star:
                m = by[name]
                deps = [i["default"] for i in m["inputs"] if i["kind"] == "t"] + (["MPC_FF_Weather"] if any(i["kind"] == "m" for i in m["inputs"]) else []) + [m["hlsl"]]
                rows.append(rec(asset_id=m["id"], name=name, category=cat, behaviour=beh, batch="01", dependencies="; ".join(deps), source=SRC, license=LIC,
                    parameters="; ".join(i["name"] for i in m["inputs"] if i["kind"] in "svm"), quality_tier="Low-Cinematic (untested)",
                    preview_status="WebGL approximation", unreal_import_status="Script ready; NOT run in Unreal"))
            else:
                n += 1; rows.append(rec(asset_id=f"FF-SH-{n:03d}", name=name, category=cat, behaviour=beh))
    assert len(rows) == 60 and len({r["name"] for r in rows}) == 60 and sum(r["batch"] == "01" for r in rows) == 12
    return rows

def vfx():
    rows, n, by = [], 24, {e["key"]: e for e in EFFECTS}
    for cat, want, lines in sections("data/catalog_vfx.txt"):
        items = []
        for l in lines:
            grp = ""
            if re.match(r"[A-Za-z ]+: ", l): grp, l = l.split(": ", 1)
            items += [(grp, x) for x in l.split("|")]
        assert len(items) == want, (cat, len(items))
        for grp, it in items:
            name, beh = it.split("~"); key = name.replace(" ", "")
            e = by.get(key)
            if e:
                rows.append(rec(asset_id=e["id"], name=key, category=cat, behaviour=beh, batch="01",
                    dependencies="T_VFX_Atlas_4x4; " + "; ".join(sorted({"SM_FF_" + {"rock":"RockShard","ice":"IceCrystal"}[l["mesh"]] for l in e["layers"] if l["k"] == "shards"})),
                    source=SRC, license=LIC, parameters="User.Direction; User.Severity; User.WeaponWeight; User.AttackSpeed; User.SurfaceType; User.DensityScale",
                    quality_tier="Low-Cinematic (untested)", preview_status="WebGL approximation", unreal_import_status="Spec only; Niagara system NOT built",
                    animation_ref=f"proposed: AN_{e['key']} (not matched to 420-animation list)"))
            else:
                n += 1; rows.append(rec(asset_id=f"FF-VFX-{n:03d}", name=key, category=cat, behaviour=(grp + ": " if grp else "") + beh))
    names = [r["name"] for r in rows]
    dup = {x for x in names if names.count(x) > 1}
    assert len(rows) == 300 and not dup, (len(rows), dup)
    assert sum(r["batch"] == "01" for r in rows) == 24, [k for k in by if k not in names]
    return rows

def niagara():
    ribbon = {"trail": "Ribbon", "helix": "Ribbon", "threads": "Ribbon", "string": "Ribbon", "bolt": "Beam (ribbon)", "ring": "Mesh (SM_FF_ShockRing)",
              "particles": "Sprite", "glyphs": "Sprite", "shards": "Mesh", "arrow": "Mesh (SM_FF_ArrowShaft)", "dome": "Mesh (SM_FF_BarrierHex)",
              "orb": "Mesh (sphere, FF_VoidDistort)", "pillars": "Sprite", "ghost": "PoseableMesh snapshot (not Niagara)", "decal": "DecalComponent",
              "decals": "DecalComponent", "distort": "Sprite (refraction)", "flash": "Sprite", "shake": "CameraShake asset (not Niagara)", "impactframe": "FF_FilmicPost parameter (not Niagara)"}
    for e in EFFECTS:
        em = []
        for i, l in enumerate(e["layers"]):
            count = l.get("count", 1)
            collide = "bounce" in l
            sim = "CPU" if collide or count < 120 or l["k"] != "particles" else "GPU"
            em.append(dict(emitter=f"E{i:02d}_{l['n'].replace(' ', '')}", renderer=ribbon[l["k"]], stage=l["s"], sim=sim,
                start_s=l["t"], duration_s=l["d"], cull_priority=["essential (never culled)","standard","cosmetic"][l["p"]],
                burst_count=count, collision="CPU plane/scene depth" if collide else "none",
                sprite_atlas_cell=l.get("spr"), source_values={k: v for k, v in l.items() if k not in "nkstdp"}))
        spec = dict(asset_id=e["id"], system=f"NS_FF_{e['key']}", thai_name=e["th"], class_=e["cls"], element=e["element"],
            gameplay_cue=f"GameplayCue.FF.{e['cls']}.{e['key']}", units="preview metres, Y up, +X forward. Unreal = (x, z, y) * 100 cm",
            anim=dict(type=e["anim"], notify_windup_s=0.0, notify_active_s=e["windup"], notify_contact_s=e["hit"], end_s=e["length"]), sync=e["sync"],
            user_params={"User.Direction": "Vector", "User.Severity": "Float 0..1", "User.WeaponWeight": "Float 0..1", "User.AttackSpeed": "Float (time scale)", "User.SurfaceType": "Int", "User.DensityScale": "Float"},
            response_rules={"spawn_count": "base * DensityScale * lerp(0.7,1.3,Severity)", "shake_and_debris": "* lerp(0.6,1.4,WeaponWeight)", "playback": "AttackSpeed scales anticipation and trail only"},
            effect_type="EFT_FF_Combat", pooling="AutoRelease", fixed_bounds_cm=[-400,-400,-50,500,400,400], significance="distance to local view; own player first", cull_distance_cm=6000,
            emitters=em, status="Specification only. Not authored or tested in Unreal.")
        (ROOT / f"specs/niagara/NS_FF_{e['key']}.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False))

def main():
    for fname, rows in (("shader_manifest", shaders()), ("vfx_manifest", vfx())):
        (ROOT / f"manifests/{fname}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
        with open(ROOT / f"manifests/{fname}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
        print(fname, len(rows), "rows")
    niagara(); print(len(EFFECTS), "niagara specs")

if __name__ == "__main__":
    main()
