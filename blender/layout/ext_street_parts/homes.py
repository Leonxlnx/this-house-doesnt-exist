"""Neighbour houses with driveways, front walks, a few plants and fences. Which house stands where: homes_lots.json (written by cook/lanes/C_tools/homes_lots.py).
World metres. Along the street everything is given as station s and offset y like in site_common.bend: the street is straight for s -52..62 and bends beyond it."""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__)); MID, S0, S1, BEND = -19.1, -52.0, 62.0, 140.0
def lot(y):
    """Soil of any lot at the offset y (north side), the same numbers as site_common.lot."""
    if y < 0: return -0.45 - 0.30 * min(1.0, max(0.0, (-y - 3.0) / 8.0))
    t = min(1.0, max(0.0, (y - 5.0) / 8.0)); return -0.45 + 0.15 * t * t * (3 - 2 * t)
def bend(s, y):
    """World place and direction (degrees) of station s and offset y."""
    q = y - MID
    if s > S1: a = (s - S1) / BEND; r = BEND - q; return S1 + r * math.sin(a), MID + BEND - r * math.cos(a), math.degrees(a)
    if s < S0: b = (S0 - s) / BEND; r = BEND + q; return S0 - r * math.sin(b), MID - BEND + r * math.cos(b), math.degrees(b)
    return s, y, 0.0

class Lot:
    """Frame of one lot: x to the right when you look at the house from the street, y away from the street, both in metres from the house origin."""
    def __init__(self, e):
        self.e = e; self.back = e["side"] == "back"; self.south = e["side"] == "south"; y = e["y0"]; self.y0 = y; X, Y, a = bend(e["s"], 2 * MID - y if self.south else y)
        if self.back: X, Y, a = e["s"], 50.0, 0.0
        self.o = (X, Y); self.rot = a + (180.0 if self.south or self.back else 0.0); k = e.get("drive_y", 0.0) if e["style"] in ("craftsman", "dutch", "foursquare") else 0.0; self.z = -0.30 if self.back else max(-0.45, lot(y + k)); self.c, self.s = math.cos(math.radians(self.rot)), math.sin(math.radians(self.rot)); self.m = -1 if e["mirror"] else 1
    def at(self, x, y, z=0.0): return (round(self.o[0] + self.c * x - self.s * y, 4), round(self.o[1] + self.s * x + self.c * y, 4), round(z, 4))
    def soil(self, y): return lot(self.y0 + y)

WALK = 11.1                                                 # the lots end at the sidewalk
def offset(x, y):
    """Offset of a world place from the bent street, the other way round than bend()."""
    if x > S1: return MID + BEND - math.hypot(x - S1, MID + BEND - y)
    return MID - BEND + math.hypot(S0 - x, y - MID + BEND) if x < S0 else y
def meets(L, xs):
    """Where the sidewalk begins at these x of the lot (y of the lot): in the bends it is no straight line across it. A walk ends at the nearest of them, otherwise its corner lies up to 5 cm inside the slabs."""
    out = []
    for x in xs:
        y = -WALK - L.y0
        for _ in range(6): X, Y, _z = L.at(x, y); v = offset(X, Y); y += -WALK - (2 * MID - v if L.south else v)
        out.append(y)
    end = max(out); return end + 0.012 if end + WALK + L.y0 > 1e-3 else -WALK - L.y0            # the slabs of the far sidewalk are straight pieces, up to 12 mm wider than the bend
