"""Sizes of the cookware, plain Python (no Blender), so the assets, the layout and the check script use the same numbers.
Every round vessel is an outline of (radius, height) points: outside from the axis over the base to the rim, inside from the rim back to the axis.
nest(small, big) = how high a small one stands inside a bigger one, lid_z(pot, lid) = where a lid rests. Metres."""
import math
import numpy as np
GAP = 0.0005
RAD = math.radians

# ------------------------------------------------------------------ outlines
def fillet(pts, radii, seg=5):
    """Rounds the inner corners of an open polyline. radii: one number or {index: radius}."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        r = radii.get(i, 0) if isinstance(radii, dict) else radii; a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u = (a[0] - b[0], a[1] - b[1]); v = (c[0] - b[0], c[1] - b[1]); lu, lv = math.hypot(*u), math.hypot(*v)
        if r <= 0 or lu < 1e-9 or lv < 1e-9: out.append(b); continue
        u = (u[0] / lu, u[1] / lu); v = (v[0] / lv, v[1] / lv); co = max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])); half = math.acos(co) / 2
        if half > 1.56: out.append(b); continue
        d = min(r / math.tan(half), lu * 0.48, lv * 0.48); r = d * math.tan(half); p, q = (b[0] + u[0] * d, b[1] + u[1] * d), (b[0] + v[0] * d, b[1] + v[1] * d)
        m = (u[0] + v[0], u[1] + v[1]); lm = math.hypot(*m); k = r / math.sin(half); o = (b[0] + m[0] / lm * k, b[1] + m[1] / lm * k)
        a0, a1 = math.atan2(p[1] - o[1], p[0] - o[0]), math.atan2(q[1] - o[1], q[0] - o[0]); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(o[0] + r * math.cos(a0 + da * j / seg), o[1] + r * math.sin(a0 + da * j / seg)) for j in range(seg + 1)]
    return out + [pts[-1]]

def arc(cx, cz, r, a0, a1, n): return [(cx + r * math.cos(RAD(a0 + (a1 - a0) * i / n)), cz + r * math.sin(RAD(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def cut(pts, z):
    """The part of a rising outline below height z, ending exactly there."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if b[1] >= z:
            t = 0 if b[1] == a[1] else (z - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * t, z)); return out
        out.append(b)
    return out

def offset(pts, d):
    """Points moved to the left of the walking direction (for an outside that rises, left = inwards)."""
    out = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; t = (b[0] - a[0], b[1] - a[1]); l = math.hypot(*t) or 1; out.append((max(0.0, pts[i][0] - t[1] / l * d), pts[i][1] + t[0] / l * d))
    return out

def shell(out, t, floor, lip="round", b=0.002):
    """out: outside from (0, 0) to the rim. Returns (outside, inside) with the rim shared between them: lip 'round' (as thick as the wall),
    'roll' = bead of radius b rolled outwards. inside runs from the rim down to (0, floor)."""
    h = out[-1][1]
    if lip == "roll":
        a = math.degrees(math.acos((b - t) / b)); lo = cut(out, h - b - b * math.sin(RAD(a))); ri = out[-1][0] - t; ring = arc(ri + b, h - b, b, -180 + a, 180, 9); outside = lo + ring[1:]; top = h - b
    else:
        lo = cut(out, h - t / 2); ring = arc(lo[-1][0] - t / 2, h - t / 2, t / 2, 0, 180, 4); outside = lo + ring[1:]; top = h - t / 2
    ins = [(r, max(floor, z)) for r, z in offset(cut(out, top), t)]; ins[0] = (0.0, floor); ins[-1] = outside[-1]
    keep = [ins[0]]
    for p in ins[1:]:
        if math.dist(p, keep[-1]) > 2e-4 and p[0] > keep[-1][0] - 1e-6: keep.append(p)
    if keep[-1] != ins[-1]: keep[-1] = ins[-1]
    return outside, keep[::-1]

def side(rb, rt, h, rr): return fillet([(0, 0), (rb, 0), (rt, h)], rr, 6)                                     # straight wall on a flat base
def dome(rf, rt, h, n=14, p=1.0): return [(0, 0)] + [(rf + (rt - rf) * math.sin(RAD(90 * i / n)) ** p, h * (1 - math.cos(RAD(90 * i / n)))) for i in range(n + 1)]   # bowl: flat foot, wall upright at the rim

