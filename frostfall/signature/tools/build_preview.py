import base64, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "signature.json").read_text())
data["motif"] = base64.b64encode((ROOT / "textures/T_SIG_Motif.png").read_bytes()).decode()
data["meshes"] = {p.stem: p.read_text() for p in sorted((ROOT / "meshes").glob("*.obj"))}
html = (ROOT / "preview/page.html").read_text().replace("/*DATA*/", "const DATA = " + json.dumps(data, ensure_ascii=False) + ";").replace("/*APP*/", (ROOT / "preview/app.js").read_text())
(ROOT / "preview/index.html").write_text(html)
print("preview/index.html", len(html.encode()) // 1024, "KB")
