"""Cloth shapes of small_home. They are simulated once by cook/lanes/D/tools_small_home/cloth.mjs (node, about a minute each) and kept in _data/<name>.json.
cardigan_0/1 (thrown), cardigan_over (over an edge 4 cm wide along x, its top at z = 0), tee_0/1, throw_0/1 (wool throw 1.27 x 1.52 m), washing (five pieces in a basket, tag = piece), bag_tote, bag_shopper, tissue_ball."""
import base64, json
from small_home_common import *

def shape(name):
    d = json.load(open(os.path.join(DATA, f"{name}.json"))); f = lambda k, t: np.frombuffer(base64.b64decode(d[k]), t); return {"co": f("co", np.float32).reshape(-1, 3).astype(float), "lv": f("lv", np.int32), "lt": f("lt", np.int32), "uv": f("uv", np.float32).reshape(-1, 2), "tag": f("tag", np.int32), "rim": d["rim"]}

def cloth(d, name, mats, tris=2500, thick=0.003, side=-1, angle=110, squash=1.0):
    """tris = triangles of one side before it gets its thickness. squash: the solver keeps layers about 1 cm apart, real cloth lies closer."""
    if squash != 1: d = {**d, "co": d["co"] * [1, 1, squash]}
    if name == "cardigan" and len(d["lt"]) == CARDI[0]: return knitwear(d, mats, max(tris, 5200), thick)
    n = int((d["lt"] - 2).sum()); return from_sim(d, name, mats, min(1.0, tris / n), thick, side, angle)

def mirrored(d):
    """The same shape, left and right exchanged: two of them in one view are not the same picture twice. Every face runs the other way round, its first corner stays the first."""
    lv, uv, end = d["lv"].copy(), d["uv"].copy(), np.cumsum(d["lt"])
    for n in np.unique(d["lt"]):                                    # all faces with n corners at once
        at = (end - d["lt"])[d["lt"] == n][:, None] + np.arange(n); to = at[:, [0, *range(n - 1, 0, -1)]]; lv[at] = d["lv"][to]; uv[at] = d["uv"][to]
    return {**d, "co": d["co"] * [-1, 1, 1], "lv": lv, "uv": uv, "mirror": True}

def slid(d, slip=0.0, skew=0.0):
    """cardigan_over, pulled over its edge: slip metres to the back (+Y), skew = metres more per metre to the right. Nobody hangs a cardigan up in the middle and square: one hem lower than the other, one corner lower than its neighbour.
    The cloth runs on the way it lay on: straight sides 26 mm from the middle, above z = -0.012 half an ellipse 18.5 mm high (measured in _data/cardigan_over.json). Every point keeps its distance from that line."""
    a, b, z0 = 0.026, 0.0185, -0.012; t = np.linspace(0, math.pi, 721); way = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a * np.cos(t)), np.diff(b * np.sin(t))))]); half = way[-1] / 2; q = d["co"].copy(); x, y, z = q.T; up = z > z0
    ell = lambda g: np.stack([a * np.cos(g), b * np.sin(g)], 1); h = np.where(up, z - z0, 0); ang = np.arctan2(h / b, y / a); s = np.where(up, half - np.interp(ang, t, way), np.where(y < 0, -1, 1) * (half + z0 - z)); far = np.hypot(y, h) - np.linalg.norm(ell(ang), axis=1)
    s0, s = s, s + (slip + skew * x) * np.minimum(np.hypot(y / a, h / b), 1) ** 2          # what hangs beside the edge and passes under it (sleeves) moves less and less towards the middle, else it is torn in two there
    top = np.abs(s) < half; g = np.interp(half - s, way, t); e = ell(g); p = e + e / np.linalg.norm(e, axis=1, keepdims=True) * far[:, None]; on = up | top
    q[:, 1] = np.where(on, p[:, 0], y); q[:, 2] = np.where(on, np.where(top, z0 + p[:, 1], z0 + half - np.abs(s)), z - (np.abs(s) - np.abs(s0))); return {**d, "co": q}

def pieces(d, n):
    """Only the faces with tag < n."""
    use = d["tag"] < n; lk = np.repeat(use, d["lt"]); ids, lv = np.unique(d["lv"][lk], return_inverse=True); return {**d, "co": d["co"][ids], "lt": d["lt"][use], "lv": lv.astype(np.int32), "uv": d["uv"][lk], "tag": d["tag"][use]}

# ------------------------------------------------------------------ what makes the cardigan a cardigan
# cloth.mjs builds front, both sleeves, back, both sleeves, in this order, and the UVs say where on the pattern a corner lies: v = metres down from the shoulder, u = across (+ 0.3 back, + 0.6 * side sleeves)
CARDI = (5992, 1754, 2938, 4808)                                    # all faces; the front ends, its sleeves end, the back ends
LEN, SLEEVE, OPEN, NECK = 0.64, 0.50, 0.26, (0.09, 0.02)            # of the pattern: body, sleeve, depth of the V, half width of the neck and its depth behind
HEM, CUFF, BAND = 0.052, 0.062, 0.030                               # width of the ribbing

