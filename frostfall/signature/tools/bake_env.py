"""Prefilters the CC0 Poly Haven HDRIs bundled with Blender (see env/LICENSE.txt) into RGBE PNG mip levels
and finds the key-light direction of each. Run with a Python that has bpy, numpy and pillow."""
import json, pathlib, shutil, numpy as np, bpy
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
WORLD = pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world"
NAMES = ["courtyard", "night", "sunset", "interior", "forest", "studio"]

def load(name):
    im = bpy.data.images.load(str(WORLD / f"{name}.exr")); w, h = im.size
    px = np.empty(w*h*4, np.float32); im.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[::-1, :, :3].copy()                       # top row = zenith

def resize(a, w, h):
    fy, fx = a.shape[0]//h, a.shape[1]//w
    return a[:h*fy, :w*fx].reshape(h, fy, w, fx, 3).mean((1, 3))

def dirs(w, h):
    u, v = np.meshgrid((np.arange(w)+.5)/w, (np.arange(h)+.5)/h)
    phi, th = (u-.5)*2*np.pi, v*np.pi
    return np.stack([np.sin(th)*np.sin(phi), np.cos(th), np.sin(th)*np.cos(phi)], -1).astype(np.float32), np.sin(th).astype(np.float32)

def convolve(src, w, h, power):
    sd, sw = dirs(src.shape[1], src.shape[0]); sd = sd.reshape(-1, 3); sw = sw.ravel(); col = src.reshape(-1, 3)
    od = dirs(w, h)[0].reshape(-1, 3); out = np.empty_like(od)
    for i in range(0, len(od), 512):
        k = np.clip(od[i:i+512] @ sd.T, 0, 1) ** power * sw
        out[i:i+512] = (k @ col) / k.sum(1, keepdims=True)
    return out.reshape(h, w, 3)

def rgbe(a):
    m = a.max(-1); e = np.where(m > 1e-9, np.floor(np.log2(np.maximum(m, 1e-9))) + 1, -128)
    scale = 256.0 / np.exp2(e)
    return np.dstack([np.clip(a*scale[..., None], 0, 255), np.clip(e+128, 0, 255)]).astype(np.uint8)

def main():
    (ROOT / "env").mkdir(exist_ok=True); shutil.copy(WORLD / "license.txt", ROOT / "env/LICENSE.txt")
    meta = {}
    for n in NAMES:
        hdr = np.clip(load(n), 0, 200)
        base = resize(hdr, 512, 256); src = resize(hdr, 128, 64)
        levels = [base, convolve(resize(hdr, 256, 128), 256, 128, 700), convolve(src, 128, 64, 90), convolve(src, 64, 32, 18), convolve(src, 32, 16, 4), convolve(src, 16, 8, 1)]
        for i, l in enumerate(levels): Image.fromarray(rgbe(l), "RGBA").save(ROOT / f"env/{n}_{i}.png", optimize=True)
        d, sw = dirs(128, 64); lum = src @ [0.2126, 0.7152, 0.0722]
        sel = lum > np.percentile(lum, 99); vec = (d[sel] * (lum*sw)[sel][:, None]).sum(0); vec /= np.linalg.norm(vec)
        if vec[1] < .3: vec[1] = .3; vec /= np.linalg.norm(vec)          # keep shadows under the object
        mean = float((lum*sw).sum()/sw.sum())
        meta[n] = dict(sun=[round(float(v), 4) for v in vec], mean=round(mean, 4), levels=len(levels))
        print(n, meta[n])
    (ROOT / "env/env.json").write_text(json.dumps(meta, indent=1))

if __name__ == "__main__":
    main()
