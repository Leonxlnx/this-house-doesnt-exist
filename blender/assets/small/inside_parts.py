"""Drawing kit of the inside_* modules (cook/lanes/D/drawers.md): st_common.Kit plus one more picture sheet.

Cells: "$name" = my sheet (assets-src/generated/d_drawers/atlas.json, material ins_atlas), "name" = the sheet of small_tools (dt_atlas: plastics, metals, wood), "@name" = any normal material.
No *_common.py on purpose (that would rebuild the whole pack small): after a change here build the inside_* modules with --force."""
import json, math, random
import numpy as np
import hl
import st_common as st
from mathutils import Matrix, Vector, Euler
from st_common import ring_xy

GEN = f"{hl.ROOT}/assets-src/generated/d_drawers/atlas.json"
_sheet = {}

def sheet():
    if not _sheet:
        with open(GEN, encoding="utf-8") as f: _sheet.update(json.load(f))
    return _sheet

def to_ins(o, name, mode="fold", seed=0, turn=False, scale=1.0):
    """fold: metre UVs mirrored into the cell (cloth, tints), fit: once along the cell (wood), cover: UV 0-1 = the whole picture."""
    A = sheet(); c = A["cells"][name]; S = A["size"]; uv = st.get_uv(o); r = random.Random(hl.stable(name, seed, mod=99991))
    if turn: uv = uv[:, ::-1]
    if mode != "cover":
        W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]; uv = uv * scale
        if mode == "fit":
            lo = uv.min(0); e = np.maximum(uv.max(0) - lo, 1e-6); k = np.minimum(1.0, np.array([W, H]) / e); uv = ((uv - lo) * k + np.array([r.random(), r.random()]) * np.maximum(np.array([W, H]) - e * k, 0)) / [W, H]
        else: q = (uv / [W, H] + [r.uniform(0, 2), r.uniform(0, 2)]) % 2.0; uv = np.where(q > 1, 2 - q, q)
    uv = 0.004 + np.clip(uv, 0, 1) * 0.992
    st.set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1)); return o

