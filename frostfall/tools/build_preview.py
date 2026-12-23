"""Bundles the preview into one offline HTML file (preview/index.html)."""
import base64, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data"))
from effects_batch01 import EFFECTS
mats = json.loads((ROOT / "data/materials.json").read_text())
data = dict(effects=EFFECTS, materials=mats,
    hlsl={m["name"]: (ROOT / m["hlsl"]).read_text() for m in mats},
    textures={p.stem: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() for p in sorted((ROOT / "textures").glob("*.png"))},
    meshes={p.stem: p.read_text() for p in sorted((ROOT / "meshes").glob("*.obj"))})
src = ROOT / "preview/src"
js = "\n".join((src / f).read_text() for f in ("core.js", "vfx.js", "shaderlab.js", "app.js"))
html = (src / "page.html").read_text().replace("/*DATA*/", "const DATA = " + json.dumps(data, ensure_ascii=False) + ";").replace("/*APP*/", js)
(ROOT / "preview/index.html").write_text(html)
print("preview/index.html", len(html) // 1024, "KB")
