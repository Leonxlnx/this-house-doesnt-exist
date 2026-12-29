"""Puts the house together: shell modules + asset layouts -> one file set per room in build/scene/.

node tools/bl.mjs --timeout 1800 blender/scene/assemble.py -- [--rooms f1_kitchen,f1_foyer | all] [--lm 1024 | 2048 | 1024,2048] [--least 0.8] [--fresh] [--force]

Writes for every room
  <room>.blend      all rendered objects with named, empty materials (for bake.py and still.py)
  <room>.json/.bin  what the app needs, already merged, in glTF axes (for pack.mjs)
  <room>.bake.npz   the bake target: lightmap triangles, back to front per chart
  <room>.report.json  counts and everything that was missing or odd
Unchanged rooms are skipped (hash over shell, layout, assets, settings). A broken module or asset is reported, never fatal: its last working version stands
in, or its place stays empty, and the room is tried again as soon as the library changed. At the end there is one list of everything that is not right in all
rooms, also in those that were skipped (build/assemble_problems.txt).
"""
import argparse, glob, importlib.util, json, math, os, re, sys, time, traceback, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelib as sl
import bpy
import numpy as np
from mathutils import Matrix
import hl, borders, carry, lightmap, layout_parts, seen, thin
from scenelib import Node, SCENE, log

SHELL = {"interior": ["common_shell"], "stairs": ["common_shell"], "openings": ["hardware"], "exterior": ["ext_common", "common_shell", "porch"], "roof": ["ext_common", "common_shell"], "porch": ["ext_common", "common_shell"]}
NO_LM = {"glass", "water", "mirror", "emissive", "screen", "decal", "foliage"}      # these get probe light instead
CHUNK_OUT = 9.0                    # outdoors, merged meshes are cut into cells of this size so that culling can work
CLEAR = {"glass", "water", "decal", "foliage"}      # nothing hides behind these
PIPE = ("assemble.py", "lightmap.py", "seen.py", "thin.py")
HEAVY = 3.0                        # kg: heavier props (chairs, lamps, baskets) keep their soft shadow in the light map, lighter ones get picked up all the time

# ------------------------------------------------------------------ layouts
class LayoutCtx(hl.Ctx):
    """What a layout module gets. ctx.place(...) only notes the instance down; assets are built afterwards."""
    def __init__(self, room, house, report):
        super().__init__(); self.mats = sl.StubMats; self.room, self.house, self.report, self.items, self.ids = room, house, report, [], {}
    def place(self, asset, at=(0, 0, 0), rot=0, id=None, on=None, scale=None, open=None, params=None, seed=None, **kw):
        """at: world metres (with on=<id>: in the frame of that instance). rot: degrees about +Z, or (x, y, z). open: 0..1 or {part: 0..1}, the rest pose of the joints.
        A call with numbers that make no sense is reported and leaves this one thing out."""
        try: return self._place(asset, at, rot, id, on, scale, open, params, seed, kw)
        except Exception as e: self.report.append(f"layout: {asset} ({id or 'no id'}) could not be placed at {at!r}, rot {rot!r}: {e!r}"); return id
    def _place(self, asset, at, rot, id, on, scale, open, params, seed, kw):
        p = {**(params or {}), **kw}
        if seed is not None: p["seed"] = seed
        if id is None: id = f"{self.room}_{asset.split('/')[-1]}_{sum(1 for i in self.items if i['asset'] == asset) + 1}"
        if id in self.ids: self.report.append(f"layout: id {id!r} is used twice"); id = f"{id}_{len(self.items)}"
        r = [math.radians(a) for a in (rot if isinstance(rot, (tuple, list)) else (0, 0, rot))]; s = scale if isinstance(scale, (tuple, list)) else [scale or 1] * 3
        M = Matrix.Translation(at) @ hl.Euler(r).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
        if on is not None:
            if on not in self.ids: raise ValueError(f"it stands on {on!r}, which is not there")
            M = self.ids[on] @ M
        if not sl.sound_matrix(M): raise ValueError("this place cannot be calculated with")
        self.ids[id] = M; self.items.append({"asset": asset, "M": M, "id": id, "open": open, "params": p}); return id
    def where(self, id): return self.ids.get(id)

def run_layout(room, house, report):
    f = f"{sl.ROOT}/blender/layout/{room}.py"
    c = LayoutCtx(room, house, report)
    def step(what, go):
        try: go()
        except (Exception, SystemExit) as e:
            at = next((f" in line {q.lineno} of {os.path.basename(q.filename)}" for q in reversed(traceback.extract_tb(e.__traceback__)) if "layout" in q.filename), ""); report.append(f"{what} failed{at}: {e!r}. {len(c.items)} things were placed before"); traceback.print_exc()
    def own():
        spec = importlib.util.spec_from_file_location("layout_" + room, f); m = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(f)); spec.loader.exec_module(m); m.layout(c)
    def parts(): report.extend(layout_parts.place_parts(c, room))
    if os.path.exists(f): step("layout", own)
    step("layout parts", parts); return c.items          # what the topics add does not depend on the main layout

