"""Fireplace tools in black iron with brass handles. kind: stand (round foot, rod with a ring on top, four hooks at HOOK), poker, shovel, brush, tongs: each hangs by its ring on one hook (hang), can be taken and hung back.
Origin of the stand: floor. Origin of a tool: where its ring lies on the hook; it hangs down from there. HOOKS = x, y, heading of the four places on the stand."""
import math
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at, np_mesh
import lean
META = {"id": "g_fire_tools", "size": [0.20, 0.20, 0.72], "room": "f1_living"}
HR, HZ = 0.066, 0.592; HOOKS = [(0.0, -HR, 0), (HR, 0.0, 90), (0.0, HR, 180), (-HR, 0.0, 270)]

def _handle(P, iron, br, z=0.0):
    """Ring, brass grip, rod down to -0.33."""
    P.append(hl.tube("ring", [(0.0120 * math.sin(q), 0, z - 0.0098 + 0.0120 * math.cos(q)) for q in [2 * math.pi * i / 16 for i in range(16)]], 0.0022, mat=br, n=6, closed=True))
    P.append(hl.lathe("grip", [(0, z - 0.0225), (0.0052, z - 0.0230), (0.0070, z - 0.0265), (0.0055, z - 0.0310), (0.0072, z - 0.0420), (0.0088, z - 0.0620), (0.0076, z - 0.0880), (0.0058, z - 0.0990), (0.0078, z - 0.1030), (0.0078, z - 0.1060), (0.0045, z - 0.1090), (0, z - 0.1090)][::-1], mat=br, n=14))