def r_at(pts, z, most=True):
    """Largest (or smallest) radius of an outline at a height."""
    r = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(pts, pts[1:]) if min(a[1], b[1]) - 1e-9 <= z <= max(a[1], b[1]) + 1e-9 and abs(b[1] - a[1]) > 1e-9]
    r += [p[0] for p in pts if abs(p[1] - z) < 1e-9]; return (max(r) if most else min(r)) if r else None

def filled(ins, floor, lift):
    """container.profile for the app: [[radius, height], ...] of the inside from the floor to the rim, heights counted from the origin of the prop (the body stands `lift` above it)."""
    d = ins[0][1] - floor; return [[round(r_at(ins, floor + f * d), 4), round(floor + lift + (f if f > 0.02 else 0) * d, 4)] for f in (0.012, 0.05, 0.13, 0.27, 0.45, 0.64, 0.83, 1.0)]

def nest(small, big, gap=0.0004, step=0.0002):
    """Height at which `small` rests inside `big` (both (outside, inside), standing upright on the same axis)."""
    so, bi = small[0], big[1]; top = max(p[1] for p in big[0]); dz = bi[-1][1] + gap; hs = max(p[1] for p in so); Z = [i * hs / 160 for i in range(161)]; R = [r_at(so, z) or 0 for z in Z]
    while dz < top + 0.05:
        if all(z + dz > top or r <= (r_at(bi, z + dz, True) or 9) - gap for z, r in zip(Z, R)): return round(dz, 5)
        dz += step
    return round(top + gap, 5)

# ------------------------------------------------------------------ pots. wall t, base floor, handles in pot.py. litres are to the brim of the inside
def _pot(rb, rt, h, t, floor, rr, lip, b=0.002): return dict(out=side(rb, rt, h, rr), t=t, floor=floor, lip=lip, b=b, rb=rb, rt=rt, h=h)
POTS = {
    "saucepan": dict(_pot(0.0785, 0.0800, 0.095, 0.0012, 0.0055, 0.0100, "roll", 0.0022), litres=1.65, mass=0.98, name="saucepan"),
    "saucepan_l": dict(_pot(0.0985, 0.1000, 0.104, 0.0012, 0.0055, 0.0110, "roll", 0.0022), litres=2.85, mass=1.25, name="big saucepan"),
    "stock": dict(_pot(0.1190, 0.1205, 0.178, 0.0012, 0.0060, 0.0120, "roll", 0.0022), litres=7.5, mass=2.10, name="stockpot"),
    "dutch": dict(_pot(0.1160, 0.1300, 0.113, 0.0045, 0.0050, 0.0260, "round"), litres=4.6, mass=3.45, name="dutch oven"),
    "saute": dict(_pot(0.1290, 0.1320, 0.062, 0.0014, 0.0060, 0.0110, "roll", 0.0022), litres=2.75, mass=1.55, name="saute pan"),
}
for k, v in POTS.items(): v["shell"] = shell(v["out"], v["t"], v["floor"], v["lip"], v["b"]); v["ri"] = v["rt"] - v["t"]; v["ro"] = max(p[0] for p in v["shell"][0]); v["depth"] = v["h"] - v["floor"]

# ------------------------------------------------------------------ lids: a collar goes into the pot, a flange rests on the rim. Origin = lower edge of the collar
LIDS = {k: dict(collar=c, flange=v["ro"] + f, rc=v["rt"] - v["t"] - 0.0012 - 0.75 * c * (v["rt"] - v["rb"]) / v["h"], dome=d, t=t, mass=m, glass=g) for k, c, f, d, t, m, g in (
    ("saucepan", 0.0070, 0.0010, 0.017, 0.0010, 0.34, False), ("saucepan_l", 0.0070, 0.0010, 0.022, 0.0030, 0.47, True), ("stock", 0.0070, 0.0010, 0.024, 0.0010, 0.62, False),
    ("dutch", 0.0060, 0.0012, 0.023, 0.0042, 1.75, False), ("saute", 0.0070, 0.0010, 0.021, 0.0010, 0.60, False)) for v in (POTS[k],)}

def lid_z(kind, on=0.0): return on + POTS[kind]["h"] + 0.0004 - LIDS[kind]["collar"]                      # on = height of the pot's origin
def lid_top(kind): l = LIDS[kind]; return l["collar"] + l["t"] + l["dome"]

