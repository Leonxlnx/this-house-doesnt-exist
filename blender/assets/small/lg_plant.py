"""Plants of the porch. kind: thirsty (patio plant in a clay pot that nobody watered since Wednesday: 9 stems bent over, every leaf hangs, soil pale and shrunk from the pot, five leaves dropped), fern (Boston fern in a wire basket with a coir liner on three chains; origin = where the ring sits on the hook, the rim of the basket is DROP below; some fronds dry),
hook (screw hook for the ceiling, origin on the ceiling, the ring of the fern goes to HOOK below it). Leaves and pots come from green/house_plant (same materials, nothing new)."""
import math
import numpy as np
import hl
from out_kit import O, RAD
META = {"id": "lg_plant", "size": [0.42, 0.42, 0.42], "room": "ext_house"}
DROP, RB, HB = 0.620, 0.150, 0.155                      # ring to rim, radius and depth of the basket
HOOK = 0.0405

def _bez(a, b, c, n): t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c

def thirsty(k, **_):
    H = hl.load_asset("green/house_plant"); ctx, root = k.ctx, k.root; G = H.rng("lg-thirsty", k.seed); r, h = 0.115, 0.195; z, ri = H.clay_pot(ctx, root, r, h, G, 0.034, 2); s = H.soil_top(ctx, root, z, ri - 0.004, r); s.parent = root; s.matrix_parent_inverse = hl.Matrix.Identity(4)          # 4 mm of air between soil and pot: that is how dry it is
    M, UP = H.Mesh(), H.UP; leaf, old, st = ctx.mat("green_piece_hydrangea"), ctx.mat("green_house_leaf_old"), ctx.mat("green_stem"); c = H.PIECE["basil"][0]; rim = h + 0.0045
    for i in range(9):
        f = math.sqrt((i + 0.4) / 9); o = H.out(H.ring(G, i)); p0 = o * r * 0.50 * f + UP * (z - 0.012); top = rim + G.uniform(0.105, 0.185) * (1 - 0.25 * f); reach = r * 0.50 * f + G.uniform(0.045, 0.085); p1 = o * (r * 0.50 * f + 0.012) + UP * (top + 0.055); e = o * reach + UP * (top - G.uniform(0.020, 0.055)); X = _bez(p0, p1, e, 9); H.tube(M, X, np.linspace(0.0031, 0.0017, 9), st, 6); q = np.linspace(0, 1, 9); a = G.uniform(0, 3.14)
        for n_, sq in enumerate((0.42, 0.62, 0.80, 0.93)):
            for sg in (0, math.pi):
                if n_ == 0 and G.random() < 0.55: continue          # the lowest ones are already on the floor
                w = H.unit(H.out(a + sg) + o * 0.55); p = H.on(X, q, sq); L = (0.078, 0.092, 0.080, 0.056)[n_] * G.uniform(0.82, 1.12); room = p[2] - rim; far = math.hypot(*(p[:2] + w[:2] * 0.030)); el = -G.uniform(0.95, 1.30) if room > L * 0.95 or far > r + 0.012 else -max(0.10, math.asin(min(0.9, max(0.0, room * 0.8) / L)))          # hangs, but does not go through the rim
                j = p + w * 0.014 - UP * 0.004; H.tube(M, np.array([p, p + w * 0.009 + UP * 0.001, j]), np.array([0.0014, 0.0012, 0.0011]), st, 5); H.piece(M, leaf, c, j, w * math.cos(el) + UP * math.sin(el), w * 0.9 + UP * 0.5 + G.normal(0, 0.10, 3), L, G, 0.60, 4, 6, G.uniform(0.15, 0.45), 0.10, 0.10, 0.030, G.normal(0, 0.22))
            a += math.pi / 2 + G.normal(0, 0.15)
        for sg in (0, 2.1, 4.2): w = H.unit(H.out(a + sg) * 0.6 + o * 0.6); H.piece(M, leaf, c, X[-1], w * 0.55 - UP * 0.85, w + UP * 0.3, 0.034 * G.uniform(0.8, 1.2), G, 0.60, 2, 4, 0.3, 0.12, 0.05)
    n = 5; a, e_ = np.array([0.4, 1.9, 3.3, 4.6, 5.4]), G.uniform(0, 6.28, n); q = np.array([0.060, 0.040, 0.070, 0.135, 0.165]); zz = np.array([z + 0.006, z + 0.007, z + 0.005, 0.0030, 0.0030])
    H.small_leaves(M, np.stack([q * np.cos(a), q * np.sin(a), zz], 1), np.stack([np.cos(e_), np.sin(e_), 0 * e_], 1), np.tile(UP, (n, 1)) + G.normal(0, 0.06, (n, 3)), G.uniform(0.040, 0.055, n), G.uniform(0.020, 0.028, n), G, old, None, droop=(-0.2, 0.1), cup=0.22)
    M.obj("leaves", root); c1 = ctx.col(root, (2 * r * 0.80, 2 * r * 0.80, 0.110), (0, 0, 0.055)); c2 = ctx.col(root, (2 * r * 0.98, 2 * r * 0.98, h - 0.106), (0, 0, 0.110 + (h - 0.106) / 2)); [ctx.hs(o, {"collider": "cylinder"}) for o in (c1, c2)]
    ctx.hs(root, {"prop": True, "mass": 2.4, "mat": "ceramic", "collider": "compound", "name": "thirsty plant", "com": [0, 0, 0.095]}); return root

