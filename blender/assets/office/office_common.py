"""Shared code of the office pack (cook/lanes/C/office.md). Metres, Z up, the side one uses looks to -Y.

Kit(ctx, seed) collects parts and joins them: every part names its surface with one word, either a cell of the office atlas ("p_black", "steel", list SW in cook/lanes/C_tools/office_tex.mjs)
or a material ("oak_furniture", "office_plastic"). k.done(name, parent, at) makes one object out of all parts since the last call.

  k = Kit(ctx); k.box((x0, y0, z0), (x1, y1, z1), "steel"); k.cyl(0.02, 0.5, (0, 0, 0), "chrome", axis="x"); o = k.done("frame", root)

Prints: lay(ctx, o, "deck") puts a picture of the atlas on the faces that look up, slab(...) makes bent paper; both come from the desk kit of lane D, loaded a second time so that it uses this atlas."""
import importlib.util, math, os, random, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import hl

RAD = math.radians
PACK = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); PACKS = os.path.dirname(PACK)
for _p in (PACKS + "/small", PACKS + "/living"):
    if _p not in sys.path: sys.path.append(_p)
import living_common as _lc  # noqa: E402
from living_common import board_top, box_cushion, noise, simulated, softbox, thin, wood_sweep  # noqa: E402,F401

def _own(name, file):
    """A copy of its own of a helper file."""
    sp = importlib.util.spec_from_file_location(name, f"{PACKS}/small/{file}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
import json  # noqa: E402
MAT = "office_atlas"; ATLAS = json.load(open(f"{hl.ROOT}/assets-src/generated/office/atlas.json", encoding="utf-8"))
dk = _own("office_desk_kit", "desk_common"); dk.ATLAS, dk.PX, dk.MAT = ATLAS, 1 / 2048, MAT
def use(ctx, o, mat=MAT): o.data.materials.clear(); o.data.materials.append(ctx.mat(mat)); return o
dk.use = use
dv = _own("office_device_kit", "desk_device"); dv.AT, dv.use, dv.paint, dv.np_mesh, dv.join = MAT, use, dk.paint, dk.np_mesh, dk.join
paint, lay, wrap, join, move, prop, rest, np_mesh, bend, limp, child, cell, facing = dk.paint, dk.lay, dk.wrap, dk.join, dk.move, dk.prop, dk.rest, dk.np_mesh, dk.bend, dk.limp, dk.child, dk.cell, dk.facing
shell, edge, patch, loft, oval = dv.shell, dv.edge, dv.patch, dv.loft, dv.oval
PAPER = dk.PAPER

def slab(ctx, name, w, h, top, bottom="paper", edge_="paper_edge", **kw): return dk.slab(ctx, name, w, h, top, bottom, edge_, mat=MAT, **kw)
def screen(ctx, parent, w, h, at, rot=(0, 0, 0), part="screen", name="screen", r=0.002, t=0.0006, **hs):
    """Glass that a behaviour draws on (material dsk_screen, 0-1 UVs): lies in x, y, looks along +z, top of the picture towards +y. rot = (90, 0, 0) stands it up, looking to -Y."""
    o = hl.extrude(name, hl.rounded_rect(w, h, r, 3), t, (0, 0, 0), ctx.mat("dsk_screen"), None, 0.0002, 1); hl.uv_unit(o, "z"); o.parent = parent; o.location = at; o.rotation_euler = [RAD(a) for a in rot]; ctx.hs(o, {"part": part, "w": round(w, 5), "h": round(h, 5), **hs}); return o

def surface(ctx, o, m, seed=0):
    """m: word of the atlas or name of a material."""
    if m in ATLAS: return paint(ctx, o, m, seed=seed)
    o.data.materials.clear(); o.data.materials.append(ctx.mat(m)); return o

class Kit:
    def __init__(k, ctx, seed=0): k.ctx, k.seed, k.P, k.n, k.rng = ctx, seed, [], 0, random.Random(seed * 7919 + 13)
    def add(k, o, m=None):
        k.n += 1
        if m: surface(k.ctx, o, m, k.seed + k.n)
        k.P.append(o); return o
    def box(k, a, b, m, bev=0.0015, segs=2, grain="long", rot=(0, 0, 0)):
        """Between two corners; rot turns it around its own middle."""
        lo, hi = [min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)]
        return k.add(hl.box("part", [hi[i] - lo[i] for i in range(3)], [(lo[i] + hi[i]) / 2 for i in range(3)], None, None, bev, segs, tuple(rot), grain=grain, seed=k.seed * 31 + k.n), m)
    def cyl(k, r, h, at, m, axis="z", bev=0.001, n=24, r2=None, rot=(0, 0, 0)): return k.add(hl.cyl("part", r, h, at, None, None, bev, n, tuple(rot), axis, r2), m)
    def lathe(k, prof, at, m, axis="z", n=32, rot=(0, 0, 0), smooth=False): return k.add(hl.lathe("part", prof, at, None, None, n, tuple(rot), axis, 4 if smooth else 1, smooth), m)
    def ext(k, pts, depth, at, m, plane="xy", bev=0.001, segs=2, holes=(), rot=(0, 0, 0), grain="long"): return k.add(hl.extrude("part", pts, depth, at, None, None, bev, segs, tuple(rot), plane, holes, grain, k.seed * 31 + k.n), m)
    def tube(k, path, r, m, n=12, fillet=0, closed=False): return k.add(hl.tube("part", path, r, (0, 0, 0), None, None, n, closed, fillet), m)
    def sweep(k, path, prof, m, up=(0, 0, 1), closed=False, scale=None): return k.add(hl.sweep("part", path, prof, (0, 0, 0), None, None, closed, up, True, scale), m)
    def ball(k, r, at, m, n=16, scale=(1, 1, 1)): return k.add(hl.sphere("part", r, at, None, None, n, scale), m)
    def rod(k, a, b, r, m, n=12, bev=0.0004):
        """Round bar from point to point."""
        a, b = Vector(a), Vector(b); d = b - a; o = hl.cyl("part", r, d.length, (0, 0, 0), None, None, min(bev, r * 0.3), n); o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); o.data.update(); return k.add(o, m)
    def bar(k, a, b, w, t, m, up=(0, 0, 1), r=0.002):
        """Flat or square tube from point to point: w across, t along `up`."""
        return k.sweep([a, b], hl.rounded_rect(w, t, r, 2), m, up)
    def bolt(k, at, m="zinc", r=0.006, axis="z", h=0.005):
        """Head of a hexagon bolt on a washer, looking along `axis`."""
        s = {"z": (0, 0, 0), "-z": (180, 0, 0), "-y": (90, 0, 0), "y": (-90, 0, 0), "x": (0, 90, 0), "-x": (0, -90, 0)}[axis]; w = hl.cyl("w", r * 1.45, 0.0012, (0, 0, 0), None, None, 0.0003, 16); q = hl.cyl("h", r, h, (0, 0, 0.0011), None, None, 0.0006, 6); o = hl.join([w, q], "bolt"); o.data.transform(Matrix.Translation(at) @ (Matrix.Rotation(RAD(s[1]), 4, "Y") @ Matrix.Rotation(RAD(s[0]), 4, "X"))); o.data.update(); return k.add(o, m)
    def print(k, name, w, h, at, axis="-y", t=0.0002, r=0.0, sw="p_black"):
        """Sticker or label with a picture of the atlas; w level, h up."""
        o = patch(k.ctx, "label", w, h, r, at, sw, t, 3, axis); lay(k.ctx, o, name, axis); return k.add(o)
    def done(k, name, parent=None, at=(0, 0, 0), rot=(0, 0, 0), pivot=(0, 0, 0)):
        """All parts since the last call as one object with its origin at `pivot`."""
        P, k.P = k.P, []; return join(P, name, parent, at, rot, pivot)

