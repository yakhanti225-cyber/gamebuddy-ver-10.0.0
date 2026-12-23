"""Procedural textures and VFX sprite atlas (numpy only, no AI generation, no third-party images).
Each texture uses its own construction. Size: env FF_TEX_SIZE (default 512). All tile except the atlas."""
import os, pathlib, numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
N = int(os.environ.get("FF_TEX_SIZE", 512))
y, x = np.mgrid[0:N, 0:N] / N
rng = lambda s: np.random.default_rng(s)
sat = lambda a: np.clip(a, 0, 1)
def smooth(a, b, v):
    t = sat((v - a) / (b - a)); return t * t * (3 - 2 * t)

def value(freq_x, freq_y, seed, px=None, py=None):
    px = x if px is None else px; py = y if py is None else py
    g = rng(seed).random((freq_y, freq_x))
    fx, fy = px * freq_x, py * freq_y
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    v = lambda a, b: g[(iy + b) % freq_y, (ix + a) % freq_x]
    return (v(0,0)*(1-tx) + v(1,0)*tx)*(1-ty) + (v(0,1)*(1-tx) + v(1,1)*tx)*ty

def fbm(f, seed, oct=4, **k):
    return sum(value(f << i, f << i, seed + i, **k) * 0.5 ** i for i in range(oct)) / sum(0.5 ** i for i in range(oct))

def worley(cells, seed):
    pts = rng(seed).random((cells, cells, 2))
    cx, cy = np.floor(x * cells).astype(int), np.floor(y * cells).astype(int)
    f1 = np.full(x.shape, 9.0); f2 = f1.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ax, ay = cx + dx, cy + dy
            p = pts[ay % cells, ax % cells]
            d = np.hypot(x * cells - (ax + p[..., 0]), y * cells - (ay + p[..., 1]))
            f2 = np.minimum(f2, np.maximum(f1, d)); f1 = np.minimum(f1, d)
    return f1, f2