def fern(k, **_):
    H = hl.load_asset("green/house_plant"); ctx, root = k.ctx, k.root; G = H.rng("lg-fern", k.seed); M, UP = H.Mesh(), H.UP; zr = -DROP; wire = "dark_grey"
    # basket: coir bowl, wire rings and ribs, three chains to the ring
    P = [(RB * math.cos(a) * 0.985, zr - 0.004 - (HB - 0.006) * math.sin(a)) for a in [math.pi / 2 * i / 9 for i in range(10)]]
    k.keep(hl.lathe("p", [(0, P[-1][1])] + P[::-1][1:] + [(RB * 0.99, zr + 0.004), (RB * 0.95, zr + 0.005), (RB * 0.93, zr - 0.012)], n=40), "@green_straw", dens=0.1); k.lathe("@liv_soil", [(RB * 0.95, zr - 0.016), (RB * 0.5, zr - 0.010), (0, zr - 0.008)][::-1], n=24, dens=0.4)
    for u in (0.0, 0.55, 1.05): q = 1.0 * math.cos(u); k.tube(wire, [(RB * q * 1.012 * math.cos(2 * math.pi * i / 36), RB * q * 1.012 * math.sin(2 * math.pi * i / 36), zr - HB * 1.012 * math.sin(u)) for i in range(36)], 0.0020 if u == 0.0 else 0.0014, 5, closed=True)
    for i in range(10): a = 2 * math.pi * i / 10; k.tube(wire, [(RB * 1.014 * math.cos(b) * math.cos(a), RB * 1.014 * math.cos(b) * math.sin(a), zr - HB * 1.014 * math.sin(b)) for b in [math.pi / 2 * 0.985 * j / 8 for j in range(9)]], 0.0014, 4)
    for i in range(3): a = 2 * math.pi * i / 3 + 0.4; e = hl.Vector((RB * 1.01 * math.cos(a), RB * 1.01 * math.sin(a), zr)); s = hl.Vector((0.004 * math.cos(a), 0.004 * math.sin(a), -0.036)); k.tube("steel_dark", [tuple(e), tuple(e.lerp(s, 0.5) + hl.Vector((0, 0, -0.0015))), tuple(s)], 0.0015, 4)          # thin twisted wire
    k.tube("steel_dark", [(0.0135 * math.sin(2 * math.pi * i / 18), 0, -0.0170 + 0.0170 * math.cos(2 * math.pi * i / 18)) for i in range(18)], 0.0019, 6, closed=True); k.tube("steel_dark", [(0, 0.0, -0.0325), (0.003, 0.002, -0.0345), (0, 0, -0.0375)], 0.0030, 6)
    st, green, old = ctx.mat("green_stem"), ctx.mat("green_house_leaf"), ctx.mat("green_house_leaf_old"); F = {0: [[], [], [], [], []], 1: [[], [], [], [], []]}
    for i in range(26):
        o = H.out(H.ring(G, i)); f = math.sqrt((i + 0.4) / 26); dry = i in (17, 24); reach = (0.20 + 0.20 * f) * G.uniform(0.85, 1.12); rise = (0.170 - 0.085 * f) * G.uniform(0.85, 1.15); fall = (0.02 + 0.30 * f ** 1.5) * G.uniform(0.8, 1.15) + (0.06 if dry else 0); a, b, c = o * 0.045 * f + UP * (zr - 0.010), o * reach * 0.55 + UP * (zr + rise * 1.75), o * reach + UP * (zr + rise * 0.35 - fall)
        X = _bez(a, b, c, 25) + (np.cross(UP, o) * G.normal(0, 0.035))[None] * (np.linspace(0, 1, 25) ** 2)[:, None]; H.tube(M, X[::2], np.linspace(0.0017, 0.0006, 13), st, 4); d = np.linalg.norm(np.diff(X, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(d)]); L = s[-1]; n = int(L * 0.86 / 0.0125); q = L * 0.13 + (L * 0.865) * np.arange(n) / max(1, n - 1); C = np.stack([np.interp(q, s, X[:, j]) for j in range(3)], 1); T = H.unit(np.stack([np.interp(q, s, np.gradient(X[:, j])) for j in range(3)], 1)); side = H.unit(np.cross(T, UP + o * 0.2)); up = np.cross(side, T); t = q / L; ln = 0.047 * np.minimum(1, (t / 0.22) ** 0.6) * np.clip((1.03 - t) / 0.55, 0.12, 1) ** 0.8
        for sg in (-1, 1): D = side * sg + T * (0.22 + 0.5 * t[:, None]) - UP * 0.10 + G.normal(0, 0.05, (n, 3)); Fk = F[int(dry)]; [Fk[j].append(v) for j, v in enumerate((C, D, up + G.normal(0, 0.10, (n, 3)), ln * G.uniform(0.88, 1.10, n), 0.0118 * np.minimum(1, ln / 0.026) * G.uniform(0.9, 1.1, n)))]
    for i, m in enumerate((green, old)): H.small_leaves(M, *[np.concatenate(v) for v in F[i]], G, m, None, droop=(0.15, 0.9), cup=0.10, v=(0.0, 0.35, 1.0), outline=((0.0, 0.7), (0.35, 1.0), (1.0, 0.10)))
    k.col((2 * RB * 0.95, 2 * RB * 0.95, 0.080), (0, 0, zr - 0.040), kind="cylinder"); k.col((2 * RB * 0.66, 2 * RB * 0.66, HB - 0.078), (0, 0, zr - 0.080 - (HB - 0.080) / 2), kind="cylinder"); M.obj("leaves", root); k.done(2.7, "fabric", "hanging fern", rest=None, com=(0, 0, zr - 0.07), hang=[0, 0, 0.0])

def hook(k, **_):
    k.rod("zinc_screw", (0, 0, 0.004), (0, 0, -0.012), 0.0026, 8); k.lathe("zinc_screw", [(0, -0.0040), (0.0085, -0.0036), (0.0090, 0.0), (0, 0.0)], n=14); k.tube("zinc_screw", [(0, 0, -0.011), (0.0040, 0, -0.018), (0.0145, 0, -0.026), (0.0140, 0, -0.038), (0.0, 0, -0.0450), (-0.0135, 0, -0.038), (-0.0150, 0, -0.027)], 0.0026, 8, smooth=5); k.static()

KIND = {"thirsty": thirsty, "fern": fern, "hook": hook}
def build(ctx, kind="thirsty", seed=0, **p): root = ctx.root("lg_plant_" + kind); KIND[kind](O(ctx, root, seed), **p); return root
