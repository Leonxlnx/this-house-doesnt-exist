"""Interior shell of the house: per room drywall, ceilings, floors, mouldings, electrical devices, registers and fixed lights.

build(ctx, house) returns a list of root Empties, one per room; every mesh carries obj["room"]. World coordinates.
Not here: window and door units, casings and jambs (openings module), stairs, open floor edges and their rails (stairs.py),
anything outside (exterior modules), fireplace, cabinets, bath fixtures, exhaust fans, pendants and lamps (asset packs).

Light groups: <room>_main for the fixed ceiling lights, f2_hall_accent for the hall sconces, f1_foyer_accent for the landing
sconces. Emissive meshes carry their group (`group` property and hs.group) and do not cast shadows.
"""
import math, os, sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import bpy
from mathutils import Matrix, Vector
import hl
import common_shell as cs, leftover_life as life
from common_shell import C1, C2, C3, F1, F2, F3, B0, Buf, LAP, Seg, ceil_frame, frame, wall_frame

RAD = math.radians
CEIL, TRIM, WALL, OAK = "paint_ceiling_white", "paint_trim_white", "paint_wall_white", "oak_stair"
BRASS, BLACK, WHITE, LENS, BULB = "metal_brass_aged", "metal_black", "plastic_white", "light_lens", "light_bulb_warm"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
E, W, N, S = (1, 0), (-1, 0), (0, 1), (0, -1)          # wall normals in plan
CAN_R = 0.078                                          # hole of a 6 inch recessed light

# interior faces of the rectangular rooms: x0, x1, y0, y1
RECT = {
    "f1_study": (0.10, 4.54, 0.10, 4.74), "f1_foyer": (4.66, 9.34, 0.10, 4.74),
    "f1_kitchen": (0.10, 5.80, 4.86, 11.70), "f1_dining": (5.80, 9.60, 4.86, 11.70), "f1_living": (9.60, 15.90, 4.86, 11.70),
    "f1_mudhall": (9.46, 15.90, 2.66, 4.74), "f1_powder": (9.46, 11.54, 0.10, 2.54), "f1_laundry": (11.66, 15.90, 0.10, 2.54),
    "f2_hall": (4.66, 15.90, 4.86, 6.34), "f2_primary": (0.10, 5.54, 6.46, 11.70), "f2_primary_bath": (0.10, 4.54, 3.26, 6.34),
    "f2_closet": (0.10, 4.54, 0.10, 3.14), "f2_hallbath": (5.66, 8.34, 6.46, 11.70), "f2_kid": (8.46, 12.14, 6.46, 11.70),
    "f2_guest": (12.26, 15.90, 6.46, 11.70), "f2_office": (9.46, 15.90, 0.10, 4.74), "f3_loft": (0.10, 12.94, 2.06, 9.74),
}
OPEN = {"f1_kitchen": "E", "f1_dining": "EW", "f1_living": "W"}            # sides without a wall
# wall stretches without baseboard and outlets (built-ins stand there): room -> [(side, from, to)] along the wall's world axis
BUILT_IN = {"f1_kitchen": [("W", 6.50, 11.70), ("N", 0.10, 4.62), ("S", 0.10, 4.40)], "f1_living": [("E", 5.55, 9.65)], "f2_closet": [("W", 0.10, 3.14), ("S", 0.10, 2.92), ("E", 0.10, 1.45)]}
# pilasters under the ends of the two beams: side of the great room, x, foot. The last one stands on the head casing of the opening to the foyer.
# They cover the joints of kitchen, dining and living room, where the light maps of two rooms meet on one flat wall.
PILASTERS = [("N", 5.80, F1), ("N", 9.60, F1), ("S", 9.60, F1), ("S", 5.80, 2.703)]
PIL_W, PIL_D, BEAM_W, BEAM_D = 0.27, 0.045, 0.30, 0.20
NO_OUTLET = {"f1_powder", "f2_primary_bath", "f2_hallbath"}                # bath receptacles belong to the vanities (Lane B)

CANS = {   # (x, y) of the recessed lights, clear of the beams and of the pendants over island and table
    "f1_study": [(1.25, 1.25), (3.35, 1.25), (1.25, 3.55), (3.35, 3.55)],
    "f1_kitchen": [(1.15, 6.15), (2.75, 6.15), (4.55, 6.15), (1.10, 8.00), (4.75, 8.00), (1.10, 9.75), (4.75, 9.75), (1.45, 10.75), (2.90, 10.75), (4.35, 10.75)],
    "f1_dining": [(6.65, 5.95), (8.75, 5.95), (6.65, 10.65), (8.75, 10.65)],
    "f1_living": [(10.70, 5.95), (12.75, 5.95), (14.80, 5.95), (10.70, 8.28), (14.80, 8.28), (10.70, 10.60), (12.75, 10.60), (14.80, 10.60)],
    "f1_mudhall": [(10.65, 3.70), (12.70, 3.70), (14.75, 3.70)], "f1_laundry": [(12.70, 1.30), (14.80, 1.30)],
    "f2_hall": [(5.80, 5.60), (8.40, 5.60), (10.80, 5.60), (12.90, 5.60)],
    "f2_primary": [(1.20, 7.70), (4.45, 7.70), (1.20, 10.45), (4.45, 10.45)], "f2_primary_bath": [(1.00, 4.80), (2.35, 4.10), (2.35, 5.50), (3.70, 4.80)],
    "f2_hallbath": [(7.00, 7.40), (7.00, 9.20)], "f2_guest": [(13.10, 7.55), (15.05, 7.55), (13.10, 10.50), (15.05, 10.50)],
    "f2_office": [(10.70, 1.30), (12.70, 1.30), (14.70, 1.30), (10.70, 3.60), (12.70, 3.60), (14.70, 3.60)],
    "f3_loft": [(1.50, 4.45), (4.00, 4.45), (6.20, 4.45), (10.20, 4.45), (11.90, 4.45), (1.50, 7.35), (4.00, 7.35), (6.60, 7.35), (9.20, 7.35), (11.90, 7.35)],
}
WALL_OF = {"f1_study": "paint_wall_green", "f2_kid": "paint_wall_blue"}       # every other room: WALL
CROWN = {"f1_study", "f1_kitchen", "f1_dining", "f1_living", "f2_primary"}      # plus foyer and F2 hall, which build their own
FLUSH = {"f1_powder": (10.50, 1.40), "f2_closet": (2.32, 1.62), "f2_kid": (10.30, 9.10)}
CAN_WATTS = 9.0

class Room:
    """Buffers and root of one room."""
    def __init__(self, ctx, rid):
        self.ctx, self.id, self.root = ctx, rid, ctx.root(f"shell_int_{rid}"); self.root["room"] = rid; self.bufs = {}; self.segs = []
    def __getattr__(self, k):
        if k.startswith("_") or k not in ("walls", "ceiling", "floor", "trim", "devices", "fixtures", "lens", "blockers"): raise AttributeError(k)
        return self.bufs.setdefault(k, Buf(f"{self.id}_{k}", self.id))
    def light(self, name, at, watts, group=None, **kw): return cs.light(self.ctx, self.root, f"L_{self.id}_{name}", at, self.id, group or f"{self.id}_main", watts, **kw)
    def col(self, lo, hi): return cs.col(self.ctx, self.root, lo, hi, self.id)
    def finish(self):
        for k, b in self.bufs.items():
            g = k[5:] if k.startswith("lens:") else f"{self.id}_main" if k == "lens" else None
            o = b.obj(self.ctx, self.root, group=g)
            if o and g: o.visible_shadow = False
    def lens_of(self, group): return self.bufs.setdefault(f"lens:{group}", Buf(f"{self.id}_lens_{group}", self.id)) if group != f"{self.id}_main" else self.lens

