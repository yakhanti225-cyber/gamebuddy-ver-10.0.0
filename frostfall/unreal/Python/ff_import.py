"""Frostfall Batch 01 importer. Run inside the Unreal Editor (Python Editor Script Plugin):
    py "<repo>/frostfall/unreal/Python/ff_import.py"
Creates assets under /Game/Frostfall only, and SKIPS any asset that already exists (never overwrites).
STATUS: written against the UE 5.x Python API; NOT yet executed in Unreal."""
import json, pathlib
import unreal

SRC = pathlib.Path(__file__).resolve().parents[2]
DEST = "/Game/Frostfall"
tools = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.MaterialEditingLibrary
report = []

def log(msg):
    report.append(msg); unreal.log("[Frostfall] " + msg)

def exists(path):
    return unreal.EditorAssetLibrary.does_asset_exist(path)

def import_files(folder, pattern, sub):
    for f in sorted((SRC / folder).glob(pattern)):
        path = f"{DEST}/{sub}/{f.stem}"
        if exists(path):
            log(f"skip existing {path}"); continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", str(f))
        task.set_editor_property("destination_path", f"{DEST}/{sub}")
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("replace_existing", False)
        tools.import_asset_tasks([task])
        if not exists(path):
            log(f"FAILED import {f.name}"); continue
        if sub == "Textures":
            tex = unreal.load_asset(path)
            colour = f.stem.startswith("T_Terrain")
            tex.set_editor_property("srgb", colour)
            # packed maps keep all four channels, so never TC_NORMALMAP
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT if colour else unreal.TextureCompressionSettings.TC_BC7)
            unreal.EditorAssetLibrary.save_loaded_asset(tex)
        log(f"imported {path}")

WEATHER_SCALARS = ["Wetness", "Snow", "PuddleLevel", "RainIntensity", "Temperature", "LightningFlash"]

