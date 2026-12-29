"""Tests of the parts of the pipeline that are plain numpy, on small made-up rooms. Needs no Blender window and no scene, one or two seconds:

"C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -B blender/scene/test_logic.py
"""
import json, math, os, shutil, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(os.path.dirname(HERE)).replace("\\", "/")

def stub(name, **have):
    m = types.ModuleType(name); m.__dict__.update(have); m.__getattr__ = lambda a: (_ for _ in ()).throw(AttributeError(a)) if a.startswith("__") else type(a, (), {}); sys.modules[name] = m
for n in ("bpy", "mathutils", "mathutils.bvhtree"): stub(n)
stub("hl", ROOT=ROOT); stub("mats", defs=lambda: {})
import numpy as np
import scenelib as sl
import bake, borders, carry, clean, daylight

TMP = tempfile.mkdtemp(prefix="house_logic_").replace("\\", "/"); os.makedirs(f"{TMP}/lm/raw"); bad = []
for m in (sl, borders, carry, daylight, bake): m.BUILD = TMP
def check(name, ok, *more): print("ok  " if ok else "FAIL", name, *more); ok or bad.append(name)

def room(quads, S=256, density=40.0, inner=(), rest=None):
    """Atlas with one chart per quad (corner, edge u, edge v), next to each other."""
    P, N, uv, chart, rects, x = [], [], [], [], [], 4
    for i, (o, u, v) in enumerate(quads):
        o, u, v = [np.array(a, float) for a in (o, u, v)]; w, h = [int(np.ceil(np.linalg.norm(a) * density)) + 1 for a in (u, v)]; n = np.cross(u, v); n /= np.linalg.norm(n); rects.append((x, 4, w, h)); c = lambda a, b: ((x + 0.5 + a * (w - 1)) / S, (4.5 + b * (h - 1)) / S)
        for t in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))): P.append([o + u * a + v * b for a, b in t]); uv.append([c(a, b) for a, b in t]); N.append([n] * 3); chart.append(i)
        x += w + 4
    assert x <= S, x; z = {"P": np.array(P, np.float32), "N": np.array(N, np.float32), "uv": np.array(uv, np.float32), "chart": np.array(chart, np.int32), "rects": np.array(rects, np.int32), "inner": np.array([i in inner for i in range(len(quads))]), "size": np.int32(S)}
    if rest is not None: z["rest"] = rest
    return z

def store(name, z, value, layout, border=None):
    carry.keep(name, z, layout); A = clean.Atlas(z); pic = np.where(A.on[..., None], np.float32(value), 0) * np.ones(3, np.float32); np.save(f"{TMP}/lm/raw/{name}_sky_clean.npy", pic.astype(np.float16)); np.save(f"{TMP}/lm/raw/{name}_sky.npy", pic.astype(np.float16))
    sl.write_atomic(f"{TMP}/lm/{name}.json", json.dumps({"layout": layout, "size": int(z["size"]), "maps": {"sky": {"file": f"lm/{name}_sky.png", "key": "k", "spp": 32}}})); return A

def at(name, z, p, d):
    """Value of the written map at the texel closest to a place, on surfaces of direction class d."""
    _, q, e, i = carry.texels(z); m = e == d; k = np.argmin(((q[m] - np.array(p)) ** 2).sum(1)); return float(np.load(f"{TMP}/lm/raw/{name}_sky.npy").reshape(-1, 3)[i[m][k], 0])

