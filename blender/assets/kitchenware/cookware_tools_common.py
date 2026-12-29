"""Kitchen tools, one function per kind. Every tool is made along the Z axis: the business end is up, the lower end of the handle is at z = 0, its flat side looks to -Y.
make(k, kind) -> (parts, look) where look = dict(L length, r handle radius for the crock, mass, mat, name, cols [(size, at, rot)], lie (degrees around z before it is laid down)).
utensil.py lays them down or stands them up, utensil_crock.py puts them into the crock."""
import math
import hl
import cookware_common as cw
RAD = math.radians
B = lambda *a, **q: cw.bar(*a, **{"up": (0, -1, 0), **q})            # w = along X, t = along Y

def turned(name, prof, squeeze=1.0, n=14):
    """Turned stick along Z, flattened in Y."""
    o = hl.lathe(name, prof, n=n)
    if squeeze != 1.0: o.data.transform(cw.Matrix.Diagonal((1, squeeze, 1, 1))); o.data.update()
    return o

def spoon_head(name, z0, w, l, t, deep, n=20, m=11):
    """Oval bowl of a spoon: a closed skin, hollow towards -Y. z0 = where the head starts."""
    R = []; T = [(1 - math.cos(math.pi * i / m)) / 2 for i in range(m + 1)]; half = lambda s: w / 2 * abs(math.sin(math.pi * min(1, (0.02 + 0.98 * s) ** 0.80))) ** 0.62 + 0.0002
    for s in T: R.append((z0 + l * s, max(half(s), 0.004 if s < 0.5 else 0.0016), math.sin(math.pi * (0.10 + 0.86 * s)) ** 0.8))
    rings = []
    for z, h, g in R:
        front, back = [], []
        for i in range(n // 2 + 1): u = -1 + 2 * i / (n // 2); d = deep * g * (1 - u * u); front.append((h * u, d - t / 2 * 0.9, z)); back.append((h * u, d + t / 2 * 0.9 * (1 - 0.5 * u ** 4), z))
        rings.append([(front[0][0], (front[0][1] + back[0][1]) / 2, z)] + front[1:-1] + [(front[-1][0], (front[-1][1] + back[-1][1]) / 2, z)] + back[1:-1][::-1])
    return cw.loft(name, rings, None, angle=70)

def blade(name, half, z0, t, y=0.0, bow=0.0, holes=(), mat=None, bev=0.0004):
    """Flat part: outline from half widths [(z, half width), ...], standing, thickness t around y; bow curves it back."""
    o = hl.extrude(name, [(-w, z) for z, w in half][::-1] + [(w, z) for z, w in half], t, (0, 0, 0), mat, None, bev, 1, holes=holes); cw.rot(o, x=90, at=(0, y + t / 2, z0))
    if bow: L = max(z for z, _ in half); cw.bend(o, lambda P: cw.np.stack([P[:, 0], P[:, 1] + bow * ((P[:, 2] - z0) / L) ** 2, P[:, 2]], 1))
    return o

def steel_tool(k, L, grip="black", wide=0.0235, neck=0.0075):
    """Moulded grip with a steel neck, up to z = L."""
    g = k.c(B("grip", [(0, 0, 0.004), (0, 0, 0.030), (0, 0, 0.070), (0, 0, 0.104), (0, 0, 0.114)], [wide * 0.86, wide, wide * 0.80, wide * 0.92, 0.0135], [0.0120, 0.0145, 0.0135, 0.0130, 0.0095], None, steps=4, n=14, p=2.4, round_ends=(1, 0.8)), grip); s = B("neck", [(0, 0, 0.108), (0, 0, 0.130), (0, 0, L * 0.80), (0, 0, L)], [0.0110, neck, neck, neck * 1.5], [0.0030, 0.0026, 0.0024, 0.0020], k.steel(), n=8, p=4, round_ends=(0, 0)); return [g, s]

def wooden_spoon(k, w="beech"):
    P = [k.wood(cw.loft("spoon", [[(a * r, b * r * 0.86, z) for a, b in hl.circle(1.0, 12)] for r, z in ((0.0032, 0.0), (0.0056, 0.0022), (0.0064, 0.010), (0.0060, 0.090), (0.0056, 0.190), (0.0062, 0.238), (0.0075, 0.252))], None), w, "z"), k.wood(spoon_head("head", 0.236, 0.058, 0.082, 0.0060, 0.0080), w, "z")]
    return P, dict(L=0.318, r=0.0064, mass=0.036, mat="wood", name="wooden spoon", cols=[((0.012, 0.0105, 0.240), (0, 0, 0.120)), ((0.050, 0.012, 0.074), (0, 0.004, 0.277))])
def olive_spoon(k): P, d = wooden_spoon(k, "olive"); return P, {**d, "name": "olive wood spoon"}
def old_spoon(k):
    P, d = wooden_spoon(k, "worn")
    for o in P: cw.bend(o, lambda Q: cw.np.stack([Q[:, 0] + cw.np.where((Q[:, 2] > 0.300) & (Q[:, 0] < 0), (Q[:, 2] - 0.300) * 0.55, 0), Q[:, 1], Q[:, 2] - cw.np.where(Q[:, 0] > 0.004, 0, cw.np.clip(Q[:, 2] - 0.296, 0, 1) * 0.35)], 1))          # one edge is worn away from years of stirring
    return P, {**d, "mass": 0.031, "name": "old wooden spoon"}
def wood_spatula(k):
    P = [k.wood(B("spatula", [(0, 0, 0), (0, 0, 0.010), (0, 0, 0.180), (0, 0, 0.222), (0, 0, 0.252), (0, 0, 0.300), (0, 0, 0.308)], [0.0100, 0.0140, 0.0125, 0.0180, 0.0520, 0.0600, 0.0560], [0.0060, 0.0085, 0.0080, 0.0075, 0.0062, 0.0036, 0.0020], None, steps=3, n=14, p=3.0, round_ends=(0.6, 0.6)), "maple", "z")]
    return P, dict(L=0.309, r=0.0068, mass=0.040, mat="wood", name="wooden spatula", cols=[((0.0135, 0.0085, 0.225), (0, 0, 0.1125)), ((0.056, 0.006, 0.082), (0, 0, 0.267))])
def silicone_spatula(k, color="red"):
    P = [k.wood(turned("stick", [(0, 0), (0.0045, 0), (0.0068, 0.004), (0.0070, 0.040), (0.0058, 0.120), (0.0052, 0.205), (0, 0.205)]), "beech", "z"), k.c(B("blade", [(0, 0, 0.192), (0, 0, 0.206), (0.0010, 0, 0.226), (0.0020, 0, 0.262), (0.0022, 0, 0.279)], [0.0165, 0.0200, 0.0440, 0.0480, 0.0440], [0.0140, 0.0130, 0.0085, 0.0050, 0.0026], None, steps=3, n=16, p=3.2, round_ends=(0.4, 1)), color)]
    return P, dict(L=0.281, r=0.0070, mass=0.058, mat="wood", name="rubber spatula", cols=[((0.013, 0.013, 0.200), (0, 0, 0.100)), ((0.046, 0.009, 0.080), (0.001, 0, 0.240))])
def mint_spatula(k): return silicone_spatula(k, "mint")
def slotted_spoon(k):
    P = steel_tool(k, 0.248); h = blade("head", [(0, 0.0060), (0.010, 0.0150), (0.026, 0.0280), (0.052, 0.0335), (0.076, 0.0280), (0.090, 0.0140), (0.0935, 0.0040)], 0.244, 0.0012, 0.0, 0.010, [[(sx + 0.0022 * a, 0.050 + (0.0230 - abs(sx) * 0.55) * b) for a, b in hl.circle(1.0, 10)] for sx in (-0.0195, -0.0098, 0, 0.0098, 0.0195)], k.steel(), 0); P.append(h)
    return P, dict(L=0.337, r=0.0118, mass=0.112, mat="metal", name="slotted spoon", cols=[((0.022, 0.0140, 0.116), (0, 0, 0.058)), ((0.009, 0.005, 0.135), (0, 0, 0.180)), ((0.062, 0.010, 0.088), (0, 0.004, 0.291))])
def ladle(k):
    """Rim square to the handle: with the business end up the bowl opens downwards, towards the hand."""
    P = steel_tool(k, 0.272); r = 0.0425; c = [(r * math.cos(RAD(-90 + 90 * i / 9)), r * math.sin(RAD(-90 + 90 * i / 9))) for i in range(10)]; c[0] = (0, -r); q = [(x * 0.972, z * 0.972) for x, z in c[::-1]]; q[-1] = (0, -r * 0.972); bowl = hl.lathe("bowl", c + [(r * 0.99, 0.0006)] + q, mat=k.steel(), n=36); cw.rot(bowl, x=180, at=(0, -r - 0.0008, 0.262)); P.append(bowl)
    return P, dict(L=0.3045, r=0.0118, mass=0.148, mat="metal", name="ladle", out=True, cols=[((0.022, 0.0140, 0.116), (0, 0, 0.058)), ((0.009, 0.005, 0.150), (0, 0, 0.187)), ((0.068, 0.068, 0.040), (0, -r, 0.2815))])
def turner(k):
    P = steel_tool(k, 0.236, "dark"); slots = [[(sx + 0.0021 * a, 0.054 + 0.026 * b) for a, b in hl.circle(1.0, 10)] for sx in (-0.021, -0.007, 0.007, 0.021)]; P.append(blade("head", [(0, 0.0065), (0.012, 0.0180), (0.022, 0.0360), (0.090, 0.0400), (0.0915, 0.0385)], 0.232, 0.0011, 0.0, -0.006, slots, k.steel(), 0))
    return P, dict(L=0.3235, r=0.0118, mass=0.128, mat="metal", name="turner", cols=[((0.022, 0.0140, 0.116), (0, 0, 0.058)), ((0.010, 0.005, 0.125), (0, 0, 0.175)), ((0.078, 0.008, 0.084), (0, -0.003, 0.280))])
def nylon_turner(k):
    P = [k.c(B("handle", [(0, 0, 0.004), (0, 0, 0.060), (0, 0, 0.150), (0, 0, 0.222)], [0.0220, 0.0210, 0.0150, 0.0200], [0.0120, 0.0130, 0.0090, 0.0065], None, steps=4, n=12, p=3.0, round_ends=(1, 0)), "black"), k.c(blade("head", [(0, 0.0110), (0.016, 0.0300), (0.030, 0.0410), (0.096, 0.0430), (0.099, 0.0405)], 0.218, 0.0022, 0.0, -0.008, [[(sx + 0.0026 * a, 0.060 + 0.024 * b) for a, b in hl.circle(1.0, 10)] for sx in (-0.022, 0.0, 0.022)], None, 0.0005), "black")]
    return P, dict(L=0.317, r=0.0112, mass=0.071, mat="plastic", name="pancake turner", cols=[((0.021, 0.0125, 0.150), (0, 0, 0.075)), ((0.016, 0.008, 0.075), (0, 0, 0.187)), ((0.084, 0.009, 0.092), (0, -0.004, 0.268))])
def whisk(k):
    st = k.steel(); P = [hl.lathe("handle", [(0, 0), (0.0070, 0), (0.0100, 0.004), (0.0110, 0.018), (0.0095, 0.060), (0.0088, 0.105), (0.0094, 0.118), (0.0088, 0.122), (0, 0.122)], mat=k.satin(), n=20), hl.tube("eye", [(0.0072 * a, 0, -0.0050 + 0.0072 * b) for a, b in hl.circle(1.0, 16)], 0.0012, mat=st, n=6, closed=True)]
    for i in range(6):                                              # six loops of wire, each a drop in its own plane
        a = RAD(30 * i + 4); s = 1 - 0.02 * (i % 3); W = [(0.0062, 0.118), (0.0095, 0.140), (0.0205, 0.186), (0.0300, 0.232), (0.0275, 0.268), (0.0130, 0.289 * (1 - 0.004 * i) + 0.0012 * i)]; q = [(x * s, z) for x, z in W]; path = hl.catmull([(x * math.cos(a), x * math.sin(a), z) for x, z in q] + [(-x * math.cos(a), -x * math.sin(a), z) for x, z in q[::-1]], 4); P.append(hl.tube("wire", path, 0.0008, mat=st, n=5))
    for o in P: cw.rot(o, at=(0, 0, 0.0134))
    return P, dict(L=0.306, r=0.0110, mass=0.098, mat="metal", name="whisk", cols=[((0.0195, 0.0195, 0.134), (0, 0, 0.0680)), ((0.040, 0.040, 0.070), (0, 0, 0.176)), ((0.055, 0.055, 0.085), (0, 0, 0.257))])
def tongs(k):
    st = k.steel(); P = []
    for s in (-1, 1): P.append(B("arm", [(0, s * 0.0010, 0.004), (0, s * 0.0070, 0.030), (0, s * 0.0135, 0.120), (0, s * 0.0140, 0.215), (0, s * 0.0070, 0.246)], [0.0150, 0.0165, 0.0190, 0.0230, 0.0300], [0.0012] * 5, st, steps=4, n=10, p=4, round_ends=(0, 0))); P.append(k.c(B("tip", [(0, s * 0.0078, 0.240), (0, s * 0.0056, 0.258), (0, s * 0.0036, 0.278)], [0.0320, 0.0380, 0.0330], [0.0040, 0.0046, 0.0036], None, steps=3, n=14, p=3.0, round_ends=(0.5, 1)), "teal"))
    P.append(cw.rod("pin", (-0.0092, 0, 0.0150), (0.0092, 0, 0.0150), 0.0030, st, 10)); P.append(hl.tube("ring", [(0.0085 * a, 0, -0.0010 + 0.0085 * b) for a, b in hl.circle(1.0, 18)], 0.0014, mat=st, n=6, closed=True))
    for o in P: cw.rot(o, at=(0, 0, 0.0109))
    return P, dict(L=0.291, r=0.0118, mass=0.150, mat="metal", name="tongs", cols=[((0.020, 0.024, 0.150), (0, 0, 0.082)), ((0.026, 0.030, 0.100), (0, 0, 0.205)), ((0.036, 0.018, 0.036), (0, 0, 0.272))])
def masher(k):
    P = steel_tool(k, 0.205, "black"); z = 0.262; w = 0.042; pts = []
    for i in range(7): y = -0.030 + 0.010 * i; pts += [(-w * math.cos(math.asin(min(1, abs(y) / 0.044))), y, z), (w * math.cos(math.asin(min(1, abs(y) / 0.044))), y, z)][:: 1 if i % 2 else -1]
    P.append(hl.tube("wave", pts, 0.0026, mat=k.steel(), n=8, fillet=0.0045))
    for s in (-1, 1): P.append(hl.tube("leg", [(0, 0, 0.196), (s * 0.010, 0, 0.206), (s * 0.034, 0, 0.246), (s * 0.034, 0, z)], 0.0026, mat=k.steel(), n=8, fillet=0.012))
    return P, dict(L=0.2646, r=0.0118, mass=0.182, mat="metal", name="potato masher", cols=[((0.022, 0.0140, 0.116), (0, 0, 0.058)), ((0.010, 0.006, 0.085), (0, 0, 0.155)), ((0.074, 0.008, 0.062), (0, 0, 0.228)), ((0.080, 0.066, 0.006), (0, 0, 0.262))])
def pastry_brush(k):
    P = [k.wood(turned("stick", [(0, 0), (0.0040, 0), (0.0062, 0.004), (0.0066, 0.050), (0.0060, 0.110), (0.0095, 0.140), (0.0110, 0.152), (0, 0.152)], 0.62), "worn", "z"), B("band", [(0, 0, 0.142), (0, 0, 0.170)], 0.0260, 0.0100, k.steel(), n=16, p=5, round_ends=(0, 0)), k.scrap(B("hair", [(0, 0, 0.164), (0, 0, 0.185), (0, 0.0015, 0.206)], [0.0245, 0.0275, 0.0310], [0.0086, 0.0080, 0.0048], None, steps=3, n=16, p=4, round_ends=(0, 0.6)), "bristle", 0.05)]
    return P, dict(L=0.2075, r=0.0066, mass=0.028, mat="wood", name="pastry brush", cols=[((0.0135, 0.009, 0.142), (0, 0, 0.071)), ((0.027, 0.010, 0.066), (0, 0, 0.174))])
def paint_brush(k):
    P = [k.c(B("handle", [(0, 0, 0.004), (0, 0, 0.030), (0, 0, 0.085), (0, 0, 0.112)], [0.0150, 0.0240, 0.0145, 0.0420], [0.0085, 0.0105, 0.0085, 0.0115], None, steps=4, n=14, p=2.6, round_ends=(1, 0)), "yellow"), B("band", [(0, 0, 0.108), (0, 0, 0.146)], 0.0520, 0.0145, k.satin(), n=18, p=6, round_ends=(0, 0)), k.scrap(B("hair", [(0, 0, 0.142), (0, 0, 0.176), (0, 0.0008, 0.203)], [0.0500, 0.0520, 0.0550], [0.0128, 0.0116, 0.0050], None, steps=3, n=18, p=5, round_ends=(0, 0.4)), "bristle", 0.05)]
    tip = P[2]; k.c(tip, "offwhite", lambda n, c: c[:, 2] > 0.186)       # trim paint of the porch, washed out badly
    return P, dict(L=0.204, r=0.0110, mass=0.064, mat="wood", name="paintbrush from the porch", cols=[((0.022, 0.0105, 0.108), (0, 0, 0.056)), ((0.052, 0.0135, 0.092), (0, 0, 0.156))])
def peeler(k):
    st = k.steel(); P = [k.c(B("grip", [(0, 0, 0.003), (0, 0, 0.030), (0, 0, 0.078), (0, 0, 0.096)], [0.0170, 0.0220, 0.0190, 0.0200], [0.0120, 0.0140, 0.0120, 0.0085], None, steps=4, n=14, p=2.4, round_ends=(1, 0.6)), "black")]
    for s in (-1, 1): P.append(cw.rod("arm", (s * 0.0060, 0, 0.092), (s * 0.0225, 0, 0.128), 0.0019, st, 8)); P.append(cw.rod("ear", (s * 0.0225, 0, 0.1265), (s * 0.0225, 0, 0.1420), 0.0019, st, 8))
    P.append(B("blade", [(-0.0215, 0, 0.1360), (0.0215, 0, 0.1360)], 0.0105, 0.0011, st, up=(0, -1, 0), n=8, p=4, round_ends=(0, 0))); return P, dict(L=0.1440, r=0.0110, mass=0.062, mat="plastic", name="peeler", cols=[((0.021, 0.0135, 0.100), (0, 0, 0.050)), ((0.049, 0.0045, 0.050), (0, 0, 0.118))])
def pizza_cutter(k):
    st = k.steel(); P = [k.c(B("grip", [(0, 0, 0.003), (0, 0, 0.040), (0, 0, 0.090), (0, 0, 0.104)], [0.0200, 0.0245, 0.0200, 0.0300], [0.0130, 0.0165, 0.0150, 0.0140], None, steps=4, n=14, p=2.5, round_ends=(1, 0.8)), "black"), B("fork", [(0, 0, 0.100), (0, 0, 0.128), (0, 0, 0.152)], [0.0200, 0.0150, 0.0120], 0.0062, st, n=10, p=4, round_ends=(0, 1))]
    w = hl.lathe("wheel", [(0, -0.0006), (0.0290, -0.0006), (0.0330, 0.0), (0.0290, 0.0006), (0, 0.0006)], mat=st, n=48); cw.rot(w, x=90, at=(0, 0, 0.158)); P.append(w); h = hl.cyl("hub", 0.0062, 0.0082, (0, 0, 0), st, None, 0.0008, 16, origin="center"); cw.rot(h, x=90, at=(0, 0, 0.158)); P.append(h)
    return P, dict(L=0.191, r=0.0122, mass=0.110, mat="metal", name="pizza cutter", cols=[((0.024, 0.0160, 0.110), (0, 0, 0.055)), ((0.046, 0.0070, 0.080), (0, 0, 0.150))])
def can_opener(k):
    st = k.steel(); P = []
    for s, a in ((-1, -7.0), (1, 7.0)): g = k.c(B("grip", [(0, 0, 0), (0, 0, 0.030), (0, 0, 0.085), (0, 0, 0.100)], [0.0130, 0.0165, 0.0140, 0.0110], [0.0100, 0.0120, 0.0110, 0.0070], None, steps=3, n=12, p=2.6, round_ends=(1, 0.5)), "red"); cw.rot(g, y=-a, at=(s * 0.0230, 0, 0.0065)); P.append(g); b = B("arm", [(s * 0.0125, s * 0.0012, 0.100), (s * 0.0070, s * 0.0012, 0.128), (s * -0.0010, s * 0.0012, 0.156)], [0.0100, 0.0130, 0.0140], 0.0022, st, n=8, p=4, round_ends=(0, 1)); P.append(b)
    for z, r, y in ((0.1300, 0.0085, -0.0050), (0.1480, 0.0105, -0.0052)): w = hl.lathe("wheel", [(0, -0.0013), (r, -0.0013), (r, 0.0013), (0, 0.0013)], mat=st, n=22); cw.rot(w, x=90, at=(0.002, y, z)); P.append(w)
    P.append(cw.rod("axle", (0.002, -0.0060, 0.1390), (0.002, 0.0170, 0.1390), 0.0030, st, 10)); P.append(k.c(B("key", [(0.002 - 0.030, 0.0170, 0.1390), (0.002, 0.0170, 0.1390), (0.002 + 0.030, 0.0170, 0.1390)], [0.0130, 0.0090, 0.0130], 0.0060, None, up=(0, 1, 0), steps=3, n=10, p=3, round_ends=(1, 1)), "red"))
    return P, dict(L=0.166, r=0.0110, mass=0.175, mat="metal", name="can opener", cols=[((0.050, 0.0120, 0.105), (0, 0, 0.055)), ((0.026, 0.0130, 0.060), (0, -0.001, 0.134)), ((0.064, 0.0070, 0.013), (0.002, 0.0170, 0.139))])
def microplane(k):
    P = steel_tool(k, 0.118, "black"); hl.delete(P.pop()); P.append(B("neck", [(0, 0, 0.104), (0, 0, 0.128)], 0.0140, 0.0030, k.steel(), n=8, p=4, round_ends=(0, 0))); b = B("blade", [(0, 0, 0.124), (0, 0, 0.316)], 0.0250, 0.0014, None, n=10, p=8, round_ends=(0, 0)); P.append(k.scrap(b, "mesh", 0.050))
    for s in (-1, 1): P.append(B("rail", [(s * 0.0130, 0.0022, 0.124), (s * 0.0130, 0.0022, 0.317)], 0.0022, 0.0060, k.steel(), n=8, p=4, round_ends=(0, 0.6)))
    return P, dict(L=0.3182, r=0.0118, mass=0.092, mat="metal", name="zester", cols=[((0.022, 0.0140, 0.116), (0, 0, 0.058)), ((0.028, 0.0070, 0.196), (0, 0.0015, 0.219))])
def thermometer(k):
    st = k.steel(); P = [cw.rod("probe", (0, 0, 0.0), (0, 0, 0.128), 0.0019, st, 8), hl.cyl("sleeve", 0.0042, 0.012, (0, 0, 0.122), st, None, 0.0006, 12)]; c = hl.lathe("case", [(0, -0.0035), (0.0200, -0.0035), (0.0222, -0.0020), (0.0225, 0.0040), (0.0212, 0.0050), (0.0204, 0.0040), (0, 0.0040)], mat=st, n=36); cw.rot(c, x=90, at=(0, 0, 0.1540)); P.append(c); f = hl.cyl("dial", 0.0203, 0.0004, (0, 0, 0), k.sheet, None, 0, 36); cw.rot(f, x=90, at=(0, -0.0040, 0.1540)); P.append(k.pic(f, "dial_c", "-y"))
    return P, dict(L=0.1765, r=0.0022, mass=0.034, mat="metal", name="meat thermometer", cols=[((0.0042, 0.0042, 0.130), (0, 0, 0.065)), ((0.044, 0.0090, 0.044), (0, 0, 0.154))])

KINDS = {f.__name__: f for f in (wooden_spoon, olive_spoon, old_spoon, wood_spatula, silicone_spatula, mint_spatula, slotted_spoon, ladle, turner, nylon_turner, whisk, tongs, masher, pastry_brush, paint_brush, peeler, pizza_cutter, can_opener, microplane, thermometer)}
def make(k, kind): P, d = KINDS[kind](k); [cw.bake(o) for o in P]; return P, d