# ------------------------------------------------------------------ walls
def rect_segs(rid, house, z0, z1, base, crown=None, mat=WALL):
    """The wall faces of a rectangular room, counter-clockwise from the south one."""
    x0, x1, y0, y1 = RECT[rid]; out = {}
    for side, a, b in (("S", (x0, y0), (x1, y0)), ("E", (x1, y0), (x1, y1)), ("N", (x1, y1), (x0, y1)), ("W", (x0, y1), (x0, y0))):
        if side in OPEN.get(rid, ""): continue
        s = Seg(rid, a, b, z0, z1, house, base, crown, mat)
        for sd, p, q in BUILT_IN.get(rid, []):
            if sd == side: s.skip.append(tuple(sorted((s.u_of(p), s.u_of(q)))))
        for sd, x, foot in PILASTERS if rid in OPEN else ():      # the baseboard goes around the pilaster
            if sd == side and foot == F1: s.skip.append(tuple(sorted(s.u_of(x + e * (PIL_W / 2 + cs.BASE_T)) for e in (-1, 1))))
        out[side] = s
    return out

def add_walls(r, segs, above=0.09):
    """above: how far the shadow slabs go on past the ceiling."""
    for s in segs: s.build(r.walls); s.colliders(r.ctx, r.root); s.blockers(r.blockers, above=above)
    r.segs += segs

def add_mouldings(r, segs):
    for P, z, closed in cs.moulding_runs(segs, "base"): cs.baseboard(r.trim, P, closed)
    for P, z, closed in cs.moulding_runs(segs, "crown"): cs.crown(r.trim, P, closed)

# ------------------------------------------------------------------ ceilings and lights
def ceiling(r, rects, z, cans=(), thick=0.10, laps=None):
    """laps: how far the shadow slab of each rectangle reaches past its west, east, south and north side."""
    for k, (x0, x1, y0, y1) in enumerate(rects):
        cs.block_rect(r.blockers, (x0, x1, y0, y1), z, 1, laps[k] if laps else (LAP,) * 4)
        C = [(x, y, CAN_R) for x, y in cans if x0 < x < x1 and y0 < y < y1]
        cs.drywall(r.ceiling, (0, 0, z), X, Y, (0, 0, -1), (x0, x1), (y0, y1), [], CEIL, cans=C); r.col((x0, y0, z), (x1, y1, z + thick))
        for x, y, _ in C: can(r, x, y, z)

def can(r, x, y, z):
    """6 inch LED trim in a recessed can: flat ring, short white cone, frosted lens 24 mm above the ceiling (deeper ones look like black holes by day)."""
    M = ceil_frame((x, y, z))
    r.fixtures.lathe([(0.0940, 0.0), (0.0940, 0.0014), (0.0915, 0.0029), (0.0820, 0.0034), (0.0768, 0.0020), (0.0750, -0.0020), (0.0728, -0.0130), (0.0700, -0.0250)], WHITE, M, 40)
    r.lens.lathe([(0.0704, -0.0245), (0.0620, -0.0222), (0.0400, -0.0205), (0.0, -0.0198)], LENS, M, 32)
    r.light(f"can_{x:.2f}_{y:.2f}", (x, y, z - 0.004), CAN_WATTS, size=(0.12, 0.12), kelvin=3000)

def flush(r, x, y, z, watts=16):
    """Flush mount: brass pan and an opal glass drum with a small finial."""
    M = ceil_frame((x, y, z))
    r.fixtures.lathe([(0.168, 0.0), (0.168, 0.016), (0.1655, 0.0195), (0.1615, 0.0205), (0.1585, 0.0235), (0.1585, 0.030), (0.1545, 0.032), (0.150, 0.030)], BRASS, M, 56)
    r.lens.lathe([(0.1515, 0.026), (0.1530, 0.060), (0.1515, 0.082), (0.1440, 0.094), (0.1280, 0.1005), (0.0700, 0.1045), (0.0, 0.1050)], LENS, M, 56)
    r.fixtures.lathe([(0.0165, 0.1035), (0.0165, 0.1065), (0.0105, 0.1085), (0.0065, 0.1100), (0.0090, 0.1140), (0.0075, 0.1185), (0.0, 0.1205)], BRASS, M, 24)
    r.light("flush", (x, y, z - 0.108), watts, size=(0.26, 0.26), kelvin=2900)

def sconce(r, p, n, group, watts=5):
    """Brass wall sconce with an opal glass shade. p on the wall face."""
    M = wall_frame(p, n); F = M @ Matrix.Rotation(RAD(90), 4, "X")                            # local +Z leaves the wall
    b = r.fixtures; b.lathe([(0.058, 0), (0.058, 0.010), (0.0555, 0.0135), (0.050, 0.0150), (0.018, 0.0165), (0.0125, 0.0195), (0.0125, 0.030), (0, 0.031)], BRASS, F, 40)
    P = [tuple(M @ Vector(q)) for q in hl.fillet_path([(0, -0.024, 0), (0, -0.105, 0), (0, -0.105, 0.052)], 0.035, 8)]
    b.tube(P, 0.0062, BRASS, 12, up=(M.col[0][0], M.col[0][1], 0))
    A = M @ Matrix.Translation((0, -0.105, 0.050))
    b.lathe([(0, -0.004), (0.010, -0.003), (0.0135, 0.004), (0.022, 0.010), (0.0415, 0.0125), (0.0435, 0.0155), (0.0435, 0.027), (0.0415, 0.0285)], BRASS, A, 36)
    r.lens_of(group).lathe([(0.0375, 0.020), (0.0480, 0.036), (0.0535, 0.060), (0.0545, 0.130), (0.0530, 0.176), (0.0490, 0.187), (0.0400, 0.1905), (0, 0.1915)], LENS, A, 36)
    q = A @ Vector((0, 0, 0.11)); r.light(f"sconce_{q.x:.1f}_{q.y:.1f}_{q.z:.1f}", tuple(q), watts, group, kind="point", size=(0.05, 0.05), kelvin=2700)