def _pattern(d):
    """Per face corner: panel (0 front, 1 sleeve, 2 back), x and y on the pattern, metres past the edge of the ribbing (below 0 = ribbed), and the UV of the ribs, which run along V."""
    n, a, b, c = CARDI; panel = np.empty(n, int); panel[:a], panel[a:b], panel[b:c], panel[c:] = 0, 1, 2, 1; side = np.zeros(n); q = (b - a) // 2
    for at in (a, c): side[at:at + q], side[at + q:at + 2 * q] = -1, 1
    P, S = np.repeat(panel, 4), np.repeat(side, 4); u, y = d["uv"][:, 0].astype(float), d["uv"][:, 1].astype(float); low = np.where(P == 1, y < 0.069 - SLEEVE, y < 0.049 - LEN); x = (u - 0.3 * (P == 2) - 0.6 * S) / np.where(low, 1.7, 1.0)
    end = np.where(P == 1, y + SLEEVE - CUFF, y + LEN - HEM); edge = np.abs(x) - NECK[0] * np.clip((y + OPEN) / OPEN, 0, 1); neck = (np.hypot(x / (NECK[0] + BAND), y / (NECK[1] + BAND)) - 1) * 0.045; more = np.where(P == 0, edge - BAND, np.where(P == 2, neck, 9.0))
    return P, x, y, np.minimum(end, more), np.where((P == 0) & (more < end), edge, x)

def _cut(co, faces, val, line):
    """Splits the faces along val = line. faces: [[(corner point, {name: value}), ...], ...]; new points are shared between neighbours."""
    V, out, made = list(co), [], {}
    for F in faces:
        f = [c[1][val] - line for c in F]
        if min(f) >= -1e-6 or max(f) <= 1e-6: out.append(F); continue
        parts = ([], [])
        for i, (p, at) in enumerate(F):
            j = (i + 1) % len(F); r, bt = F[j]
            if f[i] <= 1e-6: parts[0].append((p, at))
            if f[i] >= -1e-6: parts[1].append((p, at))
            if f[i] * f[j] < 0 and min(abs(f[i]), abs(f[j])) > 1e-6:
                t = f[i] / (f[i] - f[j]); k = (min(p, r), max(p, r), round((t if p < r else 1 - t) * 200))
                if k not in made: made[k] = len(V); V.append(np.asarray(V[p]) * (1 - t) + np.asarray(V[r]) * t)
                m = (made[k], {n: at[n] * (1 - t) + bt[n] * t for n in at}); parts[0].append(m); parts[1].append(m)
        out += [q for q in parts if len({c[0] for c in q}) > 2 and len({c[0] for c in q}) == len(q)]
    return np.array(V, float), out

def pleats(co, seed=0, deep=0.010):
    """For what hangs over an edge along x at z = 0: soft folds that open downwards. Everything moves away from the edge, layers move together, the first centimetres lie flat."""
    z = np.clip((-co[:, 2] - 0.015) / 0.20, 0, 1); w = z * z * (3 - 2 * z); s = np.sign(co[:, 1]); p = np.stack([co[:, 0], s * 0.31, co[:, 2] * 0.16], 1); n = 0.62 * noise(p, 13, seed + 3) + 0.38 * noise(p, 27, seed + 4); q = co.copy()
    q[:, 1] += s * w * deep * np.clip(0.42 + 0.95 * n, 0, 1.3); q[:, 0] += 0.004 * w * noise(p, 9, seed + 5); return q

def knitwear(d, mat, tris, thick):
    """The simulated cardigan with ribbed cuffs, hem and button band (thicker than the rest), seams round the armholes, six buttons and the label in the neck. One object, three materials."""
    import mats as M
    tone = mat.name.rsplit("_", 1)[-1]; tone = tone if tone in ("grey", "navy", "rust", "sage") else None; body, rib = (M.get("shm_cardi_" + tone), M.get("shm_rib_" + tone)) if tone else (mat, mat)
    co = d["co"]
    if np.ptp(co[:, 2]) > 0.4: co = pleats(co, 5 if d.get("mirror") else 0)          # hangs
    P, x, y, past, ru = _pattern(d); lv = d["lv"]; F = [[(int(lv[i]), {"u": float(d["uv"][i, 0]), "v": float(y[i]), "r": float(ru[i]), "past": float(past[i])}) for i in range(k, k + 4)] for k in range(0, len(lv), 4)]
    V, F = _cut(co, F, "past", 0.0); V, F = _cut(V, F, "past", 0.004); ribbed = [np.mean([c[1]["past"] for c in f]) < 0 for f in F]
    # triangles: polygons with more than four corners come from the cuts
    uv = [((c[1]["r"], c[1]["v"]) if on else (c[1]["u"], c[1]["v"])) for f, on in zip(F, ribbed) for c in f]; o = np_mesh("cardigan", V, [[c[0] for c in f] for f in F], uv, [body, rib], None, angle=110, mat_index=[int(on) for on in ribbed], normals=False)
    far = np.full(len(V), 9.0)
    for f in F:
        for p, at in f: far[p] = min(far[p], at["past"])
    thickw, hold = o.vertex_groups.new(name="band"), o.vertex_groups.new(name="free")
    for i, q in enumerate(far): thickw.add([i], float(np.clip(1 - q / 0.004, 0, 1)), "REPLACE"); hold.add([i], 0.02 if -0.0005 < q < 0.0045 else 1.0, "REPLACE")
    n = sum(len(f) - 2 for f in F)
    if tris < n: m = o.modifiers.new("t", "DECIMATE"); m.ratio = tris / n; m.vertex_group = "free"; m.vertex_group_factor = 1.0; hl.apply_mods(o)
    nrm = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("normal", nrm); w = np.array([next((g.weight for g in v.groups if g.group == 0), 0.0) for v in o.data.vertices]); set_coords(o, coords(o) + nrm.reshape(-1, 3) * (0.0009 * w)[:, None], False)
    m = o.modifiers.new("sol", "SOLIDIFY"); m.thickness = thick + 0.0018; m.offset = -1; m.use_even_offset = False; m.thickness_clamp = 0; m.vertex_group = "band"; m.thickness_vertex_group = thick / (thick + 0.0018); hl.apply_mods(o); o.vertex_groups.clear(); hl.smooth(o, 110)
    return hl.join([o, *_trim(d, co, P, x, y, body, tone)], "cardigan")

