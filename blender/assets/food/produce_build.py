"""Every food as one finished thing, still plain numpy (no bpy): shape in its resting pose on z = 0, mass, name, collider and what the knife finds inside.
make(kind, seed, **parameters) -> Item. KINDS lists all of them. Tested by cook/tools_b/produce_check.py, turned into Blender objects by produce_common.py."""
import math
import numpy as np
import produce_mesh as pm
from produce_atlas import DISC, PATCH, cell
from produce_mesh import TAU, Mesh, block, bump, fbm, globe, join, knife, noise, patch, rest, rot, scan, sheet, smooth, to_cell, tube, unit

class Item:
    """m: Mesh. mass kg, mat: physics material, col: hull | sphere | compound, cols: [("box", size, at, rot) | ("hull", Mesh)] for compound, hs: more keys, kids: [Item] with .joint and .at (moving parts)."""
    def __init__(s, m, name, mass, mat="food_soft", col="hull", cols=(), hs=None, kids=(), at=(0, 0, 0), joint=None): s.m, s.name, s.mass, s.mat, s.col, s.cols, s.hs, s.kids, s.at, s.joint = m, name, float(mass), mat, col, list(cols), dict(hs or {}), list(kids), at, joint

# kg per m3 of the whole thing, measured values of kitchen tables
RHO = {"apple": 830, "lemon": 950, "lime": 1000, "orange": 920, "avocado": 980, "kiwi": 1030, "pomegranate": 960, "banana": 960, "tomato": 980, "onion": 970, "garlic": 780, "potato": 1080, "sweet_potato": 1010, "carrot": 1030, "ginger": 1000, "bread": 330, "cake": 560, "egg": 1070, "cheddar": 1090, "parmesan": 1190, "butter": 911, "pepper": 950, "broccoli": 400, "berry": 960, "croissant": 330, "bun": 300, "stalk": 950}
# ------------------------------------------------------------------ what the knife finds (keys of food_cut.js; "pic" is read by behaviors/cuttable.js)
FACE = {"apple": ("crisp", "apple_x", "apple_l"), "lemon": ("juicy", "lemon_x", "lemon_l"), "lime": ("juicy", "lime_x", "lime_l"), "orange": ("juicy", "orange_x", "orange_x"), "avocado": ("soft", "avocado_l", "avocado_l"), "kiwi": ("soft", "kiwi_x", "kiwi_x"), "pomegranate": ("firm", "pomegranate_x", "pomegranate_x"), "banana": ("soft", "banana_x", "banana_x"),
        "tomato": ("juicy", "tomato_x", "tomato_x"), "onion": ("crisp", "onion_x", "onion_l"), "onion_red": ("crisp", "onion_red_x", "onion_red_l"), "garlic": ("crisp", "garlic_x", "garlic_x"), "potato": ("firm", "potato_x", "potato_x"), "sweet_potato": ("firm", "sweet_potato_x", "sweet_potato_x"), "carrot": ("crisp", "carrot_x", "carrot_x"), "ginger": ("firm", "potato_x", "potato_x"), "broccoli": ("crisp", "stalk_x", "stalk_x"), "pepper": ("crisp", "stalk_x", "stalk_x")}
RIM = {"bread": 0.0085, "cake": 0.0032}                               # width of the strip between crust and crumb
REAL = {"bread": ("bread", "crumb"), "cake": ("bread", "crumb_cake"), "cheddar": ("soft", "cheddar_f"), "parmesan": ("firm", "parmesan_f"), "butter": ("soft", "butter")}
def pic(name):
    """Place of a round picture for the app: u, v (from the top, as in glTF), half width and half height in uv."""
    m, u0, v0, u1, v1 = cell(name, 0); return [round(float(x), 5) for x in ((u0 + u1) / 2, 1 - (v0 + v1) / 2, (u1 - u0) / 2 * DISC, (v1 - v0) / 2 * DISC)], m
def mark(m, pole):
    """Remembers the middle and the half sizes of the whole thing before it is cut. pole: 0, 1, 2 = axis from stem to blossom, or the long one."""
    a, b = m.box(); h = (b - a) / 2; c = (a + b) / 2; m.marks = np.concatenate([[c], c + np.diag(h)]); m.pole = pole; return m
def cut(m, food, **kw):
    """The key "cut" of the hs. The box of the whole thing turns with the marks; axes of three.js: x, z, -y."""
    c = m.marks[0]; E = m.marks[1:] - c; h = np.abs(E).sum(0); p = E[m.pole]; axis = "xyz"[int(np.abs(p).argmax())]; p = p / np.linalg.norm(p); r5 = lambda v: [round(float(x), 5) for x in v]; d = {"axis": axis, "frame": {"c": r5((c[0], c[2], -c[1])), "h": r5((h[0], h[2], h[1]))}}
    if food in FACE: how, x, l = FACE[food]; px, mat = pic(x); d.update(how=how, inside=mat, pic={"across": px, "along": pic(l)[0], "pole": r5((p[0], p[2], -p[1]))})
    else:
        how, f = REAL[food]; mat, u0, v0, u1, v1 = cell(f, 2); w, hh = PATCH[f]; d.update(how=how, inside=mat, section="metres", pic={"patch": r5(((u0 + u1) / 2, 1 - (v0 + v1) / 2, (u1 - u0) / w, (v1 - v0) / hh, w / 2, hh / 2))})
        if food in ("bread", "cake"): _, a0, b0, a1, b1 = cell("crust_edge", 2); d["pic"]["rim"] = r5((a0, a1, 1 - b1, 1 - b0, PATCH["crust_edge"][0], RIM["bread"] if food == "bread" else RIM["cake"]))          # u from, u to, v at the crust, v at the crumb, metres along, metres inwards
    d.update(kw); return d
def food(m, name, kind, rho=None, mass=None, mat="food_soft", col="hull", knifed=True, hs=None, **kw):
    """Item of a cuttable food; the mass is the volume times the density."""
    h = dict(hs or {})
    if knifed: h.update(behavior="cuttable", cut=cut(m, kind, of=name, **kw))
    return Item(m, name, mass if mass is not None else m.volume() * RHO[rho or kind], mat, col, hs=h)

# ------------------------------------------------------------------ helpers on a finished surface
def ray(m, O, D):
    """First hit of the rays O + t D with the faces that look towards the start: distance (n,), inf = none."""
    O = np.atleast_2d(np.asarray(O, float)); D = np.broadcast_to(np.asarray(D, float), O.shape); a = m.V[m.F[:, 0]]; e1 = m.V[m.F[:, 1]] - a; e2 = m.V[m.F[:, 2]] - a; out = np.full(len(O), np.inf)
    for i, (o, d) in enumerate(zip(O, D)):
        p = np.cross(d, e2); det = (e1 * p).sum(1); ok = det > 1e-16; q = o - a; u = (q * p).sum(1); r = np.cross(q, e1); v = (r @ d); t = (e2 * r).sum(1); ok &= (u >= -1e-9 * det) & (v >= -1e-9 * det) & (u + v <= det * (1 + 1e-9)); k = t[ok] / det[ok]; k = k[k > 0]
        if len(k): out[i] = k.min()
    return out
def top(m, xy, fallback=0.0): xy = np.atleast_2d(xy); t = ray(m, np.concatenate([xy, np.full((len(xy), 1), 1.0)], 1), (0, 0, -1.0)); return np.where(np.isfinite(t), 1.0 - t, fallback)
def sticker(m, name, d, w=0.021, turn=0.0):
    """Fruit sticker that follows the skin 0.25 mm above it. d: direction from the middle."""
    c = m.com(); d = unit(d); r = unit(np.cross((0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0), d)); u = np.cross(d, r); R = rot(d, turn); r, u = R @ r, R @ u; q = np.linspace(-0.5, 0.5, 5) * w; B, A = np.meshgrid(q, q, indexing="ij"); 
    O = c + d * 0.3 + r * A.reshape(-1, 1) + u * B.reshape(-1, 1); t = ray(m, O, -d); t = np.where(np.isfinite(t), t, np.nanmin(np.where(np.isfinite(t), t, np.nan))); P = O - d * (t - 0.00025)[:, None]; return sheet(P.reshape(5, 5, 3), name)
def calyx(m, g, L=0.018, n=5, w=0.0034, curl=0.006, stem=0.010, r=0.0024, pic_="stem_green"):
    """Green star and rest of the stem on the top of a tomato. It lies on the skin, the tips curl up."""
    out = []; a0 = g.uniform(0, TAU); z0 = float(top(m, (0, 0))[0])
    for i in range(n):
        a = a0 + i * TAU / n + g.uniform(-0.2, 0.2); l = L * g.uniform(0.75, 1.15); v = np.linspace(0, 1, 7); s = np.linspace(-1, 1, 3); c, k = math.cos(a), math.sin(a); W = w * (np.interp(v, [0, 0.25, 1], [0.75, 1.0, 0.05])); rr = 0.0012 + v * l; S, Q = np.meshgrid(s, rr); H = W[:, None] * S; X = np.stack([c * Q + k * H, k * Q - c * H], -1)
        z = top(m, X.reshape(-1, 2), z0).reshape(S.shape); z = np.maximum(z, z[:, 1:2] - 0.002) + 0.0006 + (curl * g.uniform(0.3, 1.2) * v ** 2.6)[:, None] + 0.0007 * S ** 2; out.append(sheet(np.concatenate([X, z[..., None]], -1), pic_, sub=(0.1 + 0.15 * (i % 4), 0.05, 0.3 + 0.15 * (i % 4), 0.95), both=True))
    b = g.uniform(-0.3, 0.3, 2); P = np.array([(0, 0, z0 - 0.0010), (0, 0, z0 + 0.0012), (b[0] * stem * 0.4, b[1] * stem * 0.4, z0 + stem * 0.6), (b[0] * stem, b[1] * stem, z0 + stem)]); out.append(tube(P, [r * 1.7, r * 1.15, r, r * 1.2], 7, pic_, caps="tan")); return join(m, out)