def ways(ctx, L, e, p):
    """Driveway and front walk: poured slabs 2 cm above the soil, from the garage door and the last step down to the sidewalk."""
    i = e["id"]; end = -WALK - L.y0; lod = min(e["lod"], 1)
    for kind, (x0, x1, y), z0 in (("drive", p["drive"], L.z + 0.012), ("walk", p["path"], None)):
        w = x1 - x0; cx = L.m * (x0 + x1) / 2; n = y - (meets(L, (cx - w / 2, cx, cx + w / 2)) if kind == "walk" and not L.back else end); Q = [q for q in (0.0, 0.6, max(0.7, L.y0 + y + 3.0), max(0.8, (L.y0 + y + 3.0 + n) / 2), n) if q <= n]; a = z0 if z0 is not None else L.soil(y) + 0.02; prof = []
        for q in sorted(set(Q)): prof.append([round(q, 3), round((-0.735 if q >= n - 1e-6 else max(L.soil(y - q) + 0.02, a if q < 0.1 else -9)) - a, 4)])
        ctx.place("homes/paving", at=L.at(cx, y, a), rot=L.rot, id=f"h_{i}_{kind}", params={"width": round(w, 2), "profile": prof, "bay": 2.6 if kind == "drive" else 1.25, "across": 2 if w > 4.4 else 1, "lod": lod}, seed=e["seed"])
def plan():
    """PLAN of blender/assets/homes/house.py without loading the asset pack: the file is plain Python, PLAN is a literal."""
    import ast; t = ast.parse(open(os.path.join(HERE, "..", "..", "assets", "homes", "house.py"), encoding="utf-8").read())
    for n in t.body:
        if isinstance(n, ast.Assign) and n.targets[0].id == "PLAN": return {ast.literal_eval(k): {q.arg: ast.literal_eval(q.value) for q in v.keywords} for k, v in zip(n.value.keys, n.value.values)}

# plants in front of the close houses: (x, y, kind, size, colour) in the frame of the house, bed: (x0, x1, y0, y1)
GREEN = {"traditional": dict(bed=[(-5.95, -2.45, -5.5, -4.45)], plants=[(-5.5, -4.95, "boxwood", 0.62, 0), (-4.75, -5.0, "hydrangea", 0.85, "white"), (-3.8, -4.9, "boxwood", 0.55, 0), (-2.95, -5.0, "fountain", 0.7, 0)]),
         "colonial": dict(bed=[(-6.0, -1.65, -5.35, -4.35), (1.65, 6.0, -5.35, -4.35)], plants=[(-5.6, -4.85, "boxwood", 0.75, 0), (-4.7, -4.9, "boxwood", 0.68, 0), (-3.7, -4.85, "boxwood", 0.72, 0), (-2.5, -4.9, "hydrangea", 0.8, "blue"), (2.5, -4.9, "hydrangea", 0.86, "blue"), (3.7, -4.85, "boxwood", 0.66, 0), (4.7, -4.9, "boxwood", 0.74, 0), (5.6, -4.8, "boxwood", 0.6, 0)]),
         "cape": dict(bed=[(-5.4, -1.25, -5.1, -4.2), (1.25, 5.4, -5.1, -4.2)], plants=[(-5.0, -4.7, "hydrangea", 0.9, "white"), (-4.0, -4.65, "boxwood", 0.55, 0), (-3.1, -4.7, "daisy", 0.6, 0), (-2.0, -4.65, "boxwood", 0.5, 0), (2.0, -4.65, "boxwood", 0.55, 0), (3.1, -4.7, "salvia", 0.6, 0), (4.0, -4.65, "boxwood", 0.6, 0), (5.0, -4.7, "hydrangea", 0.8, "white")]),
         "farmhouse": dict(bed=[(-6.2, -1.95, -5.7, -4.7), (1.1, 6.6, -6.9, -5.95)], plants=[(-5.7, -5.2, "maiden", 1.35, 0), (-4.4, -5.25, "boxwood", 0.6, 0), (-3.4, -5.2, "boxwood", 0.55, 0), (-2.4, -5.2, "fountain", 0.75, 0), (1.7, -6.4, "lavender", 0.5, 0), (2.6, -6.45, "lavender", 0.55, 0), (3.6, -6.4, "lavender", 0.5, 0), (4.8, -6.4, "boxwood", 0.55, 0), (5.9, -6.45, "fountain", 0.7, 0)]),
         "splitlevel": dict(bed=[(-7.5, -2.1, -4.7, -3.7)], plants=[(-6.9, -4.2, "boxwood", 0.8, 0), (-5.6, -4.2, "hydrangea", 0.85, "blue"), (-4.3, -4.25, "boxwood", 0.66, 0), (-3.0, -4.2, "maiden", 1.1, 0)])}
