"""The forms of the packages, part 1: cans, closures, bottles, jars, squeeze bottles, cups, the bottle carrier. Boxes, cartons, sacks and film bags: packaged_fold_common.py.
numpy only. Every function gives a Shape of packaged_geo_common.py. Sizes in metres, measured things: see cook/lanes/B/packaged.md.
The app fills clear vessels with ROUND liquids (app/src/fx/liquid.js), so every clear vessel here is round inside."""
import math
import numpy as np
from packaged_geo_common import *

TIN = tile("packaged_tin", 0.12); ALU = tile("packaged_alu", 0.10); STEEL = tile("packaged_wire", 0.05); GOLDLID = tile("packaged_goldlid", 0.10)
GLASS, GREEN, AMBER, HDPE = {"m": "glass_thin", "c": (0, 0)}, {"m": "packaged_glass_green", "c": (0, 0)}, {"m": "packaged_glass_amber", "c": (0, 0)}, pal("hdpeair", "packaged_hdpe")
PET = {"m": "packaged_pet", "c": (0, 0)}
def wet(c): return pal(c, "packaged_wet")          # sauces, jam, brine: the same colours, glossy
def lac(c): return pal(c, "packaged_lacquer")      # painted metal
def soft(c): return pal(c, "packaged_hdpe")        # polyethylene: a broad, soft sheen
def ell(a, b, n, x=0.0, y=0.0, e=2.0): t = np.linspace(-PI / 2, 1.5 * PI, n, endpoint=False); c, s = np.cos(t), np.sin(t); return [(x + a * math.copysign(abs(p) ** (2 / e), p), y + b * math.copysign(abs(q) ** (2 / e), q)) for p, q in zip(c, s)]
def spline(K, n):
    """Smooth way through the points K (Catmull-Rom), n points."""
    K = np.array(K, float); K = np.concatenate([[2 * K[0] - K[1]], K, [2 * K[-1] - K[-2]]]); m = len(K) - 3; out = []
    for u in np.linspace(0, m, n):
        i = min(int(u), m - 1); t = u - i; a, b, c, d = K[i:i + 4]; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)

# ------------------------------------------------------------------ cans
def ring_tab(g, z, y, spec, rot=0.0, k=1.0):
    """Ring of a food can: a thick raised loop with a 14 mm hole, nose and rivet 8 mm from the edge. y: place of the rivet."""
    q = Geo(); out = ell(0.0100 * k, 0.0102 * k, 16, 0, 0.0148 * k); ring_plate(q, out, ell(0.0070 * k, 0.0071 * k, 16, 0, 0.0150 * k), 0.0006, 0.0021, spec, 0.0005)
    ring_plate(q, ell(0.0062 * k, 0.0054 * k, 16, 0, 0.0024 * k, 2.8), ell(0.0030 * k, 0.0030 * k, 16, 0, 0.0008 * k), 0.0004, 0.0016, spec, 0.0004); lathe(q, [(0.0034 * k, 0), (0.0032 * k, 0.0011), (0.0026 * k, 0.0017), (0.0012 * k, 0.0014), (0, 0.0013)], spec, 14, at=(0, 0.0008 * k, 0))
    q.move(lambda P: turn(turn(P, rx=2.4), rz=rot, at=(0, 0, z)) + turn((0, y, 0), rz=rot)); g.join(q)
def food_can(art, R, H, mass, name, tab=True, seed=0, dent=None, n=40, beads=False, lid_turn=0.0, drawn=False):
    """Steel can. Three pieces: rolled seams 3 mm high and 1.2 mm proud at both ends, the body in between bare for some millimetres, then the paper with its glued lap. drawn: two pieces, round foot (tuna)."""
    RS = R + 0.0012; s = Shape((2 * RS, 2 * RS, H), mass, "metal", name); g = s.geo; low = H < 0.05
    if drawn: P = [(0, 0.0020), (R * 0.60, 0.0020), (R * 0.63, 0.0013), (R * 0.74, 0.0013), (R * 0.77, 0.0020), (R - 0.0086, 0.0020), (R - 0.0070, 0.0004), (R - 0.0058, 0), (R - 0.0044, 0.0002), (R - 0.0028, 0.0009), (R - 0.0013, 0.0022), (R - 0.0004, 0.0036), (R, 0.0050)]; z0 = 0.0058
    else: P = [(0, 0.0044), (R * 0.60, 0.0044), (R * 0.63, 0.0037), (R * 0.70, 0.0037), (R * 0.73, 0.0044), (R - 0.0036, 0.0046), (R - 0.0021, 0.0006), (R - 0.0010, 0), (R + 0.0004, 0), (RS, 0.0010), (RS, 0.0025), (R, 0.0032)]; z0 = 0.0056
    z1 = H - (0.0026 if low else 0.0032) - (0.0020 if low else 0.0040); P += [(R, z0)]; a = len(P); lab = R + 0.00012; P += [(lab, z0)]
    if beads:          # the wall is rolled into shallow waves, they press through the paper
        for i, z in enumerate(np.arange(z0 + 0.017, z1 - 0.0165, 0.0030)): P.append((lab - (0.00028 if i % 2 else 0.0), float(z)))
    P += [(lab, z1)]; b = len(P); hs = 0.0026 if low else 0.0032; zp = H - (0.0040 if low else 0.0050)
    P += [(R, z1), (R, H - hs), (R + 0.0008, H - hs + 0.0003), (RS, H - hs + 0.0009), (RS, H - 0.0009), (R + 0.0009, H - 0.0002), (R + 0.0002, H), (R - 0.0006, H - 0.0001), (R - 0.0013, H - 0.0008), (R - 0.0019, zp - 0.0004), (R - 0.0025, zp - 0.0011), (R - 0.0033, zp - 0.0011), (R - 0.0040, zp - 0.0002), (R - 0.0046, zp)]
    if tab: P += [(R - 0.0053, zp), (R - 0.0055, zp - 0.0003), (R - 0.0057, zp), (R * 0.79, zp), (R * 0.765, zp + 0.0006), (R * 0.70, zp + 0.0006), (R * 0.675, zp), (R * 0.40, zp), (R * 0.375, zp - 0.0006), (0, zp - 0.0006)]
    else: P += [(R * 0.83, zp), (R * 0.80, zp + 0.0008), (R * 0.74, zp + 0.0008), (R * 0.71, zp), (R * 0.62, zp), (R * 0.59, zp + 0.0007), (R * 0.53, zp + 0.0007), (R * 0.50, zp), (R * 0.41, zp), (R * 0.38, zp + 0.0006), (R * 0.32, zp + 0.0006), (R * 0.29, zp), (0, zp)]
    ph0 = None; mid_ = P[a - 1:b + 1]; n = cols(RS, n)
    if dent:          # a dent needs corners where it is: columns and rows close together there, wide apart elsewhere
        near = [(math.radians(ang), 0.55 * w_ / R * k) for ang, z, d, w_ in dent for k in (-3, -2, -1, 0, 1, 2, 3)]; far = [q for q in np.linspace(-PI, PI, n + 1) if all(abs(q - c - o) > 0.05 for c, o in near)]; ph0 = np.array(sorted({-PI, PI, *far, *(c + o for c, o in near if abs(c + o) < PI - 0.02)}))
        mid_ = mid_[:2] + [(lab, float(q)) for q in sorted(z + 0.36 * w_ * k for ang, z, d, w_ in dent for k in (-3, -2, -1, 0, 1, 2, 3)) if z0 + 0.0015 < q < z1 - 0.0015] + mid_[-2:]
    lathe(g, P[:a], TIN, n, phi=ph0, err=0.0002); lathe(g, mid_, [(0, pal("white")), (1, pr(art, "wrap")), (len(mid_) - 2, pal("white"))], n, phi=ph0, full=True); lathe(g, P[b:], TIN, n, phi=ph0, err=0.00015)          # three outlines with the same columns, welded by place
    w = 0.0090; ph = np.linspace(PI - w / R, PI, 6); W = 2 * PI * R; Z = np.linspace(z0, z1, 13 if not low else 5); lift = 0.0021 if seed % 6 == 3 else 0.0          # the lap: glued over the beginning of the label, on some cans a corner has come loose
    r = np.array([[lab + 0.00012 + lift * smooth((z - z1 + 0.013) / 0.013) * smooth((p - PI + 0.0075 / R) / (0.0075 / R)) for p in ph] for z in Z]); A = np.stack([r * np.sin(ph), -r * np.cos(ph), np.broadcast_to(Z[:, None], r.shape)], 2); U = np.stack(np.meshgrid(1 - (PI - ph) / (2 * PI), (Z - z0) / (z1 - z0)), 2); g.grid(A, pr(art), U); B = np.stack([(lab + 0.0) * np.sin(ph[-1:]).repeat(len(Z)), -(lab + 0.0) * np.cos(ph[-1:]).repeat(len(Z)), Z], 1)
    g.grid(np.stack([A[:, -1], A[:, -1] * (0.99985, 0.99985, 1)], 1) if lift else np.stack([A[:, -1], B], 1), pal("white"))
    if lift: g.grid(A, pal("cream"), None, True)
    if tab: ring_tab(g, zp + 0.0002, -(R - 0.0086), TIN, lid_turn, min(1.0, R / 0.034))
    if dent: dents(g, dent, R, seed)
    if drawn: s.cols.append(((2 * RS, 2 * RS, H - NEST), (0, 0, (H - NEST) / 2), "cylinder")); s.hs["collider"] = "compound"          # the foot of the next can stands in the lid
    return s