def test_borders():
    L = borders.lines(); print("     borders:", {k: v for k, v in L.items() if k[0].startswith("f1")})
    check("open sides found", ("f1_kitchen", "f1_dining") in L and ("f1_dining", "f1_living") in L and L["f1_kitchen", "f1_dining"][:2] == (0, 5.8)); check("walls are no open sides", ("f1_study", "f1_foyer") not in L and ("f1_mudhall", "f1_powder") not in L)
    check("the cased opening joins floors only", L.get(("f1_foyer", "f1_dining"), L.get(("f1_dining", "f1_foyer"), (0,) * 5))[4] == 0.05)
    k = room([((4.8, 11.7, 0.0), (1, 0, 0), (0, 0, 1.5)), ((4.8, 9.0, 0.0), (1, 0, 0), (0, 1, 0))]); d = room([((5.8, 11.7, 0.0), (1, 0, 0), (0, 0, 1.5)), ((5.8, 9.0, 0.0), (1, 0, 0), (0, 1, 0))])          # a wall that looks to -y and a piece of floor
    store("f1_kitchen", k, 1.0, "a"); store("f1_dining", d, 1.2, "b"); borders.meet("f1_kitchen", "sky"); wall, floor = 3, 4
    for what, y, z, e in (("wall", 11.7, 0.8, wall), ("floor", 9.5, 0.0, floor)):
        a, b = at("f1_kitchen", k, (5.8, y, z), e), at("f1_dining", d, (5.8, y, z), e); check(f"{what}: both sides meet in the middle", abs(a - 1.1) < 0.01 and abs(b - 1.1) < 0.01, a, b); check(f"{what}: unchanged further away", abs(at("f1_kitchen", k, (5.3, y, z), e) - 1.0) < 0.002 and abs(at("f1_dining", d, (6.3, y, z), e) - 1.2) < 0.002)
    first = np.load(f"{TMP}/lm/raw/f1_dining_sky.npy"); borders.meet("f1_dining", "sky"); check("a second time changes nothing", np.array_equal(first, np.load(f"{TMP}/lm/raw/f1_dining_sky.npy"))); check("the state knows about the border", bool(sl.read_json(f"{TMP}/lm/f1_kitchen.json")["maps"]["sky"].get("border")))
    store("f1_dining", d, 3.0, "b"); borders.meet("f1_kitchen", "sky"); check("a step that is no noise stays", abs(at("f1_kitchen", k, (5.8, 11.7, 0.8), wall) - 1.0) < 0.002)

def test_carry():
    floor, wall, cup = ((0, 0, 0), (4, 0, 0), (0, 1, 0)), ((0, 1, 0), (1, 0, 0), (0, 0, 1)), ((3, 0.2, 0.5), (0.4, 0, 0), (0, 0.4, 0)); old = room([floor, wall], rest=sl.triangle_ids(room([cup])["P"])); new = room([floor, wall, cup], rest=np.zeros(0, np.int64)); p = np.array([[3.2, 0.4, 0.0], [0.5, 0.5, 0.0]]); no = np.zeros(2, bool)
    check("a surface that came into view is no change", not carry.changed(old, new)(p, no).any()); old.pop("rest"); check("a new surface changes the light near it only", carry.changed(old, new)(p, no).tolist() == [True, False], carry.changed(old, new)(p, no).tolist())
    behind = room([floor, wall, cup], inner=(2,), rest=np.zeros(0, np.int64)); check("things in a cupboard change only the light in there", carry.changed(old, behind)(p, no).tolist() == [False, False] and carry.changed(old, behind)(p, ~no).tolist() == [True, False])
    f = f"{TMP}/lm/raw/x_sky_noisy.npz"; A = clean.Atlas(old); s = bake.Samples(f, "key", "one"); s.view = "garden"; pic = np.where(A.on[..., None], np.float32(0.5), 0) * np.ones(3, np.float32); sh = np.ones((2, 9, 3), np.float32)
    s.add(pic, A.on, sh, 16); s.add(pic * 3, A.on, sh, 16); t = bake.Samples(f, "key", "one"); z = t.load(); check("samples come back from the disk", t.spp == 32 and t.view == "garden" and z["ca"][A.on].min() == 16 and abs(z["b"][A.on].mean() - 1.5) < 1e-3)
    check("another key starts anew", bake.Samples(f, "other", "one").spp == 0); share = carry.move([f], old, new, "one", "two"); t = bake.Samples(f, "key", "two"); z = t.load(); B = clean.Atlas(new); check("samples survive an assembly", 0.2 < share < 1 and t.stored and t.spp == 0 and t.view == "garden" and set(np.unique(z["ca"])) == {0, 12}, round(share, 2))
    t.add(np.where(B.on[..., None], np.float32(1.0), 0) * np.ones(3, np.float32), B.on, sh, 16); g = z["ca"][B.on]; v = t.load()["a"][B.on][:, 0]; check("old and new samples are weighted", set(np.unique(g)) == {16, 28} and abs(v[g == 28].mean() - (0.5 * 12 + 16) / 28) < 1e-3 and abs(v[g == 16].mean() - 1) < 1e-3)
    t.empty(); check("thrown away samples are gone", t.spp == 0 and t.load() is None)

def test_outside():
    now = [np.array([[10, 0, 0], [30, 0, 0]]), np.array([[4.0, 0.4, 0.8, 0.4], [50, 5, 10, 5]])]; daylight.outdoors = lambda sc: now; a = daylight.Outside(None); check("nothing has changed", a.moved(a.name, (0, 0, 0)) == 0); now = [now[0][:1], now[1][:1]]; b = daylight.Outside(None); near, far = b.moved(a.name, (20, 0, 0)), b.moved(a.name, (-60, 0, 0)); check("a tree that is gone counts more from near", b.name != a.name and near > daylight.CHANGED > far > 0, round(near, 3), round(far, 4)); check("an unknown state is measured again", b.moved("nobody", (0, 0, 0)) == math.inf)