def normal_rg(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    l = np.sqrt(dx*dx + dy*dy + 1)
    return sat(-dx / l * 0.5 + 0.5), sat(-dy / l * 0.5 + 0.5)

def lines(count, seed, length, width):
    """Tileable random strokes (scratches)."""
    r = rng(seed); a = np.zeros((N, N))
    for _ in range(count):
        p = r.random(2) * N; ang = r.normal(0.5, 0.6); L = r.uniform(*length) * N; s = r.uniform(.35, 1)
        t = np.arange(0, L)
        px = (p[0] + np.cos(ang) * t).astype(int) % N; py = (p[1] + np.sin(ang) * t).astype(int) % N
        fade = np.sin(np.pi * t / max(L, 1)) * s
        for o in range(width): np.maximum.at(a, ((py + o) % N, px), fade * (1 - o / width))
    return a

def save(name, *ch):
    a = (sat(np.dstack(ch)) * 255 + .5).astype(np.uint8)
    Image.fromarray(a[..., 0] if a.shape[2] == 1 else a).save(ROOT / f"textures/{name}.png", optimize=True)

def build():
    f1, f2 = worley(48, 1); g1, g2 = worley(19, 2)
    skin = smooth(0, .22, f2 - f1) * .75 + smooth(0, .12, g2 - g1) * .25 + fbm(96, 3, 2) * .2
    nx, ny = normal_rg(skin, 2.2)
    save("T_Skin_Micro", nx, ny, .65 + .35 * smooth(0, .3, f2 - f1), smooth(.35, .7, fbm(6, 4)))
    save("T_Skin_Thickness", .35 + .65 * fbm(4, 5, 3))
    fib = value(160, 6, 7) * .55 + value(61, 3, 8) * .3 + value(320, 24, 9) * .15
    save("T_Eye_IrisFiber", sat((fib - .5) * 1.8 + .5))
    wav = (value(8, 4, 10) - .5) * .03
    strand = value(96, 2, 11, px=x + wav); sid = value(48, 1, 12, px=x + wav)
    save("T_Hair_Strand", strand, sid, value(24, 3, 13), smooth(.22, .5, value(128, 1, 14, px=x + wav) * .7 + strand * .3 + (1 - y) * .12))
    k = 32
    warp, weft = np.abs(np.sin(np.pi * x * k)), np.abs(np.sin(np.pi * y * k))
    over = ((np.floor(x * k) + np.floor(y * k)) % 4 < 2)      # 2/2 twill
    weave = np.where(over, warp * (.7 + .3 * weft), weft * (.7 + .3 * warp)) + (value(k*4, k*4, 15) - .5) * .18
    nx, ny = normal_rg(weave, 2.0); save("T_Fabric_Weave", nx, ny, weave)
    h1, _ = worley(11, 16); hammer = sat(h1) ** 2 + fbm(8, 17) * .15
    nx, ny = normal_rg(hammer, 9 * N / 512)
    save("T_Metal_Forged", nx, ny, fbm(5, 18, 5), lines(260, 19, (.02, .18), 2))
    save("T_Curvature_Default", np.full((N, N), .5))
    # runes: angular glyphs on a centre fuller (original strokes on a 3x4 lattice)
    r = rng(20); groove = smooth(.11, .08, np.abs(x - .5)); glyph = np.zeros((N, N))
    def seg(a, b, w):
        ax, ay = a; bx, by = b; vx, vy = bx - ax, by - ay
        t = sat(((x - ax) * vx + (y - ay) * vy) / (vx*vx + vy*vy + 1e-9))
        return smooth(w * 1.6, w * .6, np.hypot(x - ax - vx * t, y - ay - vy * t))
    for i in range(7):
        cy = (i + .5) / 7
        nodes = [(.44 + .06 * c, cy - .045 + .03 * rr) for c in range(3) for rr in range(4)]
        at = r.integers(12)
        for _ in range(4):
            near = [j for j in range(12) if 0 < abs(j//4 - at//4) + abs(j%4 - at%4) <= 2]
            nxt = int(r.choice(near)); glyph = np.maximum(glyph, seg(nodes[at], nodes[nxt], .005)); at = nxt
    save("T_Rune_Channel", sat(groove * .8 + glyph), glyph, y)
    peb, _ = worley(26, 21); soil_h = sat(fbm(8, 22, 5) * .75 + smooth(.55, .2, peb) * .35)
    c = soil_h[..., None] * np.array([.20, .15, .10]) + .07 + (fbm(3, 23)[..., None] - .5) * np.array([.04, .06, .02])
    save("T_Terrain_Soil", c[..., 0], c[..., 1], c[..., 2], soil_h)
    r1, r2 = worley(6, 24); strata = value(3, 28, 25, py=y + fbm(4, 26) * .12)
    rock_h = sat(.35 + .4 * smooth(0, .35, r2 - r1) + .35 * (strata - .5) + .3 * (fbm(16, 27) - .5))
    c = rock_h[..., None] * np.array([.30, .30, .32]) + .08
    save("T_Terrain_Rock", c[..., 0], c[..., 1], c[..., 2], rock_h)
    r = rng(28); h = np.zeros((N, N))
    for _ in range(40):
        kx, ky = r.integers(-14, 15, 2)
        if kx == 0 and ky == 0: continue
        h += np.sin(2 * np.pi * (kx * x + ky * y) + r.random() * 6.28) / np.hypot(kx, ky) ** 1.5
    h = (h - h.min()) / (h.max() - h.min())
    nx, ny = normal_rg(h, 14 * N / 512); save("T_Water_Detail", nx, ny, value(40, 40, 29) * .6 + h * .4)
    wx, wy = fbm(4, 30), fbm(4, 31)
    lick = value(8, 3, 32, px=x + (wx - .5) * .35, py=y + (wy - .5) * .2)
    save("T_Flame_Flow", wx, wy, sat(lick * .7 + value(20, 7, 33, px=x + (wy - .5) * .2) * .5 - .1))
    wx, wy = fbm(3, 34), fbm(3, 35)
    vein = 1 - np.abs(fbm(7, 36, 4, px=x + (wx - .5) * .5, py=y + (wy - .5) * .5) * 2 - 1)
    save("T_Void_Vein", fbm(6, 37), vein ** 6)

def atlas():
    """4x4 sprite atlas, white RGB with shape in alpha. Order is used by preview and Niagara specs."""
    S = N // 2
    v, u = (np.mgrid[0:S, 0:S] + .5) / S * 2 - 1
    d = np.hypot(u, v); ang = np.arctan2(v, u); U, V = (u + 1) / 2, (v + 1) / 2
    nz = lambda f, s: value(f, f, s, px=U, py=V)
    def seg(ax, ay, bx, by, w):
        vx, vy = bx - ax, by - ay; t = sat(((u-ax)*vx + (v-ay)*vy) / (vx*vx + vy*vy + 1e-9))
        return smooth(w * 1.8, w * .5, np.hypot(u - ax - vx*t, v - ay - vy*t))
    ring = lambda r0, w: smooth(w * 2, w * .4, np.abs(d - r0))
    cells = [sat(1 - d) ** 2.2,                                                            # 0 glow
             sat(1 - np.abs(v) * 7) ** 1.5 * sat(1 - u * u)]                                # 1 spark streak
    for f in range(4):                                                                     # 2-5 smoke flipbook
        n = nz(4, 40) * .55 + value(9, 9, 41, px=U + f * .045, py=V - f * .06) * .45
        cells.append(sat((1 - d * (1.15 - f * .07)) * 1.8) * smooth(.22 + f * .09, .75, n))
    cells.append(smooth(.04, 0, np.maximum.reduce([u*.9 + v*.35 - .28, -u*.8 + v*.2 - .22, -v*.95 - .62, v*.7 + u*.1 - .6])) * (.55 + .45 * (u > v*.3)))  # 6 shard
    cells.append(smooth(1, .7, np.hypot(u * (1.9 + v), v * 1.1)) * (.6 + .4 * smooth(.3, 0, np.hypot(u+.12, v-.2))))  # 7 droplet
    cells.append(smooth(0, .08, (1 - u*u) * .46 - np.abs(v - .12 * u*u)) * (1 - .5 * smooth(.05, 0, np.abs(v - .12*u*u))))  # 8 leaf
    for seed in (50, 51):                                                                  # 9-10 glyphs
        r = rng(seed); a = np.zeros_like(u); p = (0.0, -.7)
        for _ in range(6):
            q = (float(r.choice([-.5, 0, .5])), float(r.choice([-.7, -.35, 0, .35, .7])))
            a = np.maximum(a, seg(*p, *q, .05)); p = q
        cells.append(a)
    c = np.zeros_like(u); r = rng(52)                                                      # 11 ground crack
    for i in range(9):
        a = i / 9 * 6.283 + r.random() * .4; p = (0.0, 0.0)
        for s in range(1, 7):
            a2 = a + r.normal(0, .35); q = (p[0] + np.cos(a2) * .16, p[1] + np.sin(a2) * .16)
            c = np.maximum(c, seg(*p, *q, .032 * (1 - s / 8))); p = q
    cells.append(c)
    a = ring(.92, .015) + ring(.66, .01)                                                   # 12 arcane array
    for i in range(3):
        t0, t1 = i * 2.094 - 1.571, (i + 1) * 2.094 - 1.571
        a = a + seg(.9*np.cos(t0), .9*np.sin(t0), .9*np.cos(t1), .9*np.sin(t1), .012)
    a = a + (np.abs(((ang * 18 / 6.283) % 1) - .5) < .12) * ((d > .72) & (d < .84)) + ring(.22, .012)
    cells.append(sat(a))
    b = ring(.94, .01) + ring(.5, .008)                                                    # 13 rite circle: petals
    for i in range(8):
        t = i * .785; b = b + smooth(.03, .008, np.abs(np.hypot(u - .55*np.cos(t), v - .55*np.sin(t)) - .3))
    cells.append(sat(b))
    cells.append(sat((1 - d) * 2) * smooth(.3, .7, nz(7, 53) + (1 - d) * .4))              # 14 scorch/frost patch
    cells.append(sat((sat(1 - np.abs(u*v) * 40) * sat(1 - d)) ** 1.4 + sat(1 - d * 3)))     # 15 contact star
    sheet = np.zeros((S*4, S*4))
    for i, c in enumerate(cells):
        sheet[(i//4)*S:(i//4+1)*S, (i%4)*S:(i%4+1)*S] = sat(c) * ((np.abs(u) < .97) & (np.abs(v) < .97))
    one = np.ones_like(sheet); save("T_VFX_Atlas_4x4", one, one, one, sheet)

if __name__ == "__main__":
    build(); atlas(); print(len(list((ROOT / "textures").glob("*.png"))), "textures")