NEST = 0.0012
def dents(g, D, R, seed=0):
    """D: [(angle, z, depth, width)]: soft hollows as a can gets them in the bag."""
    def f(P):
        for ang, z, d, w in D:
            a = math.radians(ang); c = np.array([R * math.sin(a), -R * math.cos(a), z]); n = np.array([math.sin(a), -math.cos(a), 0]); t = np.array([math.cos(a), math.sin(a), 0]); q = P - c; u = q @ t; v = q[:, 2]; e = np.exp(-((u / w) ** 2 + (v / (w * 0.65)) ** 2)) * (np.hypot(P[:, 0], P[:, 1]) > R * 0.86) * (P @ n > 0); P = P - n * (d * e)[:, None]
        return P
    g.move(f)
def drink_can(art, R, H, name, liquid, level=1.0, opened=False, slim=False, n=64, colour=None, mass=None):
    """Two piece aluminium can: domed bottom with a 48 mm stand ring, printed wall, neck drawn in smoothly over 13 mm, a lid that lies 6 mm deep, stay-on tab."""
    s = Shape((2 * R, 2 * R, H), mass or (0.014 + 0.355 * level), "metal_thin", name); g = s.geo; rn = 0.0261; nk = 0.0095 if slim else 0.0135; ze = H - 0.0052
    P = [(0, 0.0104), (0.0100, 0.0096), (0.0168, 0.0074), (0.0208, 0.0042), (0.0225, 0.0012), (0.0232, 0.0002), (0.0240, 0), (0.0247, 0.0003), (0.0256, 0.0013), (0.0268, 0.0030), (0.0280, 0.0046)]; a = len(P) - 1; k = (R - 0.0280); P += [(0.0280 + k * q, 0.0046 + zq) for q, zq in ((0.40, 0.0024), (0.72, 0.0050), (0.92, 0.0078), (1.0, 0.0112))] + [(R, H * 0.45)]
    P += [(R - (R - rn) * float(smooth(q)), ze - nk + nk * q) for q in np.linspace(0, 1, 11)]; b = len(P) - 1; z0, z1 = 0.0046, ze; zt = H - 0.0060
    P += [(rn, H - 0.0036), (rn + 0.0004, H - 0.0031), (0.02715, H - 0.0025), (0.02735, H - 0.0018), (0.02730, H - 0.0009), (0.02690, H - 0.0002), (0.02630, H), (0.02565, H - 0.0004), (0.02530, H - 0.0014), (0.02440, H - 0.0058), (0.02400, H - 0.0071), (0.02340, H - 0.0077), (0.02270, H - 0.0074), (0.02210, H - 0.0062), (0.02150, zt), (0, zt)]
    lathe(g, P, [(0, ALU), (a, pr(art, "wrap", z=(z0, z1))), (b, ALU)], n, front=0.2604); y = -0.0088
    q = Geo(); ring_plate(q, ell(0.0112, 0.0088, 20, 0, y, 2.2), ell(0.0105, 0.0081, 20, 0, y, 2.2), -0.0001, 0.0003, ALU, 0.0002); q.move(lambda p: p + (0, 0, zt)); g.join(q); lathe(g, [(0.0150, zt), (0.0146, zt + 0.00035), (0.0141, zt)], ALU, 32, phi=np.linspace(-0.62 * PI, 0.62 * PI, 15) + PI, at=(0, 0.0030, 0))
    if opened: q = Geo(); plate(q, ell(0.0101, 0.0077, 32, 0, y, 2.2), None, 0, 0.00025, pal("dark")); q.move(lambda p: p + (0, 0, zt)); g.join(q); q = Geo(); plate(q, ell(0.0092, 0.0055, 20, 0, 0, 2.2), None, 0, 0.0004, ALU); q.move(lambda p: turn(p, rx=62, at=(0, y + 0.0048, zt - 0.0050))); g.join(q)
    t = s.part("tab", (0, 0, 0), {"part": "tab"}); q = Geo(); ring_plate(q, ell(0.0075, 0.0125, 20, 0, 0.0064, 2.8), ell(0.0050, 0.0042, 20, 0, 0.0126, 2.5), 0, 0.0015, ALU, 0.0005); ring_plate(q, ell(0.0056, 0.0042, 14, 0, 0.0008, 2.6), ell(0.0030, 0.0026, 14, 0, 0.0004, 2.2), 0.0002, 0.0018, ALU, 0.0003); lathe(q, [(0.0030, 0.0010), (0.0028, 0.0020), (0.0022, 0.0026), (0, 0.0024)], ALU, 14, at=(0, 0.0004, 0)); q.move(lambda p: turn(p, rx=1.6, at=(0, 0, zt + 0.0012))); t.join(q)
    s.fx.append(("spout", {"part": "spout"}, (0, -0.0215, H))); s.hs.update({"behavior": "pour", "container": {"capacity": 0.355, "inner": [0.0240, round(rn - 0.001, 4), round(H - 0.018, 4)], "base": 0.0108, "content": liquid, "level": round(level * 0.96, 3), **({} if opened else {"seal": "tab"}), **(colour or {})}}); return s

