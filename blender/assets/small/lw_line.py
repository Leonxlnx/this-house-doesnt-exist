"""What must not go into the dryer. kind:
line: cotton cord between two screw hooks, runs along X, hooks at x -L/2 and +L/2 at z 0, hangs through by `sag`; yaw0, yaw1 = angle between the cord and the wall behind each hook (90 = straight into the wall). The rest of the cord hangs down from the knot. Fixed. sag(x, L, sag) gives the height of the cord for what is pegged on it.
jersey (Otters 14 of Nora), camp (yellow day camp shirt of Theo), swim (one-piece of Nora): hang from two pegs. Origin = the cord in the middle between the pegs, front -Y. PEG[kind] = distance of the pegs from the middle, pegs = (n, n) their colour (0 wood, 1 blue, 2 pink).
The pegs belong to the piece and come along with it: as props of their own they stand in the cloth and push it off the cord.
peg: one spare peg on the bare cord, origin = the cord, loose (n = colour, tilt = how far it has turned over).
rag: a child's shirt, size 4, cut open, folded twice, now a cloth to wipe with; lies, origin under its middle."""
import math
import numpy as np
import hl
import st_common as st
from laundry_bits import _peg
from lw_bottles import Kit, assembler
META = {"id": "lw_line", "size": [1.42, 0.03, 0.22], "room": "f1_laundry"}
PEG = {"jersey": 0.120, "camp": 0.105, "swim": 0.052}

UP = hl.Matrix(((0, 0, 1, 0), (0, -1.35, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))          # the peg of laundry_bits lies along X, its groove runs along Z: here the groove lies along the cord, the legs stand up; 1.35 = opened by the cloth between the jaws

def pins(k, p, pegs):
    """Two pegs over the cord at +-p, groove (x -0.0195 in the peg) 2 mm above it: cloth lies between. Never twice the same angle."""
    for i, (s, n) in enumerate(zip((-1, 1), pegs)): _peg(k, n, hl.Matrix.Translation((s * p, 0, 0.0020)) @ hl.Matrix.Rotation(math.radians((-6, 9)[i] + k.r.uniform(-3, 3)), 4, "Y") @ UP @ hl.Matrix.Translation((0.0195, 0, 0)))

def peg(k, n=0, tilt=5.0, **_):
    """Its groove (2.2 mm deep) holds the 4.4 mm cord, so no stretching as in UP."""
    _peg(k, n, hl.Matrix.Rotation(math.radians(tilt), 4, "X") @ hl.Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ hl.Matrix.Translation((0.0195, 0, 0))); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.007 if n == 0 else 0.005, "mat": "wood" if n == 0 else "plastic", "collider": "box", "name": "clothes peg", "hang": [0, 0, 0]})

def sag(x, L, s): return -s * (1 - (2 * x / L) ** 2)

def line(k, L=1.42, s=0.045, yaw0=90.0, yaw1=90.0, **_):
    e = L / 2 - 0.030; k.tube("&cream", [(x, 0, sag(x, L, s)) for x in np.linspace(-e, e, 15)], 0.0022, 6, dens=0.3)
    for m, yaw in ((-1, yaw0), (1, yaw1)):                         # screw hook: plate on the wall, bent wire, the cord is tied into it
        d = np.array([m * math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0.0]); w = np.array([m * L / 2, 0, 0]); z0 = float(sag(e, L, s)); q = lambda out, z: tuple(w - d * out + [0, 0, z]); a = len(k.parts)
        k.lathe("zinc_screw", [(0, 0.0004), (0.0085, 0.0004), (0.0090, 0.0010), (0.0080, 0.0026), (0.0030, 0.0032), (0, 0.0032)], n=20); R = hl.Vector((0, 0, 1)).rotation_difference(hl.Vector(tuple(-d))).to_matrix().to_4x4(); k.turn(hl.Matrix.Translation((*w, )) @ R, a)
        k.tube("zinc_screw", [q(0.0010, 0), q(0.0140, 0), q(0.0210, z0 - 0.0060), q(0.0290, z0 - 0.0066), q(0.0340, z0), q(0.0310, z0 + 0.0060)], 0.0017, 8, smooth=3)
        k.tube("&cream", [q(0.0300, z0 - 0.0030), q(0.0250, z0 - 0.0010), q(0.0290, z0 + 0.0024), (m * (e - 0.004), 0.0010, z0 - 0.0010)], 0.0024, 6, smooth=3); k.sphere("&cream", 0.0050, (m * (e - 0.0040), 0, z0), 10, (1.3, 1, 0.9))
        for i, H in enumerate((0.21, 0.13) if m > 0 else (0.045,)): x = m * (e - 0.0040); k.tube("&cream", [(x, 0.0010 * i, z0 - 0.002), (x - m * 0.0050, 0.0040 - 0.008 * i, z0 - H * 0.4), (x - m * (0.0020 + 0.006 * i), 0.0020 - 0.007 * i, z0 - H)], 0.0020, 6, smooth=3)
    k.fixed()