# ------------------------------------------------------------------ sorting nodes into what the app wants
class Kept:
    """A node that survives as a node: instance roots, joints, props, tagged parts, empties with metadata."""
    __slots__ = ("node", "M", "parent", "room", "solid", "prop", "parts", "index", "hinged", "mass")
    def __init__(self, node, M, parent, room):
        h = node.hs or {}; self.node, self.M, self.parent, self.room, self.parts, self.index = node, M, parent, room, [], -1
        self.prop = bool(h.get("prop")) or bool(parent and parent.prop)
        self.mass = parent.mass if parent and parent.prop else float(h.get("mass") or 1.0)
        plain_root = node.root or node.src == "opening"
        self.hinged = bool(parent and parent.hinged) or h.get("joint") in ("hinge", "slide")      # moves away and opens a view
        self.solid = bool(parent and parent.solid) or "joint" in h or self.prop or (not plain_root)

class Part:
    __slots__ = ("mesh", "M", "group", "shadow", "planar", "name", "shell", "uv", "top", "unwrap")
    def __init__(self, n, M, shell, top): self.mesh, self.M, self.group, self.shadow, self.planar, self.name, self.shell, self.top, self.uv, self.unwrap = n.mesh, M, n.group, n.shadow, n.planar, n.name, shell, top, None, n.unwrap

class Room:
    def __init__(self, id): self.id, self.kept, self.static, self.cols, self.lights, self.report = id, [], [], [], [], []

def lamp(l, group, place):
    """Bulbs of a house are never all the same: two packs, two years, one replaced in a hurry. Every bulb has a tolerance of its own (4 % of its light, 60 K, what makers allow themselves),
    and about every eleventh is an older one, a little dimmer and warmer. place: decides which, so it is the same bulb after every assembly. Screens, fires, fridges and lights with an odd colour stay as they are. The app draws the glow of the bulb itself in one colour."""
    if not group.endswith(("_main", "_accent", "_lamp")): return float(l.get("watts", 5)), float(l.get("kelvin", 3000))
    r = np.random.default_rng(int(sl.sha("bulb", [round(x, 2) for x in place]), 16)); a, b, old = r.uniform(-1, 1), r.uniform(-1, 1), r.random() < 1 / 11; w, k = float(l.get("watts", 5)), float(l.get("kelvin", 3000))
    return round(w * (1 + 0.04 * a) * (0.84 if old else 1), 3), round(k + 60 * b - (120 if old else 0), 0)

def special(n): return bool(n.id or n.root or (n.hs and set(n.hs) - {"group"}))

def sort_nodes(roots, rooms, room=None, shell=False):
    def lamp_group(n):
        for c in n.walk():
            l = (c.hs or {}).get("light")
            if isinstance(l, dict) and l.get("group"): return l["group"]
    def visit(n, M, owner, r, g, top=None):
        M = M @ n.M; top = n.id if n.root else top; r = (n.room or r) if shell else r; g = n.group or g; n.group = g; R = rooms.setdefault(r or "ext_house", Room(r or "ext_house"))
        if n.col:
            if n.mesh is not None and len(n.mesh.polygons): R.cols.append((n, M, owner if owner and owner.room == R.id else None))
            return
        if special(n):
            parent = owner if owner and (owner.room == R.id or owner.solid) else None
            if parent: R = rooms[parent.room]
            owner = Kept(n, M, parent, R.id); R.kept.append(owner); l = (n.hs or {}).get("light")
            if isinstance(l, dict): lg = l.get("group") or g or f"{R.id}_main"; w, k = lamp(l, lg, M.translation); R.lights.append({"group": lg, "type": l.get("type", "point"), "watts": w, "kelvin": k, "size": l.get("size"), "angle": l.get("angle", 80), "blend": l.get("blend", 0.5), "M": [round(x, 6) for row in M for x in row]})
        if n.mesh is not None and len(n.mesh.polygons):
            p = Part(n, M, shell, top)
            if owner and owner.solid: owner.parts.append(p)
            else: R.static.append(p)
        for c in n.children: visit(c, M, owner, R.id, g, top)
    for n in roots: visit(n, Matrix.Identity(4), None, room, None if shell else lamp_group(n))

# ------------------------------------------------------------------ geometry of one room
def density_of(p, room):
    if sl.is_outdoor(room): return 16.0 if p.planar else 30.0 if room == "ext_house" else 14.0
    if room == "garage" and p.shell: return 50.0
    if p.shell: return 48.0 if p.name.endswith("_ceiling") else 80.0
    return 120.0

def slots(me): return [sl.base(m.name) if m else "default" for m in me.materials] or ["default"]

def solid_triangles(p):
    """World triangles of a part that one cannot look through."""
    g = sl.geometry(p.mesh); s = slots(p.mesh); m = np.array([sl.material_type(x) not in CLEAR for x in s])[np.minimum(g[4], len(s) - 1)]; return sl.transform(g[0][m], g[1][m], p.M)[0].astype(np.float32)

def shell_triangles(rooms):
    """What the walls of the other rooms hide: [(room, does it open?, triangles)]. Taken before any furniture is in."""
    return [(R.id, bool(k and k.hinged), t) for R in rooms.values() for p, k in [(p, None) for p in R.static] + [(p, k) for k in R.kept if not k.prop for p in k.parts] for t in [solid_triangles(p)] if len(t)]