def chandelier(r, x, y, zc, z):
    """Two-tier forged ring chandelier, 12 candles. zc = ceiling, z = height of the lower ring."""
    b = r.fixtures; T = lambda px, py, pz: (x + px, y + py, z + pz)
    def ring(R, h, w, t, n): b.sweep([T(R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), h) for i in range(n)], cs.chamfered(-t / 2, t / 2, -w / 2, w / 2, 0.0015), BLACK, True)
    ring(0.46, 0, 0.030, 0.007, 64); ring(0.27, 0.46, 0.026, 0.006, 48)
    hub = frame((x, y, z), X, Y, Z)
    b.lathe([(0, -0.150), (0.008, -0.147), (0.0135, -0.137), (0.010, -0.126), (0.0055, -0.120), (0.0085, -0.112), (0.0235, -0.098), (0.0270, -0.080), (0.0225, -0.064), (0.0105, -0.052), (0.0085, -0.040), (0.0085, 0.400), (0.0105, 0.408), (0.0205, 0.420), (0.0225, 0.434), (0.0190, 0.448), (0.0085, 0.458), (0.0085, 0.905), (0.0125, 0.910), (0.0135, 0.925), (0.0085, 0.940), (0, 0.942)], BLACK, hub, 24)
    b.lathe([(0.0275, -0.0815), (0.0285, -0.0805), (0.0285, -0.0775), (0.0275, -0.0765)], BRASS, hub, 24); b.lathe([(0.0232, 0.4325), (0.0242, 0.4335), (0.0242, 0.4365), (0.0232, 0.4375)], BRASS, hub, 24)
    n = 8
    for i in range(8):                                    # arms: scrolled from the hub to the lower ring
        a = 2 * math.pi * i / 8; c, s = math.cos(a), math.sin(a)
        if i % 2 == 0: b.tube(hl.fillet_path([T(0.015 * c, 0.015 * s, -0.080), T(0.20 * c, 0.20 * s, -0.080), T(0.36 * c, 0.36 * s, -0.004), T(0.457 * c, 0.457 * s, -0.004)], 0.14, 7), 0.0052, BLACK, n)
        candle(r, T(0.46 * c, 0.46 * s, 0.015), 0.085, i == 5)
    for i in range(4):
        a = 2 * math.pi * (i + 0.5) / 4; c, s = math.cos(a), math.sin(a)
        b.tube(hl.fillet_path([T(0.015 * c, 0.015 * s, 0.434), T(0.13 * c, 0.13 * s, 0.434), T(0.20 * c, 0.20 * s, 0.457), T(0.267 * c, 0.267 * s, 0.457)], 0.08, 5), 0.0045, BLACK, n)
        b.tube([T(0.459 * c, 0.459 * s, 0.0), T(0.268 * c, 0.268 * s, 0.46)], 0.0036, BLACK, n); candle(r, T(0.27 * c, 0.27 * s, 0.473), 0.075)
    # chain and canopy
    zt, zb = zc - 0.055, z + 0.935; L = 0.040; k = max(1, round((zt - zb) / (L - 0.007))); p = (zt - zb) / k
    for i in range(k):
        h = zb + (i + 0.5) * p; e = (1, 0) if i % 2 else (0, 1); R = 0.0085; m = L / 2 - R; Q = []
        for j in range(12):
            a = 2 * math.pi * j / 12; u, v = R * math.cos(a), R * math.sin(a) + (m if j < 6 else -m); Q.append((x + e[0] * u, y + e[1] * u, h + v))
        b.tube(Q, 0.0021, BLACK, 6, closed=True, up=(e[1], e[0], 0))
    b.lathe([(0.066, 0), (0.066, 0.007), (0.0635, 0.013), (0.052, 0.022), (0.026, 0.030), (0.0135, 0.035), (0.0105, 0.041), (0.0125, 0.047), (0.0095, 0.054), (0, 0.056)], BLACK, ceil_frame((x, y, zc)), 40)

def candle(r, p, h, dead=False):
    """dead: burnt out since spring, up there nobody changes it. Grey glass without glow and without a light of its own."""
    F = frame(p, X, Y, Z)
    r.fixtures.lathe([(0, -0.004), (0.010, -0.003), (0.0235, 0.004), (0.0285, 0.0105), (0.0280, 0.0125), (0.0125, 0.0065), (0.0125, 0.0040)], BRASS, F, 24)
    r.fixtures.lathe([(0.0112, 0.004), (0.0112, h - 0.002), (0.0100, h), (0.0070, h)], WHITE, F, 16)
    r.fixtures.lathe([(0.0068, h - 0.001), (0.0068, h + 0.007)], BRASS, F, 14)
    r.bufs.setdefault("dead" if dead else "lens", Buf(f"{r.id}_" + ("dead" if dead else "lens"), r.id)).lathe([(0.0066, h + 0.006), (0.0115, h + 0.013), (0.0165, h + 0.026), (0.0172, h + 0.035), (0.0150, h + 0.048), (0.0095, h + 0.064), (0.0035, h + 0.078), (0, h + 0.082)], "out_bulb_dead" if dead else BULB, F, 16)
    if not dead: r.light(f"candle_{p[0]:.2f}_{p[1]:.2f}", (p[0], p[1], p[2] + h + 0.034), 3.2, kind="point", size=(0.012, 0.012), kelvin=2700)

# ------------------------------------------------------------------ wall devices
def auto_outlets(r, segs, z):
    """Receptacles 0.40 m above the floor, never more than 1.8 m from any point of the wall, moved to the nearest stud (16 inch grid)."""
    for s in segs:
        if s.base is None: continue
        for a, b in s.free(z + 0.40, cs.CASING + 0.09):
            L = b - a
            if L < 0.75: continue
            k = math.ceil(L / 3.3)
            for i in range(k):
                u = a + L * (i + 0.5) / k + (0.33 if k == 1 and L > 2.2 else 0.0)
                if L > 1.2: u = min(max(round(u / 0.4064) * 0.4064 + 0.055, a + 0.08), b - 0.08)
                cs.outlet(r.devices, s.at(u, z + 0.40), s.n)

def sw(r, x, y, n, z, *groups): cs.switch(r.ctx, r.devices, r.root, (x, y, z + 1.20), n, groups)

def smoke(r, p, ajar=False): cs.smoke_detector(r.ctx, r.root, p, r.id, ajar=ajar)

def thermostat(r, p, n):
    """Round thermostat on a white square plate; the ring turns."""
    M = wall_frame(p, n); r.devices.box((-0.058, -0.0045, -0.058), (0.058, 0, 0.058), WHITE, 0.0025, M=M, skip="+y")
    b = Buf(f"thermostat_{r.id}", r.id); F = Matrix.Rotation(RAD(90), 4, "X")
    b.lathe([(0.0405, 0.0045), (0.0405, 0.0060), (0.0425, 0.0075), (0.0425, 0.0215), (0.0415, 0.0232), (0.0388, 0.0240), (0.0372, 0.0232)], "aluminium", F, 56)
    b.lathe([(0.0373, 0.0230), (0.0330, 0.0238), (0.0180, 0.0246), (0, 0.0248)], "screen_black", F, 56)
    o = b.obj(r.ctx, r.root, {"joint": "rotary", "axis": "y", "min": -150, "max": 150, "detents": list(range(-150, 151, 10)), "name": "thermostat", "feel": "knob_click"}); o.matrix_local = M
    c = r.ctx.col(o, (0.085, 0.024, 0.085), (0, -0.012, 0)); c["room"] = r.id

def saddle(r, x0, x1, y0, y1, z, mat, h=0.007):
    """Threshold between two floor materials."""
    r.floor.box((x0, y0, z - 0.001), (x1, y1, z + h), mat, 0.0045, "x" if x1 - x0 > y1 - y0 else "y", 7, skip="-z")

def beam(r, x, y0, y1, w=BEAM_W, d=BEAM_D):
    """Dropped box beam from three oak boards, mitred along the lower edges."""
    t = 0.019; z = C1; b = r.trim; oak = cs.mat_or(r.ctx, "oak_beam", "oak_stair")
    b.box((x - w / 2, y0, z - d), (x - w / 2 + t, y1, z), oak, 0.0016, "y", 21, skip="+z-y+y"); b.box((x + w / 2 - t, y0, z - d), (x + w / 2, y1, z), oak, 0.0016, "y", 22, skip="+z-y+y")
    b.box((x - w / 2 + t, y0, z - d + 0.0004), (x + w / 2 - t, y1, z - d + t), oak, 0.0010, "y", 23, skip="+z-y+y-x+x"); r.col((x - w / 2, y0, z - d), (x + w / 2, y1, z))