def shell(size, r, t, step, name, inner=None, open_="-z", taper=0.0, inset=0.0):
    """Box with a wall of thickness t and one open side (-z or z), closed skin: block outside, a smaller block inside turned over, joined along the opening. taper: how much narrower the closed end is (m on every side). Origin in the middle of the opening."""
    n0, n1 = np.asarray(size, float), np.asarray(size, float) - np.array([2 * t, 2 * t, t]); sg = 1.0 if open_ == "-z" else -1.0; H = n0[2]
    def half(n, rr, pict):
        b = block((n[0], n[1], n[2] * 2), rr, step, pict); b.scale((1, 1, sg)) if sg < 0 else None; z = b.V[:, 2] * sg; keep = (z[b.F] > -1e-9).all(1)            # the upper half of a box of double height: straight walls down to z = 0
        assert np.abs(z[z > -1e-9]).min() < 1e-7, "the lattice needs a row at the middle"; b.F, b.UV, b.MI = b.F[keep], b.UV[keep], b.MI[keep]; return pm.tidy(b)
    cells = max(1, int(round(2 * (n0[2] - r) / step))); step = step if cells % 2 == 0 else 2 * (n0[2] - r) / (cells + 1); a = half(n0, r, name); b = half(n1, max(r - t, 0.0004), inner or name)
    for m in (a, b): k = 1 - (np.abs(m.V[:, 2]) / H) * taper * 2 / n0[0]; ky = 1 - (np.abs(m.V[:, 2]) / H) * taper * 2 / n0[1]; m.V[:, 0] *= k; m.V[:, 1] *= ky
    ring = lambda m: open_edges(m); ra, rb = ring(a), ring(b); na = len(a.V); b.F = b.F[:, ::-1]; b.UV = b.UV[:, ::-1]; m = a.copy(); m.add(b); A, B = a.V[ra], b.V[rb]; F = []; i = j = 0; ang = lambda q: np.unwrap(np.arctan2(q[:, 1], q[:, 0])); s = np.argmin(np.linalg.norm(B - A[0], axis=1)); rb = np.roll(rb, -s); B = b.V[rb]; ta, tb = ang(np.concatenate([A, A[:1]])), ang(np.concatenate([B, B[:1]])); tb += TAU * round((ta[0] - tb[0]) / TAU)
    while i < len(ra) or j < len(rb):                              # band between the two outlines, always the shorter step first
        if j >= len(rb) or (i < len(ra) and ta[i + 1] - ta[0] <= tb[j + 1] - tb[0]): F.append([ra[i], na + rb[j % len(rb)], ra[(i + 1) % len(ra)]]); i += 1
        else: F.append([ra[i % len(ra)], na + rb[j], na + rb[(j + 1) % len(rb)]]); j += 1
    F = np.array(F)
    e = set(map(tuple, np.concatenate([a.F[:, [0, 1]], a.F[:, [1, 2]], a.F[:, [2, 0]]]).tolist()))
    if (int(ra[0]), int(ra[1])) not in e: F = F[:, ::-1]          # the band runs against the skin along the outline
    uv, mt = patch(m.V[F][..., :2] + n0[:2], name); m.F = np.concatenate([m.F, F]); m.UV = np.concatenate([m.UV, uv]); m.MI = np.concatenate([m.MI, np.full(len(F), m.slot(mt))]); return m
def open_edges(m):
    """The points of the one open outline of a mesh, in order, seen counter-clockwise from the side of the faces."""
    e = np.concatenate([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]); s = set(map(tuple, e.tolist())); nx = {int(a): int(b) for a, b in s if (b, a) not in s}; a = next(iter(nx)); L = [a]
    while nx[L[-1]] != a: L.append(nx[L[-1]])
    P = m.V[L]; x, y = P[:, 0], P[:, 1]; return np.array(L if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() > 0 else L[::-1])
def raw(m, mat, size=1.0):
    """Tiling material: uv in metres, laid flat on the side a face looks to."""
    a, b, c = (m.V[m.F[:, i]] for i in range(3)); n = np.abs(np.cross(b - a, c - a)); k = n.argmax(1); o = np.array([[1, 2], [0, 2], [0, 1]])[k]; T = m.V[m.F]; m.UV = np.take_along_axis(T, o[:, None, :].repeat(3, 1), 2) / size; m.mats = [mat]; m.MI[:] = 0; return m
G = lambda *k: np.random.default_rng([abs(int(x)) for x in k])

# ------------------------------------------------------------------ fruit
def apple(seed=0, kind="apple", tag=False):
    g = G(1, seed); m = mark(scan("apple_green" if kind == "green" else "apple", g.uniform(0.93, 1.04), (g.uniform(0.97, 1.03), 1, g.uniform(0.96, 1.03))), 2); m.turn(rot("z", g.uniform(0, 360))); rest(m)
    if tag: m = keep(m, join(m, sticker(m, "plu_0", (0.6, -0.55, 0.5), turn=14)))
    return food(m, "green apple" if kind == "green" else "apple", "apple", mass=m.volume() * RHO["apple"], hs={"rolls": True})
def keep(a, b): b.marks = a.marks; b.pole = a.pole; return b
def longx(m): return m.turn(rot("y", 90))                             # stem up -> along x, so slices are cut across
def citrus(seed=0, kind="lemon", tag=False):
    g = G(2, seed); k = g.uniform(0.94, 1.05)
    if kind == "orange": m = mark(globe(lambda A, T: pm.f_orange(A, T, 0.0385 * k), 40, pm.ORANGE_T, "orange"), 2); m.turn(rot((g.normal(), g.normal(), 0.3), g.uniform(10, 120)))
    else: m = longx(mark(scan(kind, k, (1, 1, g.uniform(0.93, 1.04))), 2)); m.turn(rot("x", g.uniform(0, 360)))
    rest(m)
    if tag: m = keep(m, join(m, sticker(m, "plu_1", (0.3, -0.5, 0.75), turn=-20)))
    return food(m, kind, kind, hs={"rolls": True})
def avocado(seed=0, tag=False):
    """With its stone inside, so the knife finds it."""
    g = G(3, seed); k = g.uniform(0.95, 1.05); m = mark(scan("avocado", k), 2); m = keep(m, join(m, pit(k))); m.turn(rot("y", 90) @ rot("z", g.uniform(0, 360))); rest(m)
    if tag: m = keep(m, join(m, sticker(m, "plu_2", (0.1, -0.6, 0.7), turn=35)))
    return food(m, "avocado", "avocado", inside={"produce_scan_b": "produce_cut", "produce_skin": "produce_skin"})
PIT = (0.0205, -0.011)                                                # radius, height below the middle
def pit(k=1.0, r=None): r = r or PIT[0]; return globe(lambda A, T: np.stack([r * np.sin(math.pi * T) * np.cos(A), r * np.sin(math.pi * T) * np.sin(A), -1.12 * r * np.cos(math.pi * T)], -1), 18, 10, "pit").move(z=PIT[1]).scale(k)
def kiwi(seed=0): g = G(4, seed); m = longx(mark(scan("kiwi", g.uniform(0.92, 1.02)), 2)); m.turn(rot("x", g.uniform(0, 360))); return food(rest(m), "kiwi", "kiwi", hs={"rolls": True})
def pomegranate(seed=0): g = G(5, seed); m = mark(scan("pomegranate", g.uniform(0.92, 1.0)), 2); m.turn(rot("x", 62 + g.uniform(-10, 10))); return food(rest(m), "pomegranate", "pomegranate", mat="food_hard", hs={"rolls": True})
def banana(seed=0, kind=None):
    """kind: a, b, c = one banana, bunch = five of them."""
    kind = kind or "abc"[seed % 3]; g = G(6, seed); m = mark(scan("banana_" + kind, 0.96 if kind != "bunch" else 1.0), 1); rest(m); return food(m, "bananas" if kind == "bunch" else "banana", "banana", knifed=kind != "bunch", mass=None if kind != "bunch" else 0.80)
def blueberry(seed=0): g = G(7, seed); k = g.uniform(0.84, 1.12); m = globe(lambda A, T: pm.f_berry(A, T, 0.0068 * k), 12, 9, "blueberry"); m.turn(rot((g.normal(), g.normal(), g.normal()), g.uniform(0, 180))); return Item(rest(m), "blueberry", m.volume() * RHO["berry"], "food_soft", "sphere", hs={"rolls": True})
def berry_box(seed=0):
    """Pint box of grey pulp, 11.4 cm at the rim, 9.4 at the foot, 7.4 high, with the label of the market."""
    H = 0.074; m = shell((0.114, 0.114, H), 0.006, 0.0019, 0.018, "white", open_="z", taper=0.010); m.move(z=H); m.V[:, 2] += 0.0006 * noise(m.V, 45, 3) * smooth(0.01, 0.05, m.V[:, 2]); raw(m, "produce_pulp"); m.floor(); w = 0.074; q = np.linspace(-0.5, 0.5, 7); B, A = np.meshgrid(q * w * 0.5, q * w, indexing="ij"); O = np.stack([A.ravel(), np.full(A.size, -0.2), B.ravel() + 0.036], 1); t = ray(m, O, (0, 1.0, 0)); P = O + np.array([0, 1.0, 0]) * (t - 0.0004)[:, None]
    lab = sheet(P.reshape(7, 7, 3), "berry_label"); s = H / math.cos(math.atan2(0.010, H)); a = math.degrees(math.atan2(0.010, H)); cols = [("box", (0.090, 0.090, 0.0020), (0, 0, 0.0010), (0, 0, 0))]
    for sx in (-1, 1): cols += [("box", (0.0022, 0.100, s), (sx * 0.0510, 0, H / 2), (0, sx * a, 0)), ("box", (0.100, 0.0022, s), (0, sx * 0.0510, H / 2), (-sx * a, 0, 0))]
    return Item(join(m, lab), "pint box", 0.018, "cardboard", "compound", cols)

# ------------------------------------------------------------------ vegetables
def tomato(seed=0, star=None):
    g = G(11, seed); k, w = g.uniform(0.92, 1.08), g.uniform(0, 6); m = globe(lambda A, T: pm.f_tomato(A, T, 0.0335 * k, 4 + seed % 3, w), 36, 22, "tomato"); mark(m, 2); v = m.volume()
    if seed % 3 != 2 if star is None else star: m = keep(m, calyx(m, g, 0.019 * k))
    m.turn(rot("z", g.uniform(0, 360)) @ rot("x", g.uniform(0, 14))); return food(rest(m), "tomato", "tomato", mass=v * RHO["tomato"], hs={"rolls": True})
def tomato_vine(seed=0, n=5):
    """Tomatoes on their stalk, lying: two rows that lean towards the stalk between them. Seven were bought."""
    g = G(12, seed); xs = [(-0.0345, -0.068), (0.0350, -0.034), (-0.0350, 0.001), (0.0345, 0.036), (-0.0345, 0.070), (0.0350, 0.105)][:n]; y0 = np.mean([y for _, y in xs]); parts = []; cols = []; zs = 0.0600; mass = 0.0; ends = []
    for i, (x, y) in enumerate(xs):
        k = g.uniform(0.93, 1.02); m = globe(lambda A, T: pm.f_tomato(A, T, 0.0335 * k, 4 + i % 3, i * 1.7 + seed), 28, 17, "tomato"); mass += m.volume() * RHO["tomato"]; m = calyx(m, g, 0.018 * k, stem=0.004, curl=0.008); d = np.array([-x * 0.92, g.uniform(-0.012, 0.012), 0.030]); d = unit(d); m.turn(rot(np.cross((0, 0, 1), d), math.degrees(math.acos(d[2]))) @ rot("z", g.uniform(0, 360))); skin = m.V[:28 * 16 + 2]; m.move(z=-skin[:, 2].min()); m.move(x, y - y0)
        parts.append(m); cols.append(("hull", Mesh(m.V[:28 * 16 + 2], m.F[:28 * 2 * 16], m.UV[:28 * 2 * 16], "x"))); ends.append(m.V[-1].copy())          # the last point is the middle of the end of the stem
    ys = [y - y0 for _, y in xs]; P = np.array([(0.004 * math.sin(t * 40 + seed), t, zs + 0.003 * math.sin(t * 25)) for t in np.linspace(min(ys) - 0.018, max(ys) + 0.030, 12)]); parts.append(tube(P, np.linspace(0.0021, 0.0029, 12), 7, "stem_green", caps="tan"))
    for e in ends: j = int(np.argmin(np.abs(P[:, 1] - e[1] - 0.010))); q = P[j]; mid = (e + q) / 2 + (0, -0.002, 0.004); parts.append(tube([e, (e + mid) / 2 + (0, 0, 0.0015), mid, q], [0.0021, 0.0019, 0.0026, 0.0018], 6, "stem_green"))
    m = join(parts); low = min(c[1].V[:, 2].min() for c in cols); assert abs(low) < 1e-6; return Item(m, "tomatoes on the vine", mass + 0.012, "food_soft", "compound", cols)
