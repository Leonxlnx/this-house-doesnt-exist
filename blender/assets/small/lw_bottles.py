"""Bottles and jars that stand round basins, tubs and showers, all half used (sheet: assets-src/generated/d_life_baths). This module also holds the Kit of the lw_* modules: inside_parts.Kit plus the cells of that sheet: "&name" as plastic or paper (lw_atlas), "~name" as cloth (lw_cloth).
kind: saltmeadow (n 0 shampoo, 1 conditioner, 2 body wash; up=True stands on its flip cap because it is nearly empty), quill (amber pump bottle, a finger of soap left; the pump works, behaviour soap_pump), detangler (trigger spray, turned nozzle; behaviour sprayer), gel (jar of glitter gel, lid beside it: lid=True on it), salt (glass jar, clumped bath salt, scoop in it).
Origin: middle of the footprint, front -Y. All loose."""
import json, math, random
import numpy as np
import hl
import st_common as st
import inside_parts as ip
META = {"id": "lw_bottles", "size": [0.066, 0.042, 0.190], "room": "f2_primary_bath"}
GEN = f"{hl.ROOT}/assets-src/generated/d_life_baths/atlas.json"
_sheet = {}

def sheet():
    if not _sheet:
        with open(GEN, encoding="utf-8") as f: _sheet.update(json.load(f))
    return _sheet

class Kit(ip.Kit):
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] not in "&~": return super().keep(o, cell, mode, turn, scale, dens)
        A = sheet(); c = A["cells"][cell[1:]]; S = A["size"]; st.bake(o); self._n += 1; o.data.materials.clear(); o.data.materials.append(self.ctx.mat("lw_atlas") if cell[0] == "&" else self.ctx.mat("lw_cloth")); uv = st.get_uv(o); r = random.Random(hl.stable(cell, self.seed * 31 + self._n, mod=99991))
        if turn: uv = uv[:, ::-1]
        if mode != "cover": W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]; q = (uv * scale / [W, H] + [r.uniform(0, 2), r.uniform(0, 2)]) % 2.0; uv = np.where(q > 1, 2 - q, q)
        uv = 0.004 + np.clip(uv, 0, 1) * 0.992; st.set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1))
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((1.0 if dens is None else dens) * 1000); return o
    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return Kit(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)

def assembler(table):
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](Kit(ctx, root, seed), **p); return root
    return build

def oval(w, d, z, n=28, p=0.80):
    """Super ellipse seen from above, against the clock."""
    f = lambda v: math.copysign(abs(v) ** p, v); return [(w / 2 * f(math.cos(a)), d / 2 * f(math.sin(a)), z) for a in [2 * math.pi * i / n for i in range(n)]]
def front(w, d, x, p=0.80):
    """y of the front of that oval at x."""
    q = min(abs(x) / (w / 2), 0.9999); return -d / 2 * (1 - q ** (2 / p)) ** (p / 2)