def pilaster(r, side, x, foot):
    """Flat painted pilaster under a beam end: eased shaft, cap in two steps, baseboard and shoe around its foot."""
    y, n = (RECT[r.id][3], -1) if side == "N" else (RECT[r.id][2], 1); h, top, back, floor = PIL_W / 2, C1 - BEAM_D + 0.0015, "+y" if n < 0 else "-y", foot == F1
    def part(over, z0, z1, bev, skip):
        ya, yb = sorted((y, y + n * (PIL_D + over))); r.trim.box((x - h - over, ya, z0), (x + h + over, yb, z1), TRIM, bev, "z", skip=back + skip)
    part(0, foot, top, 0.003, "+z-z" if floor else "+z"); part(0.006, top - 0.062, top - 0.042, 0.002, "+z"); part(0.012, top - 0.042, top, 0.003, "+z")
    ya, yb = sorted((y, y + n * PIL_D)); r.col((x - h, ya, foot), (x + h, yb, top))
    if floor: cs.baseboard(r.trim, [(x - n * h, y, foot), (x - n * h, y + n * PIL_D, foot), (x + n * h, y + n * PIL_D, foot), (x + n * h, y, foot)], caps=(False, False))

def hatch(r, x, y, z, s=0.61):
    """Attic access panel with casing and a small ring pull."""
    b = r.trim; w, h = 0.057, s / 2
    for lo, hi, g in (((x - h - w, y - h - w), (x + h + w, y - h), "x"), ((x - h - w, y + h), (x + h + w, y + h + w), "x"), ((x - h - w, y - h), (x - h, y + h), "y"), ((x + h, y - h), (x + h + w, y + h), "y")): b.box((*lo, z - 0.016), (*hi, z), TRIM, 0.0022, g, skip="+z")
    b.box((x - h + 0.002, y - h + 0.002, z - 0.006), (x + h - 0.002, y + h - 0.002, z), "paint_door_white", 0.0015, skip="+z")
    M = ceil_frame((x, y + h - 0.08, z - 0.006)); r.fixtures.lathe([(0.017, 0), (0.017, 0.0022), (0.0145, 0.0032), (0.004, 0.0034), (0.004, 0.0065), (0, 0.007)], BRASS, M, 24)
    r.fixtures.tube([tuple(M @ Vector((0.0145 * math.cos(a), 0.0145 * math.sin(a), 0.0062))) for a in (2 * math.pi * i / 20 for i in range(20))], 0.0014, BRASS, 6, closed=True)

# ------------------------------------------------------------------ floors
def floors(ctx, R):
    oak = ["floor_oak"] + sorted(k for k in ctx.mats.defs() if k.startswith("floor_oak_"))           # tone variants, when the material file has them
    f = lambda rid: R[rid].floor; e = cs.EDGE_BACK
    def lay(rects, rows, z, depth, fresh=None):
        cs.boards(f, rects, rows, z, oak, fresh=fresh)
        for room, x0, x1, y0, y1 in rects: R[room].col((x0, y0, z - depth), (x1, y1, z))
    def mended(rows, x1, y0, y1, mat):
        """The rows with their middle between y0 and y1 get one new board from the west wall to x1, or on to the next joint where the rest would be shorter than 30 cm. Returns the rows and {seed: material}."""
        out, new = [], {}
        for k, (ya, yb, row) in enumerate(rows):
            if y0 < (ya + yb) / 2 < y1:
                end = next((b for a, b, _ in row if x1 <= b < x1 + 0.30), x1); sd = 77001 + k; new[sd] = mat; row = [(row[0][0], end, sd)] + [(max(a, end), b, s) for a, b, s in row if b > end + 1e-6]
            out.append((ya, yb, row))
        return out, new
    # the dishwasher leaked once: four boards in front of it and of the left half of the sink are newer than the rest, paler (oak goes yellow with the years), with tight joints
    ground, new = mended(cs.board_rows(0.02, 16, 0.02, 11.8, 1101), 1.36, 7.05, 7.80, oak[min(1, len(oak) - 1)])
    lay([("f1_study", 0.10, 4.54, 0.10, 4.74), ("f1_study", 4.54, 4.60, 2.0, 3.6), ("f1_foyer", 4.60, 4.66, 2.0, 3.6),
         ("f1_foyer", 4.66, 7.03, 0.10, 4.74), ("f1_foyer", 4.90, 6.70, 0.02, 0.10), ("f1_foyer", 7.03, 8.235, 4.40, 4.74), ("f1_foyer", 8.235, 9.34, 4.16, 4.74),
         ("f1_foyer", 8.392, 9.128, 4.06, 4.16), ("f1_foyer", 8.27, 9.34, 2.04, 4.06),
         ("f1_foyer", 4.75, 8.20, 4.74, 4.80), ("f1_kitchen", 4.75, 5.80, 4.80, 4.86), ("f1_dining", 5.80, 8.20, 4.80, 4.86),
         # one floor in three rooms, cut exactly at their borders: a board that belonged to one room as a whole left a hole in the next one while that room was not drawn
         ("f1_kitchen", 0.10, 5.80, 4.86, 11.70), ("f1_dining", 5.80, 9.60, 4.86, 11.70), ("f1_living", 9.60, 15.90, 4.86, 11.70), ("f1_dining", 6.20, 9.20, 11.70, 11.78),
         ("f1_living", 9.90, 11.10, 4.80, 4.86)], ground, F1, 0.20, new)
    lay([("f2_hall", 4.66, 7.0 + e, 4.60 + e, 4.86), ("f2_hall", 7.0 + e, 8.13 + e, 4.40, 4.86), ("f2_hall", 8.13 + e, 9.34, 4.136 + e, 4.86), ("f2_hall", 4.66, 15.90, 4.86, 6.34),
         ("f2_hall", 4.75, 5.52, 6.34, 6.40), ("f2_primary", 4.75, 5.52, 6.40, 6.46), ("f2_primary", 0.10, 5.54, 6.46, 11.70), ("f2_primary", 2.0, 2.85, 6.40, 6.46),
         ("f2_hall", 6.6, 7.4, 6.34, 6.40), ("f2_hall", 9.0, 9.8, 6.34, 6.40), ("f2_kid", 9.0, 9.8, 6.40, 6.46), ("f2_kid", 8.46, 12.14, 6.46, 11.70),
         ("f2_hall", 12.8, 13.6, 6.34, 6.40), ("f2_guest", 12.8, 13.6, 6.40, 6.46), ("f2_guest", 12.26, 15.90, 6.46, 11.70),
         ("f2_closet", 0.10, 4.54, 0.10, 3.14), ("f2_closet", 3.4, 4.2, 3.14, 3.20), ("f2_office", 9.46, 15.90, 0.10, 4.74), ("f2_office", 10.0, 11.6, 4.74, 4.80), ("f2_hall", 10.0, 11.6, 4.80, 4.86)],
        cs.board_rows(0.02, 16, 0.10, 11.8, 2203), F2, 0.20)
    x0, x1, y0, y1 = cs.F3_HOLE
    lay([("f3_loft", 0.10, x0 - e, 2.06, 9.74), ("f3_loft", x0 - e, x1 + e, y1 + e, 9.74), ("f3_loft", x1 + e, 12.94, 2.06, 9.74)], cs.board_rows(0.02, 13, 2.02, 9.8, 3307), F3, 0.20)
    # shadow slabs below the floors
    for rid, q in RECT.items():
        if rid not in ("f2_hall", "f3_loft"): cs.block_rect(R[rid].blockers, q, F1 if rid.startswith("f1") else F2, -1)
    a, b, p, q = RECT["f2_hall"]
    for k, lap in (((a, b, p, q), (LAP,) * 4), ((a, 7.02, 4.62, p), (LAP, 0, 0, 0)), ((7.02, 8.17, 4.42, p), (0,) * 4), ((8.15, 9.34, 4.156, p), (0, LAP, 0, 0))): cs.block_rect(R["f2_hall"].blockers, k, F2, -1, lap)
    a, b, p, q = RECT["f3_loft"]
    for k, lap in (((a, x0 - 0.02, p, q), (LAP, 0, LAP, LAP)), ((x0 - 0.02, x1 + 0.02, y1 + 0.02, q), (0, 0, 0, LAP)), ((x1 + 0.02, b, p, q), (0, LAP, LAP, LAP))): cs.block_rect(R["f3_loft"].blockers, k, F3, -1, lap)
    # tiles
    gl, gd = cs.mat_or(ctx, "grout_light", "plaster"), cs.mat_or(ctx, "grout_grey", "concrete"); ge = cs.mat_or(ctx, "grout_light_edge", gl)
    def tiled(rid, rects, z, *a, **k):
        cs.tiles(R[rid].floor, rects, z, *a, **k)
        for q in rects: R[rid].col((q[0], q[2], z - 0.20), (q[1], q[3], z))
    mud = ("bond", (0.60, 0.30), 0.003, "tile_mud_floor", gd)
    tiled("f1_mudhall", [(9.46, 15.90, 2.66, 4.74), (9.90, 11.10, 4.74, 4.80), (15.90, 15.98, 3.30, 4.20), (10.10, 10.90, 2.60, 2.66), (12.60, 13.45, 2.60, 2.66)], F1, *mud, seed=11, origin=(9.61, 2.74))
    tiled("f1_laundry", [(11.66, 15.90, 0.10, 2.54), (12.60, 13.45, 2.54, 2.60)], F1, *mud, seed=12, origin=(11.80, 0.04))
    tiled("f1_powder", [(9.46, 11.54, 0.10, 2.54), (10.10, 10.90, 2.54, 2.60)], F1, "hex", 0.152, 0.0025, "tile_bath_floor", gl, seed=13, origin=(10.50, 1.32), edge=(ge, (0.075, 0.055, 0.110, 0.060)))
    tiled("f2_primary_bath", [(0.10, 4.54, 3.26, 6.34), (3.4, 4.2, 3.20, 3.26), (2.0, 2.85, 6.34, 6.40)], F2, "bond", (0.60, 0.30), 0.0025, "tile_bath_floor", gl, seed=14, origin=(0.17, 3.30), along="y", edge=(ge, (0.060, 0.090, 0.050, 0.080)))
    tiled("f2_hallbath", [(5.66, 8.34, 6.46, 11.70), (6.6, 7.4, 6.40, 6.46)], F2, "hex", 0.203, 0.0025, "tile_bath_floor", gl, seed=15, origin=(7.0, 9.0), edge=(ge, (0.090, 0.120, 0.060, 0.070)))
    # one tile inside the garage door is cracked across its corner (something heavy came down). A hairline in the colour of the grout, 0.3 mm over the tiles, which differ by 0.35 mm. Shorter
    # than thin.LONG, so it needs no place in the light map: it takes the light of its tile (x 15.01 to 15.61, y 3.64 to 3.94)
    C, wide = [(15.4300, 3.9365), (15.4620, 3.8980), (15.5170, 3.8700), (15.5510, 3.8130), (15.6065, 3.7840)], (0.0005, 0.0009, 0.0011, 0.0008, 0.0004); side = []
    for i, (x, y) in enumerate(C):
        (ax, ay), (bx, by) = C[max(i - 1, 0)], C[min(i + 1, len(C) - 1)]; l = math.hypot(bx - ax, by - ay) / (wide[i] / 2); dx, dy = -(by - ay) / l, (bx - ax) / l; side.append(((x - dx, y - dy, F1 + 0.0004), (x + dx, y + dy, F1 + 0.0004)))
    for (a, b), (c, d) in zip(side, side[1:]): R["f1_mudhall"].floor.face([a, c, d, b], (0, 0, 1), [p[:2] for p in (a, c, d, b)], gd)
    saddle(R["f1_mudhall"], 9.90, 11.10, 4.775, 4.825, F1, OAK); saddle(R["f2_primary_bath"], 3.4, 4.2, 3.145, 3.255, F2, "marble_white")      # the other doors get theirs from openings.py