def reach(R, box):
    """The box for the eyes: also where the room's own walls and stairs leave its box by more than half a metre. The flight to the loft belongs to f2_hall and lies 2.6 m beside it."""
    T = [solid_triangles(p) for p in R.static if p.shell]; T = [t for t in T if len(t)]
    if not T: return box
    lo, hi = np.min([t.min((0, 1)) for t in T], 0), np.max([t.max((0, 1)) for t in T], 0); b = [np.array(box[0], float), np.array(box[1], float)]
    return [np.where(lo < b[0] - 0.5, lo, b[0]).tolist(), np.where(hi > b[1] + 0.5, hi, b[1]).tolist()]

def judge(R, box, others, P, N, pid, F, L):
    """Class (seen.py) of every triangle."""
    ch, nc, area, n = lightmap.pieces(P, pid, F, L); flip = (n * N.mean(1)).sum(1) < 0; n[flip] *= -1; lo, hi = np.array(box[0]) - 4.0, np.array(box[1]) + 4.0; shut, fixed = [], []
    for t, opens in [(solid_triangles(p), False) for p in R.static] + [(solid_triangles(p), k.hinged) for k in R.kept if not k.prop for p in k.parts] + [(t, o) for r, o, t in others if r != R.id and (t.max((0, 1)) > lo).all() and (t.min((0, 1)) < hi).all()]:
        shut.append(t); fixed += [] if opens else [t]
    out = sl.is_outdoor(R.id); a = seen.tree(np.concatenate(shut)); b = seen.tree(np.concatenate(fixed)) if fixed else a; where = np.zeros((0, 3)) if out else seen.eyes(a, reach(R, box))
    kind = seen.classify(P, n, ch, nc, area, a, b, where, out)[ch]; m2 = [round(float(area[kind == k].sum()), 1) for k in range(3)]; log(f"{R.id}: {len(where)} eye points, seen {m2[0]} m2, inside {m2[1]} m2, hidden {m2[2]} m2; triangles {np.bincount(kind, minlength=3).tolist()}"); return kind, m2

def unwrap(R, size, box, others, least=0.8):
    """Lightmap UVs for everything that does not move freely. Fills part.uv (T,3,2, nan = no lightmap) and returns (layout, bake arrays)."""
    parts = [(p, k) for k in R.kept if not k.prop for p in k.parts] + [(p, None) for p in R.static]; P, N, pid, F, D, L, use, G = [], [], [], [], [], [], [], []
    for i, (p, _) in enumerate(parts):
        g = sl.geometry(p.mesh); mi = np.minimum(g[4], len(slots(p.mesh)) - 1); ok = np.array([sl.material_type(s) not in NO_LM for s in slots(p.mesh)])[mi]
        P2, N2, order = sl.transform(g[0], g[1], p.M); q = P2.astype(np.float32); area = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); ok &= area > 1e-11
        p.uv = np.full((len(ok), 3, 2), np.nan, np.float32); ix = np.nonzero(ok)[0]
        rot = np.identity(3) if p.planar else np.array(p.M.to_quaternion().to_matrix()); F.append(rot); D.append(p.unwrap or density_of(p, R.id)); L.append(p.planar)
        use.append((ix, order))
        if len(ix): P.append(q[ix][:, order]); N.append(N2[ix][:, order].astype(np.float32)); pid.append(np.full(len(ix), i)); G.append(g[2][ix][:, order].astype(np.float64) if p.unwrap else np.full((len(ix), 3, 2), np.nan))
    if not P: return None, None
    P, N, pid = np.concatenate(P), np.concatenate(N), np.concatenate(pid); F, D, L = np.array(F), np.array(D), np.array(L, bool)
    flat = np.concatenate(G); kind, m2 = judge(R, box, others, P, N, pid, F, L); fl = np.nonzero(~np.isnan(flat[:, 0, 0]))[0]
    if len(fl): _, side = np.unique(pid[fl] * 64 - np.rint(flat[fl, :, 1] / 10).max(1).astype(np.int64), return_inverse=True); side = side.reshape(-1); best = np.full(side.max() + 1, 9); np.minimum.at(best, side, kind[fl]); kind[fl] = best[side]          # a side of a curtain is seen or not, never in pieces
    strand, cls, sheet = thin.strands(P, pid, F, L, kind, seen.NOBODY); hidden, slim = kind == seen.NOBODY, strand >= 0; has = np.nonzero(~hidden & ~slim)[0]; rest = sl.triangle_ids(P[hidden | slim])
    if not len(has): return None, None
    lay = lightmap.layout(P[has], pid[has], F, D, L, size, kind=kind[has], least=least, sheet=sheet[has], flat=flat[has]); lay.stats["m2_seen_inside_hidden"] = m2; uv = np.full((len(P), 3, 2), lightmap.NOWHERE / lay.size, np.float32); uv[has] = lay.uv; s = 0
    if slim.any():                                                          # strands read the light of what lies next to them
        o = lay.order; at = has[o]; mover = np.array([movers(k) for _, k in parts])[pid]; got = thin.borrow(P, strand, cls, mover, {"P": P[at], "uv": lay.uv[o], "mover": mover[at], "kind": kind[at], "rect": lay.rects[lay.chart[o], 2:4].min(1)}, seen.tree); uv[slim] = got[strand[slim]][:, None, :]; lone = int(np.isnan(got[:, 0]).sum()); lay.stats["strands"] = [len(cls), lone]
        log(f"{R.id}: {len(cls)} strands thinner than {thin.THICK * 1000:.0f} mm take the light of what is next to them, {lone} that of the probes")
    P, N = P[has], N[has]
    for (p, _), (ix, order) in zip(parts, use): p.uv[ix] = uv[s:s + len(ix)][:, order]; s += len(ix)      # (0, 2, 1) undoes itself
    moves = np.array([bool(k and k.hinged) for _, k in parts]); inner = (lay.chart_kind == seen.INSIDE) & ~moves[lay.chart_part]      # doors carry their hidden sides along: those are lit by the probes as soon as they show
    o = lay.order; return lay, {"P": P[o], "N": N[o], "uv": lay.uv_bake, "rects": lay.rects, "chart": lay.chart[o].astype(np.int32), "inner": inner, "kind": lay.chart_kind.astype(np.int8), "rest": rest, "size": np.int32(lay.size)}