def pepper(seed=0, kind="red"):
    """Hollow: wall of 4 mm, the seeds hang from the lid. Lies on its side."""
    g = G(13, seed); lobes = 3 + (seed % 3 != 0); H = 0.092 * g.uniform(0.92, 1.12); R = 0.0405 * g.uniform(0.93, 1.05); fn = lambda A, T: pm.f_pepper(A, T, R, H, lobes, seed); m = mark(globe(fn, 56, 28, "pepper_" + kind), 2); v = m.volume(); i = globe(fn, 28, 16, "pepper_in").scale(0.895); i.F, i.UV = i.F[:, ::-1], i.UV[:, ::-1]; v += i.volume(); z = float(top(m, (0, 0))[0])
    core = globe(lambda A, T: np.stack([0.0105 * np.sin(math.pi * T) ** 0.7 * (1 + 0.25 * noise(np.stack([np.cos(A), np.sin(A), T * 3], -1), 2.4, seed)) * np.cos(A), 0.0105 * np.sin(math.pi * T) ** 0.7 * np.sin(A), 0.024 * (T - 1)], -1), 14, 9, "seed_melon").move(z=z - 0.0065)
    b = g.uniform(-1, 1, 2) * 0.006; st = tube([(0, 0, z - 0.0015), (0, 0, z + 0.0010), (0, 0, z + 0.0045), (b[0] * 0.5, b[1] * 0.5, z + 0.015), (b[0], b[1], z + 0.027)], [0.0125, 0.0100, 0.0056, 0.0046, 0.0054], 10, "stem_green", caps="stalk_x"); m = keep(m, join(m, i, core, st)); return food(rest(m, rot("x", 84) @ rot("z", g.uniform(0, 360))), kind + " pepper", "pepper", mass=v * 950 + 0.012, inside={"produce_skin": "produce_cut"})
def onion(seed=0, kind="yellow", lying=None):
    g = G(14, seed); m = mark(scan("onion_red" if kind == "red" else "onion", g.uniform(0.88, 1.04), (1, 1, g.uniform(0.92, 1.02))), 2); m.turn(rot("z", g.uniform(0, 360))); lying = seed % 2 == 0 if lying is None else lying; rest(m, rot("x", 78) if lying else None); return food(m, ("red " if kind == "red" else "") + "onion", "onion_red" if kind == "red" else "onion", rho="onion", hs={"rolls": True})
def garlic(seed=0): g = G(15, seed); k = g.uniform(0.9, 1.08); m = mark(globe(lambda A, T: pm.f_garlic(A, T, 0.0275 * k, seed * 0.7), 54, 24, "garlic"), 2); return food(rest(m, rot("x", g.uniform(0, 12)) @ rot("z", g.uniform(0, 360))), "garlic", "garlic")
def clove(seed=0): g = G(16, seed); k = g.uniform(0.9, 1.1); m = mark(globe(lambda A, T: pm.f_clove(A, T, 0.029 * k, seed % 3), 14, 12, "clove"), 2); return food(rest(m, rot("z", g.uniform(0, 360)) @ rot("x", 90)), "garlic clove", "garlic")
def potato(seed=0, kind="russet"):
    g = G(17, seed); f = 6 * seed + (kind == "gold"); size = np.array((0.080, 0.060, 0.052) if kind == "gold" else (0.112, 0.066, 0.056)) * g.uniform(0.86, 1.10) * g.uniform(0.95, 1.05, 3); m = mark(globe(lambda A, T: pm.f_potato(A, T, f, size), 28, 22, "potato_gold" if kind == "gold" else "russet", "x"), 0); m.turn(rot("x", g.uniform(0, 360))); return food(rest(m), "potato", "potato", mat="food_hard", hs={"rolls": True})
def sweet_potato(seed=0): g = G(18, seed); m = mark(longx(scan("sweet_potato", g.uniform(0.9, 1.05), (0.60, 0.58, 1))), 0); m.turn(rot("x", g.uniform(0, 360))); return food(rest(m), "sweet potato", "sweet_potato", mat="food_hard")
def ginger(seed=0): m = mark(longx(scan("ginger", 0.95)), 0); return food(rest(m), "ginger", "ginger", mat="food_hard", knifed=False)
def carrot(seed=0):
    g = G(19, seed); L, R = 0.178 * g.uniform(0.86, 1.08), 0.0142 * g.uniform(0.88, 1.12); m = mark(globe(lambda A, T: pm.f_carrot(A, T, L, R, seed), 16, np.array([0.004, 0.012, 0.03, 0.06, 0.10, 0.15, 0.2, 0.26, 0.32, 0.38, 0.44, 0.5, 0.56, 0.62, 0.68, 0.74, 0.8, 0.85, 0.89, 0.92, 0.945, 0.963, 0.978, 0.989, 0.996]), "carrot", "x"), 0); v = m.volume(); e = m.V[-1]; P = [m]
    for i in range(5): a, r = g.uniform(0, TAU), 0.0026 * math.sqrt((i + 0.4) / 5); l = g.uniform(0.004, 0.010); b = np.array([e[0] - 0.0015, e[1] + r * math.cos(a), e[2] + r * math.sin(a)]); d = unit([1, 0.5 * math.cos(a), 0.5 * math.sin(a)]); P.append(tube([b, b + d * l * 0.5, b + d * l], 0.0013, 5, "stem_green", caps="tan"))
    m = keep(m, join(P)); return food(rest(m), "carrot", "carrot", mass=v * RHO["carrot"], mat="food_hard")
def dome(m, R, name):
    """Picture in real size from the top downwards, for heads that are nearly round (middle of the head at the origin)."""
    d = unit(m.V[m.F]); a = np.arccos(np.clip(d[..., 2], -1, 1)); s = np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-6); m.UV, mt = patch(np.stack([d[..., 0] / s, d[..., 1] / s], -1) * (a * R)[..., None] + 0.03, name); m.mats = [mt]; m.MI[:] = 0; return m
def floret(R, seed, nu=30, nt=17, flat=0.78):
    """Head of one branch: round clusters of buds, 11 to 15 mm wide, with gaps of 2 to 4 mm between them."""
    g = G(22, seed); k = max(14, int(4 * math.pi * R * R / 0.0128 ** 2)); i = np.arange(k) + 0.5; z = 1 - 2 * i / k; a = i * 2.39996; C_ = unit(np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1) + g.normal(0, 0.05, (k, 3))); up = g.uniform(-0.0010, 0.0016, k)
    def f(A, T):
        D = np.stack([np.sin(math.pi * T) * np.cos(A), np.sin(math.pi * T) * np.sin(A), -np.cos(math.pi * T)], -1); q = D.reshape(-1, 3); ang = np.arccos(np.clip(q @ C_.T, -1, 1)) * R; o = np.argsort(ang, 1)[:, :2]; d1, d2 = np.take_along_axis(ang, o, 1).T; e = 0.0034 * np.sqrt(np.maximum(1 - (d1 / 0.0090) ** 2, 0)) - 0.0030 * smooth(0.0032, 0.0002, d2 - d1) + up[o[:, 0]]; r = R * (1 + 0.075 * noise(q * R + seed, 95, seed)) - 0.0012 + e; return q.reshape(D.shape) * (r.reshape(D.shape[:-1]) * (1 - 0.30 * smooth(0.1, -0.8, D[..., 2])))[..., None] * [1, 1, flat]
    return dome(globe(f, nu, nt, "broccoli"), R, "broccoli")
def broccoli(seed=0):
    """One crown, 14 cm wide, stalk of 6 cm with a dry cut."""
    g = G(20, seed); P = [tube([(0, 0, 0), (0.001, 0, 0.012), (0, 0.001, 0.045), (0, 0, 0.066)], [0.0165, 0.0170, 0.0180, 0.0230], 14, "stalk", u=(0, 0.9), v=(0.05, 0.75), caps="stalk")]; q = [(0, 0, 0.108, 0.034)]
    for i in range(6): a = i * TAU / 6 + g.uniform(-0.2, 0.2); q.append((0.041 * math.cos(a), 0.041 * math.sin(a), 0.092 + g.uniform(-0.004, 0.006), 0.0265 * g.uniform(0.92, 1.08)))
    for i in range(4): a = i * TAU / 4 + 0.5 + g.uniform(-0.3, 0.3); q.append((0.047 * math.cos(a), 0.047 * math.sin(a), 0.069 + g.uniform(-0.004, 0.004), 0.0175 * g.uniform(0.9, 1.1)))
    for i, (x, y, z, r) in enumerate(q):
        d = np.array([x, y, 0]); h = z - 0.55 * r; P.append(tube([(x * 0.12, y * 0.12, 0.050), (x * 0.45, y * 0.45, 0.050 + (h - 0.050) * 0.55), (x * 0.95, y * 0.95, h + 0.006)], [0.0085, 0.0070, 0.0100 * r / 0.026], 8, "stalk", u=(0.1, 0.4), v=(0.2, 0.55))); f = floret(r, seed * 13 + i, *((36, 20) if i == 0 else (30, 17) if r > 0.02 else (20, 12))); n = unit(d * 1.5 + (0, 0, 0.09)); f.turn(rot(np.cross((0, 0, 1), n) if i else (1, 0, 0), math.degrees(math.acos(n[2])) * 0.8 if i else 6)); P.append(f.move(x, y, z))
    a = g.uniform(0, 6); L = np.linspace(0, 1, 5); S = np.linspace(-1, 1, 5); o = np.array([math.cos(a), math.sin(a), 0]); t = np.array([math.sin(a), -math.cos(a), 0]); P.append(sheet([[o * (0.018 + 0.020 * v - 0.004 * s * s) + t * 0.020 * s + np.array([0, 0, 0.040 + 0.062 * v]) for s in S] for v in L], "brocco_leaf"))
    m = mark(join(P), 2); return food(rest(m, rot("x", 80) @ rot("z", g.uniform(0, 360))), "broccoli", "broccoli", mass=0.31)
