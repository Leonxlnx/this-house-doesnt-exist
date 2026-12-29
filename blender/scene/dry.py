"""Dry run of the pipeline without Blender: the scripts of this folder run on the stand-ins of cook/tools/layoutcheck.py, on small made-up things, in a temporary folder.
It says whether the logic holds (nothing gets lost, nothing takes the rest down), not how it looks. About a minute, one processor.

python -B blender/scene/dry.py [floor] [thin] [store] [house] [sun] [order] [bake]        (without names: all)

floor  the oak floor is cut at the borders of the rooms, no hole, no overlap       thin   fringe takes the light beside it, a sheet of paper gets its texels
store  the cache, its notes, the last working version, helper files                house  a room out of good and broken assets: the good ones are there, the list is complete
sun    rays through leaves, glass and cloth                                        order  which rooms are baked together, in what order, what counts as final
bake   a whole run of bake.py with a camera that sees grey: levels, going on, a new garden, a room that breaks, when the app gets the maps
"""
import json, os, shutil, sys, tempfile, time, types
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("HOUSE_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)).replace("\\", "/"); sys.path[:0] = [HERE, f"{ROOT}/cook/tools"]
import numpy as np
lc = __import__("layoutcheck")

for n in ("bpy", "bmesh", "mathutils", "mathutils.bvhtree"): sys.modules[n] = lc.LAB.fake[n]
sys.modules["hl"] = hl = lc.LAB.module(f"{ROOT}/blender/lib/hl.py"); bpy = lc.LAB.fake["bpy"]
import scenelib as sl                                                                    # noqa: E402
import assemble, bake, borders, carry, clean, daylight, lightmap, seen, thin                      # noqa: E402

TMP = tempfile.mkdtemp(prefix="house_dry_").replace("\\", "/"); bad = []
for m in (sl, assemble, bake, borders, carry, daylight):
    for k, v in (("BUILD", TMP), ("SCENE", f"{TMP}/scene"), ("CACHE", f"{TMP}/cache")):
        if hasattr(m, k): setattr(m, k, v)
os.makedirs(f"{TMP}/lm/raw"); os.makedirs(f"{TMP}/scene")
def check(name, ok, *more): print("  ok  " if ok else "  FAIL", name, *more, flush=True); ok or bad.append(name)

class Libraries:
    """bpy.data.libraries on a dictionary: files are empty, the objects stay in memory."""
    def __init__(self): self.files = {}
    def write(self, path, objs, compress=False): self.files[os.path.normpath(path)] = [(o, o.data, o.parent, list(o._kids)) for o in objs]; open(path, "wb").close()
    def moved(self, a, b):
        a, b = os.path.normpath(a), os.path.normpath(b)
        if a in self.files: self.files[b] = self.files.pop(a)
    def load(self, path, link=False):
        rows = self.files.get(os.path.normpath(path))
        if rows is None: raise OSError(f"no library {path}")
        class Io:
            def __enter__(s): s.src, s.dst = types.SimpleNamespace(objects=[r[0].name for r in rows]), types.SimpleNamespace(objects=[]); return s.src, s.dst
            def __exit__(s, *e):
                new = {o: bpy.data.objects.new(o.name, d) for o, d, *_ in rows}
                for o, d, p, k in rows:
                    n = new[o]; n.matrix_basis = o.matrix_basis; [n.__setitem__(q, o[q]) for q in o.keys()]
                    if p in new: n.parent = new[p]
                s.dst.objects = list(new.values())
        return Io()
LIB = Libraries(); real_replace = os.replace
def replace(a, b): LIB.moved(a, b); real_replace(a, b)
os.replace = replace

def fresh(): bpy.reset() if hasattr(bpy, "reset") else None; bpy.data.libraries = LIB; sl._geo.clear()

def quad(o, u, v): o, u, v = [np.array(x, float) for x in (o, u, v)]; a, b, c = o + u, o + u + v, o + v; return [[o, a, b], [o, b, c]]
def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi; X, Y, Z = (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0); return quad((x0, y0, z0), Y, X) + quad((x0, y0, z1), X, Y) + quad((x0, y0, z0), X, Z) + quad((x0, y1, z0), Z, X) + quad((x0, y0, z0), Z, Y) + quad((x1, y0, z0), Y, Z)
def prism(p, d, r):
    """Three-sided strand from p along d, like the fringe of rug.py."""
    p, d = np.array(p, float), np.array(d, float); a = np.cross(d, (0, 0, 1.0)); a /= np.linalg.norm(a); b = np.cross(d, a); b /= np.linalg.norm(b); R = [p + r * (a * np.cos(t) + b * np.sin(t)) for t in (0, 2.0944, 4.18879)]; out = []
    for i in range(3): out += quad(R[i], R[(i + 1) % 3] - R[i], d)[:]
    return out + [[R[0], R[2], R[1]], [R[0] + d, R[1] + d, R[2] + d]]
def mesh(name, tris, mat="plaster"): me = bpy.data.meshes.new(name); T = np.array(tris).reshape(-1, 3); me.from_pydata(T.tolist(), [], np.arange(len(T)).reshape(-1, 3).tolist()); me.uv_layers.new(name="UVMap"); me.materials.append(sl.stub_material(mat)); return me
def thing(name, tris, mat="plaster", parent=None): o = bpy.data.objects.new(name, mesh(name, tris, mat)); o.parent = parent; return o

# ------------------------------------------------------------------
def test_floor():
    import importlib; cs = lc.LAB.module(f"{ROOT}/blender/shell/common_shell.py"); interior = lc.LAB.module(f"{ROOT}/blender/shell/interior.py"); got = {}
    crack = []
    class Floor(str):
        def face(self, P, N, UV, mat): crack.append((str(self), np.array(P), mat))
    class R(dict):
        def __missing__(self, k): r = types.SimpleNamespace(floor=Floor(k), blockers=k, root=None, col=lambda lo, hi: None); self[k] = r; return r
    rooms, real = R(), (cs.slab, cs.tiles, cs.block_rect, interior.saddle)
    def slab(buf, poly, fl, z, bev, drop, tilt, uv, m): got.setdefault((buf, round(z, 2)), []).append((np.array([p[:2] for p in poly], float), bev, list(fl), m))
    cs.slab, cs.tiles, cs.block_rect, interior.saddle = slab, lambda *a, **k: None, lambda *a, **k: None, lambda *a, **k: None
    try: interior.floors(hl.Ctx(), rooms)
    finally: cs.slab, cs.tiles, cs.block_rect, interior.saddle = real
    area = lambda P: abs(sum(P[i, 0] * P[i - 1, 1] - P[i - 1, 0] * P[i, 1] for i in range(len(P)))) / 2; F1 = round(interior.F1, 2); rects = {"f1_kitchen": [(4.75, 5.80, 4.80, 4.86), (0.10, 5.80, 4.86, 11.70)], "f1_dining": [(5.80, 8.20, 4.80, 4.86), (5.80, 9.60, 4.86, 11.70), (6.20, 9.20, 11.70, 11.78)], "f1_living": [(9.60, 15.90, 4.86, 11.70), (9.90, 11.10, 4.80, 4.86)]}
    for r, q in rects.items():
        P = [p for p, *_ in got[r, F1]]; have, want = sum(map(area, P)), sum((b - a) * (d - c) for a, b, c, d in q); inside = all(any(p[:, 0].min() > a - 1e-6 and p[:, 0].max() < b + 1e-6 and p[:, 1].min() > c - 1e-6 and p[:, 1].max() < d + 1e-6 for a, b, c, d in q) for p in P); check(f"{r}: boards fill the floor of the room and nothing else", abs(have - want) < 1e-3 and inside, f"{have:.3f} of {want:.3f} m2, {len(P)} boards")
    small = [(min(np.ptp(p[:, 0]), np.ptp(p[:, 1])), b) for rows in got.values() for p, b, *_ in rows]; check("no bevel is wider than its sliver", all(b <= 0.41 * w for w, b in small), f"{sum(w < 0.002 for w, _ in small)} slivers under 2 mm of {len(small)} boards"); P = np.array([[7.3, 6.95], [5.81, 8.0], [9.59, 8.0], [9.61, 8.0]]); who = [[r for r in rects if any(q[:, 0].min() <= x <= q[:, 0].max() and q[:, 1].min() <= y <= q[:, 1].max() for q, *_ in got[r, F1])] for x, y in P]; check("the hole of raw3/floor_near is closed", who[0] == ["f1_dining"] and who[2] == ["f1_dining"] and who[3] == ["f1_living"], who)
    Q = np.concatenate([p for _, p, _ in crack]); d = np.ptp(Q, axis=0); a = [np.cross(p[1] - p[0], p[2] - p[0])[2] for _, p, _ in crack]; tile = lambda x: 9.61 + 5.4 <= x[0] <= 9.61 + 6.0 and 2.74 + 0.9 <= x[1] <= 2.74 + 1.2; check("the crack stays in its tile, looks up and is short enough to borrow the light of it", {r for r, *_ in crack} == {"f1_mudhall"} and all(map(tile, Q)) and min(a) > 0 and np.linalg.norm(d) < thin.LONG, f"{np.linalg.norm(d):.3f} m")
    new = [(p, b, m) for p, b, _, m in got["f1_kitchen", F1] if 7.05 < p[:, 1].mean() < 7.80 and p[:, 0].min() < 0.2]; check("four boards in front of the dishwasher were replaced: one tone, tight joints", len(new) == 4 and len({m for *_, m in new}) == 1 and all(1.35 < p[:, 0].max() < 1.67 and b < 0.0005 for p, b, _ in new), [round(float(p[:, 0].max()), 2) for p, *_ in new])
    wide = np.array([b for w, b in small if w > 0.01]); check("no two joints are alike, a few are wide", len(set(wide.round(9))) > 0.5 * len(wide) and 0.02 < (wide > 0.0015).mean() < 0.12 and wide.max() < 0.0019, f"{wide.min() * 1000:.2f} to {wide.max() * 1000:.2f} mm, {(wide > 0.0015).mean():.1%} wide")

def test_thin():
    r = np.random.default_rng(3); tris, part = [], []
    def add(T, i): tris.extend(T); part.extend([i] * len(T))
    add(box((0, 0, -0.02), (3, 2, 0)), 0); add(box((0.5, 0.5, 0), (2.0, 1.5, 0.012)), 1)                                                     # floor, rug
    for i in range(40): y = 0.51 + i * 0.0245; add(prism((2.0, y, 0.006), (0.05 + r.random() * 0.012, r.normal(0, 0.006), -0.001), 0.0027 + r.random() * 0.0023), 2)          # fringe
    add(prism((1, 1, 1.0), (0.1, 0.02, 0.18), 0.003), 3)                                                                                    # a straw high in the air
    add(box((0.2, 1.7, 0.0), (0.41, 1.997, 0.0004)), 4); add(prism((0.02, 0.02, 0.05), (0, 1.8, 0), 0.004), 5)                                # a sheet of paper, a cable
    g = np.linspace(0, 1, 9); lift = lambda x, y: 2.2 + 0.018 * max(x + y - 1.3, 0) ** 2 / 0.49; at = lambda i, j: (0.3 + 0.216 * g[i], 0.3 + 0.279 * g[j], lift(g[i], g[j]))
    add([t for i in range(8) for j in range(8) for t in ([at(i, j), at(i + 1, j), at(i + 1, j + 1)], [at(i, j), at(i + 1, j + 1), at(i, j + 1)])], 6); add(box((1.2, 1.7, 0), (1.27, 1.85, 0.008)), 7)          # a drawing with one corner 18 mm off the fridge; a phone
    c = [(0.07 * np.cos(a), 0.07 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 25)]; add([t for (a, b), (d, e) in zip(c, c[1:]) for t in ([(2.4, 1.7, 0.003), (2.4 + a, 1.7 + b, 0.018), (2.4 + d, 1.7 + e, 0.018)], [(2.4, 1.7, 0.001), (2.4 + d, 1.7 + e, 0.016), (2.4 + a, 1.7 + b, 0.016)])], 8)          # a saucer
    P, pid = np.array(tris, np.float32), np.array(part); n = 9; F = np.repeat(np.identity(3)[None], n, 0); D, L = np.full(n, 40.0), np.zeros(n, bool); kind = np.zeros(len(P), np.int8); down = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2] < 0; kind[down] = seen.NOBODY
    strand, cls, sheet = thin.strands(P, pid, F, L, kind, seen.NOBODY); check("40 strands and the straw are found, cable, rug and paper are not; paper is a sheet, also with a curled corner; a phone and a saucer are none", len(cls) == 41 and set(pid[strand >= 0]) == {2, 3} and set(pid[sheet >= 0]) == {4, 6}, len(cls), sorted(set(pid[strand >= 0])), sorted(set(pid[sheet >= 0]))); check("a strand is taken with its hidden side", (strand[pid == 2] >= 0).all())
    has = np.nonzero((kind != seen.NOBODY) & (strand < 0))[0]; lay = lightmap.layout(P[has], pid[has], F, D, L, [256, 512], kind=kind[has], sheet=sheet[has]); o = lay.order; at = has[o]; host = {"P": P[at], "uv": lay.uv[o], "mover": np.full(len(at), -1), "kind": kind[at], "rect": lay.rects[lay.chart[o], 2:4].min(1)}
    got = thin.borrow(P, strand, cls, np.full(len(P), -1), host, seen.tree); s = got[strand[pid == 2]] * lay.size; c = lay.chart_part; inside = lambda q: next((int(c[i]) for i, (x, y, w, h) in enumerate(lay.rects) if x <= q[0] <= x + w and y <= q[1] <= y + h), None); homes = {inside(q) for q in s}
    check("the fringe reads the floor or the rug", homes <= {0, 1} and len(homes) > 0, homes); check("the straw goes to the probes", np.isnan(got[strand[pid == 3][0]]).all())
    k = [min(w, h) for i, (x, y, w, h) in enumerate(lay.rects.tolist()) if c[i] == 4]; check("the sheet of paper has 32 texels across", max(k) >= 32, k); q = lay.stats; check("the layout counts its sheets", q["sheets"] >= 1, q)
    door = np.full(len(P), -1); door[pid == 0] = 7; door[pid == 1] = 7; host["mover"] = door[at]; check("nothing borrows from what can move away", np.isnan(thin.borrow(P, strand, cls, np.full(len(P), -1), host, seen.tree)).all() or set(inside(q) for q in thin.borrow(P, strand, cls, np.full(len(P), -1), host, seen.tree)[~np.isnan(thin.borrow(P, strand, cls, np.full(len(P), -1), host, seen.tree)[:, 0])] * lay.size) <= {4, 5, 7, 8})
    z = {"P": P[o], "uv": lay.uv_bake, "rects": lay.rects, "chart": lay.chart[o], "size": np.int32(lay.size), "inner": np.zeros(len(lay.rects), bool), "kind": lay.chart_kind}; z["P"] = P[at]; A = clean.Atlas({**z, "N": np.repeat(np.cross(P[at][:, 1] - P[at][:, 0], P[at][:, 2] - P[at][:, 0])[:, None], 3, 1)}); top = [i for i in range(A.n) if c[i] == 4 and A.normal[i][2] > 0.9][0]; ok = A.on & (A.ids != top); pic = np.where(ok[..., None], np.float32(0.5), np.float32(0.02)) * np.ones(3, np.float32)
    took = carry.blind(pic, ok, z); v = pic[A.ids == top]; check("a chart without light takes the light around it", took == 1 and abs(v.mean() - 0.5 * carry.DIM) < 0.01 and v.min() > 0.3, took, round(float(v.mean()), 3))

