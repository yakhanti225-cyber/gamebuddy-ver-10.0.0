"""Motif mask (every stroke is an explicitly listed coordinate, no random scatter, no AI imagery) and models.
Rime Script grammar: a stem plus barbs, all strokes on 60-degree directions like broken ice dendrites."""
import math, pathlib, numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
N = 1024
# 12 glyphs on a unit triangular lattice: each stroke = (x0,y0, angle_in_60deg_steps, length); order = writing order
GLYPHS = [
 [(0,-1,1.5,2),(0,0,.5,.6),(0,.4,2.5,.5)], [(0,-1,1.5,2),(0,-.4,0,.6),(0,.3,3,.5),(0,.3,1,.4)],
 [(-.4,-.8,1,1.6),(.4,.6,3,.7),(-.1,-.1,0,.5)], [(0,-1,1.5,1.1),(0,.1,1,.8),(0,.1,2,.8),(0,.55,0,.35)],
 [(-.5,-.6,0,.9),(.4,-.6,2,1.2),(-.2,0,5,.5),(-.2,0,0,.4)], [(.3,-1,2,.7),(-.05,-.4,1,.9),(.4,.4,2,.7),(.4,.4,0,.3)],
 [(0,-.9,1.5,1.8),(0,-.3,4,.6),(0,.2,5,.6),(0,.9,3,.4)], [(-.4,.7,5,1.5),(.35,-.6,3,.8),(.1,.2,1,.6)],
 [(-.3,-.9,1.5,1.3),(-.3,.4,0,.7),(.4,.4,4,.9),(0,-.2,0,.3)], [(0,0,0,.5),(0,0,2,.8),(0,0,4,.8),(.5,0,1,.6),(0,-.7,3,.4)],
 [(-.2,-1,1,1),(.3,-.15,2,1),(-.2,.7,0,.6),(.4,.7,5,.35)], [(.2,-1,1.5,2),(.2,-.6,3,.6),(.2,0,3,.45),(.2,.6,3,.3),(.2,.6,1,.35)],
]
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N

def stroke(canvas, pts, width, order=None, o0=0.0, o1=0.0, taper=0.5):
    """Draw a polyline (uv units, wrapping) with hand-like taper; optionally record writing order."""
    total = sum(math.dist(pts[i], pts[i+1]) for i in range(len(pts)-1)) or 1
    done = 0.0
    for i in range(len(pts)-1):
        (ax, ay), (bx, by) = pts[i], pts[i+1]; L = math.dist(pts[i], pts[i+1]) or 1e-6
        pad = width * 2
        x0, x1 = int((min(ax,bx)-pad)*N), int((max(ax,bx)+pad)*N)+1
        y0, y1 = int((min(ay,by)-pad)*N), int((max(ay,by)+pad)*N)+1
        X, Y = np.meshgrid(np.arange(x0,x1), np.arange(y0,y1))
        u, v = X / N, Y / N
        t = np.clip(((u-ax)*(bx-ax) + (v-ay)*(by-ay)) / (L*L), 0, 1)
        g = (done + t*L) / total                              # progress along whole stroke
        w = width * (1 - taper * g)
        d = np.hypot(u - ax - (bx-ax)*t, v - ay - (by-ay)*t)
        a = np.clip((w - d) * N / 2.0 + 0.5, 0, 1)
        iy, ix = Y % N, X % N
        better = a > canvas[iy, ix]
        canvas[iy[better], ix[better]] = a[better]
        if order is not None: order[iy[better], ix[better]] = (o0 + (o1-o0)*g)[better]
        done += L

def bez(p0, p1, p2, p3, n=28):
    t = np.linspace(0, 1, n)[:, None]; P = [np.array(p, float) for p in (p0,p1,p2,p3)]
    q = (1-t)**3*P[0] + 3*(1-t)**2*t*P[1] + 3*(1-t)*t*t*P[2] + t**3*P[3]
    return [tuple(v) for v in q]