# ------------------------------------------------------------------ the kinds
def saltmeadow(k, n=0, up=False, **_):
    """400 ml: 66 x 42 mm, 172 mm without the cap. With `up` it stands on its cap (flat, 46 x 34 mm) and the print is upside down, as in every shower."""
    w, d = 0.066, 0.042; body = [oval(0.058, 0.035, 0.0), oval(0.0640, 0.0405, 0.0016), oval(w, d, 0.0050), oval(w, d, 0.134), oval(0.0640, 0.0405, 0.146), oval(0.0560, 0.0370, 0.155), oval(0.0440, 0.0320, 0.160)]
    if up: body = [[(x, y * (1 - 0.13 * math.exp(-((z - 0.075) / 0.036) ** 2) * (0.5 + 0.5 * math.cos(min(1.0, abs(x) / 0.030) * math.pi))), z) for x, y, z in r] for r in body]           # sucked in a little: nearly empty
    a = len(k.parts); k.loft("&sand", body, dens=0.12 if up else 0.55, angle=40)
    c = "&saltblue"; k.loft(c, [oval(0.0470, 0.0345, 0.1602), oval(0.0480, 0.0355, 0.1612), oval(0.0480, 0.0355, 0.1800), oval(0.0460, 0.0335, 0.1820)], angle=40); k.box(c, (0.0160, 0.0016, 0.0030), (0, -0.0180, 0.1770), bev=0.0006, segs=1); k.loft(c, [oval(0.0474, 0.0349, 0.1716), oval(0.0474, 0.0349, 0.1719)], caps=False)
    pw, ph = 0.054, 0.104 * 0.054 / 0.062
    def fn(P):
        P = P.copy(); y = np.array([front(w, d, x) for x in P[:, 0]])
        if up: z = P[:, 2] + 0.071; y = y * (1 - 0.13 * np.exp(-((z - 0.075) / 0.036) ** 2) * (0.5 + 0.5 * np.cos(np.minimum(1.0, np.abs(P[:, 0]) / 0.030) * math.pi)))
        P[:, 1] = y - 0.0003; return P
    k.picture("&" + ("sm_shampoo", "sm_cond", "sm_wash")[n % 3], pw, ph, (0, 0, 0.071), (0, 0, 0), 12, 8 if up else 1, fn)
    if up: k.turn(hl.Matrix.Translation((0, 0, 0.1820)) @ hl.Matrix.Rotation(math.pi, 4, "Y"), a); k.col((0.0450, 0.0325, 0.0230), (0, 0, 0.0115)); k.col((0.062, 0.0375, 0.156), (0, 0, 0.0230 + 0.078)); k.done(0.085, "plastic", ("shampoo", "conditioner", "body wash")[n % 3], heavy=True, com=(0, 0, 0.062)); return
    k.col((0.062, 0.0385, 0.157), (0, 0, 0.0785)); k.col((0.0460, 0.0335, 0.0230), (0, 0, 0.1705)); k.done(0.300, "plastic", ("shampoo", "conditioner", "body wash")[n % 3], heavy=True, com=(0, 0, 0.070))

def quill(k, level=0.10, **_):
    """12 fl oz amber bottle, 70 mm across, 126 mm to the shoulder, black pump. The soap inside: level = share that is left."""
    R = 0.0350; t = 0.0022; H = 0.126; prof = [(0, 0.0014), (R - 0.0060, 0.0006), (R - 0.0020, 0.0), (R, 0.0024), (R, 0.0980), (R - 0.0020, 0.1060), (R - 0.0100, 0.1150), (0.0150, 0.1190), (0.0140, 0.1210), (0.0140, H), (0.0120, H), (0.0120, 0.1190), (R - 0.0120, 0.1125), (R - 0.0044, 0.1045), (R - t, 0.0970), (R - t, 0.0050), (R - 0.0060, 0.0034), (0, 0.0034)]
    k.lathe("@packaged_glass_amber", prof, n=36, dens=0.0); z1 = 0.0038 + 0.100 * level; r = R - t - 0.0005; k.lathe("&amber", [(0, 0.0036), (r - 0.0030, 0.0036), (r, 0.0060), (r, z1), (0, z1)], n=32)
    k.wrap("&quill", R + 0.0003, 0.072, (0, 0, 0.0200), -49, 49, 18); k.lathe("black", [(0, 0.1262), (0.0152, 0.1262), (0.0160, 0.1270), (0.0160, 0.1410), (0.0148, 0.1424), (0.0070, 0.1430), (0.0066, 0.1440), (0.0066, 0.1530), (0, 0.1530)], n=28)
    a = math.radians(k.r.uniform(-24, 24)); c, s = math.cos(a), math.sin(a); q = lambda y, z: (-y * s, y * c, z); p = k.child("pump")          # head, spout and stem go down 8 mm: 11 mm of air between head and collar
    p.cyl("steel", 0.0026, 0.0140, (0, 0, 0.1520), n=10, bev=0); p.cyl("black", 0.0110, 0.0120, (0, 0, 0.1640), n=24, bev=0.0022); p.tube("black", [q(-0.0060, 0.1705), q(-0.0300, 0.1700), q(-0.0390, 0.1680), q(-0.0420, 0.1630)], 0.0040, 10, fillet=0.003); p.fx("outlet", {"part": "outlet", "fx": "soap_outlet", "radius": 0.0018}, q(-0.0420, 0.1624)); p.col((0.022, 0.022, 0.0140), (0, 0, 0.1690)); p.col((0.0090, 0.0360, 0.0100), q(-0.0250, 0.1690), (0, 0, math.degrees(a))); p.join(rest=None); k.ctx.hs(p.root, {"part": "pump", "joint": "press", "axis": "-z", "depth": 0.0080, "name": "soap", "feel": "button"})
    k.tube("$cotton", [(0, 0, 0.1290), (0.0010, 0, 0.060), (0.0120, 0, 0.0060)], 0.0026, 8)
    k.col((2 * R, 2 * R, 0.112), (0, 0, 0.056), kind="cylinder"); k.col((0.030, 0.030, 0.041), (0, 0, 0.1325)); k.done(0.305, "glass", "hand soap", heavy=True, com=(0, 0, 0.050), breakable=True, behavior="soap_pump", liquid="#c99a4e")