# ------------------------------------------------------------------ special rooms
def foyer(ctx, r, house):
    """Double-height hall. Owns the walls of the void and of the stairwell up to the F2 ceiling."""
    i = "f1_foyer"; x0, x1, y0, y1 = RECT[i]; yn = 4.16
    s = Seg(i, (x0, y0), (x1, y0), F1, C2, house, F1); e = Seg(i, (x1, y0), (x1, y1), F1, C1, house, F1); e2 = Seg(i, (x1, y0), (x1, 4.86), C1, C2, house, lap=(LAP, -B0))
    n = Seg(i, (x1, y1), (x0, y1), F1, C1, house, F1); w = Seg(i, (x0, y1), (x0, y0), F1, C1, house, F1); w2 = Seg(i, (x0, 4.60), (x0, y0), C1, C2, house)
    s.skip.append((7.0 - x0, x1 - x0)); e.skip.append((0.0, yn - y0)); add_walls(r, [s, e2, w2]); add_walls(r, [e, n, w], 0.30); add_mouldings(r, [s, e, n, w])
    cs.crown(r.trim, [(x0, 4.60, C2), (x0, y0, C2), (cs.F3_HOLE[0], y0, C2)], caps=(False, True))
    ceiling(r, [(x0, cs.F3_HOLE[0], y0, 4.60)], C2, laps=[(LAP, -B0, LAP, LAP)])
    for q, lap in (((x0, 7.0, 4.60, y1), (LAP, 0.04, -0.02, LAP)), ((7.0, 8.13, 4.40, y1), (-0.02, 0.04, -0.02, LAP)), ((8.13, x1, yn, y1), (-0.02, LAP, -0.02, LAP))):
        cs.drywall(r.ceiling, (0, 0, C1), X, Y, (0, 0, -1), q[:2], q[2:], [], CEIL); cs.block_rect(r.blockers, q, C1, 1, lap)
    chandelier(r, 5.83, 2.35, C2, 4.30)
    sconce(r, (x1, 1.30, 1.789 + 1.85), W, "f1_foyer_accent")
    sw(r, x0, 0.62, E, F1, "f1_foyer_main", "f1_foyer_accent", "f2_hall_main"); sw(r, x1, 4.50, W, F2, "f1_foyer_main", "f1_foyer_accent", "f2_hall_main")
    cs.outlet(r.devices, (x0, 1.10, 0.40), E); cs.outlet(r.devices, (x0, 4.45, 0.40), E); cs.register(r.trim, (x0, 4.10, 0.33), (0.46, 0.26), E, TRIM)
    cs.register(r.floor, (4.98, 1.35, 0), (0.305, 0.14), "+z", BLACK, rot=RAD(90)); smoke(r, (7.60, 4.58, C1))