def garden(ctx, L, e):
    g = GREEN.get(e["style"])
    if not g or e["lod"]: return
    for k, (x0, x1, y0, y1) in enumerate(g["bed"]):
        c = ((x0 + x1) / 2, (y0 + y1) / 2); w, h = (x1 - x0) / 2, (y1 - y0) / 2; n = 5; front = [[round(w - 2 * w * i / n, 3), round(-h - 0.10 * (i % 2), 3)] for i in range(n + 1)]; ctx.place("green/bed", at=L.at(L.m * c[0], c[1], L.soil(c[1])), rot=L.rot, id=f"h_{e['id']}_bed{k}", params={"outline": [[round(p, 3), round(q, 3)] for p, q in [[-w, -h], *[[-p, q] for p, q in front[1:-1]], [w, -h], [w, h], [-w, h]]], "wall": [n + 1], "chips": 9}, seed=e["seed"] + k)
    for k, (x, y, kind, size, col) in enumerate(g["plants"]): ctx.place("green/shrub", at=L.at(L.m * x, y - 0.15, L.soil(y) + 0.04), rot=(k * 137 + e["seed"] * 31) % 360, id=f"h_{e['id']}_plant{k}", params={"kind": kind, "size": size, "lod": 1, **({"color": col} if col else {})}, seed=(k + e["seed"]) % 3)

# fences of the others: asset, style, stations and offsets of both ends (negative side: south lots count from their own front, like y0), good side to the street
FENCES = [("s1", "white", "picket", -24.05, -18.75, -10.55), ("s1", "white", "picket", -16.45, -9.75, -10.55), ("w1", "white", "privacy", -26.8, -24.0, 1.4), ("e1", "cedar", None, 50.75, 51.9, 3.0), ("s3", "cedar", None, 15.6, 17.7, 0.8), ("s3", "cedar", None, 34.6, 36.0, 0.9), ("s2", "white", "privacy", -8.9, -7.5, 4.0)]
def fences(ctx):
    for k, (who, kind, style, a, b, y) in enumerate(FENCES):
        south = who[0] == "s"; Y = 2 * MID - y if south else y; n = abs(b - a); x = max(a, b) if (south and kind == "white") or (not south and kind == "cedar") else min(a, b); rot = 180 if x == max(a, b) else 0; z = lot(y)
        # white pickets stand on the -Y side of their rails, the good side of cedar is +Y: both look to the street
        ctx.place(f"homes/fence_{kind}", at=(x, Y, round(z, 4)), rot=rot, id=f"h_fence_{k}", params={"length": round(n, 3), **({"style": style} if style else {"nails": True})}, seed=k)

def place(ctx):
    P = plan()
    for e in json.load(open(os.path.join(HERE, "homes_lots.json"), encoding="utf-8"))["lots"]:
        L = Lot(e); ctx.place("homes/house", at=L.at(0, 0, L.z), rot=round(L.rot, 3), id="h_" + e["id"], params={"style": e["style"], "scheme": e["scheme"], "lod": e["lod"], "mirror": e["mirror"], "number": str(e["number"] or ""), "baked": e["lod"] == 0 or (e["lod"] == 1 and not L.back), **({"ajar": e["ajar"]} if "ajar" in e else {})}, seed=e["seed"])
        if not L.back: ways(ctx, L, e, P[e["style"]]); garden(ctx, L, e)
    fences(ctx); ctx.place("homes/trampoline", at=(35.4, 18.6, -0.30), rot=14, id="h_trampoline", seed=1)      # behind the house of the Hendersons, seen from our upper floor
