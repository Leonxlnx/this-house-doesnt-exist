"""Herbs of the kitchen window. kind: basil (a supermarket plant, picked on one side), rosemary (woody), thyme (low, hangs over the rim). pot 0 clay with a saucer, 1 white glazed, 2 the black plastic pot it came in. Leaves: green/house_plant."""
from small_home_common import *
_g = f"{hl.ROOT}/blender/assets/green"
if _g not in sys.path: sys.path.append(_g)
import house_plant as HP  # noqa: E402
from green_common import Mesh, rng, cards, tube, unit, UP  # noqa: E402
META = {"id": "herb_pot", "size": [0.13, 0.13, 0.26], "room": "f1_kitchen"}

def picked(M, zc):
    """Front left of the basil: whole leaves whose foot is over zc are gone, the stems end there in a pinched tip. A block of the mesh is one leaf (4 fields wide) or one stem (6 sides)."""
    K = Mesh(); n0 = 0; gone = lambda c: c[..., 0] * 0.8 + c[..., 1] * 0.6 < -0.022
    for V, F, UV, N, mi in zip(M.V, M.F, M.UV, M.N, M.MI):
        F = F - n0; n0 += len(V); mat = M.mats[mi[0]]
        if "stem" in mat.name:
            R = V.reshape(-1, 7, 3).copy(); c = R.mean(1); i = np.flatnonzero(gone(c) & (c[:, 2] > zc))
            if len(i) and i[0] > 0:
                i = i[0]; q = (zc - c[i - 1, 2]) / max(c[i, 2] - c[i - 1, 2], 1e-6); q = min(max(q, 0.1), 1.0); m = c[i - 1] + (c[i] - c[i - 1]) * q; R[i] = m + (R[i] - c[i]) * 0.3; ok = F.max(1) < (i + 1) * 7; V, F, UV, N = R[:i + 1].reshape(-1, 3), F[ok], UV[ok], N[ok]
        else:
            f = V[:5].mean(0)
            if gone(f) and f[2] > zc: continue
        K.add(V, F, UV, N, mat)
    return K