def bend_mesh(o, fn):
    """Moves every vertex: fn(P (n,3)) -> P."""
    n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co); P = np.asarray(fn(co.reshape(-1, 3).astype(float)), np.float32); o.data.vertices.foreach_set("co", P.ravel()); o.data.update(); return hl.smooth(o, 60)

def sheet_mesh(name, P, uv_scale, mat, parent=None, thick=0.0, angle=100, wrap_u=False):
    """Cloth from a grid of points P (rows, columns, 3). UVs in metres from the length along the grid. thick > 0: two sides and a rim."""
    P = np.asarray(P, float); J, I = P.shape[:2]; du = np.concatenate([np.zeros((J, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1); dv = np.concatenate([np.zeros((1, I)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), axis=0)], 0); U = np.broadcast_to(du.mean(0), (J, I)) * uv_scale; V = np.broadcast_to(dv.mean(1)[:, None], (J, I)) * uv_scale
    F, UV = [], []
    for j in range(J - 1):
        for i in range(I - 1): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * I + b for a, b in q]); UV += [(U[a, b], V[a, b]) for a, b in q]
    o = np_mesh(name, P.reshape(-1, 3), F, UV, mat, None, angle)
    if thick: hl.solidify(o, thick, 0); hl.smooth(o, angle)
    o.parent = parent; return o