def motifs():
    R, G, B, A = (np.zeros((N, N), np.float32) for _ in range(4))
    # B/A: a column of glyphs down the middle, one writing order for the whole column
    seq = [0, 4, 9, 2, 6, 11, 3, 7]
    for k, gi in enumerate(seq):
        cy, strokes = (k + .5) / len(seq), GLYPHS[gi]
        for j, (x, y, d, ln) in enumerate(strokes):
            ang = d * math.pi / 3
            a = (.5 + x*.055, cy + y*.048); b = (a[0] + math.cos(ang)*ln*.055, a[1] + math.sin(ang)*ln*.048)
            stroke(B, [a, b], .0085, A, (k + j/len(strokes))/len(seq), (k + (j+1)/len(strokes))/len(seq), taper=.45)
    # R: engraving vine, three unequal main curves with curls, barbs on alternating sides
    mains = [bez((.05,.93),(.02,.55),(.45,.62),(.40,.30)), bez((.40,.30),(.37,.08),(.68,.04),(.74,.20)),
             bez((.74,.20),(.80,.36),(.60,.40),(.62,.28)), bez((.22,.63),(.55,.82),(.62,.56),(.93,.66)),
             bez((.93,.66),(1.02,.72),(.90,.90),(.80,.80)), bez((.55,.69),(.50,.95),(.72,.98),(.70,.86))]
    for c in mains:
        stroke(R, c, .013, taper=.55)
        for n, i in enumerate(range(5, len(c)-4, 6)):
            (ax, ay), (bx, by) = c[i-1], c[i]; ang = math.atan2(by-ay, bx-ax) + (1 if n % 2 else -1) * math.pi/3
            ln = .075 - .008*n
            tip = (bx + math.cos(ang)*ln, by + math.sin(ang)*ln)
            stroke(R, [(bx,by), tip], .0075, taper=.7)
            stroke(R, [tip, (tip[0]+math.cos(ang - math.pi/3)*ln*.4, tip[1]+math.sin(ang - math.pi/3)*ln*.4)], .003, taper=.6)
    # G: embroidery, frost boughs (stitched: broken into satin stitches)
    def bough(a, ang, ln, depth):
        b = (a[0] + math.cos(ang)*ln, a[1] + math.sin(ang)*ln)
        stroke(G, [a, b], .004 + .0035*depth, taper=.35)
        if depth == 0: return
        for f, side, s in ((.3, 1, .52), (.52, -1, .46), (.74, 1, .3)):
            bough((a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f), ang + side*math.pi/3, ln*s, depth-1)
    for a, deg, ln in (((.08,.96),-60,.46), ((.52,.99),-90,.30), ((.64,.52),-30,.34), ((.10,.40),0,.30), ((.60,.16),-120,.20)):
        bough(a, math.radians(deg), ln, 2)
    G *= np.clip((np.abs(((xx*1.0 + yy*.6) * 90) % 1 - .5) - .06) * 9, .25, 1)
    img = np.dstack([R, G, B, A])
    Image.fromarray((np.clip(img, 0, 1)*255+.5).astype(np.uint8), "RGBA").save(ROOT / "textures/T_SIG_Motif.png", optimize=True)