def build(ctx, seed=0, kind="basil", pot=None):
    k = Kit(ctx, seed); root = ctx.root("herb_" + kind); pot = ({"basil": 2, "rosemary": 0, "thyme": 1}[kind] if pot is None else pot) % 3; r, h = [(0.058, 0.102), (0.056, 0.096), (0.054, 0.092)][pot]; G = rng("herb_pot", kind, seed); P = []
    if pot == 0:
        b = r * 0.72; o = hl.lathe("pot", [(0, 0.004), (b * 0.9, 0.004), (b * 0.94, 0), (b, 0.003), (r * 0.895, h * 0.74), (r * 0.985, h * 0.75), (r, h * 0.79), (r, h - 0.003), (r - 0.002, h), (r - 0.0055, h), (r - 0.0065, h - 0.003), (r * 0.80, h * 0.4), (0, h * 0.4)], n=44); k.c(o, "terracotta"); s = hl.lathe("saucer", [(0, 0), (r * 0.80, 0), (r * 0.98, 0.013), (r * 0.95, 0.0145), (r * 0.76, 0.0035), (0, 0.0035)], n=44); k.c(s, "terracotta"); o.location.z = 0.0036; P += [o, s]
    elif pot == 1: P.append(k.c(hl.lathe("pot", [(0, 0.003), (r - 0.014, 0.003), (r - 0.010, 0), (r - 0.004, 0.002), (r - 0.002, 0.010), (r, h - 0.004), (r - 0.0015, h - 0.0008), (r - 0.003, h), (r - 0.0055, h - 0.001), (r - 0.0062, h - 0.004), (r - 0.007, h * 0.45), (0, h * 0.45)], n=44), "white"))
    else:
        b = r * 0.74; P.append(k.c(hl.lathe("pot", [(0, 0.002), (b * 0.8, 0.002), (b * 0.84, 0), (b, 0.0006), (r * 0.93, h - 0.012), (r * 0.985, h - 0.011), (r, h - 0.009), (r, h - 0.001), (r - 0.0012, h), (r - 0.0022, h - 0.001), (r * 0.80, h * 0.4), (0, h * 0.4)], n=44), "blackmatte")); sl = hl.box("stick", (0.018, 0.0008, 0.085), (0.021, 0.020, h + 0.012), None, None, 0, rot=(9, 5, 24)); P.append(k.c(sl, "offwhite"))
    ri = r - 0.0072; z = h - 0.014; s = hl.lathe("soil", [(0, z)] + [(x, z) for x in np.linspace(ri * 0.15, ri, 8)], mat=k.m("liv_soil"), n=30); aim(s, (0, 0, 1)); c = coords(s); q = np.hypot(c[:, 0], c[:, 1]) / ri; c[:, 2] += (0.0030 * noise(c, 60, seed) + 0.0022 * noise(c, 150, seed + 2)) * (1 - q ** 6) + 0.004 * (1 - q * q); set_coords(s, c); P.append(s); M = Mesh(); H = {"basil": 0.245, "rosemary": 0.285, "thyme": 0.175}[kind] * G.uniform(0.92, 1.06)
    if kind == "thyme":
        n = 190; mat = ctx.mat("green_herb_leaf"); b = G.uniform(0, 6.28, n); q = np.sqrt(G.random(n)); o = np.stack([np.cos(b), np.sin(b), 0 * b], 1); t = unit(UP * (1.05 - 0.95 * q ** 2)[:, None] + o * (0.25 + q * 0.95)[:, None] + G.normal(0, 0.22, (n, 3))); a = 0.042 * G.uniform(0.7, 1.2, n); lv = G.random(n); p = o * (ri * (0.75 * q + 0.42 * q ** 3))[:, None] + UP * (h - 0.010) + t * ((H - h) * 0.72 * lv * (1 - 0.45 * q))[:, None]; A_ = (p, t, unit(UP * 0.5 + o * 0.6 + G.normal(0, 0.5, (n, 3))), a, 8 + G.integers(0, 3, n)); B_ = (G.uniform(0.08, 0.3, n), G.uniform(0.0, 0.35, n), unit(o * q[:, None] + UP * 0.8)); fl = G.random(n) < 0.5; dry = G.random(n) < 0.05 + 0.12 * (lv < 0.25)
        for m_, w in ((mat, ~dry), (ctx.mat("green_herb_leaf_old"), dry)): cards(M, *(x[w] for x in A_), m_, *(x[w] for x in B_), 0.35, fl[w], inset=0.002)               # a few dry sprigs low in the plant
        for i in range(0, n, 5): tube(M, [o[i] * ri * 0.5 * q[i] + UP * (z - 0.004), (o[i] * ri * 0.6 * q[i] + UP * (h + 0.004) + p[i]) / 2, p[i] + t[i] * 0.008], [0.0011, 0.0009, 0.0007], ctx.mat("green_stem"), 4)
    else: {"basil": HP.basil, "rosemary": HP.rosemary}[kind](ctx, M, G, H - z, z, ri)      # their H counts from the soil
    if kind == "basil": M = picked(M, h + 0.065)                       # somebody picks from the front left
    for i in range(len(M.V)): v = M.V[i]; z0 = h - 0.014; M.V[i] = np.column_stack([v[:, :2] * 0.77, np.where(v[:, 2] > z0, z0 + (v[:, 2] - z0) * 0.87, v[:, 2])])                    # a plant of the kitchen window, about 22 cm wide
    b = bake(hl.join(P, "pot")); pose(b); dz = coords(b)[:, 2].min(); join_at([b], "pot", root); o = M.obj("leaves", root); k.cols(root, ((r * 1.42, r * 1.42, h), (0, 0, h / 2 + dz)), ((r * 1.85, r * 0.75, h * 0.6), (0, 0, h * 0.68)), ((r * 0.75, r * 1.85, h * 0.6), (0, 0, h * 0.68)))
    return k.prop(root, [0.72, 0.68, 0.42][pot], ["ceramic", "ceramic", "plastic"][pot], f"{kind} in a pot", "compound", com=[0, 0, h * 0.45], **({"breakable": True} if pot < 2 else {}))
