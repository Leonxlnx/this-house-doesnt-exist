"""Billiard lamp: aged brass bar with three green enamelled domes, white inside, on two chains. Hangs from the ceiling: origin in the ceiling plane, bar along X. drop = ceiling to the lower edge of the shades.
A pull chain with a ball switches it (group)."""
import math
import hl
from loft_common import *
from lamp_common import bulb
META = {"id": "pool_lamp", "size": [1.60, 0.36, 0.95], "room": "f3_loft"}

def chain(P, a, b, mat, seed=0):
    """Links between two points, every second one turned."""
    a, b = Vector(a), Vector(b); d = b - a; n = max(2, round(d.length / 0.0170)); src = hl.tube("link", [(0.0052 * math.cos(t) , 0, 0.0052 * math.sin(t) + (0.0058 if math.sin(t) > 0 else -0.0058)) for t in [2 * math.pi * (i + 0.5) / 6 for i in range(6)]], 0.0014, mat=mat, n=3, closed=True); q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    P.append(merged("chain", (src, [Matrix.Translation(a + d * ((i + 0.5) / n)) @ q @ Matrix.Rotation(RAD(90 * (i % 2) + 12), 4, "Z") for i in range(n)]), mat))

def side(o, out):
    """Which side of an open shell has the faces: recalc_face_normals guesses from the farthest face and turns a cone far below its origin inside out. The radial part of the area decides here."""
    me = o.data; s = sum((q.normal.x * q.center.x + q.normal.y * q.center.y) * q.area for q in me.polygons)
    if (s > 0) != out: me.flip_normals(); me.update(); hl.split_normals(me)
    return o

def build(ctx, seed=0, drop=0.92, span=1.10, group="f3_loft_accent", watts=30):
    root = ctx.root("pool_lamp"); br, green, white = ctx.mat("loft_brass"), ctx.mat("loft_enamel_green"), ctx.mat("loft_enamel_white"); P = []; zs = -drop; R, H = 0.178, 0.150; zb = zs + H + 0.105
    for s in (-1, 1):
        x = s * span * 0.36; P.append(hl.lathe("canopy", [(0, -0.030), (0.010, -0.030), (0.012, -0.026), (0.030, -0.022), (0.046, -0.014), (0.056, -0.004), (0.057, 0), (0, 0)], (x, 0, 0), br, None, 36)); P.append(hl.tube("eye", [(x + 0.0075 * math.cos(t), 0, -0.038 + 0.0075 * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]], 0.0018, mat=br, n=7, closed=True))
        chain(P, (x, 0, -0.043), (x, 0, zb + 0.030), br); P.append(hl.tube("eye2", [(x + 0.0085 * math.cos(t), 0, zb + 0.0215 + 0.0085 * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]], 0.0021, mat=br, n=7, closed=True)); P.append(hl.lathe("collar", [(0.0095, -0.012), (0.0145, -0.010), (0.0145, 0.010), (0.0095, 0.012)], (x, 0, zb), br, None, 24, axis="x"))
        P.append(hl.lathe("finial", [(0.0085, 0), (0.0130, 0.004), (0.0140, 0.010), (0.0090, 0.016), (0.0110, 0.024), (0.0150, 0.034), (0.0130, 0.046), (0.0060, 0.054), (0, 0.056)], (s * (span / 2 + 0.155), 0, zb), br, None, 24, axis="x", rot=(0, 0, 0 if s > 0 else 180)))
        cord = hl.catmull([(x, 0.004, -0.028), (x + 0.012, 0.010, -0.16 * drop - 0.05), (x - 0.010, -0.008, -0.45 * drop), (x + 0.010, 0.008, zb + 0.10), (x + 0.004, 0.010, zb + 0.008)], 6) if s < 0 else None
        if cord: P.append(hl.tube("cord", cord, 0.0024, mat=ctx.mat("study_cord"), n=8))
    P.append(hl.tube("bar", [(-span / 2 - 0.156, 0, zb), (0, 0, zb), (span / 2 + 0.156, 0, zb)], 0.0088, mat=br, n=20)); S = []
    prof = [(0.030, H), (0.046, H - 0.004), (0.082, H - 0.020), (0.116, H - 0.046), (0.144, H - 0.082), (0.163, H - 0.118), (0.1735, 0.012), (R, 0.004)]; rough = prof; prof = [(a, b) for a, b, _ in hl.catmull([(a, b, 0) for a, b in prof], 2)]
    for i in range(3):
        x = (i - 1) * span / 2; P.append(hl.lathe("drop", [(0.0088, zb - 0.010), (0.0130, zb - 0.012), (0.0130, zb - 0.020), (0.0078, zb - 0.026), (0.0078, zs + H + 0.052), (0.0200, zs + H + 0.046), (0.0250, zs + H + 0.036), (0.0265, zs + H + 0.012), (0.0330, zs + H + 0.006), (0.0345, zs + H - 0.001), (0.0290, zs + H - 0.002)], (x, 0, 0), br, None, 20)); P.append(hl.lathe("tee", [(0.0092, -0.014), (0.0128, -0.012), (0.0128, 0.012), (0.0092, 0.014)], (x, 0, zb), br, None, 20, axis="x"))
        S.append(side(hl.lathe("dome", [(a, b + zs) for a, b in prof], (x, 0, 0), green, None, 36), True)); S.append(side(hl.lathe("dome_in", [(a - 0.0012, b + zs - 0.0004) for a, b in rough][::-1], (x, 0, 0), white, None, 36), False)); S.append(hl.tube("rim", [(x + R * math.cos(2 * math.pi * k / 36), R * math.sin(2 * math.pi * k / 36), zs + 0.0030) for k in range(36)], 0.0027, mat=green, n=5, closed=True)); S.append(hl.lathe("socket", [(0.0185, zs + H - 0.002), (0.0195, zs + H - 0.036), (0.0170, zs + H - 0.040), (0, zs + H - 0.040)], (x, 0, 0), white, None, 24))
        bulb(ctx, zs + H - 0.038, group, root, 0.95, (x, 0), up=False); ctx.fx(f"light{i}", {"light": {"group": group, "type": "point", "size": [0.06, 0.06], "watts": round(watts / 3, 2), "kelvin": 2700}}, (x, 0, zs + 0.050), root)
    one(P, "metalwork", root); one(S, "shades", root); ctx.col(root, (span + 0.36, 0.34, H), (0, 0, zs + H / 2))
    k = []; x = span / 4; p = [(0, 0, -0.012 - 0.0052 * i) for i in range(52)]; src = hl.sphere("bead", 0.0017, mat=br, n=6); k.append(merged("beads", (src, [Matrix.Translation(q) for q in p]), br)); k.append(hl.lathe("pull", [(0, 0), (0.0040, 0.0010), (0.0068, 0.0060), (0.0062, 0.0120), (0.0030, 0.0190), (0.0022, 0.0220), (0, 0.0225)], (0, 0, -0.3040), br, None, 18)); k.append(hl.box("switch", (0.022, 0.017, 0.024), (0, 0, -0.006), br, None, 0.003, 2))
    o = join_at(k, "lamp_chain", root, (x, 0, zb - 0.010)); ctx.hs(o, {"joint": "press", "axis": "-z", "depth": 0.012, "feel": "button", "part": "chain", "name": "lamp chain", "sound": "pull_chain", "light": group}); ctx.col(o, (0.024, 0.024, 0.080), (0, 0, -0.270)); ctx.hs(root, {"name": "billiard lamp", "mat": "metal"}); return root