# ------------------------------------------------------------------ closures
def screw_cap(r, h, spec, n=60, knurl=0.00035, top=None, drop=0.0006, ring=True):
    """Plastic cap, its lower edge at z = 0: tamper ring with a gap, ribbed skirt, soft edge, flat top with a print."""
    g = Geo(); z0 = 0.0034 if ring else 0.0; prof = ([(r - 0.0010, 0.0003), (r + 0.0002, 0), (r + 0.0002, 0.0024), (r - 0.0009, 0.0027), (r - 0.0009, 0.0031)] if ring else []) + [(r - 0.0002, z0), (r, z0 + 0.0004), (r, h - 0.0024), (r - 0.0004, h - 0.0011), (r - 0.0012, h - 0.0003), (r - 0.0024, h), (r - 0.0036, h - drop), (0, h - drop)]; i = len(prof) - 2; rib = ribs(max(6, n // 2), knurl * 2) if knurl else round_; f = lambda ph, q, z: rib(ph, q, z) if z0 + 0.0002 < z < h - 0.0012 and q > r - 0.0006 else round_(ph, q, z)
    lathe(g, prof, [(0, spec), (i, top or spec)], n, sec=f); return g
def lug_lid(R, spec, top, h=0.0150, n=48):
    """Twist-off lid of a jar: one piece of metal with a rolled lower edge, four lugs pressed inwards, a pressed ring and the safety button."""
    g = Geo(); P = [(R - 0.0016, 0.0013), (R - 0.0010, 0.0002), (R + 0.0002, 0), (R + 0.0011, 0.0005), (R + 0.0013, 0.0013), (R + 0.0008, 0.0021), (R - 0.0001, 0.0025), (R - 0.0003, 0.0034), (R - 0.0004, h - 0.0032), (R - 0.0008, h - 0.0014), (R - 0.0018, h - 0.0003), (R - 0.0030, h), (R - 0.0044, h - 0.0002), (R - 0.0056, h - 0.0011), (R - 0.0066, h - 0.0014), (R * 0.60, h - 0.0014), (R * 0.57, h - 0.0009), (R * 0.53, h - 0.0009), (R * 0.50, h - 0.0014), (0.0108, h - 0.0014), (0.0098, h - 0.0008), (0.0070, h - 0.0005), (0, h - 0.0004)]
    def f(ph, q, z): d = 0.0007 * np.exp(-(((ph + PI / 4) % (PI / 2) - PI / 4) / 0.13) ** 2) if z < 0.0024 else 0.0; return (q - d) * np.sin(ph), -(q - d) * np.cos(ph)
    t = dict(top); t["map"] = "disc"; t["R"] = R + 0.0005; lathe(g, P, [(0, spec), (9, t if "r" in t else spec)], n, sec=f); return g
def crown(spec_top, spec):
    """Crown cap, 32 mm over its 21 flutes, 6 mm high."""
    g = Geo(); r = 0.0133; w = lambda ph, z: 0.0027 * np.clip(1 - z / 0.0050, 0, 1) ** 1.3 * (0.42 + 0.58 * (0.5 + 0.5 * np.cos(21 * ph))); f = lambda ph, q, z: ((q + w(ph, z)) * np.sin(ph), -(q + w(ph, z)) * np.cos(ph)) if q > r - 0.0004 else round_(ph, q, z)
    lathe(g, [(r - 0.0003, 0.0004), (r, 0), (r, 0.0012), (r, 0.0026), (r, 0.0040), (r - 0.0006, 0.0052), (r - 0.0020, 0.0059), (r - 0.0050, 0.0062), (0, 0.0063)], [(0, spec), (4, {**spec_top, "map": "disc", "R": r + 0.0006})], 84, sec=f); return g

# ------------------------------------------------------------------ glass
def vessel(s, prof, spec, n=48, sec=round_, wall=0.0, phi=None):
    """The outside of a bottle, and its mouth with the inner wall down to `wall` metres below the rim, so that the neck reads as thick."""
    P = list(prof); r, z = P[-1]
    if wall: P += [(r - 0.0009, z + 0.0004), (r - 0.0022, z - 0.0002)] + [(max(p[0] - 0.0024, 0.002), p[1]) for p in reversed(prof) if z - wall < p[1] < z - 0.002]
    lathe(s.geo, P, spec, n, sec, phi)
def inner(prof, wall, floor, top):
    """What fills a vessel: outline of the inside from `floor` to the height `top`."""
    r = [p[0] for p in prof if p[1] >= 0.003]; z = [p[1] for p in prof if p[1] >= 0.003]; f = lambda q: float(np.interp(q, z, r)) - wall; Z = [floor + 0.0010] + [q for q in z if floor + 0.003 < q < top - 0.0015] + [top]; return [(0, floor), (f(floor + 0.004) - 0.0020, floor)] + [(f(q), q) for q in Z] + [(0, top)]
def prof_of(P): return [[round(float(r), 4), round(float(z), 4)] for r, z in P[1:-1]]
def level_at(I, z):
    """Share of the volume of the inside I up to the height z."""
    Z = np.linspace(I[0][1], I[-1][1], 400); R = np.interp(Z, [p[1] + 1e-9 * i for i, p in enumerate(I[:-1])], [p[0] for p in I[:-1]]); V = np.cumsum(R ** 2); return round(float(np.interp(z, Z, V / V[-1])), 3)
def bottle_hs(s, prof, wall, floor, litres, liquid, level, full=None, **q):
    """level: 0..1 of what is in a full bottle; full: height to which it is filled when it is new."""
    I = inner(prof, wall, floor, prof[-1][1]); top = level_at(I, full) if full else 1.0; s.hs.update({"behavior": "pour", "container": {"capacity": litres, "inner": [round(I[1][0], 4), round(I[-2][0], 4), round(prof[-1][1] - floor, 4)], "base": floor, "content": liquid, "level": round(level * top, 3), "profile": prof_of(I), **q}}); s.fx.append(("spout", {"part": "spout"}, (0, -prof[-1][0], prof[-1][1])))
def beer(seed=0, opened=False):
    """Long neck: shoulder in one line into the neck, a strong glass collar 27 mm wide under the crown cap, filled to 55 mm below it."""
    H = 0.2290; s = Shape((0.0616, 0.0616, H), 0.55, "glass", "beer bottle", breakable=True); R = 0.0308
    P = [(0, 0.0060), (0.0170, 0.0045), (0.0240, 0.0006), (0.0262, 0), (0.0282, 0.0005), (0.0300, 0.0026), (R, 0.0070), (R, 0.1230)] + [tuple(q) for q in spline([(R, 0.1230), (0.0300, 0.1330), (0.0272, 0.1450), (0.0229, 0.1580), (0.0187, 0.1710), (0.0160, 0.1850), (0.0146, 0.2000), (0.0134, 0.2115)], 17)[1:]] + [(0.0126, 0.2130), (0.0128, 0.2138), (0.0133, 0.2146), (0.0136, 0.2160), (0.0136, 0.2206), (0.0131, 0.2222), (0.0129, 0.2262), (0.0123, 0.2276)]
    vessel(s, P, AMBER, 48); patch(s.geo, P, round_, 0.0160, 0.1040, 0.0760, pr("beer_front")); patch(s.geo, P, round_, 0.0230, 0.0970, 0.0620, pr("beer_back"), mid=PI); patch(s.geo, P, round_, 0.1770, 0.2050, 0.0840, pr("beer_neck"), sag=0.00002)
    if not opened: s.part("cap", (0, 0, 0.2227), {"part": "cap"}).join(crown(pr("beercap"), lac("rust")))
    bottle_hs(s, P, 0.0030, 0.0080, 0.355, "beer", 0.0 if opened else 1.0, 0.1680, **({} if opened else {"seal": "tab"})); s.hs["mass"] = 0.21 if opened else 0.56; return s
def wine(kind="red", opened=False):
    H = 0.3000; R = 0.0372 if kind == "red" else 0.0390; s = Shape((2 * R, 2 * R, H), 1.25, "glass", f"{kind} wine bottle", breakable=True)
    if kind == "red": P = rnd([(0, 0.0280), (0.0120, 0.0240), (0.0270, 0.0040), (0.0320, 0, 0.002), (R - 0.0004, 0.0008, 0.004), (R, 0.1950, 0.020), (0.0330, 0.2080, 0.012), (0.0160, 0.2220, 0.010), (0.0140, 0.2850)], 5)
    else: P = [(0, 0.0180), (0.0170, 0.0130), (0.0300, 0.0020), (0.0335, 0), (0.0375, 0.0020), (R, 0.0070), (R, 0.1450)] + [tuple(q) for q in spline([(R, 0.1450), (0.0380, 0.1660), (0.0338, 0.1880), (0.0280, 0.2070), (0.0218, 0.2250), (0.0172, 0.2430), (0.0148, 0.2620), (0.0140, 0.2850)], 17)[1:]]
    P += [(0.0150, 0.2858), (0.0152, 0.2925), (0.0144, 0.2935), (0.0142, 0.2990)]; vessel(s, P, GREEN, 48)
    a, b = ("wine_red", 0.096) if kind == "red" else ("wine_white", 0.092); w = mm(a)[0] / 1000; z = 0.0520 if kind == "red" else 0.0420; patch(s.geo, P, round_, z, z + b, w, pr(a), round_c=0.0006); patch(s.geo, P, round_, z + 0.004, z + 0.088, 0.062, pr(a + "_b"), mid=PI, round_c=0.0006)
    c = lac("capsule" if kind == "red" else "sage"); cap_ = s.part("cap", (0, 0, 0.2360), {"part": "cap"}); wr = noise(3 if kind == "red" else 4, dim=2, lo=2, hi=6); f = lambda ph, z: 0.00016 * wr(np.stack([ph * 1.2, np.full_like(ph, z * 18)], -1)) * (0.2 < z / 0.064 < 0.9)
    lathe(cap_, [(0.0162, 0), (0.0164, 0.0002), (0.0158, 0.0120), (0.0154, 0.0240), (0.0150, 0.0420), (0.0148, 0.0486), (0.0154, 0.0491), (0.0159, 0.0498), (0.0160, 0.0560), (0.0156, 0.0568), (0.0151, 0.0572), (0.0150, 0.0632), (0.0142, 0.0644), (0, 0.0644)], c, 40, wob=f); s.size = (2 * R, 2 * R, 0.3004)
    bottle_hs(s, P, 0.0034, 0.0290 if kind == "red" else 0.0190, 0.75, "wine" if kind == "red" else "white_wine", 1.0, 0.2360, seal="cork"); s.hs["mass"] = 1.25; return s
def oil_bottle(art, back, H, R, neck_r, glass, cap_c, liquid, level, litres, name, lw, lz, back_w=0.0, bz=None, cap_h=0.024, mass=0.9, shoulder=0.72, rs=0.018):
    """Round bottle with a set-off shoulder and a slim neck (olive oil, vinegar), pourer cap."""
    s = Shape((2 * R, 2 * R, H), mass, "glass", name, breakable=True); zs = H * shoulder; P = rnd([(0, 0.0050), (R * 0.62, 0.0036, 0.004), (R * 0.79, 0.0002), (R * 0.84, 0), (R * 0.89, 0.0007), (R, 0.0060, 0.006), (R, zs, rs), (neck_r * 1.25, zs + R * 0.72, 0.014), (neck_r, H - cap_h - 0.012, 0.010), (neck_r, H - 0.0050)], 6); vessel(s, P, glass, 48)
    patch(s.geo, P, round_, lz[0], lz[1], lw, pr(art))
    if back: patch(s.geo, P, round_, (bz or lz)[0], (bz or lz)[1], back_w, pr(back), mid=PI)
    c = s.part("cap", (0, 0, H - cap_h), {"part": "cap"}); r = neck_r + 0.0024; lathe(c, [(r - 0.0012, 0.0003), (r, 0), (r, 0.0070), (r - 0.0004, 0.0074), (r - 0.0004, 0.0082), (r, 0.0086), (r, cap_h - 0.0026), (r - 0.0004, cap_h - 0.0011), (r - 0.0012, cap_h - 0.0003), (r - 0.0024, cap_h), (0, cap_h - 0.0002)], lac(cap_c), 60, sec=lambda ph, q, z: ribs(30, 0.0005)(ph, q, z) if 0.0085 < z < cap_h - 0.0020 else round_(ph, q, z))
    bottle_hs(s, P, 0.0030, 0.0080, litres, liquid, level, zs + R * 0.45); return s
def maple(level=0.7):
    """Pint of syrup: a round glass jug with the little finger loop at the neck."""
    R = 0.0400; H = 0.1860; s = Shape((2 * R, 2 * R, H), 0.75, "glass", "maple syrup bottle", "hull", breakable=True); P = [(0, 0.0045), (0.0270, 0.0034), (0.0335, 0), (0.0362, 0.0006), (0.0388, 0.0030), (R, 0.0080), (R, 0.1010)] + [tuple(q) for q in spline([(R, 0.1010), (0.0392, 0.1110), (0.0360, 0.1220), (0.0296, 0.1320), (0.0218, 0.1405), (0.0163, 0.1490), (0.0140, 0.1590), (0.0137, 0.1660)], 15)[1:]] + [(0.0150, 0.1668), (0.0150, 0.1682), (0.0130, 0.1690), (0.0130, 0.1830)]
    vessel(s, P, GLASS, 52); patch(s.geo, P, round_, 0.0120, 0.0980, 0.0840, pr("maple")); drip(s.geo, P, -0.55, 0.1662, 0.0430, wet("maple"), 0.0032, 3); drip(s.geo, P, -0.30, 0.1662, 0.0170, wet("maple"), 0.0026, 5); K = [(0.0140, 0, 0.1600), (0.0215, 0, 0.1625), (0.0290, 0, 0.1590), (0.0315, 0, 0.1510), (0.0290, 0, 0.1420), (0.0225, 0, 0.1385)]; tube(s.geo, spline(K, 17), 0.0029, GLASS, 10)
    s.part("cap", (0, 0, 0.1690), {"part": "cap"}).join(screw_cap(0.0158, 0.0170, soft("white"), 56)); bottle_hs(s, P, 0.0030, 0.0075, 0.473, "syrup", level, 0.1420, color=[0.42, 0.16, 0.03], opacity=0.86, flow=0.02); s.fx.append(("handle", {"part": "handle"}, (0.030, 0, 0.151))); return s
def soda2l(level=0.8):
    """Two litre PET bottle with the five feet of its base."""
    H = 0.3120; R = 0.0550; s = Shape((2 * R, 2 * R, H), 0.05 + 2 * level, "plastic", "root beer bottle"); foot = lambda ph, z: -0.0085 * np.clip(1 - z / 0.030, 0, 1) ** 1.2 * (0.5 - 0.5 * np.cos(5 * ph)) ** 2
    P = [(0, 0.0170), (0.0160, 0.0140), (0.0300, 0.0040), (0.0380, 0), (0.0450, 0.0030), (0.0505, 0.0120), (0.0538, 0.0240), (R, 0.0360), (R, 0.0690), (0.0542, 0.0710), (0.0542, 0.1640), (R, 0.1660)] + [tuple(q) for q in spline([(R, 0.1660), (0.0546, 0.1800), (0.0512, 0.1980), (0.0440, 0.2180), (0.0345, 0.2370), (0.0245, 0.2560), (0.0170, 0.2720), (0.0142, 0.2830), (0.0140, 0.2890)], 17)[1:]] + [(0.0165, 0.2896), (0.0165, 0.2912), (0.0132, 0.2918), (0.0132, 0.3090)]
    i = next(k for k, p in enumerate(P) if p[1] >= 0.0360); lathe(s.geo, P[:i + 1], PET, 60, wob=foot); lathe(s.geo, P[i:], PET, 60, full=False); lathe(s.geo, [(0.0541, 0.0712), (0.0546, 0.0714), (0.0546, 0.1636), (0.0541, 0.1638)], [(0, pal("white")), (1, pr("soda2l")), (2, pal("white"))], 60, front=0.25)
    s.part("cap", (0, 0, 0.2918), {"part": "cap"}).join(screw_cap(0.0156, 0.0196, soft("white"), 56)); bottle_hs(s, P, 0.0006, 0.0180, 2.0, "cola", level, 0.2560); return s
def carafe(level=0.75):
    """Orange juice: a clear round carafe with a waist to hold it."""
    H = 0.2520; R = 0.0465; s = Shape((2 * R, 2 * R, H), 0.06 + 1.5 * level, "plastic", "orange juice bottle"); P = [(0, 0.0060), (0.0280, 0.0044), (0.0370, 0), (0.0420, 0.0014), (0.0454, 0.0056), (R, 0.0110), (R, 0.1420)] + [tuple(q) for q in spline([(R, 0.1420), (0.0444, 0.1510), (0.0408, 0.1600), (0.0398, 0.1690), (0.0418, 0.1790), (0.0424, 0.1880), (0.0392, 0.2020), (0.0318, 0.2140), (0.0252, 0.2230), (0.0222, 0.2290)], 25)[1:]] + [(0.0222, 0.2330), (0.0206, 0.2340), (0.0206, 0.2490)]
    lathe(s.geo, P, PET, 56); patch(s.geo, P, round_, 0.0130, 0.1410, 0.0920, pr("orange"), round_c=0.006); patch(s.geo, P, round_, 0.0200, 0.1320, 0.0920, pr("orange_back"), mid=PI, round_c=0.006); s.part("cap", (0, 0, 0.2330), {"part": "cap"}).join(screw_cap(0.0238, 0.0184, soft("orange"), 72)); bottle_hs(s, P, 0.0006, 0.0070, 1.53, "juice", level, 0.2180); return s
def milk_jug(level=0.6):
    """Gallon of milk: thin HDPE, soft square with flat recessed panels, the hollow handle in one corner of the shoulder with a hole for the hand, the parting line of the mould, small dents. The print jug_wrap carries what the light does in the wall: warm white where milk stands behind it, greyer above."""
    H = 0.2530; a = 0.0750; s = Shape((0.150, 0.150, H), 0.06 + 3.85 * level, "plastic", "gallon of milk", "hull"); sec = squircle(4.6, neck=(0.150, 0.226)); hd = 0.75 * PI; hx, hy = math.sin(hd), -math.cos(hd)
    P = [(0, 0.0050), (0.0480, 0.0040), (0.0600, 0.0006), (0.0650, 0), (0.0690, 0.0010), (0.0726, 0.0046), (0.0744, 0.0100), (a, 0.0180), (a, 0.0270), (a, 0.0290)] + [(a, float(z)) for z in np.linspace(0.040, 0.120, 9)] + [(a, 0.1290), (a, 0.1310)] + [tuple(q) for q in spline([(a, 0.1310), (0.0738, 0.1420), (0.0690, 0.1580), (0.0606, 0.1760), (0.0498, 0.1940), (0.0378, 0.2110), (0.0274, 0.2220), (0.0212, 0.2290), (0.0190, 0.2350)], 17)[1:]] + [(0.0190, 0.2470)]
    ph = np.unique(np.concatenate([even(sec, 64, a, 0.05), [q + d for q in (hd, hd - PI) for d in (-0.012, 0.0, 0.012)]])); zl = 0.006 + 0.185 * level; i = next(k for k, p in enumerate(P) if p[1] > zl and k > 8)
    if abs(P[i][1] - zl) > 0.001 and abs(P[i - 1][1] - zl) > 0.001: P.insert(i, (float(np.interp(zl, [P[i - 1][1], P[i][1]], [P[i - 1][0], P[i][0]])), zl))
    zl = P[i][1]; low, high = sub(pr("jug_wrap"), 0, 0, 1, 0.5), sub(pr("jug_wrap"), 0, 0.5, 1, 0.5); lathe(s.geo, P, [(0, {**low, "z": (0, zl)}), (i, {**high, "z": (zl, 0.2470)})], len(ph) - 1, sec, ph); nz = noise(4, 9, 0.7, 1.6, 3)
    def f(p):
        p = p.copy(); x, y, z = p.T; r = np.hypot(x, y); seam = np.abs((np.arctan2(x, -y) - hd + PI / 2) % PI - PI / 2) < 0.004; p[:, :2] *= (1 + np.where(seam & (r > 0.02), 0.0004, 0) / np.maximum(r, 1e-6))[:, None]
        for ax in (0, 1):          # panels: 1 mm deep, soft rim; the walls give a little
            o = p[:, ax]; u = p[:, 1 - ax]; k = smooth((np.abs(o) - 0.060) / 0.012) * smooth((0.060 - np.abs(u)) / 0.005) * smooth((z - 0.0275) / 0.002) * smooth((0.1305 - z) / 0.002); p[:, ax] = o - np.sign(o) * k * 0.0011
        w = smooth((z - 0.012) / 0.03) * smooth((0.215 - z) / 0.03); d = nz(np.stack([x / 0.09, y / 0.09, z / 0.09], 1)); p[:, 0] -= x / np.maximum(r, 1e-6) * w * np.maximum(0, d) * 0.0024; p[:, 1] -= y / np.maximum(r, 1e-6) * w * np.maximum(0, d) * 0.0024
        t = p[:, 0] * hx + p[:, 1] * hy; q = -p[:, 0] * hy + p[:, 1] * hx; k = smooth((z - 0.119) / 0.022) * smooth((0.228 - z) / 0.012) * smooth((t - 0.010) / 0.022) * np.exp(-(q / 0.033) ** 4); m = (t - 0.016) * 0.80 * k; p[:, 0] -= m * hx; p[:, 1] -= m * hy; return p
    s.geo.move(f); q = Geo(); K = spline([(0.010, 0.2215), (0.030, 0.2235), (0.0530, 0.2130), (0.0660, 0.1930), (0.0695, 0.1700), (0.0690, 0.1480), (0.0655, 0.1290), (0.0590, 0.1120)], 21); rr = np.interp(np.linspace(0, 1, 21), [0, 0.2, 0.45, 0.75, 1], [0.0120, 0.0128, 0.0122, 0.0126, 0.0170]); tube(q, np.stack([K[:, 0] * hx, K[:, 0] * hy, K[:, 1]], 1), rr, HDPE, 14, sy=1.0, up=(-hy, hx, 0)); s.geo.join(q)
    fr = [(a - 0.0011, 0.0), (a - 0.0011, 0.2)]; patch(s.geo, fr, sec, 0.0315, 0.1275, 0.1130, pr("jug"), round_c=0.003, lift=0.0012); patch(s.geo, fr, sec, 0.0315, 0.1275, 0.1130, pr("jug_back"), mid=-PI / 2, round_c=0.003, lift=0.0012)
    c = s.part("cap", (0, 0, 0.2360), {"part": "cap"}); c.join(screw_cap(0.0215, 0.0168, soft("red"), 80)); bottle_hs(s, P, 0.0008, 0.0060, 3.78, "milk", level); s.fx.append(("handle", {"part": "handle"}, (0.066 * hx, 0.066 * hy, 0.172))); return s

# ------------------------------------------------------------------ jars
def lumps(g, spec_list, ri, z0, z1, n, size, seed, m=8, flat=0.5):
    """Pieces of what is in the jar, pressed flat against the inside of the glass (ri)."""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = i * 2.39996 + r.uniform(-0.4, 0.4); z = z0 + (z1 - z0) * float((i * 0.618 + r.uniform(0, 0.08)) % 1); k = float(r.uniform(*size)) / 2; q = Geo(); e = r.uniform(0.55, 1.0); j = r.uniform(0, 6.28, 2); lathe(q, [(0, -k * 0.62), (k, 0), (0, k * 0.62)] if k < 0.0013 else [(0, -k * 0.60), (k * 0.88, -k * 0.24), (k * 0.88, k * 0.24), (0, k * 0.60)], spec_list[i % len(spec_list)], 5 if k < 0.0013 else m - 1, wob=lambda ph, zz: k * (0.16 * np.sin(2 * ph + j[0]) + 0.12 * np.sin(3 * ph + j[1])))
        def f(P):
            P = turn(turn(P * [1, e, 1], rx=90 + r.uniform(-14, 14), ry=0) * [1, flat, 1], ry=r.uniform(-90, 90)); P = turn(P, rz=math.degrees(a), at=((ri - k * 0.12) * math.sin(a), -(ri - k * 0.12) * math.cos(a), z)); q_ = np.hypot(P[:, 0], P[:, 1]); P[:, :2] *= np.minimum(1, ri / np.maximum(q_, 1e-9))[:, None]; return P
        q.move(f); g.join(q)
def flecks(g, spec, ri, z0, z1, n, size, seed):
    """Herbs: thin flat scraps on the inside of the glass."""
    r = np.random.default_rng(seed)
    for i in range(n):
        a = r.uniform(-PI, PI); z = r.uniform(z0, z1); l = r.uniform(*size) / 2; w = l * r.uniform(0.3, 0.8); t = r.uniform(0, PI); pts = []
        for u, v in ((-1, 0), (-0.3, -1), (0.6, -0.7), (1, 0.1), (0.2, 0.9), (-0.6, 0.6)): x, y = u * l * math.cos(t) - v * w * math.sin(t), u * l * math.sin(t) + v * w * math.cos(t); b = a + x / ri; pts.append((ri * math.sin(b), -ri * math.cos(b), z + y))
        g.face(pts, [spec["c"]] * 6, spec["m"])
def drip(g, prof, a, z0, down, spec, w=0.0030, seed=0):
    """What ran down the outside when somebody closed it: a thin track from z0 downwards with a drop at its end, 30 triangles. prof: the outline of the vessel, a: angle, w: width of the track."""
    q = [p for p in prof if p[1] >= 0.003]; r_ = np.random.default_rng(seed + 211); rr, zz = [p[0] for p in q], [p[1] for p in q]; rows = []; sway = r_.uniform(-1, 1)
    for t, k, h in ((1.0, 0.30, 0.00025), (0.93, 1.05, 0.00085), (0.80, 0.80, 0.00060), (0.50, 0.52, 0.00040), (0.22, 0.72, 0.00036), (0.0, 1.30, 0.00030)):
        z = z0 - down * t; r = float(np.interp(z, zz, rr)); b = a + sway * 0.0016 * math.sin(2.6 * t) / max(r, 0.01); rows.append([((r + o) * math.sin(b + u * k * w / 2 / r), -(r + o) * math.cos(b + u * k * w / 2 / r), z) for u, o in ((-1, 0.00004), (-0.45, h), (0.45, h), (1, 0.00004))])
    g.grid(np.array(rows), spec); return g
def film(g, spec, rf, z0, up, seed, n=48):
    """What clings to the glass above the contents: a coat whose upper edge sank back in long waves, with two or three places where a lump stuck higher. rf(z): inside radius, up: (least, most) height."""
    r_ = np.random.default_rng(seed + 61); f = noise(seed + 61, 10, 0.12, 0.55, 2); ph = np.linspace(-PI, PI, n + 1); c = np.stack([np.cos(ph), np.sin(ph)], 1); t = 0.38 + 0.55 * f(c)          # at most four waves on one time round: twelve columns for each, or the edge turns into teeth
    for a, w, k in zip(r_.uniform(-PI, PI, 3), r_.uniform(0.16, 0.42, 3), r_.uniform(0.15, 0.55, 3)): t = t + k * np.exp(-(((ph - a + PI) % (2 * PI) - PI) / w) ** 2)
    h = up[0] + (up[1] - up[0]) * smooth(np.clip(t, 0, 1)); h[-1] = h[0]; rows = []
    for v in (0, 0.5, 1.0): z = z0 + h * v; r = np.array([rf(q) for q in z]); rows.append(np.stack([r * np.sin(ph), -r * np.cos(ph), z], 1))
    g.grid(np.array(rows), spec); g.grid(np.array(rows) * (0.997, 0.997, 1), spec, None, True)
def jar(art, R, H, mouth, name, lab, lid_c, top, content, level, mass, w=None, plastic=False, bits=None, herbs=0, opened=False, shoulder=0.020, seed=0, breakable=True, lid_h=0.0150, seg=48, smear=None, waves=0.0, emboss=0):
    """Jar with a round shoulder. lab: (z0, z1) of the label, w: its width (None: once around), content: colour of what is in it, level 0..1, bits: [(colours, n, (least, most size))], herbs: number of flecks, smear: height of the coat above the contents, waves: height of its uneven surface."""
    s = Shape((2 * R, 2 * R, H), mass, "plastic" if plastic else "glass", name, "cylinder", breakable=not plastic); zr = H - 0.0030; zc = H - lid_h; P = rnd([(0, 0.0034), (R * 0.72, 0.0024, 0.004), (R * 0.81, 0.0002), (R * 0.86, 0), (R * 0.91, 0.0007), (R, 0.0060, 0.0055), (R, zc - shoulder, shoulder * 0.60), (mouth + 0.0010, zc - 0.0036, shoulder * 0.42), (mouth, zc - 0.0010), (mouth, zr)], 6); spec = PET if plastic else GLASS; vessel(s, P, spec, seg, wall=0 if plastic else 0.022)
    wl = 0.0012 if plastic else 0.0027; fl = 0.0050 if plastic else 0.0085; top_z = fl + (zc - 0.004 - fl) * level; I = inner(P, wl, fl, top_z); c = wet(content) if isinstance(content, str) else content
    if waves:
        ri, zt = I[-2]; I = I[:-1] + [(ri * 0.93, zt + 0.0004), (ri * 0.72, zt), (ri * 0.45, zt), (ri * 0.2, zt), (0, zt)]; body = Geo(); lathe(body, I, c, seg); nf = noise(seed + 71, 10, 0.8, 2.2, 2); body.move(lambda p: p + np.stack([0 * p[:, 0], 0 * p[:, 0], waves * nf(p[:, :2] / 0.05) * (p[:, 2] > zt - 0.0002)], 1)); s.geo.join(body)
    else: lathe(s.geo, I, c, seg)
    zz, rr = [p[1] for p in P if p[1] >= 0.003], [p[0] for p in P if p[1] >= 0.003]; rf = lambda z: float(np.interp(z, zz, rr)) - wl
    if smear: film(s.geo, c, rf, top_z - 0.0008, (0.0015, max(0.003, min(smear, zc - 0.0065 - top_z))), seed)
    zm = min(top_z, zc - shoulder) - 0.002
    if isinstance(content, str) and level < 0.9 and not plastic: drip(s.geo, P, (0.62, -0.95, 2.3)[seed % 3], zc - 0.0004, min(0.016, zc - lab[1] + 0.004) + 0.002 * (seed % 3), c, 0.0034, seed)          # somebody closed it with a sticky rim
    for c_, n, size in bits or []: lumps(s.geo, [wet(q) for q in c_], R - wl + 0.0003, fl + 0.003, zm, n, size, seed + 5)
    if herbs: flecks(s.geo, wet("herb"), R - wl + 0.00045, fl + 0.003, zm, herbs, (0.0010, 0.0032), seed + 9)
    if emboss: r0 = lambda z: float(np.interp(z, zz, rr)); z = zc - shoulder * 0.55; [lathe(s.geo, [(r0(z + d) - 0.0001, z + d) if k in (0, 4) else (r0(z + d) + 0.0005, z + d) for k, d in enumerate((-0.0011, -0.0006, 0, 0.0006, 0.0011))], spec, 5, phi=np.linspace(-0.045, 0.045, 5) + 2 * PI * i / emboss) for i in range(emboss)]
    if w is None: lathe(s.geo, [(R - 0.00004, lab[0]), (R + 0.00015, lab[0]), (R + 0.00015, lab[1]), (R - 0.00004, lab[1])], [(0, pal("white")), (1, pr(art)), (2, pal("white"))], seg)
    else: patch(s.geo, P, round_, lab[0], lab[1], w, pr(art), nx=max(20, int(seg * w / (2 * PI * R)) + 1), round_c=0.0015)
    rl = mouth + 0.0022; L = (screw_cap(rl, lid_h, soft(lid_c), 96, 0.0004, ring=False) if plastic else lug_lid(rl, lid_c if isinstance(lid_c, dict) else lac(lid_c), pr(top) if isinstance(top, str) else (lid_c if isinstance(lid_c, dict) else lac(lid_c)), lid_h)); s.part("cap", (0, 0, zc), {"part": "cap"}).join(L); s.hs["behavior"] = "use_screwcap"; s.size = (2 * max(R, rl + 0.0013), 2 * max(R, rl + 0.0013), H); return s

# ------------------------------------------------------------------ squeeze bottles
def ketchup(level=0.8):
    """Stands on its cap: clear plastic, the ketchup behind it, a coat of it where the bottle is empty; oval, held in the middle."""
    H = 0.1960; s = Shape((0.0880, 0.0560, H), 0.05 + 0.6 * level, "plastic", "ketchup", "hull"); g = s.geo; sec = squircle(2.4, 1.0, 0.62); cs = squircle(2.4, 1.0, 0.76); c = soft("white")
    lathe(g, [(0, 0.0010), (0.0200, 0.0010), (0.0222, 0), (0.0236, 0.0006), (0.0243, 0.0020), (0.0245, 0.0090), (0.0245, 0.0098), (0.0238, 0.0100), (0.0238, 0.0104), (0.0245, 0.0106), (0.0245, 0.0265), (0.0242, 0.0282), (0.0230, 0.0292), (0.0190, 0.0294), (0, 0.0294)], c, 56, cs); q = Geo(); loft(q, [rrect(0.0120, 0.0026, 0.0010, z, 3, 0, 0.0178) for z in (0.0060, 0.0064, 0.0138, 0.0142)], c, cap0=c, cap1=c); g.join(q); q = Geo(); loft(q, [rrect(0.0140, 0.0030, 0.0012, z, 3, 0, -0.0178) for z in (0.0070, 0.0074, 0.0092, 0.0096)], c, cap0=c, cap1=c); g.join(q)
    P = [(0.0180, 0.0290), (0.0205, 0.0296), (0.0262, 0.0322)] + [(r - (0.0005 if i % 2 else 0), z) for i, (r, z) in enumerate([(0.0310, 0.0356), (0.0332, 0.0376), (0.0351, 0.0396), (0.0367, 0.0416), (0.0381, 0.0436), (0.0393, 0.0456), (0.0404, 0.0480)])] + [tuple(q) for q in spline([(0.0416, 0.0510), (0.0432, 0.0580), (0.0438, 0.0690), (0.0428, 0.0880), (0.0412, 0.1060), (0.0406, 0.1240), (0.0412, 0.1420), (0.0420, 0.1600), (0.0416, 0.1740), (0.0392, 0.1850), (0.0338, 0.1920), (0.0240, 0.1948)], 19)] + [(0.0120, 0.1940), (0, 0.1936)]; ph = even(sec, 48, 0.04, 0.05); lathe(g, P, PET, 48, sec, ph)
    w = 0.0013; zt = 0.034 + 0.150 * level; r = [p[0] for p in P[1:-1]]; z = [p[1] for p in P[1:-1]]; rf = lambda q: float(np.interp(q, z, r)) - w; I = [(0, 0.0312), (rf(0.0312) - 0.001, 0.0312)] + [(rf(q), q) for q in z if 0.0325 < q < zt - 0.001][::2] + [(rf(zt), zt)]; k = I[-1][0]; body = Geo(); lathe(body, I + [(k * 0.8, zt - 0.0012), (k * 0.4, zt - 0.0004), (0, zt)], wet("ketchup"), 48, sec, ph); g.join(body)
    f = noise(17, 14, 1.0, 5.0, 2); h = 0.002 + 0.024 * np.clip(0.4 + 0.8 * f(np.stack([np.cos(ph), np.sin(ph)], 1)), 0, 1) ** 1.6; h[-1] = h[0]; h = np.minimum(h, 0.1935 - zt); rows = []
    for v in (0, 0.4, 0.75, 1.0): q = zt - 0.001 + h * v; x, y = sec(ph, np.array([rf(t) for t in q]), 0.05); rows.append(np.stack([x, y, q], 1))
    g.grid(np.array(rows), wet("ketchup")); g.grid(np.array(rows) * (0.997, 0.997, 1), wet("ketchup"), None, True)
    patch(g, P, sec, 0.0600, 0.1720, 0.0620, pr("ketchup"), nx=26, round_c=0.005, lift=0.0002); patch(g, P, sec, 0.0600, 0.1720, 0.0560, pr("ketchup_back"), nx=24, mid=PI, round_c=0.005, lift=0.0002); s.hs["fill"] = level; return s
def flip_cap(c, r, h, spec, hinge=0.012, n=72):
    """Flip top: ribs 1 mm apart below, the parting line all around, the hinge behind, a notch for the thumb in front."""
    zp = h * 0.52; rib = ribs(max(12, int(2 * PI * r / 0.0020)), 0.0004); lathe(c, [(r - 0.0020, 0.0006), (r - 0.0004, 0), (r, 0.0006), (r, zp - 0.0022), (r - 0.0020, zp - 0.0018)], spec, 2 * max(12, int(2 * PI * r / 0.0020)), sec=lambda ph, q, z: rib(ph, q, z) if q > r - 0.0001 else round_(ph, q, z)); lathe(c, [(r - 0.0020, zp - 0.0022), (r, zp - 0.0022), (r, zp - 0.0004), (r - 0.0004, zp), (r - 0.0009, zp + 0.0001), (r - 0.0009, zp + 0.0005), (r - 0.0004, zp + 0.0006), (r, zp + 0.0010), (r, h - 0.0030), (r - 0.0005, h - 0.0014), (r - 0.0016, h - 0.0004), (r - 0.0034, h), (0, h - 0.0003)], spec, n)          # the smooth cap lies as a ledge over the upper ends of the ribs
    q = Geo(); loft(q, [rrect(hinge, 0.0022, 0.0008, z, 2, 0, r + 0.0002) for z in (zp - 0.0040, zp - 0.0036, zp + 0.0046, zp + 0.0050)], spec, cap0=spec, cap1=spec); c.join(q); q = Geo(); loft(q, [rrect(0.0140, 0.0026, 0.0010, z, 3, 0, -r - 0.0002) for z in (zp + 0.0008, zp + 0.0012, zp + 0.0026, zp + 0.0032)], spec, cap0=spec, cap1=spec); c.join(q)
def mustard(level=0.8):
    """One yellow from top to bottom: a waist for the hand, the label in its own shallow recess, a twist nozzle."""
    H = 0.1960; R = 0.0310; capz = 0.1540; s = Shape((2 * R, 2 * R * 0.76, H), 0.05 + 0.4 * level, "plastic", "yellow mustard", "hull"); sec = squircle(2.3, 1.0, 0.76, neck=(0.132, 0.150)); d = 0.0006
    P = [(0, 0.0030), (R * 0.70, 0.0022), (R * 0.86, 0), (R * 0.95, 0.0012), (R * 0.995, 0.0050), (R, 0.0090), (R, 0.0128), (R - d, 0.0138)] + [(R - d - 0.0004 * float(smooth((z - 0.05) / 0.05)), float(z)) for z in np.linspace(0.024, 0.094, 7)] + [(R - d - 0.0006, 0.1030), (R - 0.0006, 0.1040)] + [tuple(q) for q in spline([(R - 0.0006, 0.1040), (0.0286, 0.1090), (0.0268, 0.1150), (0.0272, 0.1210), (0.0290, 0.1270), (0.0296, 0.1330), (0.0276, 0.1410), (0.0226, 0.1480), (0.0186, 0.1520)], 21)[1:]] + [(0.0175, capz)]; ph = even(sec, 56, R, 0.05); lathe(s.geo, P, soft("mustard"), 56, sec, ph)
    patch(s.geo, P, sec, 0.0150, 0.1020, 0.0540, pr("mustard"), nx=26, round_c=0.010, edge="mustard", lift=0.0001); c = s.part("cap", (0, 0, capz), {"part": "cap"}); rib = ribs(32, 0.0008); lathe(c, [(0.0186, 0.0004), (0.0200, 0), (0.0202, 0.0010), (0.0200, 0.0100), (0.0194, 0.0118), (0.0178, 0.0130), (0.0120, 0.0148), (0.0108, 0.0152), (0.0108, 0.0162), (0.0100, 0.0166), (0.0092, 0.0168), (0.0076, 0.0220), (0.0058, 0.0320), (0.0051, 0.0380), (0.0046, 0.0396), (0.0036, 0.0402), (0.0017, 0.0402), (0.0015, 0.0360), (0, 0.0355)], [(0, soft("red")), (16, soft("dark"))], 64, sec=lambda ph_, q, z: rib(ph_, q, z) if 0.0005 < z < 0.0105 and q > 0.019 else round_(ph_, q, z)); q = Geo(); lathe(q, [(0, 0.0384), (0.0020, 0.0396), (0.0017, 0.0407), (0, 0.0411)], wet("mustard"), 7, wob=lambda ph_, z: 0.0003 * np.sin(2 * ph_ + 1)); q.move(lambda p: p + (0.0006, -0.0003, 0)); c.join(q);          # a dried bit at the tip
    s.size = (2 * R, 2 * R * 0.76, capz + 0.0402); return s
def ranch(level=0.8):
    H = 0.2080; R = 0.0360; capz = 0.1800; s = Shape((2 * R, 2 * R * 0.64, H), 0.05 + 0.45 * level, "plastic", "ranch dressing", "hull"); sec = squircle(2.6, 1.0, 0.64, neck=(0.128, 0.176)); P = [(0, 0.0028), (R * 0.72, 0.0020), (R * 0.88, 0), (R * 0.96, 0.0014), (R * 0.995, 0.0056), (R, 0.0100)] + [(R - 0.0005 * float(math.sin(PI * (z - 0.010) / 0.112)), float(z)) for z in np.linspace(0.022, 0.110, 8)] + [tuple(q) for q in spline([(R, 0.1220), (0.0354, 0.1340), (0.0326, 0.1470), (0.0274, 0.1600), (0.0218, 0.1700), (0.0186, 0.1760)], 15)] + [(0.0175, capz)]; ph = even(sec, 60, R, 0.05); lathe(s.geo, P, soft("ranch"), 60, sec, ph)
    patch(s.geo, P, sec, 0.0180, 0.1140, 0.0560, pr("ranch"), nx=28, round_c=0.005, lift=0.0002); c = s.part("cap", (0, 0, capz), {"part": "cap"}); flip_cap(c, 0.0205, H - capz, soft("darkgreen")); s.size = (2 * R, 2 * R * 0.64, H); return s
def honey(level=0.8):
    """Clear bottle, round so that the honey the app pours into it fills it; a comb pressed into the shoulder, small bubbles."""
    H = 0.1640; R = 0.0325; capz = 0.1380; s = Shape((2 * R, 2 * R, H), 0.05 + 0.45 * level, "plastic", "honey bottle"); g = s.geo; P = [(0, 0.0040), (R * 0.66, 0.0030), (R * 0.84, 0), (R * 0.93, 0.0012), (R * 0.99, 0.0052), (R, 0.0100), (R, 0.0860)] + [tuple(q) for q in spline([(R, 0.0860), (0.0318, 0.0960), (0.0296, 0.1060), (0.0258, 0.1160), (0.0212, 0.1250), (0.0184, 0.1310)], 13)[1:]] + [(0.0175, capz)]; lathe(g, P, PET, 56)
    rr, zz = [p[0] for p in P[3:]], [p[1] for p in P[3:]]; A = lambda a, z: (float(np.interp(z, zz, rr)) * math.sin(a), -float(np.interp(z, zz, rr)) * math.cos(a), z)
    for j in range(3):          # raised cells around the shoulder
        for i in range(14): a0 = 2 * PI * (i + 0.5 * (j % 2)) / 14; z = 0.0885 + j * 0.0088; k = 0.0046; w = k / float(np.interp(z, zz, rr)); pts = [A(a0 + w * math.sin(t), z + k * math.cos(t)) for t in np.linspace(0, 2 * PI, 7)]; tube(g, pts, 0.00040, PET, 3, ends=False)
    r = np.random.default_rng(9)
    for i in range(11): a = r.uniform(-PI, PI); z = r.uniform(0.012, 0.092); k = r.uniform(0.0003, 0.0009); q = Geo(); lathe(q, [(0, -k), (k * 0.9, -k * 0.4), (k * 0.9, k * 0.4), (0, k)], PET, 5); q.move(lambda p: p + ((R - 0.0008 - k) * math.sin(a), -(R - 0.0008 - k) * math.cos(a), z)); g.join(q)
    patch(g, P, round_, 0.0180, 0.0780, 0.0600, pr("honey"), round_c=0.004); drip(g, P, 0.75, 0.1376, 0.0310, wet("honey"), 0.0036, 8); c = s.part("cap", (0, 0, capz), {"part": "cap"}); flip_cap(c, 0.0200, H - capz, soft("honeycap")); bottle_hs(s, P, 0.0009, 0.0060, 0.33, "honey", level, 0.1080); s.size = (2 * R, 2 * R, H); return s

# ------------------------------------------------------------------ cups, tubs
def cup(art, lid_art, r0, r1, H, name, mass, foil=True, seed=0, seg=48, plastic_lid=None):
    """Tapered plastic cup: recessed base, a step below the rolled rim; closed with a printed foil lid and its tongue, or a tub with a snap lid (skirt, stacking ring, tear tab)."""
    s = Shape((2 * r1 + 0.006, 2 * r1 + 0.006, H), mass, "plastic", name); g = s.geo; zr = H - (0.0006 if foil else 0.0050); w = soft("white"); zs = zr - (0.0060 if foil else 0.0110)
    P = [(0, 0.0034), (r0 * 0.78, 0.0032), (r0 * 0.86, 0.0024), (r0 * 0.89, 0), (r0 * 0.95, 0), (r0 * 0.99, 0.0008), (r0, 0.0028)]; a = len(P) - 1; P += [(r0 + (r1 - r0) * 0.5, zs * 0.5), (r1 - 0.0006, zs)]; b = len(P) - 1; P += [(r1 - 0.0002, zs + 0.0006), (r1 + 0.0006, zs + 0.0010), (r1 + 0.0008, zr - 0.0022), (r1 + 0.0022, zr - 0.0019), (r1 + 0.0030, zr - 0.0012), (r1 + 0.0029, zr - 0.0005), (r1 + 0.0020, zr), (r1 + 0.0004, zr)] + ([] if foil else [(r1 - 0.0010, zr - 0.0010), (r1 - 0.0016, zr - 0.0060), (0, zr - 0.0060)]); lathe(g, P, [(0, w), (a, pr(art)), (b, w)], seg, front=0.25)
    if foil:
        t = {**pr(lid_art, "disc"), "R": r1 + 0.0030}; f = noise(seed + 41, 16, 1.5, 4.0, 2); R = r1 + 0.0029; q = Geo(); lathe(q, [(R - 0.0006, zr - 0.0011), (R, zr - 0.0007), (R - 0.0002, zr + 0.0001), (R - 0.0012, zr + 0.0004), (R - 0.0030, zr + 0.0004), (R - 0.0036, zr + 0.0001), (R * 0.72, zr - 0.0004), (R * 0.50, zr - 0.0007), (R * 0.26, zr - 0.0008), (0, zr - 0.0008)], t, 52, full=True)
        def wr(p): r = np.hypot(p[:, 0], p[:, 1]); a_ = np.arctan2(p[:, 0], -p[:, 1]); k = smooth((r - R * 0.20) / (R * 0.4)) * smooth((R - 0.0034 - r) / 0.003); e = smooth((r - R + 0.0036) / 0.0006) * smooth((R - 0.0006 - r) / 0.0004); return p + np.stack([0 * r, 0 * r, 0.00034 * k * np.sin(a_ * 17 + 3 * f(p[:, :2] / 0.03)) * np.clip(f(p[:, :2] / 0.02) + 0.3, 0, 1) + 0.00022 * f(p[:, :2] / 0.022) * (r < R * 0.8) + 0.00012 * e * np.cos(a_ * 36)], 1)
        q.move(wr); g.join(q); n = 7; x = np.linspace(-1, 1, 9); T = np.array([[(X * 0.0085 * math.sqrt(1 - 0.62 * v ** 3), -R + 0.0040 - 0.0165 * v, 0) for X in x] for v in np.linspace(0, 1, n)]); d = np.maximum(0, -R + 0.0002 - T[..., 1]); T[..., 1] += d * 0.05; T[..., 2] = zr + 0.0005 - d * 0.36 - 9.0 * d ** 2 + 0.0002 * np.cos(T[..., 0] * 900) * (d > 0.002); U = np.stack([0.5 + T[..., 0] / (2 * t["R"]), np.clip(0.5 + T[..., 1] / (2 * t["R"]), 0.03, 1)], 2); g.grid(T[::-1], pr(lid_art), U[::-1]); g.grid(T - (0, 0, 0.00008), pal("foil", "packaged_foilback"))
    else:
        c = soft(plastic_lid); L = s.part("lid", (0, 0, zr - 0.0070), {"part": "cap"}); R = r1 + 0.0040; h = 0.0088; lathe(L, [(R - 0.0010, 0.0004), (R, 0), (R + 0.0005, 0.0006), (R + 0.0004, 0.0014), (R - 0.0002, 0.0018), (R - 0.0003, h - 0.0016), (R - 0.0008, h - 0.0005), (R - 0.0018, h), (R - 0.0030, h - 0.0004), (R - 0.0042, h - 0.0024), (R - 0.0058, h - 0.0028), (R - 0.0100, h - 0.0028), (R - 0.0106, h - 0.0016), (R - 0.0114, h - 0.0013), (R - 0.0122, h - 0.0016), (R - 0.0128, h - 0.0028), (0, h - 0.0026)], [(0, c), (15, {**pr(lid_art, "disc"), "R": R - 0.0128})], 72)
        q = Geo(); loft(q, [rrect(0.0150, 0.0070, 0.0030, z, 4, 0, -R - 0.0016) for z in (0.0002, 0.0005, 0.0012, 0.0015)], c, cap0=c, cap1=c); L.join(q); s.hs["behavior"] = "use_screwcap"; s.size = (2 * R, 2 * R, zr + h - 0.0070)
    return s

# ------------------------------------------------------------------ carriers
def carrier():
    """Cardboard basket for six bottles of 61 mm: cells of 67 mm, walls of 1.1 mm board that belly a little, creased and worn at the corners, a handle wall with an 85 x 28 mm slot and its flap folded back, slanted dividers. The bottles are loose."""
    w, d, h1, h = 0.2085, 0.1395, 0.1250, 0.2600; t = 0.0011; s = Shape((w, d, h), 0.11, "cardboard", "six pack carrier", "compound"); g = s.geo; A, En = pr("carrier"), pr("carrier_end"); K = tile("packaged_kraft", 0.28); raw = pal("oat"); hw, hd = w / 2, d / 2; c = 0.0012
    ring = []; N = {"x": 9, "y": 7}          # outside: front, right, back, left in one belt with soft corners
    def belt(off, spec_f, spec_e, flip):
        for (p, q, o, sp, L) in (((-hw, -hd), (hw, -hd), (0, -1), spec_f, w), ((hw, -hd), (hw, hd), (1, 0), spec_e, d), ((hw, hd), (-hw, hd), (0, 1), spec_f, w), ((-hw, hd), (-hw, -hd), (-1, 0), spec_e, d)):
            m = 13; a = np.linspace(0, 1, m); a = np.unique(np.concatenate([a, [c / L, c * 0.35 / L, 1 - c / L, 1 - c * 0.35 / L]])); Z = np.linspace(0, h1, 8); P = np.zeros((len(Z), len(a), 3)); U = np.zeros((len(Z), len(a), 2))
            for i, z in enumerate(Z):
                for j, u in enumerate(a): e = min(u, 1 - u) * L; r = -(c - math.sqrt(max(0, c * c - (c - min(e, c)) ** 2))) * 0.75; b = 0.0015 * math.sin(PI * u) * math.sin(PI * min(1, 0.12 + 0.8 * z / h1)); P[i, j] = (p[0] + (q[0] - p[0]) * u + o[0] * (b + r - off), p[1] + (q[1] - p[1]) * u + o[1] * (b + r - off), z); U[i, j] = (u, z / h1) if "r" in sp else (z, u * L)
            g.grid(P, sp, U, flip); ring.append(P[-1])
    belt(0, A, En, False); belt(t, K, K, True)
    for a, b in zip(ring[:4], ring[4:]): g.grid(np.array([a, b]), raw)
    plate(g, [(-hw + t, -hd + t), (hw - t, -hd + t), (hw - t, hd - t), (-hw + t, hd - t)], None, 0.0002, t, K)
    def sheet(out, x0=None, hole=None, th=t):
        """Upright sheet in the plane of the handle: outline (x, z)."""
        q = Geo(); n = len(out); f = lambda p: (p[1], p[0])
        plate(q, out, hole, -th / 2, th / 2, K, f); q.move(lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)); return q
    # handle wall: two layers glued, slot with full radii, flap
    sl, sh, zc = 0.0425, 0.0140, 0.2290; pts = rnd([(-hw + t, t), (hw - t, t), (hw - t, h1 - 0.012), (0.0660, h1 + 0.046, 0.030), (0.0600, h - 0.004, 0.010), (0.0520, h, 0.012), (-0.0520, h, 0.012), (-0.0600, h - 0.004, 0.010), (-0.0660, h1 + 0.046, 0.030), (-hw + t, h1 - 0.012)], 4); L = []
    for k in range(len(pts)): p, q = np.array(pts[k]), np.array(pts[(k + 1) % len(pts)]); m = max(1, int(np.linalg.norm(q - p) / 0.008)); L += [tuple(p + (q - p) * u) for u in np.linspace(0, 1, m + 1)[:-1]]
    L = np.array(L); ang = np.unwrap(np.arctan2(L[:, 1] - zc, L[:, 0])); H_ = []
    for x, z in L:
        a = math.atan2((z - zc) / sh * 1.0, x / sl); cx = math.cos(a) * sl; cz = math.sin(a) * sh * 1.6; cx = max(-sl, min(sl, cx)); e = max(0, abs(cx) - (sl - sh)); top = math.sqrt(max(0, sh * sh - e * e)); H_.append((cx, zc + max(-top, min(top, cz))))
    q = sheet([tuple(p) for p in L], None, H_, 2 * t); g.join(q)
    e = [tuple(p) for p in H_]; q = Geo(); F = np.array([[(x * 0.985, -0.0012 - 0.0100 * v * (1 - (x / sl) ** 4), zc + 0.0135 - 0.0220 * v * 0.35 + 0.0004) for x in np.linspace(-sl + 0.009, sl - 0.009, 11)] for v in (0, 0.33, 0.66, 1.0)]); g.grid(F[::-1], K, np.stack(np.meshgrid(np.linspace(0, 0.08, 11), np.linspace(0, 0.02, 4)), 2)); g.grid(F + (0, 0.0009, 0.0003), K, np.stack(np.meshgrid(np.linspace(0, 0.08, 11), np.linspace(0, 0.02, 4)), 2)); g.grid(np.array([F[-1] + (0, 0.0009, 0.0003), F[-1]]), raw)
    # dividers: from the handle wall down to the front and the back, cut on a slant, glued with a tongue
    for x in (-w / 6, w / 6):
        for sy in (-1, 1):
            y0, y1 = 0.0011, hd - t - 0.0002; Y = np.linspace(y0, y1, 5); top = lambda y: 0.112 - 0.040 * (y - y0) / (y1 - y0); q = Geo(); o = [(y, 0.0400) for y in Y] + [(y, top(y)) for y in Y[::-1]]; plate(q, o, None, -t / 2, t / 2, K, lambda p: (p[1], p[0])); q.move(lambda P: np.stack([x + P[:, 2], sy * P[:, 0], P[:, 1]], 1)); q = q if sy > 0 else mirror(q); g.join(q); s.cols.append(((t, y1 - y0, 0.060), (x, sy * (y0 + y1) / 2, 0.070)))
            q = Geo(); plate(q, [(-0.0080, 0.0420), (0.0080, 0.0420), (0.0080, 0.0700), (-0.0080, 0.0700)], None, 0, 0.0008, K, lambda p: (p[1], p[0])); q.move(lambda P: np.stack([x + P[:, 0] + 0.0080, sy * (y1 - 0.0001 - P[:, 2]), P[:, 1]], 1)); g.join(q if sy > 0 else mirror(q))
    s.cols += [((w, t * 2, h1), (0, -hd + t, h1 / 2)), ((w, t * 2, h1), (0, hd - t, h1 / 2)), ((t * 2, d - 4 * t, h1), (-hw + t, 0, h1 / 2)), ((t * 2, d - 4 * t, h1), (hw - t, 0, h1 / 2)), ((w - 4 * t, d - 4 * t, t), (0, 0, t / 2)), ((w * 0.96, 2 * t, h1 + 0.030), (0, 0, (h1 + 0.030) / 2)), ((0.118, 2 * t, 0.040), (0, 0, h1 + 0.050)), ((0.100, 2 * t, 0.014), (0, 0, h - 0.008))]; s.size = (w + 0.003, d + 0.003, h); return s
def mirror(g):
    """Turns the winding (after a mirroring move)."""
    g.F = [f[::-1] for f in g.F]; g.UV = [u[::-1] for u in g.UV]; return g