def panel(k, cell, side, half, top, L, depth, folds, picture, nx=20, nz=15, t=0.0016):
    """One side of a flat piece of clothing. half(v) = half width, top(u) = height of its upper edge over u = -1..1, v runs 0..1 to the hem at -L. side -1 = front (-Y)."""
    P, F, UV = [], [], []
    for j in range(nz + 1):
        v = j / nz
        for i in range(nx + 1):
            u = 2 * i / nx - 1; h = half(v); x = u * h; z0 = top(u); z = z0 + (-L + 0.006 * math.sin(u * 5 + 1 + side) - z0) * v; f = folds(x, v); P.append((x + 0.35 * f * math.cos(x * 40) * v, side * depth(v) * math.sqrt(max(0.0, 1 - abs(u) ** 2.6)) + f * v ** 0.7, z))
    for j in range(nz):
        for i in range(nx): q = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]; F.append([b * (nx + 1) + a for a, b in q]); H = [min(1.0, max(0.0, 1 + P[b * (nx + 1) + a][2] / L)) for a, b in q]; UV += [((a / nx if side < 0 else 1 - a / nx), e) if picture else (P[b * (nx + 1) + a][0], e * L) for (a, b), e in zip(q, H)]          # by the true height, so the print stays straight under the neck
    return k.sheet(st.np_mesh("p", np.array(P), F, UV, None), cell, t, "cover" if picture else "fold")

def sleeve(k, cell, s, x, z, hw0, L, hw1, droop, fold):
    """Flat tube from the armhole (x, z = its middle, hw0 = half its height) down and out; open at the end."""
    d = np.array([s * math.cos(droop), 0, -math.sin(droop)]); n1 = np.array([s * math.sin(droop), 0, math.cos(droop)]); n0 = np.array([s * 0.28, 0, 0.96]); R = []
    for u, inn in ((0, 0), (0.18, 0), (0.42, 0), (0.70, 0), (0.97, 0), (1.0, 0), (0.99, 0.0016), (0.80, 0.0016)):
        h = hw0 + (hw1 - hw0) * u; n = n0 * (1 - min(1, u * 1.6)) + n1 * min(1, u * 1.6); n = n / np.linalg.norm(n); c = np.array([x, 0, z]) + d * L * u; b = 0.0085 + 0.0060 * math.sin(u * 2.6) - inn
        R.append([tuple(c + n * (h - inn) * math.cos(q) + np.array([0, b * math.sin(q) + fold * u * math.sin(2.2 * q + 1), 0])) for q in [2 * math.pi * j / 20 for j in range(20)]])
    k.loft(cell, R, angle=70, dens=0.2)