def lettuce(seed=0, n=17):
    """Heart of romaine with the outer leaves still on, 25 cm, lies on its side. Six leaf pictures, each also mirrored; puckers of 4 to 9 mm, edges that curl and fold, a stem of 8 to 14 mm that thins out towards the tip."""
    g = G(21, seed); P = []; I, J = 9, 31; V, S = np.meshgrid(np.linspace(0, 1, J), np.linspace(-1, 1, I), indexing="ij"); six = [("lettuce_f", 0.075, 0.155), ("lettuce_e", 0.090, 0.178), ("lettuce_d", 0.105, 0.200), ("lettuce_c", 0.115, 0.222), ("lettuce_b", 0.130, 0.240), ("lettuce_a", 0.130, 0.250)]
    for i in range(n):
        k = i / (n - 1); a = i * 2.39996 + g.uniform(-0.25, 0.25); pict, W, L = six[min(5, int(k * 6))] if i % 3 else six[max(0, min(5, int(k * 6)) - 1)]; L = L * g.uniform(0.92, 1.05); r0 = 0.006 + 0.013 * k; wrap = 0.012 + 0.034 * k; rad = r0 + (0.004 + 0.020 * k) * V ** 0.8 + 0.022 * k * smooth(0.70, 1.0, V) ** 1.5; x = S * W / 2; e = np.abs(S)
        q = np.stack([x + 0.3 * i, V * L, 0 * x + seed], -1); puck = (0.0022 + 0.0034 * k) * (noise(q, 62, 3 + i) + 0.55 * noise(q, 118, 40 + i)) * smooth(0.14, 0.45, e) * smooth(0.10, 0.35, V); f = g.uniform(0.85, 1.25); side = np.sign(S) * 1.7; ruf = (0.0030 + 0.0055 * k) * e ** 2.6 * (np.sin(V * L * TAU / 0.027 * f + side + i) + 0.5 * np.sin(V * L * TAU / 0.0165 * f + 2 * side)) * smooth(0.18, 0.42, V); curl = (0.004 + 0.011 * k) * smooth(0.62, 1.0, e) * smooth(0.45, 0.9, V) * (0.5 + 0.8 * noise(np.stack([V * 3, side, 0 * V + i], -1), 1.0, seed))
        ph = x / (wrap + 0.012 * V); d = rad - wrap * (1 - np.cos(ph)) + puck + ruf + curl; h = wrap * np.sin(ph); z = V * L * (1 - 0.05 * k) - 0.012 * S ** 2 * k - 0.010 * k * smooth(0.82, 1.0, V) * V; c, s_ = math.cos(a), math.sin(a); at = lambda d, h, z: np.stack([c * d + s_ * h, s_ * d - c * h, z + 0.010], -1); P.append(sheet(at(d, h, z), pict, sub=(0, 0, 1, 1) if g.random() < 0.5 else (1, 0, 0, 1)))
        v = np.array([0.0, 0.10, 0.22, 0.36, 0.50, 0.64]); th = np.interp(v, [0, 0.10, 0.36, 0.64], [0.0058, 0.0056, 0.0030, 0.0008]) * (0.62 + 0.45 * k); o = np.array([np.interp(v, V[:, 0], (rad + puck)[:, I // 2])]).ravel() - th * 0.10; P.append(tube(at(o, 0 * v, v * L * (1 - 0.05 * k)), th, 7, pict, u=(0.44, 0.56), v=(0.03, 0.62), caps="stalk", flat=1.7, up=(c, s_, 0)))
    P.append(tube([(0, 0, 0), (0, 0, 0.010), (0, 0, 0.030)], [0.0175, 0.0205, 0.0170], 12, "stalk", caps="stalk")); m = join(P); m.turn(rot("z", g.uniform(0, 360))); m.turn(rot("y", 88)); z = m.V[:, 2]; lo = np.quantile(z, 0.03); m.V[:, 2] = np.where(z < lo, lo + (z - lo) * 0.25, z); return Item(m.drop(), "romaine lettuce", 0.42, "food_soft", "hull")

# ------------------------------------------------------------------ herbs: the leaf sprays of the pack green
def blade(name, A, foot, t, nn, g, dome_=0.006, droop=0.12, flip=False):
    """One leaf: a square cell of side A, foot at the lower edge, domed across and along, the tip hangs a little."""
    V, S = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1, 1, 5), indexing="ij"); s = np.cross(nn, t); up = dome_ * (1 - S ** 2) * np.sin(math.pi * np.clip(V, 0, 1)) ** 0.8 + 0.0012 * g.normal(0, 1, S.shape) * np.abs(S) * V - droop * A * V ** 2.2; return sheet(foot + t * (V * A)[..., None] + s * (S * A / 2)[..., None] + nn * up[..., None], name, sub=(1, 0, 0, 1) if flip else (0, 0, 1, 1))
def herbs(seed=0, kind="parsley"):
    """Bunch with a rubber band, lying. Parsley, basil and mint: single leaves of the pack food on their stems; rosemary: the cards of the herb atlas of the pack green."""
    g = G(31, seed); P = []; band = lambda: tube(np.stack([0.0082 * np.cos(np.linspace(0, TAU, 15)), 0.0082 * np.sin(np.linspace(0, TAU, 15)), 0.001 * np.sin(2 * np.linspace(0, TAU, 15))], 1), 0.0011, 6, "rubber_violet" if seed % 2 else "rubber_blue")
    L, n, spread, per, pics, r = {"parsley": (0.088, 15, 0.40, 3, (("parsley_a", 0.044), ("parsley_b", 0.036)), 0.0011), "basil": (0.056, 9, 0.46, 5, (("basil_a", 0.050), ("basil_b", 0.034)), 0.0015), "mint": (0.072, 9, 0.40, 6, (("mint_a", 0.046), ("mint_b", 0.036)), 0.0014), "rosemary": (0.030, 14, 0.20, 0, (), 0.0013)}[kind]; V, F, UV = [], [], []
    for i in range(n):
        b = i * 2.39996; q = math.sqrt((i + 0.5) / n); d = np.array([math.cos(b), math.sin(b), 0]); foot = d * 0.0075 * q + (0, 0, -0.052 + g.uniform(-0.012, 0.010)); tie = d * 0.0055 * q; t = unit([spread * q * math.cos(b), spread * q * math.sin(b), 1]); l = L * g.uniform(0.62, 1.0); mid = tie + t * l * 0.55 + g.normal(0, 0.002, 3); tip = tie + unit(t + 0.35 * d * q) * l; P.append(tube([foot, tie, mid, tip], [r, r * 0.95, r * 0.85, r * 0.65], 5, "stem_green" if kind != "rosemary" else "stem_dry"))
        for j in range(per):
            v = 1.0 if j == 0 else 1.0 - (j + 1) // 2 * (0.20 if kind != "parsley" else 0.26) + g.uniform(-0.03, 0.03); o = tie + (tip - tie) * v if v > 0.55 else mid + (tie - mid) * (0.55 - v); turn = b * 1.7 + (j // 2) * math.pi / 2 + (j % 2) * math.pi + g.uniform(-0.35, 0.35); out = np.array([math.cos(turn), math.sin(turn), 0]); dr = unit(t * (1.0 if j == 0 else g.uniform(0.35, 0.8)) + out * (0.35 if j == 0 else 0.9)); nn = unit(np.cross(np.cross(dr, unit(t + 0.2 * out)), dr) + g.normal(0, 0.12, 3)); nn = unit(nn - dr * (nn @ dr)); nm, A = pics[0 if (j == 1 or j == 2) or (j == 0 and i % 2) else 1] if g.random() < 0.86 else pics[1]; A = A * g.uniform(0.82, 1.10); P.append(blade(nm, A, o - dr * 0.001, dr, nn, g, {"basil": 0.0075, "mint": 0.0045, "parsley": 0.0035}[kind] * A / 0.046, g.uniform(0.05, 0.22), g.random() < 0.5))
        if kind == "rosemary": A = 0.115 * g.uniform(0.8, 1.12); h = A / math.sqrt(2); nn = unit(np.array([math.cos(b), math.sin(b), 0.5]) + g.normal(0, 0.4, 3)); nn = unit(nn - t * (nn @ t)); s = np.cross(nn, t); m0 = tip + t * h * 0.98; o = len(V); fo = g.uniform(0.05, 0.25) * A; V += [tip - t * 0.004, m0 - s * h - nn * fo, tip + t * h * 2, m0 + s * h - nn * fo]; F += [[o, o + 1, o + 2], [o, o + 2, o + 3]]; c, w, e = 3 if i % 5 == 4 else int(g.integers(0, 3)), 2, 0.002; U = np.array([(c / 4 + e, 1 - (w + 1) / 4 + e), ((c + 1) / 4 - e, 1 - (w + 1) / 4 + e), ((c + 1) / 4 - e, 1 - w / 4 - e), (c / 4 + e, 1 - w / 4 - e)]); UV += [U[[0, 1, 2]], U[[0, 2, 3]]]
    if V: P.append(Mesh(V, F, UV, "green_herb_leaf"))
    P.append(band()); m = join(P); m.turn(rot("y", 88)); m.V[:, 2] *= np.where(m.V[:, 0] > 0.01, 0.60, 1.0); z = m.V[:, 2]; m.V[:, 2] = np.maximum(z, -0.0105 - 0.012 * smooth(0.0, 0.09, m.V[:, 0]) + 0.0012 * noise(m.V, 210, 5)); return Item(m.drop(), f"bunch of {kind}", 0.045, "food_soft", "hull")

# ------------------------------------------------------------------ bread
LOAF_X = np.concatenate([[0.012, 0.028, 0.05, 0.075, 0.10, 0.13], np.linspace(0.16, 0.84, 38), [0.87, 0.90, 0.925, 0.95, 0.972, 0.988]])
CAKE_T = np.concatenate([[0.012, 0.05, 0.09, 0.125], np.linspace(0.15, 0.85, 44), [0.875, 0.91, 0.95, 0.988]])
_loaf = {}
def loaf_mesh(which="sour"):
    if which not in _loaf: _loaf[which] = mark(globe(pm.f_loaf, 0, LOAF_X, "crust", "x", th=pm.loaf_columns(LOAF_X)), 0) if which == "sour" else mark(globe(pm.f_cake, 0, CAKE_T, "crust_cake", "x", th=pm.cake_columns()), 0)
    return _loaf[which].copy()
TOAST = {"name": "slice of bread", "behavior": ["cuttable", "toastable"], "states": ["produce_bread", "produce_toast"]}
def bread(seed=0, kind="whole", x=0.040, t=0.0115):
    """Country sourdough, 24 x 15 x 10 cm. kind: whole, cut (everything left of x, the cut face looks to +x), slice (lying, thickness t, cut at x), heel (the end piece, lying on its cut face)."""
    g = G(41, seed); m = loaf_mesh(); at = (g.uniform(-0.004, 0.004), g.uniform(0.0, 0.012)); face = dict(face="crumb", mode="patch", rim=("crust_edge", RIM["bread"]), relief=pm.crumb_depth)
    if kind == "whole": return food(m.drop(), "loaf of bread", "bread", slice=TOAST)
    if kind == "cut": m = keep(m, knife(m, (1, 0, 0), x, at=at, **face)); return food(m.drop(), "loaf of bread", "bread", slice=TOAST)
    if kind == "heel": m = keep(m, knife(m, (-1, 0, 0), -x, at=at, **face)); return food(rest(m, rot("y", -90)), "heel of bread", "bread", slice=TOAST)
    m = knife(knife(m, (1, 0, 0), x, at=at, **face), (-1, 0, 0), t - x, at=(at[0] + 0.002, at[1]), **face); m.pole = 0; m.marks = loaf_mesh().marks; m.V = m.V + 0.0006 * np.stack([noise(m.V, 30, 2 + seed), 0 * m.V[:, 0], 0 * m.V[:, 0]], 1); return sliced(rest(m, rot("y", 90 if seed % 2 else -90)))
def slab(m, n=12):
    """Collider of a flat thing with rough sides: the outline seen from above with an even underside and an even top. A hull of the rough faces has only tiny facets, on which another slice tips over."""
    a = 2 * np.pi * (np.arange(n) + 0.5) / n; w = np.ptp(m.V[:, :2], axis=0); P = m.V[np.argmax((m.V[:, :2] / w) @ np.stack([np.cos(a), np.sin(a)]), axis=0), :2]; P = P[[i for i in range(n) if np.linalg.norm(P[i] - P[i - 1]) > 1e-4]]; k = len(P); t = float(np.quantile(m.V[m.V[:, 2] > m.V[:, 2].max() * 0.9, 2], 0.8))
    V = np.concatenate([np.c_[P, np.zeros(k)], np.c_[P, np.full(k, t)]]); F = [(0, i + 1, i) for i in range(1, k - 1)] + [(k, k + i, k + i + 1) for i in range(1, k - 1)] + [q for i in range(k) for j in [(i + 1) % k] for q in ((i, j, k + j), (i, k + j, k + i))]; return Mesh(V, F, np.zeros((len(F), 3, 2)), "produce_skin")
def sliced(m): i = food(m, "slice of bread", "bread", slice=TOAST); i.col, i.cols = "compound", [("hull", slab(m))]; i.hs.update(behavior=TOAST["behavior"], states=TOAST["states"]); return i
CAKE_SLICE = {"name": "slice of blueberry cake"}
def cake(seed=0, kind="cut", x=0.074, t=0.021):
    """Lemon blueberry loaf from the pan, 21 x 11 x 8 cm. kind: whole, cut (one end is gone), slice (lying), end (the end piece)."""
    m = loaf_mesh("cake"); g = G(42, seed); at = (g.uniform(-0.020, 0.020), 0.0); face = dict(face="crumb_cake", mode="patch", rim=("crust_edge", RIM["cake"]))
    if kind == "whole": return food(m.drop(), "blueberry cake", "cake", slice=CAKE_SLICE)
    if kind == "cut": return food(keep(m, knife(m, (1, 0, 0), x, at=at, **face)).drop(), "blueberry cake", "cake", slice=CAKE_SLICE)
    if kind == "end": return food(rest(keep(m, knife(m, (-1, 0, 0), -x, at=at, **face)), rot("y", -90)), "end of the blueberry cake", "cake")
    M = m; m = keep(M, knife(knife(M, (1, 0, 0), x, at=at, **face), (-1, 0, 0), t - x, at=at, **face)); return food(rest(m, rot("y", 90 if seed % 2 else -90)), "slice of blueberry cake", "cake")
def croissant(seed=0, n=11):
    """With a few flakes of the crust, 3 to 8 mm, that came loose at one end."""
    g = G(43, seed); m = mark(scan("croissant", g.uniform(0.92, 1.05)), 0); v = m.volume(); rest(m); a, b, c = (m.V[m.F[:, i]] for i in range(3)); N = np.cross(b - a, c - a); area = np.linalg.norm(N, axis=1); N = N / np.maximum(area, 1e-12)[:, None]; w = area * (N[:, 2] > 0.15); uv = np.array(pm._S["croissant"]["uv"], float).reshape(-1, 3, 2); out = []
    for f in g.choice(len(w), n, replace=False, p=w / w.sum()): o = (a[f] + b[f] + c[f]) / 3; t = unit(np.cross(N[f], (0, 0, 1.0)) + 0.2 * g.normal(0, 1, 3)); t = unit(t - N[f] * (t @ N[f])); s = np.cross(N[f], t); l, k = g.uniform(0.003, 0.008), g.uniform(0.0018, 0.0042); V, S = np.meshgrid(np.linspace(0, 1, 4), np.array([-0.5, 0, 0.5]), indexing="ij"); S = S * (1 - 0.45 * V + 0.25 * g.uniform(-1, 1, V.shape)); z = 0.0001 + g.uniform(0.0008, 0.0024) * V ** 1.7 - 0.0004 * np.abs(S); q = uv[f].mean(0); e = 0.012; out.append(sheet(o + s * (V * l)[..., None] + t * (S * k)[..., None] + N[f] * z[..., None], "croissant", sub=(q[0] - e, q[1] - e, q[0] + e, q[1] + e), both=True))
    return food(keep(m, join(m, out)), "croissant", "bread", rho="croissant", mass=v * RHO["croissant"])
def bun(seed=0): m = mark(scan("bun_" + "ab"[seed % 2]), 0); return food(rest(m), "bun", "bread", rho="bun")

# ------------------------------------------------------------------ eggs
EGG = {"brown": "egg_brown", "white": "egg_white", "cream": "egg_cream"}
def egg_mesh(kind, g): kx, kz = g.uniform(0.97, 1.02), g.uniform(0.96, 1.03); return globe(pm.f_egg, 24, 16, EGG[kind]).scale((kx, kx, kz))
def egg(seed=0, kind="brown", standing=False):
    """Lying, or standing with the thin end down as in the carton (z = 0 is the lowest point)."""
    g = G(51, seed); m = egg_mesh(kind, g); m.turn(rot("z", g.uniform(0, 360)))
    if standing: m.turn(rot("x", 180)); m.drop()
    else: rest(m, rot("x", 88))
    return Item(m, "egg", m.volume() * RHO["egg"], "food_hard", "hull", hs={"rolls": True})
PITCH, CARTON = 0.0475, (0.300, 0.106, 0.036)                         # cups 47.5 mm apart, long side, short side, height of the lower half
SEAT = 0.0070                                                         # lowest point of an egg above the table
def cup(i): return ((i % 6 - 2.5) * PITCH, (i // 6 - 0.5) * PITCH)
def tray_z(x, y):
    """Upper side of the lower half: every cup follows the egg 1.1 mm away, saddles between the cups, posts where four of them meet."""
    cx = (np.clip(np.round(x / PITCH + 2.5), 0, 5) - 2.5) * PITCH; cy = np.where(y > 0, 0.5, -0.5) * PITCH; d = np.hypot(x - cx, y - cy); e = SEAT + 0.0286 - 0.0286 * np.sqrt(np.maximum(1 - (np.minimum(d, 0.0215) / 0.0228) ** 2, 0)); z = np.maximum(e - 0.0011, 0.0050); inner = np.abs(x) < 2.6 * PITCH; post = smooth(0.0255, 0.0325, d) * (np.abs(y) < 0.012) * inner; rim = smooth(0.0450, 0.0490, np.abs(y)) + smooth(0.1415, 0.1455, np.abs(x)); return np.maximum(z, 0.0245 * smooth(0.0205, 0.0230, d)) + 0.019 * post + (CARTON[2] - 0.0245) * np.clip(rim, 0, 1) * smooth(0.0205, 0.024, d)
def egg_carton(seed=0, open=0.0):
    """Pulp carton for a dozen, 30 x 10.6 x 7 cm, lid with a hinge at the back. The eggs are things of their own: egg(standing=True) at cup(i), SEAT."""
    L, W, h = CARTON; nx, ny = 76, 28; X, Y = np.meshgrid(np.linspace(-L / 2 + 0.0035, L / 2 - 0.0035, nx), np.linspace(-W / 2 + 0.0035, W / 2 - 0.0035, ny)); Z = tray_z(X, Y); up = Mesh(np.stack([X, Y, Z], -1).reshape(-1, 3), sheet(np.stack([X, Y, Z], -1), "white").F, np.zeros((2 * (nx - 1) * (ny - 1), 3, 2)), "x")
    ring = np.concatenate([np.arange(nx), np.arange(2, ny + 1) * nx - 1, np.arange(ny * nx - 2, (ny - 1) * nx - 1, -1), np.arange((ny - 2) * nx, 0, -nx)]); k = len(ring); base = up.V[ring]; V = [up.V]; F = [up.F]; prev = ring; n0 = len(up.V)                                                                                      # skirt: over the rolled rim, down the wall to the foot, then the floor
    for grow, z in ((0.0035, h), (0.0035, h - 0.0016), (0.0012, h - 0.0030), (-0.0020, 0.018), (-0.0050, 0.0015), (-0.0075, 0.0)): q = base.copy(); q[:, 0] = np.clip(np.sign(q[:, 0]) * np.minimum(np.abs(q[:, 0]), L / 2 - 0.0035) * (1 + grow / (L / 2)), -L, L); q[:, 1] = q[:, 1] * (1 + grow / (W / 2)); q[:, 2] = z; now = np.arange(k) + n0; n0 += k; V.append(q); j = np.roll(np.arange(k), -1); F += [np.stack([prev, now, now[j]], 1), np.stack([prev, now[j], prev[j]], 1)]; prev = now
    V.append(np.array([[0, 0, 0.0]])); F.append(np.stack([np.full(k, n0), prev[np.roll(np.arange(k), -1)], prev], 1)); F = np.concatenate(F); m = Mesh(np.concatenate(V), F, np.zeros((len(F), 3, 2)), "x"); raw(m, "produce_pulp")
    H = 0.0335; lid = shell((L, W, H), 0.0075, 0.0016, 0.022, "white", open_="-z", taper=0.004); lid.V[:, 2] += 0.0008 * noise(lid.V, 30, 5 + seed) * smooth(0.02, 0.033, lid.V[:, 2]); raw(lid, "produce_pulp"); lab = []
    def label(name, w, hh, o, r, u, n, off=0.0004): q, p = np.linspace(-0.5, 0.5, 9) * w, np.linspace(-0.5, 0.5, 5) * hh; B, A = np.meshgrid(p, q, indexing="ij"); O = np.asarray(o, float) + np.asarray(r, float) * A.reshape(-1, 1) + np.asarray(u, float) * B.reshape(-1, 1); n = np.asarray(n, float); t = ray(lid, O + n * 0.05, -n); lab.append(sheet((O + n * (0.05 - t + off)[:, None]).reshape(5, 9, 3), name))
    label("eggs_top", 0.270, 0.0788, (0, 0, H), (1, 0, 0), (0, 1, 0), (0, 0, 1)); label("eggs_front", 0.262, 0.0218, (0, -W / 2, 0.0150), (1, 0, 0), (0, 0, 1), (0, -1, 0)); label("eggs_side", 0.076, 0.0190, (L / 2, 0, 0.0145), (0, 1, 0), (0, 0, 1), (1, 0, 0)); lid = join(lid, lab); lid.move(0, -W / 2, 0.0003)                                                     # origin of the lid = its hinge at the back edge
    cols = [("box", (0.284, 0.090, SEAT - 0.0006), (0, 0, (SEAT - 0.0006) / 2), (0, 0, 0))] + [("box", (0.0026, 0.094, 0.021), (i * PITCH, 0, 0.0135), (0, 0, 0)) for i in range(-2, 3)] + [("box", (0.286, 0.0026, 0.021), (0, 0, 0.0135), (0, 0, 0))] + [("box", (0.0030, 0.104, 0.033), (s * 0.1475, 0, 0.0185), (0, 0, 0)) for s in (-1, 1)] + [("box", (0.292, 0.0030, 0.033), (0, s * 0.0505, 0.0185), (0, 0, 0)) for s in (-1, 1)]
    lc = [("box", (0.292, 0.098, 0.0020), (0, -W / 2, H - 0.0010), (0, 0, 0))] + [("box", (0.0020, 0.100, 0.029), (s * 0.1475, -W / 2, 0.0160), (0, 0, 0)) for s in (-1, 1)] + [("box", (0.290, 0.0020, 0.029), (0, y, 0.0160), (0, 0, 0)) for y in (-W + 0.0020, -0.0020)]
    kid = Item(lid, "lid", 0.026, "cardboard", "compound", lc, at=(0, W / 2, h), joint={"joint": "hinge", "axis": "-x", "min": 0, "max": 172, "open": open, "name": "egg carton", "feel": "lid", "part": "lid"}); return Item(m, "egg carton", 0.036, "cardboard", "compound", cols, kids=[kid])

# ------------------------------------------------------------------ cheese and butter
def cheese(seed=0, kind="cheddar"):
    """cheddar: half eaten block in its printed film, cut end to +x. slice: thin, lying. parmesan: wedge with rind and the label of the market. cube: for a salad."""
    g = G(61, seed)
    if kind == "slice": m = mark(block((0.052, 0.033, 0.0030), 0.0008, 0.0085, "cheddar_f", lambda V: V + np.stack([0 * V[:, 0], 0 * V[:, 0], 0.0010 * np.sin(V[:, 0] * 60 + seed)], 1)), 0); return food(m.drop(), "slice of cheddar", "cheddar")
    if kind == "cube": m = mark(block((0.013, 0.013, 0.013), 0.0006, 0.012, "cheddar_f"), 0); return food(m.drop(), "cube of cheddar", "cheddar", knifed=False)
    if kind == "parmesan":
        L, B, H = 0.080, 0.054, 0.066
        def f(V): x = V[:, 0] / L + 0.5; w = 0.05 + 0.95 * x; side = smooth(0.55, 1.0, np.abs(V[:, 1]) / (B / 2)); y = V[:, 1] * w; X = V[:, 0] + 0.007 * smooth(0.9, 1, x) * (1 - (y / (B / 2)) ** 2); k = 0.0040 * fbm(V, 55, 3, seed) + 0.0016 * noise(V, 170, seed + 1) - 0.0018 * np.maximum(noise(V, 320, seed + 2), 0) * smooth(0.70, 0.98, 2 * np.abs(V[:, 2]) / H); return np.stack([X, y + np.sign(V[:, 1]) * k * side * smooth(0.02, 0.2, x), V[:, 2]], 1)
        m = mark(block((L, B, H), 0.0016, 0.0056, "parmesan_f", f, sides={"x": "rind", "z": "rind"}), 0); T = m.V[m.F]; n_ = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); mid_ = T.mean(1); band = (np.abs(n_[:, 1]) > 0.7 * np.linalg.norm(n_, axis=1)) & ((mid_[:, 0] > L / 2 - 0.0070) | (mid_[:, 2] > H / 2 - 0.0070)); uv, mt = patch(T[band][..., [0, 2]] + (0.05, 0.035), "rind"); m.UV[band] = uv; m.MI[band] = m.slot(mt); m.drop(); v = m.volume(); w, hh = 0.050, 0.0375; q, p = np.linspace(-0.5, 0.5, 5) * w, np.linspace(-0.5, 0.5, 5) * hh; Bq, A = np.meshgrid(p, q, indexing="ij"); O = np.stack([A.ravel() + 0.012, np.full(A.size, -0.2), Bq.ravel() + H / 2 + 0.004], 1); t = ray(m, O, (0, 1.0, 0)); i = np.array(O + np.array([0, 1.0, 0]) * (t - 0.0003)[:, None]); i[:, 1] = np.minimum(i[:, 1], np.polyval(np.polyfit(i[:, 0], i[:, 1], 1), i[:, 0]) - 0.0004); return food(keep(m, join(m, sheet(i.reshape(5, 5, 3), "parmesan_label"))), "parmesan", "parmesan", mass=v * RHO["parmesan"])
    L, B, H = 0.078, 0.055, 0.034; m = mark(block((L, B, H), 0.0018, 0.0085, "cheddar", lambda V: V - np.stack([0.0024 * np.maximum(noise(V, 260, 7 + seed) + 0.15, 0) * smooth(L / 2 - 0.004, L / 2 - 0.0005, V[:, 0]) * np.maximum(smooth(0.80, 1.0, 2 * np.abs(V[:, 1]) / B), smooth(0.72, 1.0, 2 * np.abs(V[:, 2]) / H)), 0 * V[:, 0], 0 * V[:, 0]], 1), sides={"x": "cheddar_f"}), 0); v = m.volume(); m.move(z=H / 2 + 0.0009); cut_ = 0.020                                                                                  # film: a sleeve 0.8 mm outside, torn 20 mm before the cut end
    a = np.linspace(0, TAU, 41); c, s = np.cos(a), np.sin(a); e = 9.0; r = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e); y, z = r * c * (B / 2 + 0.0008), r * s * (H / 2 + 0.0008); X = [-L / 2 - 0.0009, -L / 2 + 0.012, -0.012, 0.004, L / 2 - cut_]; rows = []
    for j, x in enumerate(X): tear = (0.0045 * noise(np.stack([y * 1.0, z, 0 * y + 0.3], -1), 170, 9 + seed) if j == 4 else 0) + 0.0; lift = 1 + (0.030 + 0.035 * noise(np.stack([y, z, 0 * y], -1), 120, 4)) * (j == 4) + 0.010 * (j == 3); rows.append(np.stack([np.full_like(y, x) + tear, y * lift, np.maximum(z * lift, -H / 2 - 0.0009)], -1))
    S = np.array(rows).transpose(1, 0, 2); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))]); U = np.stack([np.tile((np.array(X) + L / 2) / 0.105, (41, 1)), np.tile(((d - d[10]) / 0.060 + 0.5)[:, None], (1, 5))], -1)
    lab = sheet(S[::-1], "cheddar_label", uv=np.clip(np.stack([U[::-1, :, 0], np.abs((U[::-1, :, 1] + 1) % 2 - 1)], -1), 0.01, 0.99), both=True); end = globe_end(y, z, -L / 2 - 0.0009); lab.move(z=H / 2 + 0.0009); end.move(z=H / 2 + 0.0009); m = keep(m, join(m, lab, end)); m.floor(); return food(m, "cheddar", "cheddar", mass=v * RHO["cheddar"])
