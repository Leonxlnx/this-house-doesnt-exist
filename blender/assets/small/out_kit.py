"""Drawing kit of the out_* modules (cook/lanes/D/outside_small.md): st_common.Kit plus the four picture sheets of assets-src/generated/d_outside_small.

Cells: "name" = dt_atlas (small tools), "@name" = normal material with metre UVs, "!name" = dt_ink, and mine:
"#name" = prints and worn surfaces (out_atlas), "%name" = spray paint, stains (out_marks, alpha), "&name" = the same picture seen from both sides (out_web), "~name" = chalk (out_chalk, alpha), "^name" = weeds, feather (out_card, cut out).
Everything stands on z 0, front -Y. Not called *_common.py on purpose: that would rebuild the whole pack small."""
import json, math, random
import bmesh
import numpy as np
import hl
import st_common as st
from st_common import Kit, LIFT, bake, get_co, get_uv, loft, noise, np_mesh, ring_xy, set_co, set_uv          # noqa: F401
from mathutils import Matrix, Vector

RAD, DEG = math.radians, math.degrees
GEN = f"{hl.ROOT}/assets-src/generated/d_outside_small"
SHEETS = {"#": ("atlas", "out_atlas"), "%": ("marks", "out_marks"), "&": ("marks", "out_web"), "~": ("chalk", "out_chalk"), "^": ("card", "out_card")}
st.DENSE.update({"#pigskin": 0.0, "#clay_old": 1.9, "#grey_wood": 0.5, "@garage_lumber": 0.5, "@garage_lumber_old": 0.5, "@out_cast": 2.2, "@canvas": 0.4, "@rubber_black": 1.1})
_sheets = {}

def sheet(name):
    if name not in _sheets:
        with open(f"{GEN}/{name}.json", encoding="utf-8") as f: _sheets[name] = json.load(f)
    return _sheets[name]

def on_cell(o, sh, name, mode="fold", seed=0, turn=False, scale=1.0):
    """fold: metre UVs mirrored into a plain cell; fit: once along the cell (boards, webbing); cover: UV 0-1 = the whole picture."""
    A = sheet(sh); c = A["cells"][name]; W0, H0 = A["size"]; uv = get_uv(o); r = random.Random(hl.stable(name, seed, mod=99991))
    if turn: uv = uv[:, ::-1]
    if mode != "cover":
        W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]; uv = uv * scale; lo, hi = uv.min(0), uv.max(0); e = np.maximum(hi - lo, 1e-6)
        if mode == "fit": k = np.minimum(1.0, np.array([W, H]) / e); q = (uv - lo) * k; q += np.array([r.random(), r.random()]) * np.maximum(np.array([W, H]) - e * k, 0); uv = q / [W, H]
        else: q = (uv / [W, H] + [r.uniform(0, 2), r.uniform(0, 2)]) % 2.0; uv = np.where(q > 1, 2 - q, q)
    uv = 0.003 + np.clip(uv, 0, 1) * 0.994; set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / W0, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / H0], 1)); return o