def movers(k):
    """Number of the door or drawer that takes this along when it opens, -1 for what stands still."""
    if not (k and k.hinged): return -1
    while k.parent and k.parent.hinged: k = k.parent
    return id(k)

PRIME = np.array([73856093, 19349663, 83492791, 1640531513, 2246822519, 3266489917, 668265263, 374761393, 2654435761, 951274213], np.uint64)
def weld(P, N, UV, LM):
    """Corner arrays -> indexed vertices."""
    K = [np.rint(P * 1e5), np.rint(N * 1000), np.rint(UV * 2e4)] + ([np.rint(LM * 262144)] if LM is not None else [])
    k = np.concatenate(K, 1).astype(np.int64).astype(np.uint64); h = (k * PRIME[:k.shape[1]]); h ^= h >> np.uint64(29); h = (h * PRIME[:k.shape[1]][::-1]).sum(1)
    _, first, inv = np.unique(h, return_index=True, return_inverse=True); inv = inv.reshape(-1).astype(np.uint32)
    return first, inv

class Raw:
    """Arrays of one room in a single .bin with a directory."""
    def __init__(self): self.buf, self.size, self.meshes, self.keys = [], 0, [], {}
    def arr(self, a):
        b = np.ascontiguousarray(a); d = {"o": self.size, "n": int(b.shape[0]), "w": int(b.shape[1]) if b.ndim > 1 else 1, "t": {"float32": "f32", "uint32": "u32"}[str(b.dtype)]}; r = b.tobytes(); self.buf.append(r); self.size += len(r); return d
    def prim(self, mat, P, N, UV, LM, whose=None):
        """P, N, UV, LM per triangle corner in Blender axes -> one indexed primitive in glTF axes. whose: [(id, triangles), ...] in the order of P: "from" of the result says
        which stored triangles came from which thing, one after the other (app and pack.mjs do not read it, cook/tools/budget.mjs may)."""
        P, N, UV = P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2); LM = LM.reshape(-1, 2) if LM is not None else None; first, idx = weld(P, N, UV, LM)
        t = idx.reshape(-1, 3); real = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); t = t[real]
        if not len(t): return None
        yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype(np.float32); flip = lambda a: np.stack([a[:, 0], 1 - a[:, 1]], 1).astype(np.float32)
        d = {"mat": mat, "pos": self.arr(yup(P[first])), "nrm": self.arr(yup(N[first])), "uv": self.arr(flip(UV[first])), "idx": self.arr(t.reshape(-1).astype(np.uint32))}
        if LM is not None: d["lm"] = self.arr(flip(LM[first]))
        d["lo"], d["hi"] = [[round(float(x), 5) for x in f(P[first], 0)] for f in (np.min, np.max)]
        if whose:
            d["from"] = []; at = 0
            for name, n in whose:
                k = int(real[at:at + n].sum()); at += n
                if k and d["from"] and d["from"][-1][0] == name: d["from"][-1][1] += k
                elif k: d["from"].append([name, k])
        return d
    def mesh(self, name, prims, extras=None, key=None):
        if key is not None and key in self.keys: return self.keys[key]
        prims = [p for p in prims if p]
        if not prims: return -1
        self.meshes.append({"name": name, "prims": prims, **({"extras": extras} if extras else {})}); i = len(self.meshes) - 1
        if key is not None: self.keys[key] = i
        return i

def corners(p, M):
    """Triangles of a part moved by M, split by material: yields (material, P, N, UV, LM or None)."""
    g = sl.geometry(p.mesh); P, N, o = sl.transform(g[0], g[1], M); s = slots(p.mesh); mi = np.minimum(g[4], len(s) - 1); lm = p.uv
    for k, name in enumerate(s):
        m = mi == k
        if not m.any(): continue
        m = np.nonzero(m)[0]; lit = np.zeros(len(m), bool) if lm is None else ~np.isnan(lm[m, 0, 0])
        if lit.any() and not lit.all(): T = P[m]; lit = [lit, ~lit & (np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-11)]          # strands without a host are lit by the probes; triangles without a surface are not needed
        else: lit = [lit, ~lit]
        for has, q in zip((True, False), lit):
            if q.any(): i = m[q]; yield name, P[i][:, o].astype(np.float32), N[i][:, o].astype(np.float32), g[2][i][:, o], lm[i][:, o] if has else None