@lean.on
def build(ctx, seed=0, kind="stand"):
    root = ctx.root("fire_" + kind); iron, br = ctx.mat("liv_cast_iron"), ctx.mat("liv_brass"); P = []
    if kind == "stand":
        P.append(hl.lathe("foot", [(0, 0.0020), (0.094, 0.0020), (0.098, 0.0050), (0.098, 0.0100), (0.093, 0.0140), (0.060, 0.0170), (0.022, 0.0210), (0.0130, 0.0290), (0.0090, 0.0400), (0, 0.0400)], mat=iron, n=44)); P.append(hl.cyl("felt", 0.086, 0.0022, (0, 0, 0), ctx.mat("liv_felt"), None, 0.0003, 30))
        P.append(hl.cyl("rod", 0.0062, 0.640, (0, 0, 0.030), iron, None, 0.0006, 12)); P.append(hl.lathe("collar", [(0.0060, HZ - 0.0240), (0.0125, HZ - 0.0200), (0.0135, HZ - 0.0120), (0.0125, HZ - 0.0040), (0.0060, HZ)], mat=br, n=20)); P.append(hl.lathe("knop", [(0.0060, 0.300), (0.0110, 0.306), (0.0125, 0.314), (0.0110, 0.322), (0.0060, 0.328)], mat=br, n=18))
        P.append(hl.lathe("neck", [(0.0060, 0.662), (0.0098, 0.667), (0.0098, 0.673), (0.0050, 0.679), (0, 0.679)], mat=br, n=16)); P.append(hl.tube("eye", [(0, 0.0230 * math.sin(q), 0.6985 - 0.0230 * math.cos(q)) for q in [2 * math.pi * i / 20 for i in range(20)]], 0.0035, mat=br, n=8, closed=True))
        for x, y, h in HOOKS:                                          # arm out of the collar, its end turned up in front of the ring
            q = math.radians(h - 90); c, s = math.cos(q), math.sin(q); P.append(hl.tube("hook", hl.catmull([(0.010 * c, 0.010 * s, HZ - 0.012), (0.036 * c, 0.036 * s, HZ - 0.010), (0.058 * c, 0.058 * s, HZ - 0.0062), (0.0665 * c, 0.0665 * s, HZ - 0.0050), (0.0750 * c, 0.0750 * s, HZ + 0.0020), (0.0775 * c, 0.0775 * s, HZ + 0.0110)], 3), 0.0027, mat=iron, n=8)); ctx.fx("hook", {"socket": "hook"}, (x, y, HZ), root)
        join_at(P, "stand", root); ctx.col(root, (0.172, 0.172, 0.016), (0, 0, 0.008)); ctx.col(root, (0.030, 0.030, 0.66), (0, 0, 0.350)); ctx.hs(root, {"prop": True, "mass": 4.2, "mat": "metal", "collider": "compound", "name": "fireplace tools"}); return root
    _handle(P, iron, br); rod = lambda z0, r=0.0040: P.append(hl.cyl("rod", r, -0.105 - z0, (0, 0, z0), iron, None, 0, 9)); mass = 0.55; name = {"poker": "poker", "shovel": "ash shovel", "brush": "hearth brush", "tongs": "fire tongs"}[kind]
    if kind == "poker":
        rod(-0.500, 0.0046); P.append(hl.cyl("tip", 0.0046, 0.030, (0, 0, -0.530), iron, None, 0, 9, r2=0.0046)); P.append(hl.tube("barb", hl.catmull([(0, 0, -0.470), (0, -0.012, -0.484), (0, -0.026, -0.482), (0, -0.034, -0.468)], 3), 0.0038, mat=iron, n=7, scale=[1, 1, 1, 0.95, 0.9, 0.85, 0.8, 0.7, 0.6, 0.4])); ctx.col(root, (0.014, 0.014, 0.50), (0, 0, -0.275)); ctx.col(root, (0.010, 0.036, 0.014), (0, -0.017, -0.478))
    elif kind == "shovel":
        rod(-0.392); w, L = 0.043, 0.118; V, F = [], []                 # blade: a bent sheet with turned up sides
        for j in range(6):
            q = j / 5; hw = w * (0.62 + 0.38 * min(1, q * 2.4)); z = -0.380 - L * q; y = 0.010 * math.sin(math.pi * min(q, 0.55)) - 0.004
            for x, up in ((-1, 0.016), (-0.94, 0.002), (-0.5, 0), (0, 0), (0.5, 0), (0.94, 0.002), (1, 0.016)): V.append((x * hw, y - up * (1 - 0.65 * q), z))
        n = len(V); V += [(x, y + 0.0016, z) for x, y, z in V]
        for j in range(5):
            for i in range(6): a = j * 7 + i; F += [(a, a + 7, a + 8, a + 1), (n + a, n + a + 1, n + a + 8, n + a + 7)]
        edge = list(range(7)) + [7 * j + 6 for j in range(1, 6)] + [35 + i for i in range(5, -1, -1)] + [7 * j for j in range(4, 0, -1)]; F += [(edge[i], edge[(i + 1) % len(edge)], n + edge[(i + 1) % len(edge)], n + edge[i]) for i in range(len(edge))]
        b = np_mesh("blade", V, F, None, iron, None, angle=35); hl.uv_box(b); P.append(b); ctx.col(root, (0.014, 0.014, 0.36), (0, 0, -0.205)); ctx.col(root, (0.084, 0.012, 0.118), (0, 0.002, -0.439))
    elif kind == "brush":
        rod(-0.360); P.append(hl.lathe("ferrule", [(0, -0.352), (0.0075, -0.352), (0.0085, -0.360), (0.0180, -0.372), (0.0185, -0.392), (0.0165, -0.394), (0, -0.394)][::-1], mat=br, n=20)); V, F, U, n = [], [], [], 40          # bristles: one flaring body with a ragged end
        P.append(hl.lathe("bristles", [(0.0160, -0.392), (0.0205, -0.420), (0.0265, -0.470), (0.0300, -0.498), (0.0285, -0.503), (0.0200, -0.4985), (0.0100, -0.5030), (0, -0.4995)][::-1], mat=ctx.mat("liv_rope"), n=26)); b = P[-1]
        for v in b.data.vertices:
            if v.co.z < -0.45: a = math.atan2(v.co.y, v.co.x); v.co.z += 0.004 * math.sin(9 * a) * math.cos(5 * a + 1); k = 1 + 0.06 * math.sin(13 * a); v.co.x *= k; v.co.y *= k
        ctx.col(root, (0.014, 0.014, 0.34), (0, 0, -0.195)); ctx.col(root, (0.044, 0.044, 0.130), (0, 0, -0.436))
    else:
        for s in (-1, 1): P.append(hl.tube("leg", hl.catmull([(0, s * 0.0036, -0.112), (s * 0.006, s * 0.0036, -0.150), (s * 0.016, s * 0.0030, -0.250), (s * 0.018, s * 0.0010, -0.360), (s * 0.013, 0, -0.450), (s * 0.0060, 0, -0.482)], 3), 0.0036, mat=iron, n=7)); P.append(hl.box("claw", (0.0040, 0.020, 0.026), (s * 0.0052, 0, -0.490), iron, None, 0.0012, 1, (0, s * 9, 0)))
        P.append(hl.cyl("rivet", 0.0062, 0.0140, (0, 0.0070, -0.114), br, None, 0.0014, 12, axis="y")); ctx.col(root, (0.040, 0.016, 0.38), (0, 0, -0.305)); ctx.col(root, (0.014, 0.014, 0.10), (0, 0, -0.065))
    join_at(P, kind, root); ctx.hs(root, {"prop": True, "mass": mass, "mat": "metal", "collider": "compound", "name": name, "hang": [0, 0, 0]}); return root