def cache_cloth(name, make, hand, mat, parent=None, at=(0, 0, 0), version=1):
    """Cloth that Blender has to simulate. make() -> object with the simulated shape, hand() -> object drawn by hand. The simulation only runs when HL_OFFICE_SIM=1 is set
    (cook/lanes/C_tools/office_sim.py does that); its result stays in blender/assets/office/_data/<name>.npz and is used from then on. Without it: the shape by hand."""
    if os.environ.get("HL_OFFICE_SIM") == "1" or os.path.exists(f"{PACK}/_data/{name}.npz"):
        old, _lc.DATA = _lc.DATA, f"{PACK}/_data"
        try: return simulated(name, make, mat, parent, at, (0, 0, 0), version)
        except Exception as e: print("office cloth", name, "by hand:", e)
        finally: _lc.DATA = old
    o = hand(); o.parent = parent; o.location = at; return o

def settle(o, solids, frames=50, thickness=0.003, mass=0.35, stiffness=12, bending=0.6, pins=None):
    """Lets a cloth that was shaped by hand fall into place on boxes: solids = [(size, at, rot), ...] in the frame of the cloth. Only for the make() of cache_cloth."""
    C = [softbox("solid", s, 0.006, 0.02, 1, at=at, rot=rot) for s, at, rot in solids]; hl.update(); hl.cloth(o, C, pins, frames, 6, mass, stiffness, bending, False, thickness=thickness)
    for c in C: hl.delete(c)
    return o

def over_rail(name, x, front, back, r, fold, seed, uv=1.0, nv=30, spread=0.0, slip=0.0):
    """Cloth over a round bar along X whose upper side is z = 0. x: (n,) places across in the flat cloth, or fn(s) -> (n,) with s = way from the ridge (minus = front, towards -Y).
    front, back: how far it hangs down on each side. fold: depth of the folds at the hem. The cloth keeps its length along the fall; across it is drawn together by the folds."""
    c = r + 0.0035; half = c * math.pi / 2; S = np.concatenate([np.linspace(-front, -half, nv // 2), np.linspace(-half, half, 7)[1:-1], np.linspace(half, back, nv // 2)]); rows = []
    for i, s in enumerate(S):
        X = np.asarray(x(s) if callable(x) else x, float); a = np.clip(s / c, -math.pi / 2, math.pi / 2); d = max(abs(s) - half, 0.0); e = np.sign(s) if d > 0 else 0.0; q = (d / max(front, back)) ** 0.8; p = noise(np.stack([X * 0 + 3.1 * e, X, X * 0 + d * 0.35], 1), (1, 13, 3), seed); w = np.sin(X * 34 + 1.7 * e + seed + 5.0 * d + 1.4 * p)
        y = c * math.sin(a) + e * (fold * q * (0.62 + 0.55 * w + 0.45 * p) + 0.004 * q); z = c * math.cos(a) - r - d; g = 1 - spread * q; rows.append(np.stack([X * g + 0.012 * q * np.sin(9 * d + seed) + 0.003 * p, y, z - 0.012 * q * np.abs(w) + slip * X * e * (d > 0) * q], 1))
    return sheet_mesh(name, np.array(rows), uv, None)