def detangler(k, **_):
    """8 fl oz oval bottle with a white trigger head; the nozzle is turned a little."""
    w, d = 0.068, 0.046; k.loft("&cream", [oval(0.060, 0.040, 0.0, p=0.7), oval(0.066, 0.0445, 0.0014, p=0.7), oval(w, d, 0.0060, p=0.7), oval(w, d, 0.1130, p=0.7), oval(0.0600, 0.0430, 0.1260, p=0.75), oval(0.0400, 0.0340, 0.1370, p=0.85), oval(0.0290, 0.0290, 0.1420, p=1.0), oval(0.0280, 0.0280, 0.1480, p=1.0)], dens=0.45, angle=40)
    def fn(P): P = P.copy(); P[:, 1] = np.array([front(w, d, x, 0.7) for x in P[:, 0]]) - 0.0003; return P
    k.picture("&detangle", 0.060, 0.0825, (0, 0, 0.0610), (0, 0, 0), 14, 1, fn); k.lathe("&lilac_plastic", [(0, 0.1482), (0.0150, 0.1482), (0.0158, 0.1490), (0.0158, 0.1600), (0.0146, 0.1612), (0, 0.1612)], n=24)
    a = len(k.parts); k.loft("white", [[(x, y, z) for x, y in hl.rounded_rect(0.0200, D, 0.0060, 2)] for z, D in ((0.1610, 0.0240), (0.1720, 0.0260), (0.1760, 0.0300))]); k.box("white", (0.0210, 0.0620, 0.0220), (0, -0.0060, 0.1860), bev=0.0050, segs=2); k.box("&lilac_plastic", (0.0150, 0.0090, 0.0150), (0, -0.0410, 0.1870), (0, 14, 0), bev=0.0016, segs=1)
    k.sweep("&lilac_plastic", hl.catmull([(0, -0.0250, 0.1770), (0, -0.0330, 0.1660), (0, -0.0330, 0.1520), (0, -0.0400, 0.1390)], 4), hl.rounded_rect(0.0150, 0.0040, 0.0018, 1), up=(1, 0, 0)); k.turn(hl.Matrix.Rotation(math.radians(-19), 4, "Z"), a)
    n = math.radians(-19); k.fx("nozzle", {"fx": "nozzle"}, (0.0462 * math.sin(n), -0.0462 * math.cos(n), 0.1870), (0, 0, -19)); k.col((0.063, 0.042, 0.136), (0, 0, 0.068)); k.col((0.030, 0.034, 0.030), (0, 0, 0.150)); k.col((0.022, 0.074, 0.030), (-0.003, -0.008, 0.184), (0, 0, -19)); k.done(0.205, "plastic", "detangling spray", heavy=True, com=(0, 0, 0.064), behavior="sprayer", jet="trigger", grip={"rot": [0, 0, -161], "upright": True})          # -161: the nozzle, 19 degrees off the front, points away from the hand

def lid(k, R, h, cell, name, mass, at=None, rot=(0, 0, 0)):
    """Screw lid as its own loose thing: lies with the opening down at `at`."""
    c = k.child("lid", at, rot); c.lathe(cell, [(0, h - 0.0012), (R - 0.0014, h - 0.0012), (R - 0.0012, 0.0), (R, 0.0), (R, h - 0.0014), (R - 0.0014, h), (0, h)], n=30); c.col((1.9 * R, 1.9 * R, h), (0, 0, h / 2), kind="cylinder"); c.done(mass, "plastic", name)