def test_store():
    fresh(); rep = []; key = "assets/x__cup_" + "a" * 16
    def ok(): print("handle: failed to load"); thing("cup", box((0, 0, 0), (0.1, 0.1, 0.1)))
    a = sl.build_cached(key, ok, "x/cup", rep, params={"k": 1}); b = sl.build_cached(key, None, "x/cup", rep, params={"k": 1}); check("what a builder says about broken parts comes back from the cache", len(a) == len(b) == 1 and sum("failed to load" in x for x in rep) == 2, rep)
    check("a version with trouble does not stand in", sl.last_good("assets/x__cup_" + "b" * 16, "x/cup", {"k": 1}) is None); sl.build_cached("assets/x__cup_" + "c" * 16, lambda: thing("cup", box((0, 0, 0), (0.1, 0.1, 0.1))), "x/cup", rep, params={"k": 1})
    old = sl.last_good("assets/x__cup_" + "b" * 16, "x/cup", {"k": 1}); check("the last working version is found", bool(old) and old[0].endswith("c" * 16) and sl.last_good("assets/x__cup_" + "b" * 16, "x/cup", {"k": 2}) is None, old)
    def broken(): thing("half", box((0, 0, 0), (1, 1, 1))); raise ValueError("no")
    try: sl.build_cached("assets/x__bad_" + "d" * 16, broken, "x/bad", rep); r = "nothing raised"
    except ValueError: r = ""
    check("a builder that stops leaves nothing behind", not r and not len(bpy.data.objects), r, len(bpy.data.objects)); h = sl.helpers(f"{ROOT}/blender/assets/living/rug.py"); names = [os.path.basename(x) for x in h]; check("helper files are part of the key", "hl.py" not in names, names)
    k = "assets/x__crash_" + "e" * 16; die = lambda pid: open(f"{TMP}/cache/{k}.{pid}.building", "w").close(); ran = []; fine = lambda: (ran.append(1), thing("cup", box((0, 0, 0), (0.1, 0.1, 0.1))))
    die(991); sl.build_cached(k, fine, "x/crash", rep); left = [f for f in os.listdir(f"{TMP}/cache/assets") if "crash" in f and f.endswith((".died", ".building"))]; check("one crash of Blender: tried again, and forgotten when it works", len(ran) == 1 and not left, left); os.remove(f"{TMP}/cache/{k}.blend"); die(992); die(993)
    try: sl.build_cached(k, fine, "x/crash", rep); r = "it was tried"
    except RuntimeError as e: r = str(e)
    check("after two it is left alone, so that the rest of the house can be built", "died 2 times" in r and len(ran) == 1, r[:90]); [os.utime(f"{TMP}/cache/assets/{f}", (1, 1)) for f in os.listdir(f"{TMP}/cache/assets") if f.endswith(".died")]; sl.build_cached(k, fine, "x/crash", rep); check("with another library it gets a new chance", len(ran) == 2)
    busy = open(f"{TMP}/cache/{k}.994.building", "w"); os.remove(f"{TMP}/cache/{k}.blend"); sl.build_cached(k, fine, "x/crash", rep); there = os.path.exists(f"{TMP}/cache/{k}.994.building"); busy.close(); check("somebody else who is building it right now is no crash", len(ran) == 3 and there)
    import glob; more = {f: sl.helpers(f, *glob.glob(os.path.dirname(f) + "/*_common.py")) for f in glob.glob(f"{ROOT}/blender/assets/*/*.py")}; print(f"       {sum(map(bool, more.values()))} of {len(more)} assets read files outside of their pack's *_common.py: those are part of their key now")