def globe_end(y, z, x):
    """Folded end of the film."""
    n = len(y) - 1; V = np.concatenate([np.stack([np.full(n, x), y[:-1], z[:-1]], 1), [[x - 0.0012, 0, 0]]]); i = np.arange(n); F = np.stack([np.full(n, n), (i + 1) % n, i], 1); uv, m = patch(V[F][..., 1:] + 0.025, "film"); return Mesh(V, F, uv, m)
def butter(seed=0, kind="open", L=0.066):
    """open: the rest of a stick on its unfolded paper, tablespoon marks on the outside. stick: wrapped. pat: one tablespoon."""
    B = 0.0320
    if kind == "pat": m = mark(block((0.0148, B, B), 0.0016, 0.012, "butter"), 0); return food(rest(m, rot("y", 90)), "pat of butter", "butter")
    if kind == "stick":
        m = mark(block((0.121, B + 0.0006, B + 0.0006), 0.0022, 0.0135, "butter"), 0); v = m.volume(); a, b, c = (m.V[m.F[:, i]] for i in range(3)); n = np.cross(b - a, c - a); T = m.V[m.F]; k = np.abs(n).argmax(1); u = np.clip(T[..., 0] / 0.121 + 0.5, 0, 1); W = np.zeros(T.shape[:2]); p = B / 2
        for f, (ax, sg, base) in enumerate(((1, -1, 0), (2, 1, 1), (1, 1, 2), (2, -1, 3))): on = (k == ax) & (np.sign(n[:, ax]) == sg); w = T[..., 2] if ax == 1 else T[..., 1]; W[on] = 1 - (base + 0.5 - np.clip(w[on] * (1 if sg * (1 if ax == 1 else 1) else 1) / (2 * p), -0.49, 0.49) * (1 if (ax, sg) in ((1, -1), (2, 1)) else -1)) / 4
        ends = k == 0; W[ends] = 0.985; u = np.where(ends[:, None], 0.02 + 0.9 * (T[..., 1] / B + 0.5), u); m.UV, mt = to_cell(np.stack([u, W], -1), "butter_wrap"); m.mats = [mt]; m.MI[:] = 0; return food(m.drop(), "stick of butter", "butter", mass=v * RHO["butter"])
    m = mark(block((L, B, B), 0.0020, 0.011, "butter", lambda V: V + np.stack([0.0012 * noise(V, 60, 3) * (V[:, 0] > L / 2 - 0.004), 0 * V[:, 0], -0.0008 * smooth(0.0, 0.016, V[:, 2]) * noise(V, 45, 5) + np.sign(V[:, 2]) * smooth(L / 2 - 0.005, L / 2, V[:, 0]) * smooth(0.86, 1.0, 2 * np.abs(V[:, 2]) / B) * (0.0009 + 0.0011 * noise(V, 170, 9))], 1)), 0); v = m.volume(); m.floor(); m.move(x=0.121 / 2 - L / 2 - 0.004, z=0.0008)
    path = [(-0.0580, 0.0060), (-0.0500, 0.0120), (-0.0350, 0.0250), (-0.0225, 0.0140), (-0.0178, 0.0012), (-0.0160, 0.0003), (0.0, 0.0003), (0.0160, 0.0003), (0.0180, 0.0014), (0.0255, 0.0165), (0.0300, 0.0290), (0.0310, 0.0330)]; Q = np.array(path); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); xs = np.linspace(-0.5, 0.5, 9) * 0.121          # paper: down the left side, under the butter, up the right side
    S = np.array([[(x, y + 0.0024 * noise(np.array([x, y, z]), 55, seed) * (z > 0.004), max(0.0003, z + 0.0030 * noise(np.array([x, y, z]), 48, seed + 2) * (z > 0.004))) for y, z in path] for x in xs]).transpose(1, 0, 2)[::-1]; vv = 1 - d[::-1] / 0.128; uu = np.linspace(0.005, 0.995, 9); U = np.stack(np.meshgrid(uu, vv), -1); inside = sheet(S[::-1], "film"); outside = sheet(S, "butter_wrap", uv=np.clip(U, 0.004, 0.996))
    m = keep(m, join(m, inside, outside)); m.floor(); return food(m, "butter", "butter", mass=v * RHO["butter"] + 0.002)