def hall(ctx, r, house):
    """F2 hall, open to the void and the stairs on its south side between x 4.66 and 9.34."""
    i = "f2_hall"; x0, x1, y0, y1 = RECT[i]; xo, xe, yh = cs.F3_HOLE[0], cs.F3_HOLE[1], cs.F3_HOLE[3]
    G = "paint_wall_green"      # HALL UP, SAGE 214. The west wall goes on into the foyer and stays white, the colours meet in corners
    s = Seg(i, (xe, y0), (x1, y0), F2, C2, house, F2, None, G, lap=(-B0, LAP)); e = Seg(i, (x1, y0), (x1, y1), F2, C2, house, F2, None, G); n = Seg(i, (x1, y1), (x0, y1), F2, C2, house, F2, None, G); w = Seg(i, (x0, y1), (x0, 4.60), F2, C2, house, F2)
    add_walls(r, [s, e, n, w]); lead = Seg(i, (xe, 4.150), (xe, y0), F2, C2, None, F2)            # its wall belongs to the foyer, the baseboard is ours
    add_mouldings(r, [lead, s, e, n, w]); r.segs = [s, e, n, w]
    cs.crown(r.trim, [(xe, yh, C2), (xe, y0, C2), (x1, y0, C2), (x1, y1, C2), (x0, y1, C2), (x0, 4.60, C2)], caps=(True, False))
    ceiling(r, [(x0, x1, y0, y1), (x0, xo, 4.60, y0), (xo, xe, yh, y0)], C2, CANS[i], laps=[(LAP,) * 4, (LAP, 0, LAP, 0), (0, LAP, 0, 0)])
    for x in (9.67, 12.10, 14.30): sconce(r, (x, y0, F2 + 1.72), N, "f2_hall_accent")
    sconce(r, (cs.F3_HOLE[1], 1.30, 5.036 + 1.55), W, "f2_hall_accent")                       # upper stair landing
    sw(r, 5.76, y1, S, F2, "f2_hall_main", "f2_hall_accent"); sw(r, cs.F3_HOLE[1], 1.75, W, 5.036, "f3_loft_main", "f2_hall_accent")
    thermostat(r, (8.45, y1, F2 + 1.50), S); hatch(r, 14.55, 5.60, C2); smoke(r, (9.60, 5.60, C2), True); cs.register(r.trim, (15.05, y0, F2 + 0.36), (0.61, 0.36), N, TRIM)

def loft_blockers(r, H, sky, yd):
    """Shadow slabs behind the gables, slopes, skylight wells, stairwell cheeks and the dormer.
    H: gable windows (y0, y1, z0, z1), sky: holes in the north slope (x0, x1, v0, v1), yd: where the dormer lid meets the slope."""
    x0, x1, y0, y1 = RECT["f3_loft"]; K = cs.SLOPE_K; c = 1 / math.sqrt(1 + K * K); sn = K * c; zk = cs.slope_z(y0); ya, yb = cs.FLAT_Y0, 2 * cs.RIDGE_Y - cs.FLAT_Y0
    hx0, hx1 = cs.F3_HOLE[:2]; b = r.blockers; v = lambda y: (y - y0) / c; top = v(ya) + 0.06; g = 0.004; EAST = (-1, 0, 0)
    for x, n, holes in ((x0, X, H), (x1, EAST, [])):      # gables, in columns between the breaks of the roof line and the windows
        ys = sorted({y0 - LAP, ya, yb, y1 + LAP} | {q for h in holes for q in (h[0] - g, h[1] + g)}); up = lambda y: cs.slope_z(y) + 0.06
        for p, q in zip(ys, ys[1:]):
            h = next((h for h in holes if h[0] - g < (p + q) / 2 < h[1] + g), None)
            cs.plate(b, [(x, p, F3 - 0.10), (x, q, F3 - 0.10), (x, q, h[2] - g if h else up(q)), (x, p, h[2] - g if h else up(p))], n)
            if h: cs.plate(b, [(x, p, h[3] + g), (x, q, h[3] + g), (x, q, up(q)), (x, p, up(p))], n)
    def slope(p, q, s, t, yc, sg): cs.plate(b, [(x, yc + sg * w * c, zk + w * sn) for x, w in ((p, s), (q, s), (q, t), (p, t))], (0, sg * sn, -c))
    D = cs.DORMER; dx0, dx1 = D["x"]; yf, zs, zl = D["y0"], D["sill"], D["ceil"]
    slope(x0 - LAP, dx0 - g, -0.06, top, y0, 1); slope(dx0 - g, x1 + LAP, v(yd) + 0.005, top, y0, 1); slope(hx0 - LAP, hx1 + LAP, v(0.10) - 0.06, 0, y0, 1)
    xs = [x0 - LAP] + [q for h in sky for q in (h[0] - g, h[1] + g)] + [x1 + LAP]
    for p, q in zip(xs[::2], xs[1::2]): slope(p, q, -0.06, top, y1, -1)
    for h in sky:
        slope(h[0] - g, h[1] + g, -0.06, h[2] - g, y1, -1); slope(h[0] - g, h[1] + g, h[3] + g, top, y1, -1)
        q = [(u, y1 - w * c, zk + w * sn + 0.045) for u, w in ((h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3]))]
        for j, m in enumerate(((0, -1, 0), EAST, (0, 1, 0), X)):
            p, t = Vector(q[j]), Vector(q[(j + 1) % 4]); d = (t - p).normalized() * 0.04; p, t = p - d, t + d; z = Vector((0, 0, SKY_WELL - 0.05))
            cs.plate(b, [tuple(k) for k in (p, t, t + z, p + z)], m, B0, 0.04)
    for x, n in ((hx0, X), (hx1, EAST)): cs.plate(b, [(x, 0.05, C2 + 0.005), (x, y0 - B0, C2 + 0.005), (x, y0 - B0, zk + 0.05), (x, 0.05, cs.slope_z(0.05) + 0.11)], n)
    for x, n in ((dx0, X), (dx1, EAST)): cs.plate(b, [(x, yf - LAP, zs - 0.05), (x, y0 - B0, zs - 0.05), (x, y0 - B0, zk + 0.03), (x, yd + 0.02, zl + 0.05), (x, yf - LAP, zl + 0.05)], n)
    cs.plate(b, [(dx0 - LAP, yf - LAP, zl), (dx1 + LAP, yf - LAP, zl), (dx1 + LAP, yd + 0.02, zl), (dx0 - LAP, yd + 0.02, zl)], (0, 0, -1), 0.020, 0.060)
    wh = D["window"]; f = Seg(r.id, (dx0, yf), (dx1, yf), zs, zl); f.ops = [(wh[0] - dx0, wh[1] - dx0, wh[2], wh[3], {})]; f.blockers(b, 0.05, 0.05)