def merged(raw, name, parts, Minv=None, group=None, key=None):
    """One glTF mesh from several parts (in the frame Minv), one primitive per material."""
    if key is not None and key in raw.keys: return raw.keys[key]
    by = {}
    for p in parts:
        for mat, P, N, UV, LM in corners(p, Minv @ p.M if Minv is not None else p.M): by.setdefault((mat, LM is not None), []).append((P, N, UV, LM))
    prims = [raw.prim(mat, *(np.concatenate([q[i] for q in qs]) if has or i < 3 else None for i in range(4))) for (mat, has), qs in sorted(by.items(), key=lambda x: x[0])]
    return raw.mesh(name, prims, {"castShadow": False} if not any(p.shadow for p in parts) else None, key)

def trs(M, report, name):
    t, q, s = M.decompose(); back = Matrix.LocRotScale(t, q, s)
    if max(abs(back[i][j] - M[i][j]) for i in range(3) for j in range(3)) > 1e-3: report.append(f"{name}: sheared or mirrored transform")
    r = lambda v: [round(float(x), 7) for x in v]; o = {}
    if t.length > 1e-7: o["t"] = r((t.x, t.z, -t.y))
    if abs(abs(q.w) - 1) > 1e-9: o["q"] = r((q.x, q.z, -q.y, q.w))
    if max(abs(x - 1) for x in s) > 1e-5: o["s"] = r((s.x, s.z, s.y))
    return o

def extract(R, raw):
    """Nodes and meshes of a room."""
    nodes = []; rep = R.report
    def add(name, mesh=-1, parent=-1, extras=None, **t): nodes.append({"name": name, **t, **({"mesh": mesh} if mesh >= 0 else {}), **({"parent": parent} if parent >= 0 else {}), **({"extras": extras} if extras else {})}); return len(nodes) - 1
    # static geometry: one mesh per material, group and shadow flag (and cell outdoors)
    by = {}; out = sl.is_outdoor(R.id)
    for p in R.static:
        for mat, P, N, UV, LM in corners(p, p.M):
            g = p.group if sl.material_type(mat) == "emissive" or sl.mats.defs().get(mat, {}).get("emissive") else None; cell = np.floor(P.mean(1)[:, :2] / CHUNK_OUT).astype(np.int64) if out and not p.planar else None
            if cell is None: by.setdefault((mat, g or "", p.shadow, LM is not None, 0), []).append((P, N, UV, LM, p.top or "shell")); continue
            c = cell[:, 0] * 1000 + cell[:, 1]
            for u in np.unique(c): m = c == u; by.setdefault((mat, g or "", p.shadow, LM is not None, int(u)), []).append((P[m], N[m], UV[m], LM[m] if LM is not None else None, p.top or "shell"))
    s = add("static")
    for (mat, g, shadow, has, c), qs in sorted(by.items(), key=lambda x: x[0]):
        pr = raw.prim(mat, *(np.concatenate([q[i] for q in qs]) if has or i < 3 else None for i in range(4)), whose=[(q[4], len(q[0])) for q in qs])
        if pr: add(f"s_{mat}" + (f"_{c}" if c else ""), raw.mesh(f"s_{mat}", [pr], {"castShadow": False} if not shadow else None), s, {"group": g} if g else None)
    # nodes
    for k in sorted(R.kept, key=lambda k: 0 if k.parent is None else 1):
        chain = []; q = k
        while q is not None and q.index < 0: chain.append(q); q = q.parent
        for q in reversed(chain):
            n = q.node; Mi = q.M.inverted(); mesh = -1
            if q.parts:
                key = ("p", *sorted((p.mesh.name, p.group or "", *(round(x, 5) for row in (Mi @ p.M) for x in row)) for p in q.parts)) if q.prop else None
                mesh = merged(raw, n.asset.split("/")[-1] if n.asset else n.name, q.parts, Mi, key=key)
            ex = {}
            if n.id: ex["id"] = n.id
            if n.asset: ex["asset"] = n.asset
            if n.hs: ex["hs"] = json.dumps(n.hs, separators=(",", ":"))
            g = next((p.group for p in q.parts if p.group), None)
            if g: ex["group"] = g
            q.index = add(n.id or n.name, mesh, q.parent.index if q.parent else -1, ex, **trs(q.parent.M.inverted() @ q.M if q.parent else q.M, rep, n.name))
    holder = None
    for n, M, owner in R.cols:
        g = sl.geometry(n.mesh); key = ("c", n.mesh.name); mesh = raw.keys.get(key)
        if mesh is None: mesh = raw.mesh("col", [raw.prim("collider", g[0], g[1] * 0, g[2] * 0, None)], None, key)
        if owner is None and holder is None: holder = add("colliders")
        add(n.name, mesh, owner.index if owner else holder, {"hs": json.dumps(n.hs, separators=(",", ":"))} if n.hs else None, **trs(owner.M.inverted() @ M if owner else M, rep, n.name))
    return nodes

def aabb(R, H, raw):
    r = next((r for r in H["rooms"] if r["id"] == R.id), None)
    if r: l = H["levels"][r["level"]]; top = l["ceil"] if "void_above" not in r else H["levels"]["f3"]["floor"] + 1.0; return [[r["x"][0], r["y"][0], l["floor"] - 0.3], [r["x"][1], r["y"][1], top + 0.05]]
    ps = [p for m in raw.meshes for p in m["prims"] if p["mat"] != "collider"]; return [[min(p["lo"][i] for p in ps) for i in range(3)], [max(p["hi"][i] for p in ps) for i in range(3)]] if ps else [[0, 0, 0], [1, 1, 1]]