# ------------------------------------------------------------------ cut things
def halves_of(kind, k=1.0, seed=0):
    """(whole thing with its poles along z, picture across, picture along)."""
    if kind == "orange": m = globe(lambda A, T: pm.f_orange(A, T, 0.0385 * k), 44, pm.ORANGE_T, "orange")
    elif kind == "tomato": m = globe(lambda A, T: pm.f_tomato(A, T, 0.0335 * k, 5, seed), 44, 24, "tomato")
    else: m = scan({"onion_red": "onion_red"}.get(kind, kind), k)
    return mark(m, 2)
def framed(m, n, d, name, up, turn=0.0):
    """Cut where the picture stays where it is in the fruit."""
    c = m.marks[0]; E = m.marks[1:] - c; n = unit(n); up = unit(np.asarray(up, float) - n * (np.asarray(up, float) @ n)); r = np.cross(up, n); reach = lambda q: float(np.sqrt(((E @ q) ** 2).sum())); return keep(m, knife(m, n, d, name, "frame", centre=c, axes=(r, up), radii=(reach(r), reach(up)), turn=turn))
def grains(m, g):
    """The seeds of a pomegranate on its cut face, where the picture has them: 8 to 11 mm, every one pressed flat by its neighbours in another way, standing 3 to 5 mm out."""
    import json, os
    with open(os.path.join(pm._HERE, "_data", "arils.json"), encoding="utf-8") as f: A = json.load(f)["a"]
    ring, c, e1, e2 = m.cuts[0]; mid = m.V[c]; n = unit(np.cross(e1, e2)); D = m.V[ring] - mid; w = np.arctan2(D @ e2, D @ e1); o = np.argsort(w); r = np.linalg.norm(D, axis=1)[o]; w = w[o]; out = []
    for x, y, s in A:
        R0 = float(np.interp(math.atan2(y, x), w, r, period=TAU)); ax = np.array([0.0041, 0.0038, 0.0052]) * s * g.uniform(0.94, 1.06, 3); K = [unit(q) for q in g.normal(0, 1, (int(g.integers(4, 7)), 3))]; H = g.uniform(0.66, 0.86, len(K))
        def f(a, t):
            P = np.stack([np.sin(math.pi * t) * np.cos(a), np.sin(math.pi * t) * np.sin(a), -np.cos(math.pi * t) * (1 - 0.10 * np.cos(math.pi * t))], -1)
            for k, h in zip(K, H): P = P - k * np.maximum(P @ k - h, 0)[..., None]
            return P * ax
        q = globe(f, 7, 4, "aril"); q.turn(rot("x", g.uniform(20, 75)) @ rot("z", g.uniform(0, 360))); q.turn(rot("z", g.uniform(0, 360))); q.V = mid + np.outer(q.V[:, 0], e1) + np.outer(q.V[:, 1], e2) + np.outer(q.V[:, 2] + g.uniform(0.0004, 0.0016), n) + (e1 * x + e2 * y) * R0; out.append(q)
    return join(out)