# ---------- models (Y up, preview units) ----------
class Mesh:
    def __init__(s): s.v, s.n, s.f = [], [], []
    def grid(s, fn, nu, nv, flip=False):
        """Smooth parametric patch with normals from neighbouring samples."""
        P = np.array([[fn(i/nu, j/nv) for i in range(nu+1)] for j in range(nv+1)], float)
        du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); Nn = np.cross(du, dv) * (-1 if flip else 1)
        l = np.linalg.norm(Nn, axis=2, keepdims=True); Nn = Nn / np.where(l < 1e-9, 1, l)
        base = len(s.v); s.v += [tuple(p) for p in P.reshape(-1,3)]; s.n += [tuple(p) for p in Nn.reshape(-1,3)]
        for j in range(nv):
            for i in range(nu):
                a = base + j*(nu+1) + i; b, c, d = a+1, a+nu+2, a+nu+1
                s.f += [(a,c,b), (a,d,c)] if flip else [(a,b,c), (a,c,d)]
    def flat(s, pts, centre):
        """Flat polygon; winding and normal chosen to face away from centre."""
        p = [np.array(q, float) for q in pts]
        n = np.cross(p[1]-p[0], p[2]-p[0])
        if np.linalg.norm(n) < 1e-9: n = np.cross(p[2]-p[0], p[-1]-p[0])
        n /= np.linalg.norm(n) or 1
        if np.dot(n, sum(p)/len(p) - np.array(centre, float)) < 0: n = -n; p = p[::-1]
        base = len(s.v); s.v += [tuple(q) for q in p]; s.n += [tuple(n)]*len(p)
        s.f += [(base, base+i, base+i+1) for i in range(1, len(p)-1)]
    def loft(s, rings, caps=True):
        """Faceted solid through rings of equal vertex count."""
        for a, b in zip(rings, rings[1:]):
            c = np.mean(np.array(a+b), axis=0)
            for i in range(len(a)):
                j = (i+1) % len(a)
                s.flat([a[i], a[j], b[j]], c); s.flat([a[i], b[j], b[i]], c)
        if caps:
            for ring, other in ((rings[0], rings[1]), (rings[-1], rings[-2])):
                s.flat(ring, np.mean(np.array(other), axis=0))
    def save(s, name):
        out = [f"# Frostfall {name}"] + [f"v {x:.4f} {y:.4f} {z:.4f}" for x,y,z in s.v] + [f"vn {x:.4f} {y:.4f} {z:.4f}" for x,y,z in s.n]
        out += ["f " + " ".join(f"{i+1}//{i+1}" for i in f) for f in s.f]
        (ROOT / f"meshes/{name}.obj").write_text("\n".join(out)+"\n")

def ellipse(y, rx, rz, n, cx=0.0, cz=0.0, a0=0.0):
    return [(cx + rx*math.cos(a0 + i/n*2*math.pi), y, cz + rz*math.sin(a0 + i/n*2*math.pi)) for i in range(n)]