# ------------------------------------------------------------------ frying pans
PANS = {
    "iron": dict(rb=0.1050, rt=0.1300, h=0.0505, t=0.0045, floor=0.0048, rr=0.0140, lip="round", mass=2.30, handle=0.127, name="cast iron skillet"),
    "nonstick": dict(rb=0.1130, rt=0.1510, h=0.0500, t=0.0030, floor=0.0042, rr=0.0340, lip="round", mass=1.05, handle=0.200, name="frying pan"),
    "nonstick_s": dict(rb=0.0750, rt=0.1020, h=0.0400, t=0.0026, floor=0.0036, rr=0.0260, lip="round", mass=0.56, handle=0.165, name="egg pan"),
    "steel": dict(rb=0.0950, rt=0.1280, h=0.0480, t=0.0020, floor=0.0050, rr=0.0300, lip="round", mass=1.10, handle=0.190, name="steel frying pan"),
}
for v in PANS.values(): v["shell"] = shell(side(v["rb"], v["rt"], v["h"], v["rr"]), v["t"], v["floor"], v["lip"]); v["ro"] = v["rt"]

# ------------------------------------------------------------------ bowls (nested sets)
BOWLS = {
    "steel": [dict(rf=0.058, rt=0.1400, h=0.1250, t=0.0007, mass=0.46, name="mixing bowl"), dict(rf=0.050, rt=0.1200, h=0.1100, t=0.0007, mass=0.34, name="mixing bowl"), dict(rf=0.043, rt=0.1000, h=0.0930, t=0.0007, mass=0.24, name="small mixing bowl"), dict(rf=0.034, rt=0.0800, h=0.0770, t=0.0007, mass=0.16, name="small steel bowl")],
    "glass": [dict(rf=0.062, rt=0.1300, h=0.1130, t=0.0050, mass=1.35, name="glass mixing bowl"), dict(rf=0.050, rt=0.1060, h=0.0930, t=0.0048, mass=0.88, name="glass mixing bowl"), dict(rf=0.040, rt=0.0820, h=0.0740, t=0.0045, mass=0.52, name="glass bowl")],
}
for kind, L in BOWLS.items():
    for b in L: b["shell"] = shell(dome(b["rf"], b["rt"], b["h"], 14, 0.92), b["t"], b["t"], "roll" if kind == "steel" else "round", 0.0026); b["ro"] = max(p[0] for p in b["shell"][0])
COLANDER = dict(rf=0.060, rt=0.1180, h=0.1000, t=0.0008, foot=0.018, mass=0.52)
COLANDER["shell"] = shell(dome(COLANDER["rf"], COLANDER["rt"], COLANDER["h"], 14, 0.95), COLANDER["t"], COLANDER["t"], "roll", 0.0026); COLANDER["ro"] = max(p[0] for p in COLANDER["shell"][0])

# ------------------------------------------------------------------ jars: r, h outside with the lid. The first four fit the places of the old stand-ins on the shelves
JARS = {
    "clip": dict(r=0.0530, h=0.1980, lid="clip"), "mason": dict(r=0.0415, h=0.1300, lid="band"), "wood_s": dict(r=0.0500, h=0.1220, lid="wood"), "canister": dict(r=0.0570, h=0.1780, lid="wood"),
    "wood_l": dict(r=0.0730, h=0.2180, lid="wood"), "tall": dict(r=0.0470, h=0.2850, lid="wood"), "ceramic": dict(r=0.0640, h=0.1700, lid="ceramic"),
}
SPICE = dict(r=0.0222, h=0.1040)

CROCK = dict(ro=0.0750, ri=0.0690, h=0.1680, floor=0.0080)
TOWEL_ROLL = dict(h=0.2790, r=0.0560, core=0.0210)

# ------------------------------------------------------------------ baking things: w, d outside at the rim, h, slope = how much narrower the floor is on each side, pitch = distance of two that lie in each other
TRAYS = {
    "half": dict(w=0.4570, d=0.3300, h=0.0250, slope=0.0115, r=0.0220, t=0.0011, lip=0.0050, pitch=0.0081, mass=0.86, name="baking sheet"),
    "quarter": dict(w=0.3300, d=0.2410, h=0.0250, slope=0.0115, r=0.0200, t=0.0010, lip=0.0050, pitch=0.0081, mass=0.42, name="small baking sheet"),
    "loaf": dict(w=0.2350, d=0.1350, h=0.0700, slope=0.0110, r=0.0140, t=0.0011, lip=0.0060, pitch=0.0300, mass=0.41, name="loaf pan"),
    "baker": dict(w=0.3420, d=0.2380, h=0.0600, slope=0.0100, r=0.0300, t=0.0065, lip=0.0, pitch=0.0650, mass=1.90, name="baking dish"),
}
CAKE = dict(out=side(0.1120, 0.1140, 0.0500, 0.006), t=0.0010, floor=0.0010, mass=0.33); CAKE["shell"] = shell(CAKE["out"], CAKE["t"], CAKE["floor"], "roll", 0.0022)
PIE = dict(out=side(0.0900, 0.1230, 0.0430, 0.012), t=0.0055, floor=0.0060, mass=0.98); PIE["shell"] = shell(PIE["out"], PIE["t"], PIE["floor"], "round")
MUFFIN = dict(w=0.3950, d=0.2700, h=0.0320, mass=0.52, pitch=0.0100)
RACK = dict(w=0.4200, d=0.3000, h=0.0210, mass=0.34)