def half(seed=0, kind="lemon", way="across", face="up"):
    """Half a fruit. way: across the poles (star, wheel) or along them. face: up (rocks on its round side, as it comes to rest) or down (flat on the board)."""
    f = "onion" if kind == "onion_red" else kind; g = G(71, seed); m = halves_of(kind, g.uniform(0.95, 1.03), seed); m.turn(rot("z", g.uniform(0, 360))); n = np.array([0, 0, 1.0]) if way == "across" else np.array([1.0, 0, 0]); d = float(m.marks[0] @ n) + g.uniform(-0.002, 0.002); _, x, l = FACE[kind]; m = keep(m, knife(m, n, d, x, "disc", turn=g.uniform(0, 360))) if way == "across" else framed(m, n, d, l, (0, 0, 1)); v = m.volume()
    if kind == "pomegranate" and way == "across": m = keep(m, join(m, grains(m, g)))
    R = np.eye(3) if way == "across" else rot("y", -90); R = R if face == "up" else rot("x", 180) @ R; m.turn(rot("z", g.uniform(0, 360)) @ R); rest(m); return food(m, f"half a{'n' if f in ('onion', 'apple', 'orange', 'avocado') else ''} {f}", kind, rho=f, mass=v * RHO[f])
def wedge(seed=0, kind="lemon", n=6):
    """One of n wedges, lying on one cut face."""
    g = G(72, seed); m = halves_of(kind, g.uniform(0.95, 1.03), seed); _, x, l = FACE[kind]; a = TAU / n; m.turn(rot("z", g.uniform(0, 360))); c = m.marks[0]; n1, n2 = np.array([0, -1.0, 0]), np.array([-math.sin(a), math.cos(a), 0]); m = framed(m, n1, float(c @ n1), l, (0, 0, 1)); m = framed(m, n2, float(c @ n2), l, (0, 0, 1)); f = "onion" if kind == "onion_red" else kind; return food(rest(m, rot("x", -90) if seed % 2 else rot((math.cos(a), math.sin(a), 0), 90)), f"{f} wedge", kind, rho=f)
def wheel(seed=0, kind="lemon", t=0.006, at=0.0):
    """Slice across the poles, lying. at: height of the cut above the middle."""
    g = G(73, seed); m = halves_of(kind, g.uniform(0.95, 1.03), seed); f = "onion" if kind == "onion_red" else kind; x = FACE[kind][1]; c = float(m.marks[0][2]) + at; w = g.uniform(0, 360); M = m; m = knife(M, (0, 0, 1), c + t / 2, x, "disc", turn=w); m = keep(M, knife(m, (0, 0, -1), t / 2 - c, x, "disc", turn=-w)); m.turn(rot("x", 180 * (seed % 2))); return food(rest(m), f"slice of {f}", kind, rho=f, knifed=t > 0.003)
def coin(seed=0, kind="carrot", t=0.006, at=0.3):
    """Piece of a carrot, potato or stalk. at: place along it (-0.5 to 0.5)."""
    g = G(74, seed); it = {"carrot": carrot, "potato": potato}[kind](seed); m = it.m; c = m.marks[0]; E = m.marks[1:] - c; p = unit(E[m.pole]); d = float(c @ p) + at * 2 * float(np.linalg.norm(E[m.pole])); x = FACE[kind][1]; w = g.uniform(0, 360); M = m; m = knife(M, p, d + t / 2, x, "disc", turn=w); m = keep(M, knife(m, -p, t / 2 - d, x, "disc", turn=-w)); q = np.cross(p, (0, 0, 1.0)); return food(rest(m, rot(q, 90) if t < 0.02 else None), f"piece of {kind}", kind, mat="food_hard", hs={"rolls": True} if t < 0.02 else None)
def pepper_half(seed=0, kind="red"):
    """Cut along the stem, the hollow side up, seeds taken out."""
    H, R = 0.092, 0.0405; fn = lambda A, T: pm.f_pepper(A, T, R, H, 4, seed); o = mark(globe(fn, 56, 28, "pepper_" + kind), 2); i = globe(fn, 56, 28, "pepper_in").scale(0.895); a = knife(o, (0, 1, 0), 0.0, "pepper_in", "disc"); b = knife(i, (0, 1, 0), 0.0, "pepper_in", "disc"); z = float(top(o, (0, -0.0001))[0]); ra, ca, *_ = a.cuts[0]; rb, cb, *_ = b.cuts[0]; a = drop_fan(a, ca); b = drop_fan(b, cb); b.F, b.UV = b.F[:, ::-1], b.UV[:, ::-1]; na = len(a.V); m = a.copy(); m.add(b); m.cuts = []; ra, rb = list(ra), [na + q for q in rb]; F = bridge(m.V, ra, rb, np.array([0, 1.0, 0])); uv, mt = to_cell(np.full((len(F), 3, 2), 0.5) + 0.02 * (m.V[F][..., [0, 2]] / 0.05), "pepper_in"); m.F = np.concatenate([m.F, F]); m.UV = np.concatenate([m.UV, uv]); m.MI = np.concatenate([m.MI, np.full(len(F), m.slot(mt))]); st = tube([(0, -0.004, z - 0.002), (0, -0.004, z + 0.003), (0.001, -0.005, z + 0.012), (0.003, -0.006, z + 0.024)], [0.0070, 0.0054, 0.0044, 0.0050], 9, "stem_green", caps="stalk_x"); v = pm.tidy(m.copy()).volume(); m = keep(o, join(pm.tidy(m), st)); return food(rest(m, rot("x", 90)), f"half a {kind} pepper", "pepper", mass=v * 950 + 0.006, inside={"produce_skin": "produce_cut"})
def drop_fan(m, c): k = (m.F != c).all(1); m.F, m.UV, m.MI = m.F[k], m.UV[k], m.MI[k]; return m
def bridge(V, ra, rb, n):
    """Band between two outlines of one cut (the outer one and the hollow), as faces that look along n."""
    c = V[ra].mean(0); e1 = unit(np.cross((0, 0, 1) if abs(n[2]) < 0.9 else (0, 1, 0), n)); e2 = np.cross(n, e1); ang = lambda L: np.arctan2((V[L] - c) @ e2, (V[L] - c) @ e1); ccw = lambda L: L if np.sum(np.diff(np.unwrap(np.append(ang(L), ang(L)[0])))) > 0 else L[::-1]; ra, rb = ccw(ra), ccw(rb); s = int(np.argmin(np.linalg.norm(V[rb] - V[ra[0]], axis=1))); rb = rb[s:] + rb[:s]; ta = np.unwrap(np.append(ang(ra), ang(ra)[0])); tb = np.unwrap(np.append(ang(rb), ang(rb)[0])); tb += TAU * round((ta[0] - tb[0]) / TAU); F = []; i = j = 0
    while i < len(ra) or j < len(rb):
        if j >= len(rb) or (i < len(ra) and ta[i + 1] <= tb[j + 1]): F.append([ra[i], ra[(i + 1) % len(ra)], rb[j % len(rb)]]); i += 1
        else: F.append([ra[i % len(ra)], rb[(j + 1) % len(rb)], rb[j]]); j += 1
    return np.array(F)