def gel(k, **_):
    """150 ml jar, 48 mm wide print band; a finger went through the gel. The lid lies 7 cm beside it."""
    R, H = 0.0310, 0.052; p = k.child("jar"); p.lathe("@dt_clear", [(0, 0.0016), (R - 0.0040, 0.0), (R - 0.0010, 0.0006), (R, 0.0030), (R, 0.0380), (R - 0.0024, 0.0400), (R - 0.0024, H), (R - 0.0042, H), (R - 0.0042, 0.0060), (0, 0.0050)], n=32, dens=0.0)
    r = R - 0.0050; z = 0.0290; q = [(r * u * math.cos(a), r * u * math.sin(a)) for u in (0.45, 1.0) for a in [2 * math.pi * i / 20 for i in range(20)]]; f = lambda x, y: z + 0.0022 * math.sin(x * 190) - 0.0070 * math.exp(-((y - 0.3 * x) / 0.0062) ** 2); m = [[(x, y, 0.0056 if j < 1 else f(x, y) if j > 1 else z - 0.008) for x, y in q[20:]] for j in range(3)] + [[(x, y, f(x, y)) for x, y in q[:20]]]
    p.loft("$coral", m, angle=60); p.wrap("&gel", R + 0.0003, 0.0260, (0, 0, 0.0070), -139, 139, 28); p.cup(R, H, 0.0040, 8); p.done(0.130, "plastic", "glitter gel"); s = k.seed; lid(k, 0.0325, 0.0150, "&lilac_plastic", "lid", 0.011, (0.070, 0.012 + 0.006 * (s % 3), 0), (0, 0, 40))

def salt(k, **_):
    """20 oz jar, 92 mm across, no lid any more; the salt has gone hard on one side, the scoop is stuck in it."""
    R, H = 0.0460, 0.110; p = k; p.lathe("@glass_drink", [(0, 0.0024), (R - 0.0080, 0.0006), (R - 0.0030, 0.0), (R, 0.0040), (R, 0.0900), (R - 0.0030, 0.0960), (R - 0.0030, H - 0.0010), (R - 0.0040, H), (R - 0.0056, H - 0.0010), (R - 0.0056, 0.0950), (R - 0.0030, 0.0880), (R - 0.0030, 0.0070), (R - 0.0080, 0.0050), (0, 0.0050)], n=40, dens=0.0)
    r = R - 0.0036; A = [2 * math.pi * i / 26 for i in range(26)]; f = lambda x, y: 0.0430 + 0.24 * x + 0.0022 * math.sin(x * 260 + 1) * math.sin(y * 230) - 0.004 * math.exp(-((x + 0.012) ** 2 + (y - 0.006) ** 2) / 0.0003); top = lambda u: [(r * u * math.cos(a), r * u * math.sin(a), f(r * u * math.cos(a), r * u * math.sin(a))) for a in A]
    p.loft("&salt", [[(r * 0.94 * math.cos(a), r * 0.94 * math.sin(a), 0.0056) for a in A], [(r * math.cos(a), r * math.sin(a), 0.0090) for a in A], top(1.0), top(0.72), top(0.42), top(0.16)], angle=24)
    for i in range(16): a, u = p.r.uniform(0, 6.28), r * 0.86 * math.sqrt(p.r.random()); x, y = u * math.cos(a), u * math.sin(a); e = p.r.uniform(0.0018, 0.0044); p.box("&salt", (e, e * 0.9, e * 0.8), (x, y, f(x, y) + e * 0.2), (p.r.uniform(0, 90), p.r.uniform(0, 90), 0), bev=0, segs=1)
    p.wrap("&sm_salt", R + 0.0003, 0.052, (0, 0, 0.0230), -49, 49, 18); T = hl.Matrix.Translation((-0.016, 0.006, 0.0400)) @ hl.Matrix.Rotation(math.radians(-15.6), 4, "Y") @ hl.Matrix.Rotation(math.radians(25), 4, "Z"); a = len(p.parts)          # wooden scoop: the bowl is in the salt, the handle leans on the rim: 15.6 degrees, at z 0.110 its outer side is at r 39.6 mm, the glass begins at 40.4
    p.sphere("&wood_oar", 0.0130, (0, 0, 0), 14, (1, 0.7, 1.3)); p.cyl("&wood_oar", 0.0034, 0.0820, (0, 0, 0.0120), n=10, bev=0.0012); p.turn(T, a)
    p.col((2 * R, 2 * R, H), (0, 0, H / 2), kind="cylinder"); p.done(0.560, "glass", "bath salt", heavy=True, com=(0.004, 0, 0.036), breakable=True)

build = assembler({"saltmeadow": saltmeadow, "quill": quill, "detangler": detangler, "gel": gel, "salt": salt})