def loft(ctx, r, house):
    """Room under the roof: gables, knee walls, slopes, skylight wells, dormer."""
    i = "f3_loft"; x0, x1, y0, y1 = RECT[i]; K = cs.SLOPE_K; c = 1 / math.sqrt(1 + K * K); sn = K * c; zk = cs.slope_z(y0); ya, yb = cs.FLAT_Y0, 2 * cs.RIDGE_Y - cs.FLAT_Y0
    hx0, hx1, _, hy1 = cs.F3_HOLE; D = cs.DORMER; dx0, dx1 = D["x"]; yd = (D["ceil"] - cs.SLOPE_Z) / K; b = r.walls
    # knee walls
    ks = [Seg(i, (x0, y0), (hx0, y0), F3, zk, None, F3, lap=(LAP, -B0)), Seg(i, (hx1, y0), (x1, y0), F3, zk, None, F3, lap=(-B0, LAP)), Seg(i, (x1, y1), (x0, y1), F3, zk, None, F3)]
    ks[1].ops.append((dx0 - hx1, dx1 - hx1, D["sill"], zk + 1, {}))
    for s in ks:
        cs.drywall(b, (*s.p0, 0), (*s.t, 0), Z, (*s.n, 0), (0, s.len), (F3, zk), [o[:4] for o in s.ops], WALL); s.colliders(ctx, r.root); s.blockers(r.blockers)
    # gables
    out = [(y0, F3), (y1, F3), (y1, zk), (yb, C3), (ya, C3), (y0, zk)]; win = [o for o in house["openings"] if o["wall"] == "f3_w"]; H = [(o["from"], o["to"], o["sill"], o["head"]) for o in win]
    b.poly((x0, 0, 0), Y, Z, X, out, [[(a, p), (q, p), (q, t), (a, t)] for a, q, p, t in H], WALL); cs.reveals(b, (x0, 0, 0), Y, Z, X, H, cs.WALL_SKIN_EXT, WALL)
    b.poly((x1, 0, 0), Y, Z, (-1, 0, 0), out, [], WALL)
    west = Seg(i, (x0, y1), (x0, y0), F3, C3, house, F3); east = Seg(i, (x1, y0), (x1, y1), F3, C3, None, F3); west.colliders(ctx, r.root); east.colliders(ctx, r.root)
    # slopes. v runs up the slope from the knee wall
    v = lambda y: (y - y0) / c; top = v(ya); ds, dn = (0, c, sn), (0, -c, sn); ns, nn = (0, sn, -c), (0, -sn, -c)
    cs.drywall(b, (0, y0, zk), X, ds, ns, (x0, x1), (0, top), [(dx0, dx1, -1, v(yd))], CEIL); cs.drywall(b, (0, y0, zk), X, ds, ns, (hx0, hx1), (v(0.10), 0), [], CEIL)
    sky = [(q["x"][0], q["x"][1], v(2 * cs.RIDGE_Y - q["yRange"][1]), v(2 * cs.RIDGE_Y - q["yRange"][0])) for q in house["roofOpenings"] if q["type"] == "skylight"]
    cs.drywall(b, (0, y1, zk), X, dn, nn, (x0, x1), (0, top), sky, CEIL)
    for u0, u1, v0, v1 in sky:                            # plumb wells up to the skylight's own lining
        q = [(u, y1 - w * c, zk + w * sn) for u, w in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        for j, m in enumerate(((0, -1, 0), (-1, 0, 0), (0, 1, 0), X)):
            p, t = q[j], q[(j + 1) % 4]; b.quad([p, t, (t[0], t[1], t[2] + SKY_WELL), (p[0], p[1], p[2] + SKY_WELL)], m, CEIL)
    ceiling(r, [(x0, x1, ya, yb)], C3, CANS[i]); loft_blockers(r, H, sky, yd)
    a = math.degrees(math.atan(K))
    def slope_box(p, q, g, t, yc, sg):
        """Collider 0.12 thick on the outside of a slope, x from p to q, g to t up the slope."""
        m = (g + t) / 2; h = (t - g) / 2; cy, cz = yc + sg * (m * c - 0.06 * sn), zk + m * sn + 0.06 * c
        cs.col(ctx, r.root, (p, cy - h, cz - 0.06), (q, cy + h, cz + 0.06), i, (sg * a, 0, 0))
    for sg, yc in ((1, y0), (-1, y1)):
        holes = [] if sg > 0 else sky
        parts = [(x0, dx0, 0, top), (dx1, x1, 0, top), (dx0, dx1, v(yd), top)] if sg > 0 else [(x0, sky[0][0], 0, top), (sky[0][1], sky[1][0], 0, top), (sky[1][1], x1, 0, top)] + [(h[0], h[1], h[3], top) for h in holes] + [(h[0], h[1], 0, h[2]) for h in holes]
        for p, q, g, t in parts:
            slope_box(p, q, g, t, yc, sg)
    slope_box(hx0, hx1, v(0.10), 0, y0, 1)
    # cheeks of the stairwell between the F2 ceiling and the roof
    tri = [((C2 - cs.SLOPE_Z) / K, C2), (y0, C2), (y0, zk)]
    b.poly((hx0, 0, 0), Y, Z, X, tri, [], WALL); b.poly((hx1, 0, 0), Y, Z, (-1, 0, 0), tri, [], WALL)
    for q in (hx0 - 0.06, hx1): r.col((q, 0.10, C2), (q + 0.06, y0, zk))
    # dormer: cheeks, lid, front wall around the window, sill board
    yf, zs, zl = D["y0"], D["sill"], D["ceil"]; ch = [(yf, zs), (y0, zs), (y0, zk), (yd, zl), (yf, zl)]
    b.poly((dx0, 0, 0), Y, Z, X, ch, [], WALL); b.poly((dx1, 0, 0), Y, Z, (-1, 0, 0), ch, [], WALL)
    cs.drywall(b, (0, 0, zl), X, Y, (0, 0, -1), (dx0, dx1), (yf, yd), [], CEIL)
    wh = D["window"]; cs.drywall(b, (0, yf, 0), X, Z, Y, (dx0, dx1), (zs, zl), [wh], WALL); cs.reveals(b, (0, yf, 0), X, Z, Y, [wh], 0.050, WALL)
    q = 0.0065; r.trim.box((dx0 - q, yf - q, zs - 0.024), (dx1 + q, y0 + 0.028, zs), TRIM, 0.006, "x", skip="+x-y");      # its eased edges lie in the walls: until 27 Dec they stood open, a black line 6 mm wide between board and wall
    r.trim.box((dx0 - 0.01, y0, zs - 0.105), (dx1, y0 + 0.016, zs - 0.024), TRIM, 0.002, "x", skip="-y")
    r.col((dx0, yf, zs - 0.10), (dx1, y0 + 0.028, zs)); r.col((dx0 - 0.06, yf, zs), (dx0, yd, zl)); r.col((dx1, yf, zs), (dx1 + 0.06, yd, zl)); r.col((dx0, yf, zl), (dx1, yd, zl + 0.08))
    # mouldings and devices
    add_mouldings(r, [west, ks[0]]); add_mouldings(r, [ks[1], east, ks[2]]); r.segs = [west, *ks, east]
    smoke(r, (7.90, 5.90, C3)); cs.register(r.trim, (3.05, y0, F3 + 0.30), (0.36, 0.16), N, TRIM); cs.register(r.trim, (5.40, y1, F3 + 0.30), (0.36, 0.16), S, TRIM); cs.register(r.trim, (10.60, y1, F3 + 0.30), (0.36, 0.16), S, TRIM)

SKY_WELL = 0.215       # height of the drywall in the skylight wells (roof deck 0.234 above the ceiling, lining of the unit from 0.21)

def garage(ctx, r, house):
    """Inside of the garage: taped drywall, slab with control joints, steps up to the house door."""
    i = "garage"; x0, x1, y0, y1 = 16.10, 22.90, 1.30, 8.30; z0, z1 = -0.40, 2.75; m = "drywall_garage"
    segs = [Seg(i, a, b, z0, z1, house, None, None, m) for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))]
    add_walls(r, segs); cs.drywall(r.ceiling, (0, 0, z1), X, Y, (0, 0, -1), (x0, x1), (y0, y1), [], m); r.col((x0, y0, z1), (x1, y1, z1 + 0.1))
    cs.block_rect(r.blockers, (x0, x1, y0, y1), z1, 1); cs.block_rect(r.blockers, (x0, x1, y0, y1), z0 - 0.025, -1)
    C = "ext_slab"; j = 0.006; xs = [x0, 18.30, 20.65, x1]; ys = [y0, 4.80, y1]
    r.floor.quad([(x0, y0, z0 - 0.02), (x1, y0, z0 - 0.02), (x1, y1, z0 - 0.02), (x0, y1, z0 - 0.02)], Z, C)
    for a, b in zip(xs, xs[1:]):
        for p, q in zip(ys, ys[1:]):
            cs.slab(r.floor, [(a + j / 2 * (a > x0), p + j / 2 * (p > y0)), (b - j / 2 * (b < x1), p + j / 2 * (p > y0)), (b - j / 2 * (b < x1), q - j / 2 * (q < y1)), (a + j / 2 * (a > x0), q - j / 2 * (q < y1))], [p > y0, b < x1, q < y1, a > x0], z0, 0.004, 0.02, (0, 0), lambda c: c, C)
    r.floor.quad([(17.0, 1.10, z0), (22.2, 1.10, z0), (22.2, y0, z0), (17.0, y0, z0)], Z, C); r.col((x0, 1.10, z0 - 0.2), (x1, y1, z0))
    for a, b, p, q, t in ((x0, 16.96, 3.10, 4.40, -0.02), (16.96, 17.26, 3.10, 4.40, -0.21)):              # landing and one step of painted lumber
        n = round((b - a) / 0.14); w = (b - a) / n
        for k in range(n): r.trim.box((a + k * w + 0.002, p - 0.02, t - 0.036), (a + (k + 1) * w - 0.002, q + 0.02, t), "butcher_block", 0.004, "y", 60 + k + int(b * 10), skip="")
        r.trim.box((b - 0.045, p, z0), (b - 0.012, q, t - 0.036), "butcher_block", 0.002, "y", 71); r.trim.box((a, p, z0), (b - 0.045, p + 0.036, t - 0.036), "butcher_block", 0.002, "x", 72); r.trim.box((a, q - 0.036, z0), (b - 0.045, q, t - 0.036), "butcher_block", 0.002, "x", 73)
        r.col((a, p, z0), (b, q, t))
    for x in (18.2, 20.9):                                # two 4 foot LED wrap lights
        r.fixtures.box((x - 0.07, 4.18, z1 - 0.028), (x + 0.07, 5.42, z1), WHITE, 0.004, "y", skip="+z"); r.lens.sweep([(x, 4.20, z1 - 0.026), (x, 5.40, z1 - 0.026)], [(0.060 * math.cos(RAD(a)), -0.040 * math.sin(RAD(a))) for a in range(0, 181, 15)], LENS, skip=(12,))
        r.light(f"wrap_{x}", (x, 4.80, z1 - 0.072), 40, size=(0.11, 1.18), kelvin=4000)
    sw(r, x0, 4.379, E, F1, "garage_main"); segs[0].skip.append((0.0, 1.0))
    for s in segs: s.base = z0
    auto_outlets(r, segs, z0 + 0.70)