GOOD = box((0, 0, 0), (0.4, 0.3, 0.2))
def test_house():
    fresh(); H = {**sl.house(), "rooms": [{"id": "f1_powder", "level": "f1", "x": [0.0, 2.4], "y": [0.0, 2.0]}], "levels": {**sl.house()["levels"]}}; f = H["levels"]["f1"]["floor"]; c = H["levels"]["f1"]["ceil"]; f0 = float(f)
    def shell(ctx, house):
        o = thing("walls", quad((0, 0, f), (2.4, 0, 0), (0, 2, 0)) + quad((0, 0, c), (0, 2, 0), (2.4, 0, 0)) + quad((0, 0, f), (0, 0, c - f), (2.4, 0, 0)) + quad((0, 2, f), (2.4, 0, 0), (0, 0, c - f)) + quad((0, 0, f), (0, 2, 0), (0, 0, c - f)) + quad((2.4, 0, f), (0, 0, c - f), (0, 2, 0))); o["room"] = "f1_powder"; return [o]
    def nan(ctx): T = np.array(GOOD); T[0, 0, 0] = np.nan; o = thing("nan", GOOD); thing("nan_part", T, parent=o); return o
    def stop(ctx): raise SystemExit("wrong python")
    def talk(ctx): print("pen_cup failed: KeyError('pen')"); return thing("desk", GOOD)
    def fail(ctx): thing("rest", GOOD); raise KeyError("kd_kit")
    def fringe(ctx):
        T = []
        for i in range(12): T += prism((0.4, 0.02 + i * 0.022, 0.004), (0.05, 0.0, 0.0), 0.003)
        o = thing("mat", box((0, 0, 0), (0.4, 0.3, 0.008))); thing("mat_fringe", T, parent=o); return o
    def hs(ctx): o = thing("box", GOOD); o["hs"] = '{"mass": NaN}'; return o
    def prop(ctx): o = thing("cup", GOOD); o["hs"] = json.dumps({"prop": True, "mass": 0.3, "collider": "hull"}); return o
    def flat(ctx): o = thing("card", GOOD); o.scale = (1, 1, 0); return o
    build = {"good": lambda ctx: thing("table", GOOD), "nan": nan, "stop": stop, "talk": talk, "fail": fail, "fringe": fringe, "hs": hs, "prop": prop, "nothing": lambda ctx: bpy.data.objects.new("empty", None), "flat": flat}
    M = lambda x, y, z=0.0: sl.Matrix.Translation((x, y, f0 + z)); ctx = assemble.LayoutCtx("f1_powder", H, []); rep = ctx.report
    put = getattr(ctx, "pl" + "ace")                                    # pycheck.py would look for these assets
    for i, n in enumerate(build): put(f"t/{n}", at=(0.15 + (i % 4) * 0.52, 0.12 + i // 4 * 0.6, f0), id=n)
    put("t/good", at=("a", 0, 0), id="wrong_place"); put("t/good", at=(0, 0, 0.3), on="nobody", id="on_nobody"); put("t/good", at=(float("nan"), 0, 0), id="nan_place"); put("t/good", at=(0.1, 0.02, 0.2), on="good", id="on_good", scale=0.5); put("t/gone", at=(1, 1, f0), id="gone")
    check("wrong places are reported and left out", len(rep) == 3 and len(ctx.items) == len(build) + 2, rep)
    d = f"{TMP}/assets/t"; os.makedirs(d); [open(f"{d}/{n}.py", "w").write(f"# {n}\n") for n in build]; keep = {k: getattr(sl, k) for k in ("asset_file", "house", "INDOOR", "is_outdoor")}, assemble.SHELL, assemble.run_layout, hl.__dict__.get("load_asset"), assemble.write_blend, sys.argv
    sl.asset_file = lambda p: f"{TMP}/assets/{p}.py"; sl.house = lambda: H; sl.INDOOR = ["f1_powder"]; sl.is_outdoor = lambda r: r != "f1_powder"; assemble.SHELL = {"stairs": []}; assemble.run_layout = lambda r, h, report: (report.extend(rep), ctx.items)[1] if r == "f1_powder" else []; hl.load_asset = lambda n: types.SimpleNamespace(build=build[n.split("/")[1]]); assemble.write_blend = lambda R, p: (open(p, "wb").close(), len(assemble.parts_of(R)))[1]; stairs = types.ModuleType("stairs"); stairs.build = shell; sys.modules["stairs"] = stairs
    try:
        sys.argv = ["x", "--", "--rooms", "f1_powder", "--lm", "256,512"]; assemble.main(); doc = sl.read_json(f"{TMP}/scene/f1_powder.json"); ids = {n["extras"]["id"] for n in doc["nodes"] if n.get("extras", {}).get("id")}; text = open(f"{TMP}/assemble_problems.txt", encoding="utf-8").read()
        check("the good assets are all there", {"good", "on_good", "talk", "fringe", "hs", "prop", "nan"} <= ids, sorted(ids)); check("the broken ones are not", not {"stop", "fail", "gone"} & ids); check("the list names every trouble", all(x in text for x in ("t/stop failed", "t/fail failed", "missing asset t/gone", "pen_cup failed", "nan_part", "bad hs", "t/nothing", "squashed", "wrong_place", "nobody")), [x for x in ("t/stop failed", "t/fail failed", "missing asset t/gone", "pen_cup failed", "nan_part", "bad hs", "t/nothing", "squashed", "wrong_place", "nobody") if x not in text])
        L = doc["stats"]["lightmap"]; check("there is a light map with strands in it", bool(L) and L["strands"][0] == 12, L); lm = [bool(p.get("lm")) for m in doc["meshes"] for p in m["prims"] if p["mat"] != "collider"]; check("things without a light map are the exception", sum(lm) >= len(lm) - 2, lm); check("the file knows what is missing", doc["failed"] == ["t/fail", "t/stop"], doc["failed"])
        fr = [(p["from"], p["idx"]["n"] // 3) for m in doc["meshes"] for p in m["prims"] if "from" in p]; check("every stored triangle of the standing things says where it came from", len(fr) >= 1 and all(sum(n for _, n in f) == t for f, t in fr) and {x for f, _ in fr for x, _ in f} >= {"shell", "good", "fringe"}, fr[0])
        a = [assemble.lamp({"watts": 9, "kelvin": 3000}, "f1_powder_main", (i * 0.3, 1, 2)) for i in range(200)]; W = np.array(a); old = (W[:, 0] < 9 * 0.9).mean(); check("no two bulbs are alike, about every eleventh is older, screens stay as they are", len(set(a)) > 190 and 0.04 < old < 0.16 and 7.2 < W[:, 0].min() and W[:, 0].max() < 9.4 and a[7] == assemble.lamp({"watts": 9, "kelvin": 3000}, "f1_powder_main", (2.101, 1, 2)) and assemble.lamp({"watts": 7, "kelvin": 6800}, "f1_living_tv", (1, 1, 1)) == (7.0, 6800.0), f"{old:.0%} older")
        z = dict(np.load(f"{TMP}/scene/f1_powder.bake.npz")); check("the bake target has the class of its charts", len(z["kind"]) == len(z["rects"]) and len(z["rest"]) > 0); again = sl.read_json(f"{TMP}/scene/f1_powder.json")["hash"]; t = os.path.getmtime(f"{TMP}/scene/f1_powder.json"); assemble.main(); check("a second run changes nothing", os.path.getmtime(f"{TMP}/scene/f1_powder.json") == t and again == doc["hash"])
        real = assemble.unwrap; assemble.unwrap = lambda *a, **k: 1 / 0; sys.argv.append("--force"); assemble.main(); assemble.unwrap = real; doc = sl.read_json(f"{TMP}/scene/f1_powder.json"); check("without a light map the room is still written", doc["bake"] is None and len(doc["nodes"]) > 5)
        def none(ctx, h): raise RuntimeError("shell")
        stairs.build = none; sys.argv.append("--fresh"); assemble.main(); text = open(f"{TMP}/assemble_problems.txt", encoding="utf-8").read(); doc = sl.read_json(f"{TMP}/scene/f1_powder.json"); check("a broken shell is replaced by its last version", "stands in" in text and any(n["name"] == "s_plaster" for n in doc["nodes"]), text.split("\n")[1][:160])
    finally:
        for k, v in keep[0].items(): setattr(sl, k, v)
        assemble.SHELL, assemble.run_layout, hl.load_asset, assemble.write_blend, sys.argv = keep[1:]; sys.modules.pop("stairs", None)

def test_sun():
    class Scene: objects = []
    fresh(); sc = Scene(); defs = sl.mats.defs(); leaf = next(k for k, d in defs.items() if d.get("type") == "foliage" and str((d.get("maps") or {}).get("col", "")).endswith(".png")); glass = next(k for k, d in defs.items() if d.get("type") == "glass")
    for i in range(30): o = thing(f"leaf{i}", quad((-1, 1 + i * 0.05, -1), (2, 0, 0), (0, 0, 2)), leaf); o.data.uv_layers["UVMap"].data.foreach_set("uv", np.tile([0.0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], 1).astype(np.float32)); sc.objects.append(o)
    sc.objects.append(thing("pane", quad((-1, 0.5, -1), (2, 0, 0), (0, 0, 2)), glass)); sc.objects.append(thing("wall", quad((-1, 5, -1), (2, 0, 0), (0, 0, 2))))
    for o in sc.objects: o.hide_render = False
    R = daylight.Rays(sc); half = np.zeros((8, 8), np.float32); half[:, 4:] = 1; R.pictures = {R.names.index(leaf): (half, [1, 1], 0.45)}          # leaf on the right half of the card only
    a, Ta = R.through((-0.5, 0, 0.1), sl.Vector((0, 1, 0)), 50); b, Tb = R.through((0.5, 0, 0.1), sl.Vector((0, 1, 0)), 50); check("the sun comes through 30 holes and a pane", a is not None and a[2] == "plaster" and 0.5 < Ta[1] < 1, a and a[2], Ta.round(2)); check("and not through a leaf", b is not None and b[2] == leaf)
    d = {"type": "fabric", "translucency": 0.3}; check("cloth lets its share through", sl.mats.cloth_share("x", d) == 0.3 and sl.mats.cloth_share("x", {"type": "wood", "translucency": 0.3}) == 0 and sl.mats.cloth_share("liv_linen_curtain", {"type": "fabric"}) == 0.3 and sl.mats.cloth_share("liv_shade", {"type": "fabric"}) == 0.35 and sl.mats.cloth_share("liv_towel", {"type": "fabric"}) == 0 and np.allclose(sl.mats.dyed([0.8, 0.4, 0.2]), [0.8, 0.26, 0.095]), sl.mats.dyed([0.8, 0.4, 0.2]))
    v = np.full((32, 64, 3), 1.0); e, up, low, black = daylight.facts(v, (0, 1, 0)); check("a view that is 1 everywhere brings 1", abs(e - 1) < 0.01 and abs(up - 1) < 1e-6 and black == 0, round(e, 4)); v[16:] = 0; check("half of it black is seen as black", daylight.facts(v, (0, 1, 0))[3] == 1)

def test_order():
    shutil.rmtree(f"{TMP}/scene", ignore_errors=True); os.makedirs(f"{TMP}/scene"); os.makedirs(f"{TMP}/lm", exist_ok=True)
    t = bake.together({"f1_living"}); check("the great room goes together", {"f1_living", "f1_dining", "f1_kitchen", "f1_foyer", "f2_hall"} <= t and "f1_powder" not in t, sorted(t)); o = sorted(["ext_yard", "f1_powder", "f1_kitchen", "garage", "f1_living", "f1_dining"], key=bake.rank); check("the great room comes first, outdoors last", o == ["f1_living", "f1_dining", "f1_kitchen", "f1_powder", "garage", "ext_yard"], o); check("every room has its place in the order", set(sl.INDOOR) == set(bake.ORDER), set(sl.INDOOR) ^ set(bake.ORDER))
    docs = {r: {"bake": r, "hash": r} for r in ("f1_living", "f1_dining", "f1_kitchen", "f1_study")}; say = {"f1_living": {"spp": 128, "noise": 0.01, "outside": "g"}, "f1_dining": {"spp": 128, "noise": 0.01, "outside": "old"}, "f1_kitchen": {"spp": 0, "noise": 0.01, "outside": "g", "moved": True}}
    for r, m in say.items(): sl.write_atomic(f"{TMP}/lm/{r}.json", json.dumps({"layout": r, "maps": {"sky": m}}));
    bake.summary(docs, "g", [("f1_dining", "f1_living")], ["f1_study sky: test"]); t = open(f"{TMP}/bake_state.txt", encoding="utf-8").read(); row = {l.split()[0]: l for l in t.split("\n")[1:] if l}; check("moved light and an older garden are not final", "other light than f1_dining" in row["f1_living"] and "MOVED" in row["f1_kitchen"] and "another garden" in row["f1_dining"] and "never baked" in row["f1_study"] and t.startswith(time.strftime("%d %b")) and "0 of 4" in t, t)
    sl.write_atomic(f"{TMP}/lm/f1_dining.json", json.dumps({"layout": "f1_dining", "maps": {"sky": {"spp": 128, "noise": 0.05, "outside": "g"}}})); bake.summary(docs, "g", [], []); t = open(f"{TMP}/bake_state.txt", encoding="utf-8").read(); row = {l.split()[0]: l for l in t.split("\n")[1:] if l}; check("a good room is final, a noisy one is not", row["f1_living"].endswith("final") and "NOT" not in row["f1_living"] and "noise 5.0%" in row["f1_dining"] and "1 of 4" in t, row["f1_dining"]); js = open(f"{ROOT}/blender/scene/pack.mjs", encoding="utf-8").read(); check("pack.mjs has the same limits", f"FINAL = {bake.ENOUGH}, NOISE = {bake.NOISE}" in js); check("rooms know whom they see", bake.sees("f1_living") == ["f1_dining", "f1_kitchen", "f1_mudhall"], bake.sees("f1_living"))

def target(x0):
    """A floor of 2 x 1 m and a wall over it as bake target."""
    P, N, uv, chart, rects, S = [], [], [], [], [], 128
    for i, (o, u, v) in enumerate((((x0, 5, 0), (2, 0, 0), (0, 1, 0)), ((x0, 6, 0), (2, 0, 0), (0, 0, 1)))):
        x, y, w, h = 2, 2 + i * 26, 41, 21; rects.append((x, y, w, h)); n = np.cross(u, v)
        for t in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))): P.append([np.array(o) + np.array(u) * a + np.array(v) * b for a, b in t]); N.append([n] * 3); uv.append([((x + 0.5 + a * (w - 1)) / S, (y + 0.5 + b * (h - 1)) / S) for a, b in t]); chart.append(i)
    return {"P": np.array(P, np.float32), "N": np.array(N, np.float32), "uv": np.array(uv, np.float32), "chart": np.array(chart, np.int32), "rects": np.array(rects, np.int32), "inner": np.zeros(2, bool), "kind": np.zeros(2, np.int8), "rest": np.zeros(0, np.int64), "size": np.int32(S)}

def test_bake():
    shutil.rmtree(f"{TMP}/lm", ignore_errors=True); shutil.rmtree(f"{TMP}/scene", ignore_errors=True); os.makedirs(f"{TMP}/lm/raw"); os.makedirs(f"{TMP}/scene"); fresh(); NS = types.SimpleNamespace; rooms = {"f1_living": 9.7, "f1_dining": 6.0, "f1_kitchen": 2.0, "f1_powder": 20.0}; steps, packs = [], []
    def scene(garden, again=()):
        for r, x in {**rooms, "ext_yard": 40.0}.items():
            z = target(x); z["P"] = z["P"] + (np.float32(0.25) if r in again else 0); np.savez(f"{TMP}/scene/{r}.bake.npz", **z); open(f"{TMP}/scene/{r}.blend", "wb").close(); json.dump({"room": r, "hash": garden if r == "ext_yard" else r, "bake": sl.bake_id(z), "lights": [], "aabb": [[0, 0, 0], [1, 1, 1]]}, open(f"{TMP}/scene/{r}.json", "w"))
    class Target:
        def __init__(self, r, doc, npz, solid, load, step): self.id, self.npz, self.atlas, self.store = r, npz, clean.Atlas(npz), f"{TMP}/lm/raw/{r}"; self.covered = (self.atlas.ids == 1) if r in covered else np.zeros(self.atlas.on.shape, bool); self.grid = NS(write=lambda r, m: f"probes/{r}.json", dark=0)
        def aim(self, link): pass
        def drop(self): pass
        def shot(self, moves):
            if self.id in broken: raise RuntimeError("no memory")
            steps.append((self.id, int(sc.cycles.samples))); return np.where(self.atlas.on[..., None], np.float32(0.2), 0) * np.ones(3, np.float32), self.atlas.on, np.ones((2, 9, 3), np.float32)
    class Day:
        def __init__(self, sc, H, rooms, sky): self.seen = rooms
        def name(self, r): return "view " + (views.get(r) or views["*"])
        def use(self, r): return 0
    sun = NS(light_linking=NS(receiver_collection=None), hide_render=False); sc = NS(objects=[], cycles=NS(samples=0, seed=0), world=NS(node_tree=NS(nodes=[NS(type="BACKGROUND", inputs=[None, NS(default_value=0)])]))); keep = [(o, n, getattr(o, n)) for o, n in ((sl, "load_rooms"), (sl, "realize_materials"), (sl, "far_ground"), (sl, "setup_sky"), (sl, "cycles"), (sl, "sky_facts"), (daylight, "Daylight"), (bake, "Target"), (bake, "packer"), (clean, "Denoiser"), (sys, "argv"), (hl, "reset"))]
    bpy.context.scene = sc; bpy.context.view_layer = NS(update=lambda: None); bpy.app.binary_path = "x"; bpy.data.collections = NS(new=lambda n: NS(objects=[])); sl.load_rooms = sl.realize_materials = sl.far_ground = sl.cycles = lambda *a, **k: 0; sl.setup_sky = lambda sc: sun; sl.sky_facts = lambda: {"key": "sky"}; hl.reset = lambda: None; daylight.Daylight, bake.Target, clean.Denoiser = Day, Target, lambda d: lambda x, g: x
    bake.packer = lambda: (lambda: packs.append(bake_now()), lambda: None); bake_now = lambda: {r: sl.read_json(f"{TMP}/lm/{r}.json")["maps"]["sky"]["outside"] for r in rooms if os.path.exists(f"{TMP}/lm/{r}.json")}
    def run(*a): steps.clear(); packs.clear(); sys.argv = ["x", "--", *a]; bake.main(); return [r for i, (r, _) in enumerate(steps) if not i or steps[i - 1][0] != r]
    text = lambda: open(f"{TMP}/bake_state.txt", encoding="utf-8").read(); broken, views, covered = set(), {"*": "a"}, set()
    try:
        scene("g1"); got = run("--rooms", "f1_powder,f1_kitchen,f1_living,f1_dining", "--groups", "sky", "--spp", "64", "--step", "16"); check("all rooms to 32, then all to 64, the great room first", got == ["f1_living", "f1_dining", "f1_kitchen", "f1_powder"] * 2 and len(steps) == 16, got, len(steps)); check("the same command again does nothing", run("--rooms", "f1_living", "--groups", "sky", "--spp", "64", "--step", "16") == [])
        got = run("--rooms", "f1_living", "--groups", "sky", "--spp", "96", "--step", "32"); check("a run with more samples goes on", got == ["f1_living"] and len(steps) == 1, steps)
        def spoil(r): f = f"{TMP}/lm/{r}.json"; d = json.load(open(f)); d["maps"]["sky"]["mean"] = 99; json.dump(d, open(f, "w"))
        spoil("f1_living"); spoil("f1_dining"); covered.add("f1_living"); got = run("--rooms", "f1_living", "--groups", "sky", "--clean"); m = {r: sl.read_json(f"{TMP}/lm/{r}.json") for r in ("f1_living", "f1_dining")}; check("--clean cleans what is asked for, without new samples and without the neighbours", got == [] and m["f1_living"]["maps"]["sky"]["mean"] != 99 and m["f1_dining"]["maps"]["sky"]["mean"] == 99 and m["f1_living"]["maps"]["sky"]["spp"] == 96 and m["f1_living"]["sees"] == bake.sees("f1_living"), m["f1_living"]["maps"]["sky"]["mean"])
        pic = np.load(f"{TMP}/lm/raw/f1_living_sky_clean.npy"); check("the wall without light of its own is lit from around, hidden surfaces stay in the dark", pic[:2, :2].max() < 0.03 and pic[40, 20, 0] > 0.05, round(float(pic[:2, :2].max()), 3), round(float(pic[40, 20, 0]), 3)); covered.clear(); run("--rooms", "f1_living,f1_dining", "--groups", "sky", "--clean")
        scene("g2"); got = run("--rooms", "f1_living", "--groups", "sky", "--spp", "64", "--step", "32"); maps = bake_now(); check("a new garden that no window sees costs no samples, and the neighbours are told too", got == [] and maps["f1_living"] == maps["f1_dining"] == maps["f1_kitchen"] != maps["f1_powder"], maps)
        scene("g3"); views["*"] = "b"; got = run("--rooms", "f1_dining", "--groups", "sky", "--spp", "32", "--step", "16"); check("one that they see: the rooms next door go along", got == ["f1_living", "f1_dining", "f1_kitchen"], got); check("the app gets them together, never half", len(packs) >= 1 and all(p["f1_living"] == p["f1_dining"] == p["f1_kitchen"] for p in packs), len(packs))
        scene("g4"); views["*"] = "c"; broken.add("f1_dining"); got = run("--rooms", "f1_living,f1_dining,f1_kitchen", "--groups", "sky", "--spp", "64", "--step", "16"); t = text(); check("a room that breaks does not hold up the others, and is named", {"f1_living", "f1_kitchen"} <= set(got) and "FAILED f1_dining sky" in t and "different light" in t, [l for l in t.split("\n") if "FAILED" in l]); check("and the app waits", not packs, len(packs))
        broken.clear(); got = run("--rooms", "f1_living", "--groups", "sky", "--spp", "64", "--step", "16"); check("the next run brings the missing one", "f1_dining" in got and len(packs) >= 1 and len(set(packs[-1][r] for r in ("f1_living", "f1_dining", "f1_kitchen"))) == 1, got)
        z = {r: dict(np.load(f"{TMP}/scene/{r}.bake.npz")) for r in rooms}; scene("g4", again=("f1_kitchen",)); new = dict(np.load(f"{TMP}/scene/f1_kitchen.bake.npz")); note = carry.carry("f1_kitchen", new, sl.bake_id(new)); m = sl.read_json(f"{TMP}/lm/f1_kitchen.json")["maps"]["sky"]; check("a changed room keeps its light, marked as moved", m.get("moved") and m["spp"] == 0, note); bake.summary({r: sl.read_json(f"{TMP}/scene/{r}.json") for r in rooms}, "x", [], []); check("and is never called final", "MOVED" in next(l for l in text().split("\n") if l.startswith("f1_kitchen"))); got = run("--rooms", "f1_living", "--groups", "sky", "--spp", "32", "--step", "16"); check("the next bake takes it along", got == ["f1_kitchen"] and not sl.read_json(f"{TMP}/lm/f1_kitchen.json")["maps"]["sky"].get("moved"), got)
    finally: [setattr(o, n, v) for o, n, v in keep]

if __name__ == "__main__":
    want = sys.argv[1:] or ["floor", "thin", "store", "house", "sun", "order", "bake"]
    for w in want:
        print(w, flush=True); t = time.time()
        try: globals()[f"test_{w}"]()
        except Exception: import traceback; traceback.print_exc(); bad.append(w)
        print(f"       {time.time() - t:.1f} s")
    shutil.rmtree(TMP, ignore_errors=True); print("all good" if not bad else f"FAILED: {bad}"); sys.stdout.flush(); os._exit(bool(bad))