def meshes():
    m = Mesh()   # sword: diamond blade, down-swept guard, wrapped grip, faceted pommel
    blade = [(-.42,.125,.034),(0,.15,.036),(.55,.128,.032),(1.0,.14,.028),(1.22,.105,.022),(1.5,.004,.002)]
    m.loft([[(-w,y,0),(-w*.34,y,t*.7),(0,y,t),(w*.34,y,t*.7),(w,y,0),(w*.34,y,-t*.7),(0,y,-t),(-w*.34,y,-t*.7)] for y,w,t in blade])
    for side in (-1,1):
        pts = [(0,-.46,.07,.06),(.2,-.47,.055,.045),(.34,-.52,.04,.033),(.41,-.44,.015,.012)]
        m.loft([[(side*x, y + h*math.sin(a), h*math.cos(a)*.9) for a in [i/6*2*math.pi for i in range(6)]] for x,y,h,_ in pts])
    m.loft([ellipse(y, r, r*.8, 10) for y, r in [(-1.02,.05),(-.92,.062),(-.88,.05),(-.78,.058),(-.72,.048),(-.62,.056),(-.56,.047),(-.48,.052)]])
    m.loft([ellipse(y, r, r*.7, 7) for y, r in [(-1.2,.02),(-1.15,.085),(-1.07,.095),(-1.01,.05)]])
    m.save("SM_SIG_Sword")
    m = Mesh()   # tablet: hand-chipped slab with bevel
    outline = [(-.72,-1.05),(.68,-1.08),(.75,-.3),(.70,.42),(.76,.82),(.52,1.0),(.36,.93),(-.05,1.1),(-.48,1.02),(-.73,.76),(-.69,.1),(-.76,-.5)]
    ring = lambda s, z: [(x*s, y*(1-(1-s)*.7), z) for x,y in outline]
    m.loft([ring(.95,-.14), ring(1,-.09), ring(1,.09), ring(.95,.14)])
    m.save("SM_SIG_Tablet")
    m = Mesh()   # pauldron: dome, rolled lip and two lames
    def dome(rad, t0, t1, yoff, squash):
        return lambda u,v: (rad*math.sin(t0+(t1-t0)*v)*math.cos(u*2*math.pi), rad*math.cos(t0+(t1-t0)*v)*squash + yoff, rad*math.sin(t0+(t1-t0)*v)*math.sin(u*2*math.pi)*.82)
    m.grid(dome(1.0, .001, 1.38, -.15, .95), 96, 40)
    m.grid(lambda u,v: (lambda a, b: ((.985+.05*math.cos(b))*math.cos(a), -.15+.185+.05*math.sin(b), (.985+.05*math.cos(b))*math.sin(a)*.82))(u*2*math.pi, v*2*math.pi), 96, 12, flip=True)
    m.grid(dome(1.07, 1.36, 1.72, -.23, .95), 96, 8); m.grid(dome(1.12, 1.66, 2.0, -.30, .95), 96, 8)
    m.save("SM_SIG_Pauldron")
    m = Mesh()   # crystal cluster: 6 hand-placed prisms
    for cx, cz, h, r, tx, tz, a0 in [(0,0,2.1,.36,.03,0,.2),(.45,.1,1.35,.23,.34,.05,.7),(-.42,.05,1.55,.25,-.27,-.04,.1),(.12,.4,.9,.18,.08,.42,.4),(-.2,-.38,1.05,.2,-.1,-.36,.9),(.5,-.3,.6,.13,.45,-.3,.3)]:
        base = -1.1
        rings = [[(x + tx*h*f, y, z + tz*h*f) for x,y,z in ellipse(base + h*f, r*s, r*s*.9, 6, cx, cz, a0)] for f,s in [(0,.85),(.72,1.0),(.86,.62),(1.0,.02)]]
        m.loft(rings)
    m.save("SM_SIG_Crystal")
    m = Mesh()   # drape: hanging cloth, folds widen toward the hem
    def cloth(u,v):
        x = (u-.5)*(1.5 + .45*v); y = 1.15 - 2.3*v
        z = (.05 + .17*v)*math.sin(u*17 + math.sin(v*3)*1.2) + .05*math.sin(u*7 - v*5)
        return (x, y + .05*math.sin(u*9)*v, z)
    m.grid(cloth, 110, 90, flip=True)
    m.save("SM_SIG_Drape")
    m = Mesh()   # gate surface: the portal shader ray-traces its tunnel behind this disc
    m.grid(lambda u,v: (v*1.02*math.cos(u*2*math.pi), v*1.02*math.sin(u*2*math.pi), 0.0), 72, 10)
    m.n = [(0,0,1)]*len(m.n); m.save("SM_SIG_Gate")
    m = Mesh()   # broken stone ring around the gate (real geometry, irregular blocks)
    for k, (a, span, r1, z, gap) in enumerate([(0,.55,1.36,.16,0),(.6,.42,1.30,.2,0),(1.07,.62,1.42,.13,0),(1.74,.3,1.28,.18,0),(2.35,.55,1.38,.17,0),
                                              (2.95,.48,1.33,.22,0),(3.48,.66,1.44,.14,0),(4.2,.38,1.30,.19,0),(4.63,.57,1.40,.15,0),(5.25,.44,1.34,.21,0),(5.74,.48,1.37,.16,0)]):
        def block(t, zz, s): 
            ang = a + span*t
            return [(rr*math.cos(ang), rr*math.sin(ang), q) for rr, q in ((1.02,-zz), (r1*s,-zz*.7), (r1*s,zz*.7), (1.02,zz))]
        m.loft([block(.03,z*.8,.97), block(.3,z,1.0), block(.75,z*.9,1.03), block(.95,z*.7,.96)])
    m.save("SM_SIG_GateFrame")

if __name__ == "__main__":
    motifs(); meshes()
    for f in sorted((ROOT/"meshes").glob("*.obj")): print(f.name, sum(l.startswith("f ") for l in f.read_text().splitlines()), "tris")
