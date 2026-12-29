"""Shared helper of the garage pack (cook/lanes/B/garage.md). The kit of the small tools plus a picture sheet of our own.

Cells: "name" = dt_atlas (small tools), "#name" = garage_atlas, "%name" = garage_ink (print with alpha), "!name" = dt_ink, "@material" = normal material, UV in metres.
Big plain surfaces take an @material: a cell is only 13 cm wide and is folded or stretched over anything larger.

Frame of everything: origin at the footprint on the support, front -Y. Wall things: origin on the wall. G.joint() turns a child kit into a moving part.
"""
import json, math, os, random, sys
import hl
for _p in ("small", "kitchen"):
    _d = f"{hl.ROOT}/blender/assets/{_p}"
    if _d not in sys.path: sys.path.append(_d)
import numpy as np                                                      # noqa: E402
import st_common as st                                                  # noqa: E402
from st_common import Kit, loft, ring_xy, noise, np_mesh, get_uv, set_uv, get_co, set_co, bake, LIFT      # noqa: E402,F401
from mathutils import Matrix, Vector                                    # noqa: E402

RAD, DEG = math.radians, math.degrees
GEN = f"{hl.ROOT}/assets-src/generated/b_garage"
IN = 0.0254
ROOM = "garage"
st.DENSE.update({"#alu": 2.7, "#galv": 7.8, "#copper": 8.9, "#hammertone": 7.2, "#tyre": 1.1, "@garage_lumber": 0.5, "@garage_lumber_old": 0.5, "@k_plywood": 0.6, "@garage_board": 0.65, "@garage_bin": 0.9, "#dogfood": 0.35, "@k_cast_iron": 7.2, "@metal_black": 7.8})
_sheets = {}

def sheet(name):
    if name not in _sheets: _sheets[name] = json.load(open(f"{GEN}/{name}.json", encoding="utf-8"))
    return _sheets[name]

def on_cell(o, sh, name, mode="fold", seed=0, turn=False, scale=1.0):
    """The same three ways as st_common.to_cell, for our sheets: fold (plain colour), fit (once along the cell), cover (UV 0-1 = the whole picture)."""
    A = sheet(sh); c = A["cells"][name]; S = A["size"]; uv = get_uv(o); r = random.Random(hl.stable(name, seed, mod=99991))
    if turn: uv = uv[:, ::-1]
    if mode != "cover":
        W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]; uv = uv * scale; lo, hi = uv.min(0), uv.max(0); e = np.maximum(hi - lo, 1e-6)
        if mode == "fit": k = np.minimum(1.0, np.array([W, H]) / e); q = (uv - lo) * k; q += np.array([r.random(), r.random()]) * np.maximum(np.array([W, H]) - e * k, 0); uv = q / [W, H]
        else: q = (uv / [W, H] + [r.uniform(0, 2), r.uniform(0, 2)]) % 2.0; uv = np.where(q > 1, 2 - q, q)
    uv = 0.004 + np.clip(uv, 0, 1) * 0.992
    set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1)); return o