def make_mpc():
    path = f"{DEST}/Weather/MPC_FF_Weather"
    if exists(path):
        return unreal.load_asset(path)
    mpc = tools.create_asset("MPC_FF_Weather", f"{DEST}/Weather", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    scalars = []
    for name in WEATHER_SCALARS:
        p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", name); scalars.append(p)
    wind = unreal.CollectionVectorParameter(); wind.set_editor_property("parameter_name", "WindDir")
    wind.set_editor_property("default_value", unreal.LinearColor(1.0, 0.3, 0.0, 0.0))
    mpc.set_editor_property("scalar_parameters", scalars)
    mpc.set_editor_property("vector_parameters", [wind])
    unreal.EditorAssetLibrary.save_loaded_asset(mpc)
    log(f"created {path}")
    return mpc

def node(mat, cls, x, y, **props):
    e = lib.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e

def connect(a, a_out, b, b_in):
    if not lib.connect_material_expressions(a, a_out, b, b_in):
        log(f"MANUAL: connect {a.get_name()}.{a_out} -> {b.get_name()}.{b_in}")

def source_node(mat, i, mpc, y):
    """Returns (expression, output name) feeding one Custom node input."""
    n, k, d = i["name"], i["kind"], i["default"]
    x = -900
    if k == "s":
        return node(mat, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=n, default_value=float(d)), ""
    if k == "v":
        return node(mat, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=n, default_value=unreal.LinearColor(d[0], d[1], d[2], 1.0)), ""
    if k == "t":
        return node(mat, unreal.MaterialExpressionTextureObjectParameter, x, y, parameter_name=n, texture=unreal.load_asset(f"{DEST}/Textures/{d}")), ""
    if k == "m":
        return node(mat, unreal.MaterialExpressionCollectionParameter, x, y, collection=mpc, parameter_name=n), ""
    simple = {"UV": unreal.MaterialExpressionTextureCoordinate, "Time": unreal.MaterialExpressionTime, "WorldPos": unreal.MaterialExpressionWorldPosition,
              "NormalWS": unreal.MaterialExpressionVertexNormalWS, "CameraVector": unreal.MaterialExpressionCameraVectorWS}
    if n in simple:
        return node(mat, simple[n], x, y), ""
    if n == "ViewTS":
        cam = node(mat, unreal.MaterialExpressionCameraVectorWS, x - 250, y)
        tr = node(mat, unreal.MaterialExpressionTransform, x, y, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
        connect(cam, "", tr, ""); return tr, ""
    if n == "DepthDiff":
        sd = node(mat, unreal.MaterialExpressionSceneDepth, x - 250, y)
        pd = node(mat, unreal.MaterialExpressionPixelDepth, x - 250, y + 80)
        sub = node(mat, unreal.MaterialExpressionSubtract, x, y)
        connect(sd, "", sub, "A"); connect(pd, "", sub, "B"); return sub, ""
    if n == "SceneColor":
        return node(mat, unreal.MaterialExpressionSceneTexture, x, y, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), "Color"
    raise ValueError(n)

SHADING = {"default_lit": "MSM_DEFAULT_LIT", "subsurface_profile": "MSM_SUBSURFACE_PROFILE", "hair": "MSM_HAIR", "cloth": "MSM_CLOTH",
           "single_layer_water": "MSM_SINGLE_LAYER_WATER", "unlit": "MSM_UNLIT"}
BLEND = {"opaque": "BLEND_OPAQUE", "masked": "BLEND_MASKED", "translucent": "BLEND_TRANSLUCENT"}
CMOT = {"float": "CMOT_FLOAT1", "float2": "CMOT_FLOAT2", "float3": "CMOT_FLOAT3"}
PIN = {"BaseColor": "MP_BASE_COLOR", "EmissiveColor": "MP_EMISSIVE_COLOR", "Roughness": "MP_ROUGHNESS", "Specular": "MP_SPECULAR", "Normal": "MP_NORMAL",
       "SubsurfaceColor": "MP_SUBSURFACE_COLOR", "Opacity": "MP_OPACITY", "OpacityMask": "MP_OPACITY_MASK", "Metallic": "MP_METALLIC",
       "CustomData0": "MP_CUSTOM_DATA0", "Refraction": "MP_REFRACTION"}

def make_material(m, mpc):
    path = f"{DEST}/Materials/M_{m['name']}"
    if exists(path):
        log(f"skip existing {path}"); return
    mat = tools.create_asset(f"M_{m['name']}", f"{DEST}/Materials", unreal.Material, unreal.MaterialFactoryNew())
    if m["domain"] == "post_process":
        mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    else:
        mat.set_editor_property("blend_mode", getattr(unreal.BlendMode, BLEND[m["blend"]]))
        mat.set_editor_property("shading_model", getattr(unreal.MaterialShadingModel, SHADING[m["shading"]]))
    custom = node(mat, unreal.MaterialExpressionCustom, -350, 0, description=m["name"], code=m["custom_code"],
                  output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    inputs = []
    for i in m["inputs"]:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", i["name"]); inputs.append(ci)
    custom.set_editor_property("inputs", inputs)
    outputs = []
    for o in m["outputs"][1:]:
        co = unreal.CustomOutput(); co.set_editor_property("output_name", o["output"])
        co.set_editor_property("output_type", getattr(unreal.CustomMaterialOutputType, CMOT[o["type"]])); outputs.append(co)
    custom.set_editor_property("additional_outputs", outputs)
    for row, i in enumerate(m["inputs"]):
        src, out = source_node(mat, i, mpc, -500 + row * 110)
        connect(src, out, custom, i["name"])
    for o in m["outputs"]:
        pin = PIN.get(o["pin"])
        out = "" if o["output"] == "return" else o["output"]
        prop = getattr(unreal.MaterialProperty, pin, None) if pin else None
        if prop is None or not lib.connect_material_property(custom, out, prop):
            log(f"MANUAL: {m['name']} output {o['output']} -> {o['pin']}")
    if m["shading"] == "single_layer_water":
        cls = getattr(unreal, "MaterialExpressionSingleLayerWaterMaterialOutput", None)
        if cls:
            w = node(mat, cls, 100, 500)
            connect(custom, "Scattering", w, "ScatteringCoefficients"); connect(custom, "Absorption", w, "AbsorptionCoefficients")
        else:
            log("MANUAL: add SingleLayerWaterMaterial output node")
    lib.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    log(f"created {path} (check the material compile log)")

def main():
    import_files("textures", "*.png", "Textures")
    import_files("meshes", "*.obj", "Meshes")
    mpc = make_mpc()
    for m in json.loads((SRC / "data/materials.json").read_text()):
        try:
            make_material(m, mpc)
        except Exception as e:                       # keep going, report every failure
            log(f"ERROR {m['name']}: {e}")
    out = pathlib.Path(unreal.Paths.project_saved_dir()) / "frostfall_import_report.txt"
    out.write_text("\n".join(report), encoding="utf-8")
    log(f"report written to {out}")

main()