def shirt(k, name, W, L, peg, f, b, sl, slL, neck, mass, pegs=(0, 0)):
    r = k.r; ph = [r.uniform(0, 6.28) for _ in range(4)]; hw = W / 2; pu = peg / hw; nu = neck / hw
    def edge(side):
        def top(u):                                              # pegs at +-pu hold it up on the cord, between them it hangs through, outside them the shoulder falls
            a = abs(u); m = 0.012 if a > pu - 0.06 and a < pu + 0.06 else 0.0; z = m if m else -0.030 * ((a - pu) / (1 - pu)) ** 1.1 if a > pu else -0.010 * (1 - (a / pu) ** 2)
            return z - ((0.082 if side < 0 else 0.030) * (1 - (a / nu) ** 2) if a < nu else 0.0)
        return top
    folds = lambda x, v: 0.0085 * math.sin(x * 29 + ph[0] + 1.3 * v) + 0.0050 * math.sin(x * 61 + ph[1]); depth = lambda v: 0.0020 + 0.0150 * math.sin(min(1.0, v * 1.5) * math.pi / 2); half = lambda v: hw * (1.0 - 0.045 * math.sin(v * math.pi))
    for side, cell in ((-1, f), (1, b)): panel(k, cell, side, half, edge(side), L, depth, folds, cell.endswith(("front", "back")))
    for s in (-1, 1): sleeve(k, sl, s, s * (hw - 0.026), -0.118, 0.082, slL, 0.074, math.radians(62 + 5 * s), 0.004)
    q = [(neck * 1.02 * math.sin(a), (0.0105 if math.cos(a) < 0 else -0.0105) * abs(math.cos(a)) ** 0.5, (edge(1 if math.cos(a) < 0 else -1)(neck * 1.02 * math.sin(a) / hw)) - 0.0040) for a in [2 * math.pi * i / 28 for i in range(28)]]; k.tube(sl, q, 0.0042, 5, closed=True, dens=0.2)                      # rib of the neck
    k.picture("&care", 0.0200, 0.0280, (0.0, 0.0060, -0.0560), (0, 0, 0), 1, 3, lambda P: P + np.stack([0 * P[:, 0], 0.004 * (P[:, 2] / 0.014) ** 2, 0 * P[:, 0]], 1))
    pins(k, peg, pegs); k.col((W * 0.90, 0.030, L - 0.050), (0, 0, -0.030 - (L - 0.050) / 2)); k.join(rest=None, com=(0, 0, -L * 0.48)); k.ctx.hs(k.root, {"prop": True, "mass": mass, "mat": "fabric", "collider": "compound", "name": name, "hang": [0, 0, 0]})

def jersey(k, pegs=(0, 1), **_): shirt(k, "Otters jersey", 0.430, 0.580, PEG["jersey"], "~jersey_front", "~jersey_back", "~orange_cloth", 0.150, 0.082, 0.17, pegs)
def camp(k, pegs=(0, 0), **_): shirt(k, "camp shirt", 0.400, 0.500, PEG["camp"], "~camp_front", "~camp", "~camp", 0.125, 0.076, 0.14, pegs)

def swim(k, pegs=(2, 0), **_):
    p = PEG["swim"]; L = 0.560; V = [0, 0.18, 0.34, 0.50, 0.66, 0.78, 0.88, 1.0]; H = [0.112, 0.124, 0.112, 0.108, 0.126, 0.118, 0.060, 0.030]; half = lambda v: float(np.interp(v, V, H)); z0 = -0.115
    top = lambda side: (lambda u: z0 - (0.030 if side < 0 else 0.150) * (1 - u * u) + 0.020 * abs(u) ** 3); folds = lambda x, v: 0.0050 * math.sin(x * 46 + 0.7 + 2 * v); depth = lambda v: 0.0030 + 0.0130 * math.sin(v * math.pi)
    for side in (-1, 1): panel(k, "~swim", side, half, top(side), L, depth, folds, False, 14, 16, 0.0014)
    for s in (-1, 1): k.sweep("~teal", [(s * 0.074, -0.0030, z0 - 0.0150), (s * 0.064, -0.0030, -0.060), (s * p, -0.0010, 0.0060), (s * p, 0.0010, 0.0060), (s * 0.066, 0.0030, -0.070), (s * 0.080, 0.0030, z0 - 0.0500)], hl.rounded_rect(0.0110, 0.0016, 0.0007, 1), up=(0, 1, 0), dens=0.2)
    pins(k, p, pegs); k.col((0.20, 0.028, L - 0.18), (0, 0, z0 - 0.03 - (L - 0.18) / 2)); k.join(rest=None, com=(0, 0, -0.30)); k.ctx.hs(k.root, {"prop": True, "mass": 0.095, "mat": "fabric", "collider": "compound", "name": "swimsuit", "hang": [0, 0, 0]})

def rag(k, cell="~camp", **_):
    k.lobe("@shm_plaid" if k.seed % 2 else cell, 0.240, 0.180, 0.0090, nx=8, wave=0.0030); k.lobe("@shm_plaid" if k.seed % 2 else cell, 0.170, 0.150, 0.0080, (0.022, 0.008, 0.0085), 17, nx=7, wave=0.0034, sag=0.004); k.lobe("&care", 0.020, 0.028, 0.0008, (0.080, -0.046, 0.0172), 20, nx=2, wave=0); k.col((0.220, 0.165, 0.0090), (0, 0, 0.0045)); k.col((0.155, 0.135, 0.0070), (0.022, 0.008, 0.0125), (0, 0, 17)); k.done(0.062, "fabric", "shirt turned rag", friction=1.0)

build = assembler({"line": line, "jersey": jersey, "camp": camp, "swim": swim, "peg": peg, "rag": rag})