# ------------------------------------------------------------------ everything
SWITCHES = [   # room, x, y, normal, groups: beside the latch side of each door, 1.20 m high. The three baths have ceiling and mirror lamps on ONE double plate, no second plate in the layouts
    ("f1_study", 4.54, 3.80, W, "f1_study_main"),
    ("f1_kitchen", 4.528, 4.86, N, "f1_kitchen_main", "f1_kitchen_accent"),
    ("f1_dining", 8.44, 4.86, N, "f1_kitchen_main", "f1_dining_main", "f1_living_main"), ("f1_dining", 9.378, 11.70, S, "f1_dining_main", "f1_dining_accent"),
    ("f1_living", 11.33, 4.86, N, "f1_living_main", "f1_mudhall_main"),
    ("f1_mudhall", 11.33, 4.74, S, "f1_mudhall_main"), ("f1_mudhall", 15.90, 3.08, W, "f1_mudhall_main", "garage_main"), ("f1_mudhall", 13.68, 2.66, N, "f1_mudhall_main"),
    ("f1_powder", 11.143, 2.54, S, "f1_powder_main", "f1_powder_accent"), ("f1_laundry", 12.38, 2.54, S, "f1_laundry_main"),
    ("f2_primary", 4.53, 6.46, N, "f2_primary_main"), ("f2_primary_bath", 3.103, 6.34, S, "f2_primary_bath_main", "f2_primary_bath_accent"), ("f2_closet", 3.18, 3.14, S, "f2_closet_main"),
    ("f2_hallbath", 7.643, 6.46, N, "f2_hallbath_main", "f2_hallbath_accent"), ("f2_kid", 10.02, 6.46, N, "f2_kid_main"), ("f2_guest", 13.82, 6.46, N, "f2_guest_main"), ("f2_office", 11.82, 4.74, S, "f2_office_main"),
]
REGISTERS = [  # floor registers of F1 and ceiling registers of F2, near the windows. room, x, y, turned by 90 degrees
    ("f1_study", 2.30, 0.36, 0), ("f1_study", 0.36, 2.40, 1), ("f1_dining", 5.98, 11.42, 0), ("f1_living", 11.90, 11.42, 0), ("f1_living", 14.00, 11.42, 0), ("f1_living", 15.62, 10.60, 1),
    ("f1_mudhall", 14.60, 2.92, 0), ("f1_powder", 10.50, 0.36, 0), ("f1_laundry", 13.80, 0.40, 0),
    ("f2_primary", 2.80, 11.28, 0), ("f2_primary", 0.52, 9.10, 1), ("f2_primary_bath", 0.50, 3.75, 1), ("f2_closet", 2.30, 0.50, 0), ("f2_hallbath", 7.00, 11.28, 0), ("f2_kid", 10.30, 11.28, 0), ("f2_guest", 14.10, 11.28, 0), ("f2_office", 11.20, 0.52, 0), ("f2_office", 14.20, 0.52, 0),
]
DETECTORS = [("f1_living", 9.95, 5.20, C1), ("f1_mudhall", 13.70, 3.70, C1), ("f2_primary", 2.85, 6.95, C2), ("f2_kid", 9.40, 7.10, C2), ("f2_guest", 13.20, 6.95, C2), ("f2_office", 10.80, 4.30, C2)]

GARAGE_INSIDE = True   # the inside of the garage is built here

def build(ctx, house):
    ids = [q["id"] for q in house["rooms"] if q["id"] in RECT] + (["garage"] if GARAGE_INSIDE else []); R = {i: Room(ctx, i) for i in ids}
    special = {"f1_foyer": foyer, "f2_hall": hall, "f3_loft": loft, "garage": garage}
    for i, r in R.items():
        if i in special: special[i](ctx, r, house); continue
        f, c = (F1, C1) if i.startswith("f1") else (F2, C2); g = rect_segs(i, house, f, c, f, c if i in CROWN else None, WALL_OF.get(i, WALL))
        add_walls(r, list(g.values())); add_mouldings(r, list(g.values())); x0, x1, y0, y1 = RECT[i]
        ceiling(r, [(x0, x1, y0, y1)], c, CANS.get(i, ()))
        if i in FLUSH: flush(r, *FLUSH[i], c)
    beam(R["f1_dining"], 5.80, 4.86, 11.70); beam(R["f1_dining"], 9.60, 4.86, 11.70)
    for q in PILASTERS: pilaster(R["f1_dining"], *q)
    floors(ctx, R)
    for i, r in R.items():
        if i not in NO_OUTLET and i not in ("f1_foyer", "garage"): auto_outlets(r, r.segs, F1 if i.startswith("f1") else F2 if i.startswith("f2") else F3)
    for i, x, y, n, *g in SWITCHES: sw(R[i], x, y, n, F1 if i.startswith("f1") else F2, *g)
    x, y, n = next(q[1:4] for q in SWITCHES if q[0] == "f2_hallbath"); life.on_switch(R["f2_hallbath"].devices, cs._by_hand((x, y, F2 + 1.20), n), ("dymo_b", "dymo_a"))      # two rockers that look the same: Jess got the label maker out
    thermostat(R["f1_dining"], (9.02, 4.86, 1.50), N)
    for i, x, y, turned in REGISTERS:
        if i.startswith("f1"): cs.register(R[i].floor, (x, y, F1), (0.305, 0.14), "+z", BLACK, rot=RAD(90) * turned)
        else: cs.register(R[i].fixtures, (x, y, C2), (0.36, 0.16), "-z", TRIM, rot=RAD(90) * turned)
    for i, x, y, z in DETECTORS: smoke(R[i], (x, y, z))
    for r in R.values(): r.finish()
    return [r.root for r in R.values()]