class O(Kit):
    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return O(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] not in SHEETS: return super().keep(o, cell, mode, turn, scale, dens)
        sh, mat = SHEETS[cell[0]]; flat = cell[0] != "#"; bake(o); self._n += 1; o.data.materials.clear(); o.data.materials.append(self.ctx.mat(mat)); on_cell(o, sh, cell[1:], "cover" if flat else mode, self.seed * 31 + self._n, turn, scale)
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((st.DENSE.get(cell, 0.0 if flat else 1.0) if dens is None else dens) * 1000); return o
    # -- prints in the size they were drawn
    def size_of(self, cell): c = sheet(SHEETS[cell[0]][0])["cells"][cell[1:]]; return c["w"] / c["ppm"], c["h"] / c["ppm"]
    def stick(self, cell, at, rot=(0, 0, 0), k=1.0, w=None, nx=1, ny=1, fn=None):
        """Print standing upright, facing -Y. Put it 0.3 to 0.6 mm in front of its surface."""
        a, b = self.size_of(cell); q = w / a if w else k; return self.picture(cell, a * q, b * q, at, rot, nx, ny, fn)
    def lay(self, cell, at=(0, 0, 0), turn=0.0, k=1.0, w=None, nx=1, ny=1, up=None):
        """Print lying face up, its top to +Y before the turn (degrees about Z). up(x, y) -> height, arrays, for bumpy ground (needs nx, ny)."""
        a, b = self.size_of(cell); q = w / a if w else k
        def fn(P): P[:, 1] = -np.asarray(up(P[:, 0], P[:, 2])); return P
        return self.picture(cell, a * q, b * q, at, (-90, 0, turn), nx, ny, fn if up else None)
    def cards(self, cell, spots, lean=0.0):
        """Cut-out plants: spots = [(x, y, z, height, yaw, tilt), ...], one plane each standing on its lower edge (both sides are drawn by the material)."""
        a, b = self.size_of(cell); P, F, UV = [], [], []
        for x, y, z, h, yaw, tilt in spots:
            w = h * a / b; c, s = math.cos(RAD(yaw)), math.sin(RAD(yaw)); ct, sn = math.cos(RAD(tilt)), math.sin(RAD(tilt)); i = len(P)
            for u, v in ((-0.5, 0), (0.5, 0), (0.5, 1), (-0.5, 1)): px, py, pz = u * w, v * h * sn, v * h * ct; P.append((x + px * c - py * s, y + px * s + py * c, z + pz))
            F.append([i, i + 1, i + 2, i + 3]); UV += [(0, 0), (1, 0), (1, 1), (0, 1)]
        return self.keep(np_mesh("p", P, F, UV, None, angle=100), cell, "cover", dens=0.0)
    def disc(self, cell, R, at=(0, 0, 0), up=None, n=32, rings=3, r0=0.0, span=None, turn=0.0):
        """Round piece of a picture lying face up; up(r, a) -> height (arrays). span: width in metres that the picture covers (default: the disc)."""
        q = np.linspace(r0, R, rings + 1); a = np.arange(n) / n * 2 * math.pi; r, t = (v.ravel() for v in np.meshgrid(q, a, indexing="ij")); P = np.stack([r * np.cos(t), r * np.sin(t), np.zeros_like(r) if up is None else np.asarray(up(r, t), float) + 0 * r], 1); W = span or 2 * R; F, UV = [], []; c, s = math.cos(RAD(turn)), math.sin(RAD(turn)); U = np.stack([(P[:, 0] * c - P[:, 1] * s) / W + 0.5, (P[:, 0] * s + P[:, 1] * c) / W + 0.5], 1)
        for j in range(rings):
            for i in range(n):
                f = [j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n]
                if j == 0 and r0 < 1e-6: f = [i, n + i, n + (i + 1) % n]
                F.append(f); UV += [tuple(U[v]) for v in f]
        return self.keep(np_mesh("p", P, F, UV, None, None, at), cell, "cover", dens=0.0)
    def planar(self, o, cell, w, h, ax=(0, 1), dens=None):
        """Finished object that takes a whole picture w x h straight from above (or from another side: ax = axes of u and v)."""
        me = o.data; P = get_co(o); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); set_uv(o, np.stack([P[L, ax[0]] / w + 0.5, P[L, ax[1]] / h + 0.5], 1)); return self.keep(o, cell, "cover", dens=dens)
    def back(self, gap=0.0004):
        """The other side of the last flat part (paper, cloth): the same picture seen through, a little behind it."""
        o = self.parts[-1]; me = o.data; P = get_co(o); F = [tuple(p.vertices) for p in me.polygons]; uv = get_uv(o); N = np.zeros_like(P); U = []; i = 0
        for f in F: a = np.cross(P[f[1]] - P[f[0]], P[f[-1]] - P[f[0]]); N[list(f)] += a; U += [tuple(c) for c in uv[i:i + len(f)][::-1]]; i += len(f)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; q = np_mesh("p", P - N * gap, [f[::-1] for f in F], U, me.materials[0], angle=100); bake(q); self._n += 1; self.parts.append(q); self.weights.append(0); return q
    # -- bars, screws, bumpy lumps
    def rod(self, cell, a, b, r, n=10, **kw): return self.tube(cell, [tuple(a), tuple(b)], r, n, **kw)
    def bolt(self, at, r=0.006, axis="z", cell="zinc_screw", rot=(0, 0, 0), h=0.6): return self.cyl(cell, r, r * h, at, rot, axis=axis, n=6, bev=r * 0.08)
    def board(self, L, w, t, at, axis="x", mat="@garage_lumber_old", rot=(0, 0, 0), bev=0.0025, face="flat"):
        """Sawn timber: L along axis, centre at `at`. flat: w lies horizontal, edge: w stands; a post (z) has w along X."""
        s = {"x": (L, w, t) if face == "flat" else (L, t, w), "y": (w, L, t) if face == "flat" else (t, L, w), "z": (w, t, L)}[axis]; return self.box(mat, s, at, rot, bev=bev, segs=2, **({"mode": "fit"} if mat[0] == "#" else {}))
    def lump(self, cell, size, at=(0, 0, 0), rot=(0, 0, 0), n=12, rough=0.22, freq=1.6, **kw):
        """Pebble, clod: a sphere pushed in and out."""
        o = self.sphere(cell, 0.5, n=n, **kw); s = int(self.seed * 17 + self._n * 31); P = get_co(o); P = P * (1 + rough * noise(P * 2, freq, s)[:, None]) * np.array(size); M = np.array((Matrix.Translation(at) @ Matrix.Rotation(RAD(rot[2]), 4, "Z") @ Matrix.Rotation(RAD(rot[1]), 4, "Y") @ Matrix.Rotation(RAD(rot[0]), 4, "X"))); set_co(o, P @ M[:3, :3].T + M[:3, 3], 80); return o
    def wheel_col(self, at, R, w, axis="x"):
        """Collider of a wheel: a flat cylinder."""
        self._n += 1; o = hl.cyl(f"col_wheel{self._n}", R, w, at, None, self.root, 0, 24, axis=axis, origin="center"); o.data.materials.clear(); o.hide_render = True; self.ctx.hs(o, {"collider": "cylinder"}); self.cols.append(o); return o
    # -- endings
    def centre(self):
        """Middle of the footprint to the origin (before done), for things that were turned over."""
        P = np.concatenate([get_co(o) for o in self.parts]); c = (P.min(0) + P.max(0)) / 2; self.pose(Matrix.Translation((-c[0], -c[1], 0)))
    def sunk(self, mass, mat, name, foot=0.05, lean=(0, 0), collider=(), **more):
        """Something stuck into the soil (z 0 = soil). It stands on an invisible plate, so it can be pulled out or knocked over; lean = tilt about X and Y in degrees, baked into the shape. collider: [(size, at), ...] of what is above the soil."""
        self.pose(turned(lean[0], lean[1]))
        for size, at in collider: self.col(size, tuple(turned(lean[0], lean[1]) @ Vector(at)), (lean[0], lean[1], 0))
        self.col((2 * foot, 2 * foot, 0.012), (0, 0, 0.0065)); h = float(np.concatenate([get_co(o) for o in self.parts])[:, 2].max()); self.join(rest=None, com=(0, 0, min(0.02, h * 0.2))); self.ctx.hs(self.root, {"prop": True, "mass": mass, "mat": mat, "collider": "compound", "name": name, "com": [0, 0, round(min(0.02, h * 0.2), 4)], **more}); return self.root
    def joint(self, **hs):
        """This kit (a child) becomes a moving part of its parent: parts joined, pivot = the empty."""
        if self.parts: self.join(rest=None)
        self.ctx.hs(self.root, hs); return self.root
    def static(self, name=None, **hs):
        """Stands still: no body, colliders only from col()."""
        self.join(rest=None)
        if name or hs: self.ctx.hs(self.root, {**({"name": name} if name else {}), **hs})
        return self.root

def turned(rx=0.0, ry=0.0, rz=0.0, at=(0, 0, 0)):
    """Matrix: first about X, then Y, then Z, then moved."""
    return Matrix.Translation(at) @ Matrix.Rotation(RAD(rz), 4, "Z") @ Matrix.Rotation(RAD(ry), 4, "Y") @ Matrix.Rotation(RAD(rx), 4, "X")

def assembler(table):
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root("out_" + kind); table[kind](O(ctx, root, seed), **p); return root
    return build