def _trim(d, co, P, x, y, body, tone):
    k = Kit(hl.Ctx(), 3); lv = d["lv"].reshape(-1, 4); px, py, pan = x.reshape(-1, 4), y.reshape(-1, 4), P[::4]; parts = []
    a = co[lv]; fn = np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    def spot(panel, u, v):
        """Point and normal of the cloth at a place of the pattern: the nearest face, then its corners weighted by nearness."""
        i = np.flatnonzero(pan == panel); f = i[np.argmin((px[i].mean(1) - u) ** 2 + (py[i].mean(1) - v) ** 2)]; w = 1 / (np.hypot(px[f] - u, py[f] - v) + 1e-4) ** 2; near = i[np.hypot(px[i].mean(1) - u, py[i].mean(1) - v) < 0.016]; n = fn[near].mean(0) if len(near) else fn[f]; return (a[f] * (w / w.sum())[:, None]).sum(0), n / max(np.linalg.norm(n), 1e-9)
    look = {"navy": "darkbrown", "rust": "bone", "sage": "bone"}.get(tone, "brown")
    for i in range(6):                                              # 18 mm, 64 mm apart, sewn on the middle of the band; the fourth hangs on its thread
        p, n = spot(0, 0.0145, -0.285 - 0.064 * i); q = Vector(n).to_track_quat("Z", "Y"); t = Matrix.Rotation(RAD(11 * i * i % 60 - 30), 4, "Z") @ Matrix.Rotation(RAD(13 if i == 3 else 2 + i % 3), 4, "X")
        b = k.c(hl.lathe("button", [(0.0084, 0), (0.0090, 0.0011), (0.0083, 0.0027), (0.0066, 0.0029), (0.0055, 0.0021), (0, 0.0021)], n=16), look); s = hl.box("thread", (0.0036, 0.0010, 0.0007), (0, 0, 0.0023), body, None, 0)
        for o in (b, s): o.data.transform(Matrix.Translation(Vector(p + n * (0.0013 if i != 3 else 0.0030))) @ q.to_matrix().to_4x4() @ t @ o.matrix_basis); o.matrix_basis.identity(); parts.append(o)
    # label: 34 x 17 mm on the inside of the back, below the neckband
    g = [[spot(2, u, v) for u in np.linspace(-0.017, 0.017, 5)] for v in (-0.058, -0.0665, -0.075)]; parts.append(k.c(sheet("label", [[p - n * 0.0044 for p, n in r] for r in g], None, 0.0008, angle=60), "offwhite"))
    # the sleeve is sewn in: a cord of 1.8 mm round each armhole
    n, f1, f2, f3 = CARDI; q = (f2 - f1) // 2; where = {}
    for i, y_ in zip(lv.reshape(-1), y): where.setdefault(int(i), float(y_))
    for s in (0, 1):
        ring = []
        for torso, sleeve in ((slice(0, f1), slice(f1 + s * q, f1 + (s + 1) * q)), (slice(f2, f3), slice(f3 + s * q, f3 + (s + 1) * q))):
            hit = np.intersect1d(lv[torso], lv[sleeve]); hit = sorted(hit.tolist(), key=lambda i: where[i]); ring += hit if not ring else hit[::-1]
        ring = list(dict.fromkeys(ring))
        if len(ring) > 8: vn = np.zeros((len(co), 3)); [np.add.at(vn, lv[:, c], fn) for c in range(4)]; vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9); parts.append(hl.tube("seam", [tuple(co[i] + vn[i] * 0.0003) for i in ring], 0.0009, mat=body, n=5, closed=True))
    return parts