class G(Kit):
    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return G(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] not in "#%": return super().keep(o, cell, mode, turn, scale, dens)
        bake(o); self._n += 1; o.data.materials.clear(); ink = cell[0] == "%"
        o.data.materials.append(self.ctx.mat("garage_ink" if ink else "garage_atlas")); on_cell(o, "ink" if ink else "atlas", cell[1:], "cover" if ink else mode, self.seed * 31 + self._n, turn, scale)
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((st.DENSE.get(cell, 0.0 if ink else 1.0) if dens is None else dens) * 1000); return o
    # -- prints in their own size
    def size_of(self, cell):
        s = sheet("ink" if cell[0] == "%" else "atlas")["cells"][cell[1:]]; return s["w"] / s["ppm"], s["h"] / s["ppm"]
    def stick(self, cell, at, rot=(0, 0, 0), k=1.0, w=None, nx=1, ny=1, fn=None):
        """A print standing upright, facing -Y, in the size it was drawn (times k, or width w). Put it 0.3 to 0.6 mm in front of its surface."""
        a, b = self.size_of(cell); q = w / a if w else k; return self.picture(cell, a * q, b * q, at, rot, nx, ny, fn)
    def lay(self, cell, at, turn=0.0, k=1.0, w=None):
        """A print lying face up; its top points to +Y before the turn (degrees about Z)."""
        a, b = self.size_of(cell); q = w / a if w else k; return self.picture(cell, a * q, b * q, at, (-90, 0, turn))
    def back(self, cell, w, h, at=(0, 0, 0), rot=(0, 0, 0), nx=1, ny=1, fn=None):
        """Reverse side of picture() or lay() with the same numbers: own faces that look the other way, with normals of their own (flip_normals keeps the old ones)."""
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); P = np.stack([(u.ravel() - 0.5) * w, np.zeros(u.size), (v.ravel() - 0.5) * h], 1); F, UV = [], []
        for j in range(ny):
            for i in range(nx): q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; F.append([b * (nx + 1) + a for a, b in q]); UV += [(a / nx, b / ny) for a, b in q]
        return self.keep(np_mesh("p", fn(P) if fn else P, F, UV, None, None, at, rot), cell, "cover", dens=0.0)
    def strip(self, cell, p, d, n, r, w, h, lift=0.0004, seg=6):
        """A print w x h round a tube of radius r: p = middle on the axis, d = reading direction along the tube, n = side it faces."""
        p, d, n = Vector(p), Vector(d).normalized(), Vector(n); n = (n - d * n.dot(d)).normalized(); up = n.cross(d); R = r + lift; A = h / R / 2; P, F, UV = [], [], []
        for j in range(seg + 1):
            a = -A + 2 * A * j / seg
            for i in range(2): P.append(tuple(p + d * (i - 0.5) * w + (n * math.cos(a) + up * math.sin(a)) * R))
        for j in range(seg): q = [(0, j), (1, j), (1, j + 1), (0, j + 1)]; F.append([b * 2 + a for a, b in q]); UV += [(a, b / seg) for a, b in q]
        return self.keep(np_mesh("p", P, F, UV, None), cell, "cover", dens=0.0)
    # -- wood and steel by their trade sizes
    def board(self, L, w, t, at, axis="x", mat="@garage_lumber", rot=(0, 0, 0), bev=0.0025, face="flat"):
        """Sawn timber: L along axis, centre at `at`. face 'flat': w lies horizontal, 'edge': w stands (for x and y); a post (z) has w along X, t along Y."""
        s = {"x": (L, w, t) if face == "flat" else (L, t, w), "y": (w, L, t) if face == "flat" else (t, L, w), "z": (w, t, L)}[axis]; return self.box(mat, s, at, rot, bev=bev, segs=2)
    def bolt(self, at, r=0.006, axis="z", cell="zinc_screw", rot=(0, 0, 0), h=0.6):
        """Hexagon head, its underside at `at`, growing along axis as hl.cyl does."""
        return self.cyl(cell, r, r * h, at, rot, axis=axis, n=6, bev=r * 0.08)
    def rod(self, cell, a, b, r, n=12, **kw):
        """Straight round bar between two points."""
        return self.tube(cell, [tuple(a), tuple(b)], r, n, **kw)
    def bars(self, cell, pts, r, n=10, fillet=0.0, **kw): return self.tube(cell, [tuple(p) for p in pts], r, n, fillet=fillet, **kw)
    def disc(self, at, R, w):
        """Collider of a wheel: a flat cylinder round X. Behaviours find it by its shape."""
        self._n += 1; o = hl.cyl(f"col_wheel{self._n}", R, w, at, None, self.root, 0, 28, axis="x", origin="center"); o.data.materials.clear(); o.hide_render = True; self.ctx.hs(o, {"collider": "cylinder"}); self.cols.append(o); return o
    def blades(self, spots, cell="#grass", size=(0.012, 0.045), w=0.0022, flat=0.25):
        """Dry cut grass: spots = [(x, y, z, radius, how many), ...]. Thin strips with a bend, both sides, one mesh."""
        P, F, UV = [], [], []; q = self.r
        for x, y, z, rad, n in spots:
            for _ in range(n):
                a, L, t, d = q.uniform(0, 6.283), q.uniform(*size), q.uniform(0, 6.283), rad * math.sqrt(q.random()); c = Vector((x + d * math.cos(t), y + d * math.sin(t), z + 0.0004)); e = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-e.y, e.x, 0)) * w / 2; h = L * q.uniform(0.02, flat); b = len(P); u = q.uniform(0, 0.05)
                for i, f in enumerate((0.0, 0.5, 1.0)): m = c + e * (f - 0.5) * L + Vector((0, 0, h * (1 - (2 * f - 1) ** 2) + q.uniform(0, 0.0015))); P += [tuple(m - s), tuple(m + s)]
                P += P[b:b + 6]                              # own points for the back: Blender throws away a second face on the same points
                for i in (0, 2):
                    v = [(b + i, (u, i * L / 4)), (b + i + 1, (u + w, i * L / 4)), (b + i + 3, (u + w, (i + 2) * L / 4)), (b + i + 2, (u, (i + 2) * L / 4))]
                    for g, o in ((v, 0), (v[::-1], 6)): F.append([k + o for k, _t in g]); UV += [t_ for _k, t_ in g]
        return self.keep(np_mesh("p", P, F, UV, None, angle=100), cell, dens=0.0)
    # -- moving parts and loose things
    def joint(self, **hs):
        """This kit (a child) becomes a moving part: its parts are joined, pivot = the empty."""
        if self.parts: self.join(rest=None)
        self.ctx.hs(self.root, hs); return self.root
    def light(self, name, group, at, watts, size, kelvin=5000, kind="rect", rot=(0, 0, 0)): return self.ctx.hs(hl.empty(name, at, self.root, rot), {"light": {"group": group, "type": kind, "size": size, "watts": watts, "kelvin": kelvin}})
    def static(self, name=None, **hs):
        """The rest stands still: light map, no body, colliders only from col()."""
        self.join(rest=None)
        if hs or name: self.ctx.hs(self.root, {**({"name": name} if name else {}), **hs})
        return self.root
    def hung(self, mass, mat, name, pivot, settle=True, gap=0.004, high=0.0, collider=None, **more):
        """Tool on a hook of the pegboard, already posed (front -Y, hanging): pivot = (x, z) where the wire carries it. Origin becomes the point on the face of the
        board behind it; the back of the tool stays `gap` in front of the board. settle: turned until its weight hangs straight below the hook, as it does by itself.
        high: the thing stands in a ring and reaches this far above it; it swings about its upper end."""
        c = Vector(self.com()); B = max(get_co(o)[:, 1].max() for o in self.parts); M = Matrix.Translation((-pivot[0], -B - gap, -pivot[1])); q = M @ c
        if settle and math.hypot(q.x, q.z) > 0.004: M = Matrix.Rotation(math.atan2(q.x, -q.z), 4, "Y") @ M
        self.turn(M)
        for o in self.cols + self.fxs: o.matrix_basis = M @ o.matrix_basis
        q = M @ c; self.join(rest=None, com=tuple(q)); x, y = round(float(q.x), 4), round(float(q.y), 4)          # the weight is never above the pivot: it would turn over
        self.ctx.hs(self.root, {"prop": True, "mass": mass, "mat": mat, "collider": collider or ("compound" if self.cols else "hull"), "name": name, "com": [x, y, round(min(float(q.z), high - 0.015), 4)], "hang": [0, y, high], **more}); return self.root

def smooth2(pts, steps=3):
    """Closed outline through 2D points."""
    return [(x, y) for x, y, _z in hl.catmull([(x, y, 0) for x, y in pts], steps, True)]

# a tool that lies along X with its handle at +X, thickness along Z  ->  hanging, handle down, thickness along Y, front (+Z of the drawing) to -Y
DOWN = Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
# the same with the handle up
UP = Matrix(((0, -1, 0, 0), (0, 0, -1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
# drawn in the X-Y plane and simply stood up: +Y of the drawing is up, +Z of the drawing looks to -Y
FRONT = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

# drawn round Z with something at +X: +X goes up, the +Z side lies against the wall
BACK = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
SIDE = Matrix.Rotation(math.pi / 2, 4, "Z")              # a flat tool turned with its edge to the board, for the ring hooks

def assembler(table, room=None):
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](G(ctx, root, seed), **p); return root
    return build

def one(fn, name):
    """build() of a module with a single thing."""
    def build(ctx, seed=0, **p): root = ctx.root(name); fn(G(ctx, root, seed), **p); return root
    return build
