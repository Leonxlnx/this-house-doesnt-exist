"""Kit of the parts detail_small (cook/lanes/E/detail_small.md): the kit of the garage plus one more sheet of prints. "&name" = a cell of assets-src/generated/e_detail_small/atlas.json, used whole.
    k.at(M, fn, ...): parts that fn makes are turned by M (rolls that lie along X, drawings that lean)."""
import json
import hl
from garage_common import *
from garage_common import G as _G
SHEET = f"{hl.ROOT}/assets-src/generated/e_detail_small/atlas.json"
_s = {}

def prints():
    if not _s: _s.update(json.load(open(SHEET, encoding="utf-8")))
    return _s

class D(_G):
    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return D(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] != "&": return super().keep(o, cell, mode, turn, scale, dens)
        bake(o); self._n += 1; o.data.materials.clear(); o.data.materials.append(self.ctx.mat("small_prints")); A = prints(); c = A["cells"][cell[1:]]; S = A["size"]; uv = 0.004 + np.clip(get_uv(o), 0, 1) * 0.992
        set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1))
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append(0.0); return o
    def size_of(self, cell):
        if cell[0] != "&": return super().size_of(cell)
        c = prints()["cells"][cell[1:]]; return c["w"] / c["ppm"], c["h"] / c["ppm"]
    def at(self, M, fn, *a, **kw):
        n = len(self.parts); fn(*a, **kw); self.turn(M, n)
    def plate(self, cell, w, h, t, at=(0, 0, 0), r=0.003, hole=None, bev=0.0006, segs=2):
        """Flat plate against the plane y = at[1], t thick towards -Y; hole = (width, height, radius)."""
        return self.extrude(cell, hl.rounded_rect(w, h, r, segs), t, at, plane="xz", bev=bev, segs=1, holes=[hl.rounded_rect(*hole, segs)] if hole else ())
    def label(self, cell, at, w, metal="@metal_brass_aged", rim=0.004):
        """Holder of thin metal with a written card in it, its back at `at`, front -Y."""
        a, b = self.size_of(cell); h = b * w / a; x, y, z = at; self.plate(metal, w + 2 * rim, h + 2 * rim, 0.0014, at, 0.002, (w - 0.002, h - 0.002, 0.0006), 0); self.picture(cell, w, h, (x, y - 0.0005, z))

def table(kinds):
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(kinds)); root = ctx.root(kind); kinds[kind](D(ctx, root, seed), **p); return root
    return build