def avocado_half(seed=0, stone=True):
    """Cut lengthwise, the cut face up: with the stone, or with the smooth hollow where it was."""
    g = G(76, seed); k = g.uniform(0.95, 1.04); m = halves_of("avocado", k); m.turn(rot("z", 25)); m = mark(m, 2); m = framed(m, (0, 1, 0), 0.0, "avocado_l", (0, 0, 1)); ring, c, e1, e2 = m.cuts[0]; o = np.array([0, 0, PIT[1] * k]); r = PIT[0] * k * 1.02; m = drop_fan(m, c); n = np.array([0, 1.0, 0]); D = m.V[ring] - o; w = np.arctan2(D @ e2, D @ e1); E = m.marks[1:] - m.marks[0]; reach = lambda q: float(np.sqrt(((E @ q) ** 2).sum())); R1, R2 = reach(e1), reach(e2); rows = [list(ring)]; V = [m.V]; nv = len(m.V); K = len(ring)
    for f in (0.0, 0.35, 0.68, 0.90): cs, sn = math.cos(f * math.pi / 2), math.sin(f * math.pi / 2); V.append(o + np.outer(np.cos(w), e1) * r * cs + np.outer(np.sin(w), e2) * r * 1.10 * cs - n * r * 0.96 * sn); rows.append([nv + i for i in range(K)]); nv += K
    V.append((o - n * r * 0.96)[None]); V = np.concatenate(V); F = []
    for A, B in zip(rows, rows[1:]):
        for i in range(K): j = (i + 1) % K; F += [[A[i], A[j], B[j]], [A[i], B[j], B[i]]]
    F += [[rows[-1][i], rows[-1][(i + 1) % K], nv] for i in range(K)]; F = np.array(F); q = V[F] - m.marks[0]; U = np.stack([q @ e1 / R1, q @ e2 / R2], -1); l = np.maximum(np.linalg.norm(U, axis=-1, keepdims=True), 1.0); uv, mt = to_cell(U / l * 0.5 * DISC + 0.5, "avocado_l"); a = V[F[0]]
    if np.cross(a[1] - a[0], a[2] - a[0]) @ n < 0: F = F[:, ::-1]; uv = uv[:, ::-1]
    M = m; m = Mesh(V, np.concatenate([M.F, F]), np.concatenate([M.UV, uv]), M.mats); m.MI = np.concatenate([M.MI, np.full(len(F), m.slot(mt))]); keep(M, m); v = m.volume()
    if stone: p = pit(k, PIT[0] * 0.985); p.V[:, 1] += 0.0008; m = keep(M, join(m, p))
    return food(rest(m, rot("x", 90)), "half an avocado", "avocado", mass=v * RHO["avocado"] + (0.028 if stone else 0), inside={"produce_scan_b": "produce_cut", "produce_cut": "produce_cut", "produce_skin": "produce_skin"})

# ------------------------------------------------------------------ what is left over
def finer(m):
    """Every triangle in four."""
    e = np.sort(np.concatenate([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.reshape(-1); n, f = len(m.V), len(m.F); a, b, c = inv[:f] + n, inv[f:2 * f] + n, inv[2 * f:] + n; V = np.concatenate([m.V, m.V[u].mean(1)]); A, B, C = m.F.T; U = m.UV; ab, bc, ca = (U[:, 0] + U[:, 1]) / 2, (U[:, 1] + U[:, 2]) / 2, (U[:, 2] + U[:, 0]) / 2
    F = np.concatenate([np.stack(x, 1) for x in ((A, a, c), (a, B, b), (c, b, C), (a, b, c))]); uv = np.concatenate([np.stack(x, 1) for x in ((U[:, 0], ab, ca), (ab, U[:, 1], bc), (ca, bc, U[:, 2]), (ab, bc, ca))]); r = Mesh(V, F, uv, m.mats); r.MI = np.tile(m.MI, 4); r.marks = m.marks; return r
def bitten_apple(seed=0):
    """Two bites and a half, already a little brown."""
    m = mark(scan("apple", 0.97), 2); p = m.pole; m = finer(m); m.pole = p; c = m.marks[0]; hit = np.zeros(len(m.V), bool)
    for a, z, r, out in ((-90, 0.006, 0.0190, 0.0385), (-52, -0.004, 0.0180, 0.0395), (-118, -0.010, 0.0165, 0.0415)):
        o = c + np.array([math.cos(math.radians(a)) * out, math.sin(math.radians(a)) * out, z]); D = m.V - o; l = np.linalg.norm(D, axis=1); on = l < r; q = o + unit(D) * r * (1 - 0.035 * np.abs(np.sin(np.arctan2(D[:, 2], D[:, 0]) * 7)))[:, None]; inside = np.linalg.norm(q - c, axis=1) < np.linalg.norm(m.V - c, axis=1) + 1e-4; m.V = np.where((on & inside)[:, None], q, m.V); hit |= on & inside
    f = hit[m.F].sum(1) >= 2; T = m.V[m.F[f]] - c; a = np.arctan2(T[..., 1], T[..., 0]) + math.radians(88); uv, mt = to_cell(np.clip(np.stack([0.60 + a * 0.16, 0.72 + T[..., 2] * 3.0], -1), 0.05, 0.95), "apple_l"); m.UV[f] = uv; m.MI[f] = m.slot(mt); m.turn(rot("z", seed * 77.0)); return food(rest(m), "bitten apple", "apple", mat="food_soft")
def peel(seed=0):
    """Piece of orange peel, 3.5 mm thick, white inside, lying with the white side down or up."""
    g = G(81, seed); R, t = 0.0385, 0.0034; I, J = 9, 9; a, b = g.uniform(0.55, 0.85), g.uniform(0.7, 1.15); S, V = np.meshgrid(np.linspace(-1, 1, I), np.linspace(-1, 1, J)); w = 1 + 0.16 * np.sin(np.arctan2(V, S) * 3 + seed) * np.maximum(np.abs(S), np.abs(V)); k = np.sqrt(np.maximum(1 - (S ** 2 + V ** 2) / 2 * 0.55, 0.3)); A, B = S * a * w * k, V * b * w * k; D = np.stack([np.sin(A) * np.cos(B), np.sin(B), np.cos(A) * np.cos(B)], -1); o = sheet(D * R, "peel", sub=(0.05, 0.05, 0.95, 0.95)); i = sheet((D * (R - t))[:, ::-1], "pith", sub=(0.05, 0.05, 0.95, 0.95)); n = len(o.V); m = o.copy(); m.add(i); idx = lambda j, q: j * I + q
    ring = [idx(0, q) for q in range(I)] + [idx(j, I - 1) for j in range(1, J)] + [idx(J - 1, q) for q in range(I - 2, -1, -1)] + [idx(j, 0) for j in range(J - 2, 0, -1)]; inn = [n + (r // I) * I + (I - 1 - r % I) for r in ring]; F = []
    for q in range(len(ring)): p = (q + 1) % len(ring); F += [[ring[p], ring[q], inn[q]], [ring[p], inn[q], inn[p]]]
    F = np.array(F); uv, mt = to_cell(np.full((len(F), 3, 2), 0.5) + 0.3 * D.reshape(-1, 3)[F % n][..., :2], "pith"); m.F = np.concatenate([m.F, F]); m.UV = np.concatenate([m.UV, uv]); m.MI = np.concatenate([m.MI, np.full(len(F), m.slot(mt))]); m.turn(rot("z", g.uniform(0, 360)) @ rot("x", 0 if seed % 3 else 180)); return Item(rest(m), "orange peel", m.volume() * 850, "food_soft", "hull")
FLAKE = {"onion": (("onion_flake", 0.050), ("onion_flake_b", 0.050), ("onion_flake_c", 0.036), ("onion_flake_d", 0.030)), "garlic": (("garlic_flake", 0.036), ("garlic_flake_b", 0.034), ("garlic_flake_c", 0.024))}
def flake(seed=0, kind="onion"):
    """Dry skin, curled as it was on the bulb: 10 to 30 mm radius, light comes through."""
    g = G(82, seed); pict, w = FLAKE[kind][seed % len(FLAKE[kind])]; w = w * g.uniform(0.88, 1.10); r = g.uniform(0.013, 0.030) if kind == "onion" else g.uniform(0.010, 0.018); s = np.linspace(-0.5, 0.5, 11) * w; S, V = np.meshgrid(s, s); a = S / (r * (1 + 0.35 * noise(np.stack([S * 0 + seed, V, 0 * S], -1), 60, seed))); up = g.uniform(-0.3, 0.9); P = np.stack([r * np.sin(a), V, r * np.cos(a) - up * V ** 2 / (2.4 * r) * 0.5 + 0.0016 * noise(np.stack([S, V, 0 * S + seed], -1), 95, seed) + 0.0010 * noise(np.stack([S, V * 0.4, 0 * S + seed], -1), 260, seed + 1)], -1); m = sheet(P, pict); m.mats = ["produce_dry_skin"]; m.turn(rot("z", g.uniform(0, 360)) @ rot("x", 180 * (seed % 3 == 1))); return Item(rest(m), f"{kind} skin", 0.0012, "paper", "hull")
def crumbs(seed=0, n=36, spread=0.09, big=1.0):
    """Crumbs on a surface, one flat piece without collider. Most of them near the middle, a few far away."""
    g = G(83, seed); V, F, UV = [], [], []; O = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); T = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); _, u0, v0, u1, v1 = cell("crumbs")
    for i in range(n): r = spread * abs(g.normal(0, 0.45)); a = g.uniform(0, TAU); s = big * 0.0026 * g.random() ** 2.4 + 0.00035; q = O * g.uniform(0.6, 1.3, (6, 1)) * s @ rot((g.normal(), g.normal(), 1), g.uniform(0, 360)).T; q[:, 2] -= q[:, 2].min(); q += (r * math.cos(a), r * 0.8 * math.sin(a), 0); k = 6 * i; V.append(q); F.append(T + k); c = g.uniform(0.12, 0.88, 2); UV.append(np.stack([u0 + (u1 - u0) * (c[0] + O[T][..., 0] * 0.06), v0 + (v1 - v0) * (c[1] + O[T][..., 1] * 0.06)], -1))
    return Item(Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(UV), "produce_skin"), "crumbs", 0.0, col=None)

KINDS = dict(apple=apple, citrus=citrus, avocado=avocado, kiwi=kiwi, pomegranate=pomegranate, banana=banana, blueberry=blueberry, berry_box=berry_box, tomato=tomato, tomato_vine=tomato_vine, pepper=pepper, onion=onion, garlic=garlic, clove=clove, potato=potato, sweet_potato=sweet_potato, ginger=ginger, carrot=carrot, broccoli=broccoli, lettuce=lettuce, herbs=herbs,
             bread=bread, cake=cake, croissant=croissant, bun=bun, egg=egg, egg_carton=egg_carton, cheese=cheese, butter=butter, half=half, wedge=wedge, wheel=wheel, coin=coin, pepper_half=pepper_half, avocado_half=avocado_half, bitten_apple=bitten_apple, peel=peel, flake=flake, crumbs=crumbs)
def make(thing, seed=0, **p): return KINDS[thing](seed, **p)
