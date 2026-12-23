"""Original low-poly VFX meshes (OBJ, centimetres, Z up)."""
import pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent

def write(name, v, uv, faces):
    s = [f"# Frostfall {name}"] + [f"v {a:.3f} {b:.3f} {c:.3f}" for a, b, c in v] + [f"vt {a:.4f} {b:.4f}" for a, b in uv]
    s += ["f " + " ".join(f"{i+1}/{i+1}" for i in f) for f in faces]
    (ROOT / f"meshes/{name}.obj").write_text("\n".join(s) + "\n")

def strip(name, n, fn):
    v, uv = [], []
    for i in range(n + 1):
        t = i / n; a, b = fn(t); v += [a, b]; uv += [(t, 0), (t, 1)]
    write(name, v, uv, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(n)])

def spindle(name, sides, rings, seed, jitter):
    """Closed faceted solid from (height, radius) rings."""
    r = np.random.default_rng(seed); v, uv, f = [], [], []
    for j, (z, rad) in enumerate(rings):
        for i in range(sides):
            a = i / sides * 6.2832; k = rad * (1 + r.uniform(-jitter, jitter))
            v.append((np.cos(a) * k, np.sin(a) * k, z)); uv.append((i / sides, j / (len(rings) - 1)))
    for j in range(len(rings) - 1):
        for i in range(sides):
            p = j * sides; q = p + sides
            f.append((p + i, p + (i+1) % sides, q + (i+1) % sides, q + i))
    f.append(tuple(range(sides))[::-1]); f.append(tuple(range(len(v) - sides, len(v))))
    write(name, v, uv, f)

def main():
    arc = lambda r, a: (np.cos(a) * r, np.sin(a) * r, 0.0)
    strip("SM_FF_SlashCrescent", 32, lambda t: (arc(100 - 26*np.sin(np.pi*t)**.7, (t-.5)*2.6), arc(100 + 2*np.sin(np.pi*t), (t-.5)*2.6)))
    strip("SM_FF_ShockRing", 48, lambda t: (arc(78, t*6.2832), arc(100, t*6.2832)))
    for k in range(3):
        spindle(f"SM_FF_RockShard_{k+1:02d}", 5 + k, [(-9, 3), (-3, 11), (5, 8), (11, 2)], 10 + k, .35)
    spindle("SM_FF_IceCrystal", 6, [(0, 7), (8, 10), (46, 6), (62, .4)], 4, .08)
    spindle("SM_FF_ArrowShaft", 6, [(0, 1), (62, 1), (64, 2.6), (76, .1)], 5, 0)
    spindle("SM_FF_BarrierHex", 6, [(0, 30), (2.5, 28)], 6, 0)
    spindle("SM_FF_RuneDisc", 24, [(0, 60), (1, 60)], 7, 0)
    print(len(list((ROOT / "meshes").glob("*.obj"))), "meshes")

if __name__ == "__main__":
    main()
