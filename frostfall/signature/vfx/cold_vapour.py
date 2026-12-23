"""Small stable-fluids solver for cold dense vapour (numpy + scipy), shown in Cycles through a slice atlas."""
import math
import numpy as np, bpy
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.fft import dctn, idctn

LO = np.array([-.7, -.8, -3.3]); HI = np.array([8.1, .8, 1.3])

class Vapour:
    def __init__(self, source_points, res=224, seed=4):
        self.h = float((HI[0]-LO[0])/res)
        self.n = np.array([res, int(round((HI[1]-LO[1])/self.h)), int(round((HI[2]-LO[2])/self.h))])
        self.rng = np.random.default_rng(seed)
        self.d = np.zeros(self.n, np.float32); self.v = np.zeros((3, *self.n), np.float32)
        self.idx = np.indices(self.n, dtype=np.float32)
        src = np.zeros(self.n, np.float32)
        c = np.clip(((source_points-LO)/self.h).astype(int), 0, self.n-1); np.add.at(src, tuple(c.T), 1.0)
        src = gaussian_filter(src, 1.0); self.src = np.clip(src/np.percentile(src[src > 1e-4], 75), 0, 1)
        kx, ky, kz = (2-2*np.cos(math.pi*np.arange(m)/m) for m in self.n)
        self.eig = (kx[:, None, None] + ky[None, :, None] + kz[None, None, :]).astype(np.float32); self.eig[0, 0, 0] = 1
        self.patch = self.noise()

    def noise(self):
        a = self.rng.standard_normal(self.n//3+2).astype(np.float32)
        a = map_coordinates(a, self.idx/3.0, order=1); return a/a.std()

    def step(self):
        if self.rng.random() < .12: self.patch = .6*self.patch + .8*self.noise()
        emit = self.src*np.clip(self.patch*1.0 - .1, 0, 1.7)                  # vapour leaves in uneven puffs
        self.d += emit*.13*(1-self.d).clip(0)
        self.v[2] -= .11*self.d                                               # cold air is heavier: it sinks
        near = self.src > .05
        for a in range(3): self.v[a][near] += self.rng.standard_normal(int(near.sum())).astype(np.float32)*.11
        self.v[0] += .0035*(self.d > .02)                                     # faint draught
        self.confine(.33)
        self.project()
        back = self.idx - self.v
        self.d = map_coordinates(self.d, back, order=1, cval=0.0)*.945
        self.v = np.stack([map_coordinates(self.v[a], back, order=1, mode="nearest") for a in range(3)])*.975

    def confine(self, eps):
        g = lambda f, a: np.gradient(f, axis=a); u, v, w = self.v
        cu = np.stack([g(w, 1)-g(v, 2), g(u, 2)-g(w, 0), g(v, 0)-g(u, 1)])
        m = np.sqrt((cu**2).sum(0)); N = np.stack(np.gradient(m)); N /= np.sqrt((N**2).sum(0)) + 1e-5
        self.v += eps*np.stack([N[1]*cu[2]-N[2]*cu[1], N[2]*cu[0]-N[0]*cu[2], N[0]*cu[1]-N[1]*cu[0]]).astype(np.float32)

    def project(self):
        div = sum(np.gradient(self.v[a], axis=a) for a in range(3))
        q = dctn(div, type=2, workers=4)/(-self.eig); q[0, 0, 0] = 0
        p = idctn(q, type=2, workers=4)
        self.v -= np.stack(np.gradient(p)).astype(np.float32)

    # ---------- display ----------
    def make_material(self, M, density_scale=3.6):
        nx, ny, nz = self.n; cols = int(math.ceil(math.sqrt(ny*nz/nx))); rows = int(math.ceil(ny/cols))
        self.cols, self.rows = cols, rows
        self.img = bpy.data.images.new("vapour_atlas", int(nx*cols), int(nz*rows), alpha=True, float_buffer=True)
        self.img.colorspace_settings.name = "Non-Color"
        m = M("Fog"); nt = m.t; nt.nodes.remove(m.b)
        sep = m.n("ShaderNodeSeparateXYZ"); m.put(sep.inputs[0], m.co)          # object == world coordinates
        frac = lambda out, a: m.math("DIVIDE", m.math("SUBTRACT", out, float(LO[a])), float(self.n[a]*self.h))
        fx, fy, fz = (frac(sep.outputs[a], a) for a in range(3))
        fx = m.math("MINIMUM", m.math("MAXIMUM", fx, .5/nx), 1-.5/nx); fz = m.math("MINIMUM", m.math("MAXIMUM", fz, .5/nz), 1-.5/nz)
        s = m.math("SUBTRACT", m.math("MULTIPLY", fy, float(ny)), .5); s = m.math("MINIMUM", m.math("MAXIMUM", s, 0.0), ny-1.001)
        s0 = m.math("FLOOR", s); w = m.math("SUBTRACT", s, s0)
        def tile(k):
            row = m.math("FLOOR", m.math("DIVIDE", m.math("ADD", k, .5), float(cols)))
            col = m.math("SUBTRACT", k, m.math("MULTIPLY", row, float(cols)))
            uv = m.n("ShaderNodeCombineXYZ")
            m.put(uv.inputs[0], m.math("DIVIDE", m.math("ADD", col, fx), float(cols)))
            m.put(uv.inputs[1], m.math("DIVIDE", m.math("ADD", row, fz), float(rows)))
            t = m.n("ShaderNodeTexImage", extension="CLIP", interpolation="Linear"); t.image = self.img
            m.put(t.inputs["Vector"], uv.outputs[0]); return t.outputs["Color"]
        a, b = tile(s0), tile(m.math("ADD", s0, 1.0))
        dens = m.math("ADD", m.math("MULTIPLY", a, m.math("SUBTRACT", 1.0, w)), m.math("MULTIPLY", b, w))
        # fine breakup below the grid resolution
        dens = m.math("MULTIPLY", dens, m.rng(m.noise(7.0, (1, 1, .6), 5, .65), .32, .68, .35, 1.5))
        pv = m.n("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (.84, .89, .96, 1); pv.inputs["Anisotropy"].default_value = .35
        m.put(pv.inputs["Density"], m.math("MULTIPLY", m.math("POWER", m.math("MAXIMUM", dens, 0.0), 1.25), density_scale))
        nt.links.new(pv.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
        return m.m

    def upload(self):
        nx, ny, nz = self.n; atlas = np.zeros((nz*self.rows, nx*self.cols, 4), np.float32); atlas[..., 3] = 1
        for k in range(ny):
            r, c = divmod(k, self.cols); atlas[r*nz:(r+1)*nz, c*nx:(c+1)*nx, :3] = self.d[:, k, :].T[..., None]
        self.img.pixels.foreach_set(atlas.ravel()); self.img.update()

    def domain_mesh(self, mesh, mat):
        x0, y0, z0 = LO; x1, y1, z1 = LO + self.n*self.h
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return mesh("VapourBox", v, f, mat, sharp=1)