# ------------------------------------------------------------------ how a loose thing comes to rest on a flat place
def _hull2(q):
    q = sorted(set((round(float(a), 7), round(float(b), 7)) for a, b in q))
    if len(q) < 3: return q
    def half(pts):
        h = []
        for p in pts:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(q) + half(q[::-1])

def rest(P, com, tol=2e-5, steps=40):
    """Rolls a stiff thing over its edges until it lies safely. P (n, 3), com = middle of its mass. Returns the turn R (3 x 3): new points = P @ R.T."""
    P = np.asarray(P, float).copy(); R = np.eye(3); c = np.asarray(com, float).copy()
    for _ in range(steps):
        z = P[:, 2].min(); P[:, 2] -= z; c[2] -= z; on = _hull2(P[P[:, 2] < tol][:, :2]); q = c[:2]; best = None
        if len(on) >= 3:
            out = [(b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]) for a, b in zip(on, on[1:] + on[:1])]
            if min(out) >= -1e-12: break
        for a, b in zip(on, on[1:] + on[:1]):                              # nearest place of the feet to the middle of the mass: an edge or a corner
            a, b = np.array(a), np.array(b); d = b - a; t = np.clip((q - a) @ d / max(d @ d, 1e-18), 0, 1); p = a + d * t; l = np.linalg.norm(q - p)
            if best is None or l < best[0]: best = (l, p, d / max(np.linalg.norm(d), 1e-12) if 1e-6 < t < 1 - 1e-6 else None)
        l, p, d = best
        if d is None: u = (q - p) / l if l > 1e-9 else np.array([1.0, 0.0])
        else: u = np.array([-d[1], d[0]]); u = u if (q - p) @ u >= 0 else -u
        s = (P[:, :2] - p) @ u; h = P[:, 2]; ang = np.arctan2(h, s); ang = np.where((h > tol) & (ang > 1e-7), ang, 9.0); a = float(ang.min())
        if a > 3.2: break
        k = np.array([-u[1], u[0], 0.0]); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); M = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K        # turns u towards -z
        o = np.array([p[0], p[1], 0.0]); P = (P - o) @ M.T + o; c = M @ (c - o) + o; R = M @ R
    return R

def lean(d, a, turn, floor=0.0085):
    """Place of a tool (cookware_tools_common) in the crock: its foot is close to the wall at angle a - turn / 2 and its back touches the rim at a + turn / 2. Returns (origin, axes as rows): the flat side (-y) looks to the middle, a tool with out=True looks outwards."""
    zc = CROCK["h"] - 0.004; w, t = max(((b[0], b[1]) for b, c, *_ in d["cols"] if abs(c[2] - 0.172) <= b[2] / 2 + 0.004), default=(2 * d["r"], 2 * d["r"])); fw, ft = d["cols"][0][0][:2]; ri = CROCK["ri"]
    r0, r1 = ri - math.hypot(fw, ft) / 2 - 0.0008, math.sqrt(ri * ri - (w / 2 + 0.001) ** 2) - t / 2 - 0.0007; f, g = RAD(a - turn / 2), RAD(a + turn / 2); A = np.array([r0 * math.cos(f), r0 * math.sin(f), floor]); B = np.array([r1 * math.cos(g), r1 * math.sin(g), zc])
    u = (B - A) / np.linalg.norm(B - A); s = math.sqrt(max(0.0, 1 - u[2] ** 2)); A[2] += math.hypot(fw, ft) / 2 * s + 0.0004; u = (B - A) / np.linalg.norm(B - A); out = np.array([math.cos(g), math.sin(g), 0.0]); y = out - u * (out @ u); y /= np.linalg.norm(y); y = -y if d.get("out") else y
    return A, np.stack([np.cross(y, u), y, u])