def test_clean():
    z = room([((0, 0, 0), (2, 0, 0), (0, 2, 0)), ((3, 0, 0), (0.3, 0, 0), (0, 2, 0))]); A = clean.Atlas(z); r = np.random.default_rng(1); a, b = [np.where(A.on[..., None], 1 + r.normal(0, 0.1, (*A.on.shape, 1)), 0).astype(np.float32) * np.ones(3, np.float32) for _ in "ab"]; ok = A.on & (A.ids != 1)
    pic, rep, _ = clean.finish(a, b, 16, 16, ok, A, lambda x, g: x); big = pic[A.ids == 0][:, 0]; check("the filter takes the noise and keeps the mean", big.std() < 0.03 and abs(big.mean() - 1) < 0.01, round(float(big.std()), 4), rep["noise"]); check("a chart without light is dark, not black", rep["blind"] == 1 and 0.05 < pic[A.ids == 1].mean() < 0.15)

for t in (test_borders, test_carry, test_outside, test_clean):
    try: t()
    except Exception as e: import traceback; traceback.print_exc(); bad.append(t.__name__)
# calm: streaks on a frame go, sun and shadow stay; new and uncovered surfaces take the light around them
import calm
frame = room([((0, 0, 0), (3, 0, 0), (0, 0, 0.09)), ((0, 0, 0.4), (3, 0, 0), (0, 0, 1.6))], S=256, density=30.0); A = clean.Atlas(frame); rng = np.random.default_rng(1); pic = np.where(A.on[..., None], np.float32(1), 0) * np.ones(3, np.float32); t, p, d, at = carry.texels(frame); x = p[:, 0]; flat = pic.reshape(-1, 3); thin = p[:, 2] < 0.2
streak = 1 + 0.25 * np.sin(x * 40); flat[at[thin]] *= streak[thin][:, None].astype(np.float32); sun = (x > 1.0) & (x < 1.5) & ~thin & (p[:, 2] > 1.0) & (p[:, 2] < 1.5); flat[at[sun]] = 6; shade = (x > 2.2) & (x < 2.8) & ~thin & (p[:, 2] < 0.9); flat[at[shade]] = 0.35; lone = np.nonzero(~thin & (np.abs(x - 0.4) < 0.03) & (np.abs(p[:, 2] - 1.5) < 0.03))[0]; flat[at[lone]] = 3
before = flat[at[thin], 0].std(); got, rep = calm.finish(pic.copy(), A.on.copy(), frame, A, carry.texels, clean); g = got.reshape(-1, 3)[at, 0]; inner = sun & (x > 1.1) & (x < 1.4) & (p[:, 2] > 1.1) & (p[:, 2] < 1.4)
check("streaks on a frame go", g[thin].std() < before * 0.35, round(float(before), 3), "->", round(float(g[thin].std()), 3)); check("the frame keeps its light", abs(g[thin].mean() - 1) < 0.03, round(float(g[thin].mean()), 3)); check("sun on the wall stays", abs(g[inner].mean() - 6) < 0.2, round(float(g[inner].mean()), 2)); check("a shadow stays", g[shade].mean() < 0.5, round(float(g[shade].mean()), 2)); check("a lone spot goes", len(lone) and g[lone].max() < 2.0, len(lone), round(float(g[lone].max()), 2) if len(lone) else "")
floor0 = room([((0, 0, 0), (3, 0, 0), (0, 2, 0))]); floor1 = room([((0, 0, 0), (3, 0, 0), (0, 2, 0)), ((1, 0.5, 0.02), (1, 0, 0), (0, 1, 0))]); t0, p0, d0, at0 = carry.texels(floor0); old = np.zeros((256, 256, 3), np.float32); old.reshape(-1, 3)[at0] = np.where(((p0[:, 0] > 0.3) & (p0[:, 0] < 0.6))[:, None], 0.001, 1.0)          # a strip that lay under something
new = carry.plan(floor0, floor1)[0](old); t1, p1, d1, at1 = carry.texels(floor1); w = new.reshape(-1, 3)[at1, 0]; check("what was covered is no longer black", w.min() > 0.5, round(float(w.min()), 3)); check("a new rug has the light of the floor", abs(w[t1 >= 2].mean() - 1) < 0.1, round(float(w[t1 >= 2].mean()), 3))
shutil.rmtree(TMP, ignore_errors=True); print("all good" if not bad else f"FAILED: {bad}"); sys.exit(bool(bad))