class Kit(st.Kit):
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] != "$": return super().keep(o, cell, mode, turn, scale, dens)
        st.bake(o); self._n += 1; o.data.materials.clear(); o.data.materials.append(self.ctx.mat("ins_atlas")); to_ins(o, cell[1:], mode, self.seed * 31 + self._n, turn, scale)
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((1.0 if dens is None else dens) * 1000); return o

    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return Kit(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)

    # -- packaging
    def carton(self, front, w, d, h, side, top=None, back=None, at=(0, 0, 0), dent=0.0, bev=0.0008):
        """Standing folding box, middle of the underside at `at`; prints 0.25 mm in front of the board, 1 mm smaller, so a worn plain edge stays."""
        x, y, z = at; e = 0.00025; a = len(self.parts); self.box(side, (w, d, h), (x, y, z + h / 2), bev=bev, segs=1)
        self.picture(front, w - 0.002, h - 0.002, (x, y - d / 2 - e, z + h / 2))
        if back: self.picture(back, w - 0.002, h - 0.002, (x, y + d / 2 + e, z + h / 2), (0, 0, 180))
        if top: self.picture(top, w - 0.002, d - 0.002, (x, y, z + h + e), (-90, 0, 0))
        if dent:                                       # one upper corner pushed in: moves box and prints alike
            c = np.array([x + w / 2, y - d / 2, z + h])
            for o in self.parts[a:]:
                P = st.get_co(o); q = np.clip(1 - np.linalg.norm((P - c) / [w * 0.5, d, h * 0.6], axis=1), 0, 1)[:, None]; st.set_co(o, P + q * np.array([-1, 0.6, -1]) * dent, 40)
        return self.parts[a:]

    def lay_down(self, x=90.0, first=0):
        """Everything from part `first` turned about X: 90 = the front (-Y) looks up, its top edge away from the viewer."""
        self.turn(Matrix.Rotation(math.radians(-x), 4, "X"), first); return self

    def middle(self):
        """Middle of the outline over the origin (x and y), so that the packing of the drawers is exact. Before the colliders."""
        P = np.concatenate([st.get_co(o) for o in self.parts]); m = (P.max(0) + P.min(0)) / 2; self.pose(Matrix.Translation((-m[0], -m[1], 0))); return self

    # -- cloth with few triangles
    def lobe(self, cell, w, d, t, at=(0, 0, 0), rot=0.0, nx=5, segs=1, wave=0.0012, sag=0.0, fat=1.0, scale=1.0, dens=0.25):
        """One fold of cloth: a flat roll of width w (X), depth d (Y), thickness t, with soft uneven ends. About nx * 8 * 2 triangles. at = middle of the underside."""
        r = self.r; ph = [r.uniform(0, 6.28) for _ in range(4)]; S = []; c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for i in range(nx + 1):
            u = i / nx * 2 - 1; x = u * w / 2; k = 1.0 - 0.10 * abs(u) ** 5 * fat; ring = []
            for y, z in hl.rounded_rect(d * (1 - 0.03 * abs(u) ** 6), t * k, t * k * 0.48, segs):
                yy = y + wave * 1.6 * math.sin(u * 3.1 + ph[0]) * (1 if y > 0 else 0.4); zz = t * k / 2 + z + (wave * math.sin(u * 4.3 + ph[1]) * math.sin(y / max(d, 1e-6) * 5 + ph[2]) - sag * u * u * 0.3 if z > 0 else 0.0); xx = x + wave * 1.8 * math.sin(y / max(d, 1e-6) * 4 + ph[3]) * abs(u) ** 3
                ring.append((at[0] + xx * c - yy * s, at[1] + xx * s + yy * c, at[2] + zz))
            S.append(ring)
        return self.keep(st.loft("p", S, angle=62), cell, "fold", dens=dens, scale=scale)

    def film(self, w, d, at=(0, 0, 0), nx=6, ny=5, h=0.003, cell="@dt_film"):
        """Thin crumpled sheet lying flat (plastic bag, leaflet), one sided plus its back 0.3 mm below."""
        r = self.r; ph = [r.uniform(0, 6.28) for _ in range(5)]; f = lambda x, y: h * (0.5 + 0.5 * math.sin(x * 60 + ph[0] + 1.5 * math.sin(y * 45 + ph[1]))) * (0.6 + 0.4 * math.sin(y * 70 + ph[2]))
        X = np.linspace(-w / 2, w / 2, nx + 1); Y = np.linspace(-d / 2, d / 2, ny + 1); P = np.array([(at[0] + x + 0.004 * math.sin(y * 50 + ph[3]), at[1] + y + 0.004 * math.sin(x * 40 + ph[4]), at[2] + 0.0006 + f(x, y)) for y in Y for x in X]); F, UV = [], []
        for j in range(ny):
            for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (nx + 1) + a for a, b in q]); UV += [(a / nx, b / ny) for a, b in q]
        m = len(P); n = len(UV); UV2 = [UV[k + 3 - i] for k in range(0, n, 4) for i in range(4)]
        return self.keep(st.np_mesh("p", np.concatenate([P, P - [0, 0, 0.0003]]), F + [[i + m for i in f[::-1]] for f in F], UV + UV2, None), cell, "cover", dens=0.0)

    def print_flat(self, cell, w, d, h=0.0006, back="$paper", curl=0.0, nx=1, fold=0.0):
        """A printed piece of paper on the table, picture up, front edge at -Y. curl lifts the two short ends, fold leaves a ridge across the middle."""
        def fn(P): u = P[:, 0] / (w / 2); P = P.copy(); P[:, 1] = -(curl * u ** 4 + fold * np.exp(-(P[:, 2] / (0.10 * d)) ** 2)); return P
        ny = 6 if fold else 1; n = max(nx, 5 if curl else 1); self.picture(cell, w, d, (0, 0, h), (-90, 0, 0), n, ny, fn); self.picture(back, w, d, (0, 0, 0.0002), (90, 0, 0), n, ny, lambda P: fn(P) * [1, -1, 1]); return self

    def slim(self, w, d, h, at=(0, 0, 0)):
        """Collider of a thin flat thing: at least 2 mm high so that nothing slips through."""
        return self.col((w, d, max(h, 0.002)), (at[0], at[1], at[2] + max(h, 0.002) / 2))

def assembler(table):
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](Kit(ctx, root, seed), **p); return root
    return build
