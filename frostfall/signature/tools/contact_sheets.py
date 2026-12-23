import base64, io, json, pathlib, sys
from PIL import Image, ImageDraw
ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = json.loads((pathlib.Path(sys.argv[1]) / "art_raw.json").read_text())
img = lambda u: Image.open(io.BytesIO(base64.b64decode(u.split(",")[1]))).convert("RGB")
def sheet(name, key, cols, labels):
    for part in range(2):
        chunk = rows[part*10:(part+1)*10]
        s = Image.new("RGB", (195*len(cols), 211*len(chunk)), (0,0,0)); d = ImageDraw.Draw(s)
        for y, r in enumerate(chunk):
            for x, c in enumerate(cols): s.paste(img(r[key][c]), (x*195, y*211))
            d.text((4, y*211+3), r["name"], fill=(255,220,120))
        for x, l in enumerate(labels): d.text((x*195+4, 16), l, fill=(180,220,255))
        s.save(ROOT / f"validation/{name}_{part+1}.jpg", quality=86)
sheet("lights", "lights", list(rows[0]["lights"]), ["day","night","sunset","indoor","rain","magic"])
sheet("distance", "dist", ["near","play","far"], ["near","play","far"])
metrics = [{k: r[k] for k in ("name","motion","low_diff","layer_diff")} for r in rows]
(ROOT / "validation/metrics.json").write_text(json.dumps(metrics, indent=1))