def whole(R):
    """Box around everything in a room without walls of its own."""
    ps = [q for p in [*R.static, *(p for k in R.kept for p in k.parts)] for q in [solid_triangles(p)] if len(q)]; return [[0, 0, 0], [1, 1, 1]] if not ps else [np.min([q.min((0, 1)) for q in ps], 0), np.max([q.max((0, 1)) for q in ps], 0)]

def write_blend(R, path):
    objs = set()
    for p, prop, moves, mass in [(p, k.prop, k.hinged, k.mass) for k in R.kept for p in k.parts] + [(p, False, False, 0) for p in R.static]:
        o = bpy.data.objects.new(p.name, p.mesh); o.matrix_world = p.M; o.visible_shadow = p.shadow; o["room"] = R.id; o["prop"] = int(prop); o["moves"] = int(moves); o["shell"] = int(p.shell); objs.add(o)
        if prop and mass < HEAVY: o["loose"] = 1
        if p.group: o["group"] = p.group
    tmp = f"{path}.{os.getpid()}.tmp"; bpy.data.libraries.write(tmp, objs, compress=True); os.replace(tmp, path); sl.purge(objs); return len(objs)

def absent(name):
    """Stands in for a module without a file: every function in it does nothing."""
    m = types.ModuleType(name)
    def get(a):
        if a.startswith("__"): raise AttributeError(a)
        return lambda *x, **k: None
    m.__getattr__ = get; return m

# ------------------------------------------------------------------ main
def kinds(names):
    """What the assembly depends on in the material files: glass or not, lamp or not. New colours change nothing here."""
    return sl.sha({n: [sl.material_type(n), bool(sl.mats.defs().get(n, {}).get("emissive"))] for n in names})

FAILED = re.compile(r"failed|missing asset|unknown materials|left out|could not|cannot be used|no light map|nothing in it|does not exist", re.I)
def parts_of(R): return [*R.static, *(p for k in R.kept for p in k.parts)]

def weed(R):
    """After a failure: takes the parts out that cannot even be read, so that the rest of the room stays. Returns how many."""
    n = len(R.report)
    def good(p):
        p.uv = None
        try: sum(len(q[1]) for q in corners(p, p.M)); solid_triangles(p); return True
        except Exception as e: R.report.append(f"{p.top or 'shell'}/{p.name}: cannot be used, left out: {e!r}"); return False
    R.static = [p for p in R.static if good(p)]
    for k in R.kept: k.parts = [p for p in k.parts if good(p)]
    return len(R.report) - n

def everything_wrong(rooms, shell, lost):
    """One list of all that is not right in all rooms, also in those that were not assembled now. Printed, and written to build/assemble_problems.txt."""
    say = {}
    for x in shell: say.setdefault(x, []).append("shell")
    for r in rooms:
        d = sl.read_json(f"{SCENE}/{r}.report.json")
        if r in lost: say.setdefault(f"THE ROOM COULD NOT BE ASSEMBLED: {lost[r]}" + (" (the app keeps the version from before)" if os.path.exists(f"{SCENE}/{r}.json") else ""), []).append(r)
        elif not d: say.setdefault("never assembled", []).append(r)
        for x in (d or {}).get("own", (d or {}).get("problems", [])): say.setdefault(x, []).append(r)
    rows = sorted((0 if FAILED.search(x) else 1, ", ".join(dict.fromkeys(rs)), x) for x, rs in say.items()); bad = sum(k == 0 for k, *_ in rows); text = [f"{'FAILED' if k == 0 else 'note  '}  {r:<12}  {x}" for k, r, x in rows]
    sl.write_atomic(f"{sl.BUILD}/assemble_problems.txt", f"{time.strftime('%d %b %H:%M')}  {bad} failed, {len(rows) - bad} notes\n" + "\n".join(text) + "\n")
    print(f"\n===== NOT RIGHT IN THE HOUSE: {bad} failed, {len(rows) - bad} notes (build/assemble_problems.txt) =====" if rows else "\n===== nothing failed ====="); print("\n".join([x[:400] for x in text[:bad]] + [x[:240] for x in text[bad:bad + 40]] + ([f"... and {len(rows) - bad - 40} more notes in the file"] if len(rows) - bad > 40 else [])), flush=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rooms", default="all"); ap.add_argument("--lm", default="1024"); ap.add_argument("--least", type=float, default=0.8, help="with several --lm sizes: the smallest one that keeps this share of the wanted texel density"); ap.add_argument("--fresh", action="store_true"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(sl.args_after_dashes()); H = sl.house(); os.makedirs(SCENE, exist_ok=True); hl.reset()
    layouts = [os.path.basename(f)[:-3] for f in glob.glob(f"{sl.ROOT}/blender/layout/*.py")]; layouts = [l for l in layouts if l in sl.INDOOR or l.startswith("ext_")]
    known = list(dict.fromkeys([*sl.INDOOR, "ext_house", *layouts])); want = known if a.rooms == "all" else a.rooms.split(","); problems, lost = [], {}
    try: work(a, H, want, problems, lost)
    finally: everything_wrong(list(dict.fromkeys([*known, *want])), problems, lost)

def work(a, H, want, problems, lost):
    sh = f"{sl.ROOT}/blender/shell"; size = [int(s) for s in a.lm.split(",")]; lib = sl.file_sig(*[f"{sl.ROOT}/blender/lib/{f}.py" for f in ("hl", "mats", "layout_parts")])
    keys = {m: f"shell/{m}_{sl.sha(sl.VERSION, sl.file_sig(f'{sh}/{m}.py', *[f'{sh}/{d}.py' for d in deps], f'{sl.ROOT}/spec/house.json'))}" for m, deps in SHELL.items() if os.path.exists(f"{sh}/{m}.py")}
    pipe = sl.file_sig(*[f"{sl.ROOT}/blender/scene/{p}" for p in PIPE]); plan, todo = {}, []
    for r in want:
        rep = []; items = run_layout(r, H, rep); good = []
        for i in items:
            if not os.path.exists(sl.asset_file(i["asset"])): rep.append(f"missing asset {i['asset']} ({i['id']})"); continue
            i["key"] = sl.asset_key(i["asset"], i["params"]); good.append(i)
        h = sl.sha(sl.VERSION, pipe, keys, size, a.least, [[i["asset"], i["key"], i["id"], i["open"], [round(x, 6) for row in i["M"] for x in row]] for i in good]); old = sl.read_json(f"{SCENE}/{r}.json"); plan[r] = (good, rep, h)
        broken = next((x for x in rep if x.startswith("layout failed")), None)
        if broken and old and old.get("nodes") and not a.force: lost[r] = broken + "  (--force writes it as it is)"; log(f"{r}: {broken}, the version from before stays"); continue
        again = bool(old and old.get("failed") and old.get("lib") != lib)          # something in it was broken, and the library is another one now
        if a.force or a.fresh or not old or again or old.get("hash") != h or old.get("kinds") != kinds(old["materials"]) or not all(os.path.exists(f"{SCENE}/{r}{e}") for e in (".bin", ".blend")): todo.append(r)
        else: log(f"{r}: unchanged")
    if not todo: return
    rooms, bare = {}, []; ctx = hl.Ctx(); ctx.mats = sl.StubMats
    for m in SHELL:                                       # a shell module that is not written yet must not take the ones that call it down with it
        if not os.path.exists(f"{sh}/{m}.py") and m not in sys.modules: sys.modules[m] = absent(m); problems.append(f"shell module {m} does not exist yet, calls to it do nothing")
    for m, key in keys.items():
        def build(m=m):
            mod = importlib.import_module("shell." + m) if os.path.exists(f"{sh}/__init__.py") else importlib.import_module(m); return mod.build(ctx, H)
        try: roots = sl.build_cached(key, build, f"shell/{m}", problems, a.fresh)
        except Exception as e:
            traceback.print_exc(); old = sl.last_good(key, f"shell/{m}", None); roots = None
            try: roots = sl.build_cached(old[0], None, f"shell/{m}", problems) if old else None
            except Exception: traceback.print_exc()
            problems.append(f"shell module {m} failed: {e!r}" + (f". Its version of {old[1]} stands in" if roots else "")); bare += [] if roots else [m]
        for n in sl.sort_out(roots or [], problems):
            try: sort_nodes([n], rooms, shell=True)
            except Exception as e: problems.append(f"shell module {m}: {n.name} could not be used: {e!r}")
    if bare:                                              # a room without walls is worse than the old one
        for r in [r for r in todo if os.path.exists(f"{SCENE}/{r}.json")]: lost[r] = f"the shell ({', '.join(bare)}) failed and there is no older version of it"; todo.remove(r)
    built, failed, notes, others = {}, {}, {}, shell_triangles(rooms)
    def get(i):
        """Builds an asset once. After an error its last working version is used."""
        key = i["key"]; say = notes.setdefault(key, [])
        try: built[key] = sl.build_cached(key, lambda: hl.load_asset(i["asset"]).build(ctx, **i["params"]), i["asset"], say, a.fresh, i["params"])
        except Exception as e:
            traceback.print_exc(); failed[key] = f"{e!r}"[:300]; old = sl.last_good(key, i["asset"], i["params"])
            try:
                if old: built[key] = sl.build_cached(old[0], None, i["asset"], say); failed[key] += f". Its version of {old[1]} stands in"
            except Exception: traceback.print_exc()
        if key in built:
            built[key] = sl.sort_out(built[key], say)
            if not any(n.mesh is not None and len(n.mesh.polygons) for q in built[key] for n in q.walk()): say.append(f"asset {i['asset']}: nothing in it to see")
    def put(i, r, R):
        """One thing of the layout into its room. If that fails, the room is as it was before."""
        marks = {q: [len(getattr(x, l)) for l in ("kept", "static", "cols", "lights")] for q, x in rooms.items()}
        try:
            top = Node(i["id"], None, i["M"].copy()); top.id, top.asset, top.root = i["id"], i["asset"], True; roots = [n.clone() for n in built[i["key"]]]
            if len(roots) == 1: q = roots[0]; q.M = i["M"] @ q.M; q.id, q.asset, q.root = i["id"], i["asset"], True; top = q
            else: [top.add(q) for q in roots]
            if i["open"]:
                try: sl.pose(top, i["open"])
                except Exception as e: R.report.append(f"{i['id']}: rest pose {i['open']!r} is not possible, it stays closed: {e!r}")
            sort_nodes([top], rooms, room=r)
        except Exception as e:
            traceback.print_exc(); R.report.append(f"{i['asset']} ({i['id']}) left out: {e!r}")
            for q, x in rooms.items():
                for l, n in zip(("kept", "static", "cols", "lights"), marks.get(q, (0, 0, 0, 0))): del getattr(x, l)[n:]
    def one(r):
        t = time.time(); items, rep, h = plan[r]; R = rooms.setdefault(r, Room(r)); R.report += rep; gone, told = {}, set()
        for i in items:
            if i["key"] not in built and i["key"] not in failed: get(i)
            if i["key"] not in told: told.add(i["key"]); R.report += notes[i["key"]]
            if i["key"] in failed: gone.setdefault((i["asset"], failed[i["key"]]), []).append(i["id"])
            if i["key"] in built: put(i, r, R)
        R.report += [f"asset {n} failed: {why} ({len(ids)} x: {', '.join(ids[:5])})" for (n, why), ids in gone.items()]
        if not parts_of(R) and not R.kept: sl.write_atomic(f"{SCENE}/{r}.report.json", json.dumps({"stats": {}, "problems": R.report + problems, "own": R.report + (["nothing in it, nothing written"] if items or r in sl.INDOOR else [])}, indent=1)); log(f"{r}: empty, nothing written"); return
        dark = False
        for _ in range(4):                                 # a part that breaks the light map or the files is looked for, taken out, and the room put together again
            what = "light map"
            try:
                raw = Raw(); box = aabb(R, H, raw) if r in sl.INDOOR else None; lay = bake = None
                for p in parts_of(R): p.uv = None
                for k in R.kept: k.index = -1
                if not dark: lay, bake = unwrap(R, size, box or whole(R), others, a.least)
                what = "files"; nodes = extract(R, raw); break
            except Exception as e:
                traceback.print_exc(); n = weed(R); R.report.append(f"the {what} failed at first: {e!r}. " + (f"{n} parts were taken out" if n else "No light map for this room, the probes light it" if what == "light map" else "No part of it could be blamed"))
                if n: continue
                if what != "light map": raise
                dark = True
        else: raise RuntimeError("it could not be put together after four tries")
        n = write_blend(R, f"{SCENE}/{r}.blend"); npz = f"{SCENE}/{r}.bake.npz"
        if bake: np.savez(npz + ".tmp.npz", **bake); os.replace(npz + ".tmp.npz", npz)
        tris = sum(p["idx"]["n"] // 3 for m in raw.meshes for p in m["prims"] if p["mat"] != "collider"); stats = {"triangles_stored": tris, "nodes": len(nodes), "meshes": len(raw.meshes), "objects": n, "lights": len(R.lights), "colliders": len(R.cols), "lightmap": lay.stats if lay else None}
        mats_used = sorted({p["mat"] for m in raw.meshes for p in m["prims"]} - {"collider"}); unknown = [m for m in mats_used if m not in sl.mats.defs()]
        if unknown:
            where = {}
            for p in [*R.static, *(p for k in R.kept for p in k.parts)]:
                for s in set(slots(p.mesh)) & set(unknown): where.setdefault(s, set()).add(f"{p.top or 'shell'}/{p.name}")
            R.report.append("unknown materials: " + "; ".join(f"{m} ({', '.join(sorted(w)[:4])})" for m, w in sorted(where.items())) + ("" if "default" not in unknown else "  ['default' = a mesh without material]"))
        doc = {"room": r, "hash": h, "aabb": aabb(R, H, raw), "lm": lay.size if lay else None, "bake": sl.bake_id(bake) if lay else None, "materials": mats_used, "kinds": kinds(mats_used), "lights": R.lights, "meshes": raw.meshes, "nodes": nodes, "stats": stats, "lib": lib, "failed": sorted({n for n, _ in gone}) + [f"shell: {x}"[:200] for x in problems if FAILED.search(x)]}
        sl.write_atomic(f"{SCENE}/{r}.bin", b"".join(raw.buf)); sl.write_atomic(f"{SCENE}/{r}.json", json.dumps(doc, separators=(",", ":"))); sl.write_atomic(f"{SCENE}/{r}.report.json", json.dumps({"stats": stats, "problems": R.report + problems, "own": R.report}, indent=1))
        try: note = carry.carry(r, bake, doc["bake"]) if bake else None
        except Exception as e: note = f"the old light could not be moved: {e!r}"; traceback.print_exc()
        if note:
            log(f"{r}: {note}")
            for g in sl.read_json(f"{sl.BUILD}/lm/{r}.json", {}).get("maps", {}):
                if os.path.exists(f"{sl.BUILD}/lm/raw/{r}_{g}_clean.npy"): borders.meet(r, g)
        log(f"{r}: {tris} triangles, {len(nodes)} nodes, {len(raw.meshes)} meshes, {len(R.lights)} lamps, atlas {stats['lightmap']}, {time.time() - t:.1f} s")
        for x in R.report[:12]: print("   ", x[:300])
        for k in R.kept: k.parts = []
        R.static = []
    for r in todo:
        try: one(r)
        except (Exception, SystemExit) as e: log(f"{r}: FAILED {e!r}"); traceback.print_exc(); lost[r] = f"{e!r}"[:300]

if __name__ == "__main__": main()
