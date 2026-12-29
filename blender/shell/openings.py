"""House shell, Lane A: every window, door, cased opening and the garage door of spec/house.json.

    from shell import openings
    root = openings.build(ctx, house)              # an Empty with one child Empty per opening
    openings.build(ctx, house, only={"door_kid"})  # some of them

House facts other shell modules rely on:
  * `from`, `to`, `sill`, `head` are the FINISHED opening: the jamb face lies 2 mm inside of it, the casing covers 5 to 94 mm outside
    of it (3 1/2 inch, same numbers as common_shell.CASING). Exterior trim covers up to 55 mm outside and stands 35 mm off the wall face.
  * Windows and sliders have their stool or threshold inside the opening; the window stool sticks 45 mm into the room.
  * Ids: the opening's id belongs to its group (sys.find("door_kid")); parts are "<opening>_leaf", "_handle", "_deadbolt", "_u1_lower" and so on.
  * `obj["room"]` is on every mesh and collider: the room on that side, "ext_house" for the outside.

Local frame of an opening: origin = middle of the opening on the wall's centre line at sill height, X along the wall, Z up,
-Y = outside (or the side the door is pushed from), +Y = inside (or the side the leaf swings to).

Moving parts follow CONTRACT section 3. A hinged leaf is MODELLED at its resting angle, joint value 0 = this pose, `min` = closed,
`max` = wide open. So joint.open01 == 0 always means closed.
"""
import json, math
from mathutils import Matrix, Vector
import hl
try:
    from shell import hardware as hw, leftover_life as life
except ImportError:                      # imported as a top level module with blender/shell on the path
    import hardware as hw, leftover_life as life

MB, MIRROR_X, move, place_mesh, prof, rect2, shared = hw.MB, hw.MIRROR_X, hw.move, hw.place_mesh, hw.prof, hw.rect2, hw.shared

RAD = math.radians
TRIM, DOOR, CLAD, GLASS, SEAL, BLACK, BRASS = "paint_trim_white", "paint_door_white", "op_clad_black", "glass_thin", "op_seal", "op_hw_black", "op_brass"
OUT = "ext_house"

JI = 0.002                     # jamb face, inside the opening edge
CI, CW, CT = 0.005, 0.089, 0.018   # casing: starts this far outside the opening edge, width, thickness
HW_, HT, HO = 0.100, 0.022, 0.012  # head casing: height, thickness, overhang
GAP = 0.003                    # between a leaf and its jamb
# Marks that ride with a leaf (small/traces.on_leaf): cell, metres from the hinge edge, metres over the lower edge, side (-1 the face one pushes, 1 the other), roll, size.
# Only on the flat wood of a two panel leaf: stiles up to 0.114 from the edges, rails 0 to 0.236 and 0.800 to 0.944 (0 to 0.210 at the garage door).
LEAF_MARKS = {
    "door_kid": [("st_dino", 0.262, 0.874, -1, 8, 1.0), ("star_gold", 0.331, 0.853, -1, -21, 1.0), ("st_rest", 0.055, 1.022, -1, -33, 0.9), ("tape_b", 0.050, 1.463, 1, 12, 1.0), ("shoe_b", 0.430, 0.131, 1, -6, 1.0)],
    "door_guest": [("st_ball", 0.343, 0.881, -1, -14, 1.0), ("tape_a", 0.047, 1.508, -1, 5, 1.0), ("tape_c", 0.061, 1.284, -1, -9, 1.0)],
    "door_laundry": [("shoe_c", 0.372, 0.118, -1, 4, 1.0)], "door_powder": [("shoe_a", 0.285, 0.096, -1, -7, 0.9)],
    "door_garage_int": [("claw_rail", 0.420, 0.104, 1, 2, 1.0)],                       # Biscuit wants to come along
}
UNDER = 0.012                  # interior door over the floor

# ------------------------------------------------------------------ how the house stands when you walk in
REST = {"door_powder": 80, "door_laundry": 86, "door_primary": 80, "door_pbath": 80, "door_closet": 0, "door_hallbath": 80, "door_kid": 93, "door_guest": 81,
        "door_study": (94, 89), "door_office": (87, 93), "door_garage_int": 0, "door_garage_n": 0, "door_front": 0}
OPEN_MAX = {"door_primary": 84, "door_front": 102,      # default 108; the primary door stands next to a wall
            "door_kid": 94, "door_guest": 94, "door_hallbath": 94, "door_pbath": 94, "door_office": 94, "door_office_2": 94, "door_laundry": 95.5, "door_study": 101, "door_study_2": 95.2, "door_garage_n": 96}          # there they meet their stop on the floor (small/wall_things); until 27 Dec they went on through it. The side door of the garage has its stop on the frame: at 101 degrees it met the snow shovel, further on the watering can
FRENCH_SWING = {"door_study": "west", "door_office": "south"}
PRIVACY = {"door_powder", "door_pbath", "door_hallbath", "door_primary"}
SADDLE = {"door_powder", "door_laundry", "door_pbath", "door_hallbath"}       # marble saddle between wood and tile
MUNTINS = {"win_study_w"}                               # 2 over 1 besides the whole south front
NAMES = {"door_front": "front door", "door_patio": "patio door", "door_powder": "powder room door", "door_laundry": "laundry door", "door_garage_int": "garage door", "door_garage_n": "side door",
         "door_primary": "bedroom door", "door_pbath": "bathroom door", "door_closet": "closet door", "door_hallbath": "bathroom door", "door_kid": "bedroom door", "door_guest": "guest room door",
         "door_study": "study door", "door_office": "office door"}
DIRS = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}


# ------------------------------------------------------------------ where an opening is
def room_at(house, level, x, y):
    for r in house["rooms"]:
        if r["level"] == level and r["x"][0] < x < r["x"][1] and r["y"][0] < y < r["y"][1]: return r["id"]
    if level == "f2" and 4.6 < x < 9.4 and 0 < y < 4.8: return "f1_foyer"      # void and stairwell
    if level == "f1" and 16 < x < 23 and 1.2 < y < 8.4: return "garage"
    return None


class Op:
    """One opening: size, pose, neighbours."""

    def __init__(self, spec, house):
        w = next(q for q in house["walls"] if q["id"] == spec["wall"]); self.spec, self.house, self.wall = spec, house, w
        self.id, self.type, self.level = spec["id"], spec["type"], w["level"]
        self.ax = 0 if w["a"][1] == w["b"][1] else 1; self.line = w["a"][1 - self.ax]; self.mid = (spec["from"] + spec["to"]) / 2
        self.W, self.H, self.z0, self.T = spec["to"] - spec["from"], spec["head"] - spec["sill"], spec["sill"], house["thickness"][w["kind"]]
        e = (0, 1) if self.ax == 0 else (1, 0)          # from the low side of the wall to the high side
        lo, hi = self._room(e, -1), self._room(e, 1)
        if "swing" in spec or self.id in FRENCH_SWING: d = DIRS[spec.get("swing") or FRENCH_SWING[self.id]]
        elif lo is None or hi is not None: d = e
        else: d = (-e[0], -e[1])
        self.d = d; up = d == e; self.back, self.front = (hi, lo) if up else (lo, hi); self.exterior = self.front is None
        self.back = self.back or OUT; self.front = self.front or OUT
        self.rot = {(0, 1): 0, (0, -1): 180, (1, 0): -90, (-1, 0): 90}[d]; self.sgn = d[1] if self.ax == 0 else -d[0]
        self.lim = {f: self._limits(f) for f in (-1, 1)}

    def _room(self, e, s):
        p = [0, 0]; p[self.ax] = self.mid; p[1 - self.ax] = self.line; return room_at(self.house, self.level, p[0] + s * e[0] * 0.3, p[1] + s * e[1] * 0.3)

    def lx(self, c): return (c - self.mid) * self.sgn

    def _limits(self, face):
        """Free wall beside the opening on one face: (at -X, at +X), metres from the opening edge to a wall that ends there."""
        out = []
        side = face * (self.d[1 - self.ax])             # +1: the high side of the wall line
        for s in (-1, 1):
            e = s * self.sgn; c = self.spec["to"] if e > 0 else self.spec["from"]; free = 9.0
            for q in self.house["walls"]:
                if q["level"] != self.level or (q["a"][1] == q["b"][1]) == (self.ax == 0): continue
                k = q["a"][self.ax]; a, b = sorted((q["a"][1 - self.ax], q["b"][1 - self.ax])); g = (k - c) * e
                if g > 0 and a - 0.01 <= self.line + side * 0.15 <= b + 0.01: free = min(free, g - self.house["thickness"][q["kind"]] / 2)
            out.append(free)
        return tuple(out)

    def root(self, parent):
        p = [0, 0]; p[self.ax] = self.mid; p[1 - self.ax] = self.line; o = hl.empty(self.id + "_op", (p[0], p[1], self.z0), parent, (0, 0, self.rot)); o["opening"] = self.id
        if self.type != "garage_door": o["room"] = self.back
        return o


def col(ctx, parent, lo, hi, room):
    o = ctx.col(parent, [abs(hi[i] - lo[i]) for i in range(3)], [(hi[i] + lo[i]) / 2 for i in range(3)]); o["room"] = room; return o


# ------------------------------------------------------------------ trim
def casing(mb, op, face, bottom=0.0, H=None):
    """Flat 3 1/2 inch casing with a thicker head casing that overhangs a little. Ripped narrower where a wall is in the way."""
    H = op.H if H is None else H; y0, y1, yh = face * (op.T / 2 - 0.0005), face * (op.T / 2 + CT), face * (op.T / 2 + HT); W = op.W / 2; ends = []
    for s, free in zip((-1, 1), op.lim[face]):
        w = min(CI + CW, free - 0.0005); ends.append(s * (W + min(CI + CW + HO, free - 0.0005)))
        if w > CI + 0.008: mb.box((s * (W + CI), y0, bottom), (s * (W + w), y1, H + CI), TRIM, 0.0020, "z", skip=("-z",))
    mb.box((ends[0], y0, H + CI), (ends[1], yh, H + CI + HW_), TRIM, 0.0022, "x")


def lining(mb, op, z0=0.0, T=None, mat=TRIM):
    """Jamb boards through the whole wall, 1 mm proud of the plaster so the casing has something to sit on."""
    t = (T or op.T) / 2 + 0.001; W, H = op.W / 2, op.H
    for s in (-1, 1): mb.box((s * (W - JI), -t, z0), (s * (W + 0.014), t, H - JI), mat, 0.0010, "z", skip=("-z",))
    mb.box((-W - 0.014, -t, H - JI), (W + 0.014, t, H + 0.014), mat, 0.0010, "x")


def jamb_part(mb, op, y0, y1, mat=TRIM):
    """The piece of the lining between two depths. A door that rests shut between two rooms has two of them: what lies on the far side of the leaf takes the light map of the other room (in the map of its own room it was black)."""
    W, H = op.W / 2, op.H
    for s in (-1, 1): mb.box((s * (W - JI), y0, 0), (s * (W + 0.014), y1, H - JI), mat, 0.0010, "z", skip=("-z",))
    mb.box((-W - 0.014, y0, H - JI), (W + 0.014, y1, H + 0.014), mat, 0.0010, "x")


def stool(mb, op, y_in, top=0.045, t=0.024):
    """Window stool with a rounded nose and horns, and the apron below."""
    face = op.T / 2; W = op.W / 2; nose = face + 0.045; r = 0.0085

    def outline(y): return [(y, top - t, 0), (nose, top - t, r), (nose, top, r), (y, top, 0)]
    mb.prism([(y_in, top - t, 0), (face - 0.0005, top - t, 0), (face - 0.0005, top, 0), (y_in, top, 0)], "x", -W + JI, W - JI, TRIM, caps=False)
    L, R = (min(CI + CW + 0.022, f - 0.001) for f in op.lim[1]); mb.prism(outline(face - 0.0005), "x", -W - L, W + R, TRIM, 3, caps=True, cb=0.0018)
    L, R = (min(CI + CW, f - 0.0005) for f in op.lim[1])
    mb.box((-W - L, face - 0.0005, top - t - 0.076), (W + R, face + 0.0165, top - t), TRIM, 0.0018, "x")


EXT_TRIM = [(0, 0, -0.094, 0, CLAD), (0, 0, -0.1300, 0.0025, CLAD), (0, 0.034, -0.1300, 0.0015, CLAD), (0, 0.038, -0.1240, 0.0008, CLAD), (0, 0.055 + 0.013, -0.1240, 0.0015, CLAD), (0, 0.055 + 0.013, -0.094, 0, CLAD)]


def ext_trim(mb, op, sill=True, z0=0.0):
    """Black aluminium brick mould around an opening in an exterior wall, a drip cap on top, and for windows a sloped sill nose."""
    W, H = op.W / 2, op.H; mb.ring((-W - 0.055, z0, W + 0.055, H + 0.055), 0, prof(EXT_TRIM, closed=False, hint=(0, -1)), "lrt")
    mb.prism([(-0.094, H + 0.0555, 0), (-0.141, H + 0.0515, 0.0008), (-0.141, H + 0.0465, 0.0004), (-0.1385, H + 0.0465, 0.0004), (-0.1385, H + 0.0535, 0.0004), (-0.094, H + 0.0575, 0)], "x", -W - 0.060, W + 0.060, CLAD)
    if sill:
        mb.prism([(-0.040, 0.0240, 0), (-0.150, 0.0040, 0.0030), (-0.150, -0.0300, 0.0025), (-0.139, -0.0300, 0.0010), (-0.139, -0.0240, 0.0010), (-0.094, -0.0240, 0)], "x", -W - 0.068, W + 0.068, CLAD, 2, cb=0.0015)


def wall_frame_cols(ctx, op, parent, room, depth=(-0.112, 0.10), bottom=True, w=0.030):
    y0, y1 = depth; W = op.W / 2
    for s in (-1, 1): col(ctx, parent, (s * (W - w), y0, 0), (s * W, y1, op.H), room)
    col(ctx, parent, (-W, y0, op.H - w), (W, y1, op.H), room)
    if bottom: col(ctx, parent, (-W, y0 - 0.03, 0), (W, op.T / 2 + 0.045, 0.045), room)


# ------------------------------------------------------------------ sashes and leaves
def igu(mb, x0, z0, x1, z1, y=0.0):
    """Insulated glass: two 3 mm panes with 12 mm between them."""
    mb.pane(x0, z0, x1, z1, y - 0.0090, y - 0.0060, GLASS); mb.pane(x0, z0, x1, z1, y + 0.0060, y + 0.0090, GLASS)


def bars(mb, x0, z0, x1, z1, cols, rows, yf, yb, yg, mf, mbk, w=0.022, spacer=True):
    """Simulated divided lights: bars on both glass faces and a spacer bar inside the unit. yg = (outer glass face, inner glass face)."""
    xs = [x0 + (x1 - x0) * i / cols for i in range(1, cols)]; zs = [z0 + (z1 - z0) * i / rows for i in range(1, rows)]
    for ya, yb_, m in ((yf, yg[0], mf), (yb, yg[1], mbk)):
        for x in xs: mb.box((x - w / 2, ya, z0 - 0.001), (x + w / 2, yb_, z1 + 0.001), m, 0.0032, "z")
        e = [x0 - 0.001] + [v for x in xs for v in (x - w / 2, x + w / 2)] + [x1 + 0.001]
        for z in zs:
            for a, b in zip(e[0::2], e[1::2]): mb.box((a, ya, z - w / 2), (b, yb_, z + w / 2), m, 0.0032, "x")
    if spacer:
        for x in xs: mb.box((x - 0.006, yg[0] + 0.0035, z0), (x + 0.006, yg[1] - 0.0035, z1), "op_spacer", 0)
        for z in zs: mb.box((x0, yg[0] + 0.0036, z - 0.006), (x1, yg[1] - 0.0036, z + 0.006), "op_spacer", 0)


def sash(mb, rect, w, y=0.0, T=0.035, cols=1, rows=1, front=CLAD, back=TRIM, edge=None):
    """Sash around an insulated unit. rect (x0, z0, x1, z1), member widths w = (l, r, b, t), black clad outside, painted wood inside."""
    h = T / 2; edge = edge or back
    pts = [(0, 0, y - h, 0.0014, front), (1, -0.0085, y - h, 0.0010, front), (1, 0, y - h + 0.0050, 0.0006, front), (1, 0.0004, y - 0.0090, 0, SEAL), (1, 0.0014, y - 0.0060, 0, "op_spacer"), (1, 0.0014, y + 0.0060, 0, SEAL),
           (1, 0.0004, y + 0.0090, 0, back), (1, 0, y + h - 0.0070, 0.0008, back), (1, -0.0045, y + h - 0.0042, 0.0012, back), (1, -0.0100, y + h - 0.0030, 0.0008, back), (1, -0.0106, y + h, 0.0008, back), (0, 0, y + h, 0.0020, edge)]
    mb.ring(rect, w, prof(pts), key=None); x0, z0, x1, z1 = rect[0] + w[0], rect[1] + w[2], rect[2] - w[1], rect[3] - w[3]
    igu(mb, x0 - 0.004, z0 - 0.004, x1 + 0.004, z1 + 0.004, y)
    if cols * rows > 1: bars(mb, x0, z0, x1, z1, cols, rows, y - h + 0.0015, y + h - 0.0030, (y - 0.0090, y + 0.0090), front, back)


def slab(mb, w, h, yf, yb, holes, mf, mbk=None, board=None, edge=None, r=0.0016, x0=0.0, z0=0.0, single=0.005, dents=()):
    """Door leaf as one closed skin. holes: (x0, z0, x1, z1, kind, depth); kind 'panel' = recessed on both faces, 'front' = only on the front,
    'glass' = through. A seventh number is the depth on the back when that differs. dents: (x, z, radius, depth) on the front, one per panel at most (leftover_life.dented). board(x, z) -> (grain axis, key) for stile, rail and panel grain. y: front face yf < back face yb."""
    mbk = mbk or mf; edge = edge or mbk; e = 0.004; X0, Z0, X1, Z1 = x0, z0, x0 + w, z0 + h; board = board or (lambda x, z: ("z", None)); ym = (yf + yb) / 2; one = mb._off()
    xs = sorted({round(v, 6) for v in [X0 + e, X1 - e] + [q for o in holes for q in (o[0], o[2])]}); zs = sorted({round(v, 6) for v in [Z0 + e, Z1 - e] + [q for o in holes for q in (o[1], o[3])]})

    def plane(pts, y, n, mat, c):
        g, key = board(*c); ou, ov = one if key is None else mb._off(f"{key}{n[1]}")
        mb.face([(x, y, z) for x, z in pts], [n] * len(pts), [((x if g == "z" else z) + ou, (z if g == "z" else x) + ov) for x, z in pts], mat)
    for y, n, mat, back in ((yf, (0, -1, 0), mf, False), (yb, (0, 1, 0), mbk, True)):
        mb._new(); cut = [o for o in holes if not (back and o[4] == "front")]
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                if any(o[0] < cx < o[2] and o[1] < cz < o[3] for o in cut): continue
                plane([(xs[i], zs[j]), (xs[i + 1], zs[j]), (xs[i + 1], zs[j + 1]), (xs[i], zs[j + 1])], y, n, mat, (cx, cz))
    mb.ring((X0, Z0, X1, Z1), 0, prof([(0, e, yf, 0, mf), (0, 0, yf, r, edge), (0, 0, yb, r, mbk), (0, e, yb, 0, mbk)], 2, False, (-1, 0)), cx=xs[1:-1], cz=zs[1:-1], key=board(X0, Z0 + h / 2)[1])
    q = 0.0035
    for o in holes:
        a, b, c, d, kind = o[:5]; cx = [x for x in xs if a + 1e-5 < x < c - 1e-5]; cz = [z for z in zs if b + 1e-5 < z < d - 1e-5]
        if kind == "glass":
            g = single / 2 if single else 0.0090; bead = 0.009
            pts = [(0, 0, yf, 0, mf), (0, q, yf, 0.0014, mf), (0, q + 0.0008, ym - g - bead, 0.0004, mf), (0, q + 0.0095, ym - g - 0.0012, 0.0008, mf), (0, q + 0.0095, ym - g, 0, SEAL if single else "op_spacer"),
                   (0, q + 0.0095, ym + g, 0, mbk), (0, q + 0.0095, ym + g + 0.0012, 0.0008, mbk), (0, q + 0.0008, ym + g + bead, 0.0004, mbk), (0, q, yb, 0.0014, mbk), (0, 0, yb, 0, mbk)]
            mb.ring((a, b, c, d), 0, prof(pts, 1, False, (1, 0)), cx=cx, cz=cz, key=board((a + c) / 2, b - 0.01)[1]); k = q + 0.006
            if single: mb.pane(a + k, b + k, c - k, d - k, ym - g, ym + g, GLASS)
            else: igu(mb, a + k, b + k, c - k, d - k, ym)
            continue
        for y, s, mat in ((yf, 1, mf), (yb, -1, mbk)):
            if kind == "front" and s < 0: continue
            dp = o[6] if s < 0 and len(o) > 6 else o[5]; k = q + 0.0012; mb.ring((a, b, c, d), 0, prof([(0, 0, y, 0, mat), (0, q, y, 0.0013, mat), (0, k, y + s * dp, 0, mat)], 2, False, (1, -s)), cx=cx, cz=cz, key=board((a + c) / 2, b - 0.01)[1]); mb._new()
            lo, hi = (a + k, b + k), (c - k, d - k)
            pts = [lo, *[(x, lo[1]) for x in cx], (hi[0], lo[1]), *[(hi[0], z) for z in cz], hi, *[(x, hi[1]) for x in reversed(cx)], (lo[0], hi[1]), *[(lo[0], z) for z in reversed(cz)]]
            hit = next((q_ for q_ in dents if s > 0 and lo[0] < q_[0] - q_[2] and q_[0] + q_[2] < hi[0] and lo[1] < q_[1] - q_[2] and q_[1] + q_[2] < hi[1]), None)
            if hit: k1, k2, k3 = len(cx) + 1, len(cx) + len(cz) + 2, 2 * len(cx) + len(cz) + 3; life.dented(mb, (pts[:k1 + 1], pts[k1:k2 + 1], pts[k2:k3 + 1], [*pts[k3:], lo]), y + dp, hit, mat, one); continue
            plane(pts, y + s * dp, (0, -s, 0), mat, ((a + c) / 2, (b + d) / 2))


def leaf_style(kind, w, h, T):
    """Holes, glass bars and boards of a door leaf, x from 0 to w, z from 0 to h."""
    if kind == "shaker2":
        st, top, bot, lk = 0.114, 0.114, 0.236, (0.800, 0.944)
        return dict(holes=[(st, bot, w - st, lk[0], "panel", 0.0095), (st, lk[1], w - st, h - top, "panel", 0.0095)], mf=DOOR, mbk=DOOR)
    if kind == "french":
        st, top, bot = 0.112, 0.112, 0.236; g = (st, bot, w - st, h - top)
        return dict(holes=[(*g, "glass")], mf=DOOR, mbk=DOOR, lights=(g, 2, 4))
    if kind == "side":                                       # outside door of the garage: glass above, two panels below
        st, top, bot = 0.118, 0.120, 0.210; m = w / 2
        return dict(holes=[(st, 0.98, w - st, h - top, "glass"), (st, bot, m - 0.055, 0.84, "panel", 0.011), (m + 0.055, bot, w - st, 0.84, "panel", 0.011)], mf=CLAD, mbk=DOOR, lights=((st, 0.98, w - st, h - top), 2, 2), single=0)
    if kind == "craftsman":                                  # oak: three lights over a shelf, two tall panels
        st, top, bot, z1, z2 = 0.140, 0.128, 0.205, 1.490, 1.700; m, mu, cs = w / 2, 0.046, 0.116; lw = (w - 2 * st - 2 * mu) / 3; H = []
        for i in range(3): a = st + i * (lw + mu); H.append((a, z2, a + lw, h - top, "glass"))
        H += [(st, bot, m - cs / 2, z1, "panel", 0.0125), (m + cs / 2, bot, w - st, z1, "panel", 0.0125)]

        def board(x, z):
            if x < st: return "z", "oakL"
            if x > w - st: return "z", "oakR"
            if z < bot: return "x", "oakB"
            if z > h - top: return "x", "oakT"
            if z1 <= z <= z2: return "x", "oakM"
            if z > z2: return "z", "oakU%d" % int((x - st) / (lw + mu))
            return ("z", "oakC") if abs(x - m) < cs / 2 else ("z", "oakP%d" % (x > m))
        return dict(holes=H, mf="op_door_oak", mbk="op_door_oak", board=board, single=0, r=0.0022)
    raise ValueError(kind)


def hang_leaf(ctx, parent, frame, o):
    """Hangs one leaf. o: id, kind, w, h, under, T, s (+1: hinges at -X), xj (jamb face on the hinge side), yb (leaf face on the +Y side),
    rest, max, room, name, feel, hz (lever height) or None, metal, lock (deadbolt), key (socket), privacy, stop, mate, hold, dummy."""
    s, w, h, T, z0, r = o["s"], o["w"], o["h"], o["T"], o["under"], hw.HINGE_R; g = o.get("gap", GAP); hh = o.get("hinge", hw.HINGE_H); metal = o.get("metal", BRASS); hmat = o.get("hmat", BLACK)
    pin = (o["xj"] + s * g / 2, o["yb"] + r, 0.0); mir = Matrix.Identity(4) if s > 0 else MIRROR_X
    yb, yf = -r, -r - T; ym = (yb + yf) / 2; x0 = g / 2; mb = MB(o["id"]); st = leaf_style(o["kind"], w, h, T)
    with mb.at(mir):
        with mb.at(move(x0, 0, z0)):
            slab(mb, w, h, yf, yb, st["holes"], st["mf"], st["mbk"], st.get("board"), r=st.get("r", 0.0018), single=st.get("single", 0.005))
            if "lights" in st:
                (a, b, c, d), nx, nz = st["lights"]; k = 0.0045; ga = 0.0025 if st.get("single", 1) else 0.0090
                bars(mb, a + k, b + k, c - k, d - k, nx, nz, yf + 0.0030, yb - 0.0030, (ym - ga, ym + ga), st["mf"], st["mbk"], spacer=not st.get("single", 1))
        for i, z in enumerate((z0 + h - 0.178 - hh / 2, z0 + h * 0.5, z0 + 0.254 + hh / 2)):
            with frame.at(move(*pin) @ mir): hw.hinge(frame, mb, z, g, hmat, hh, stop=o.get("max", 108) if o.get("stop") and i == 0 else 0)
        hz, xe, xh = o.get("hz"), x0 + w, x0 + w - 0.0605
        if hz:
            with mb.at(move(0, ym, 0)):
                hw.rosettes(mb, T, hz, xh, o.get("rose", BLACK), privacy=o.get("privacy", 0))
                if not o.get("dummy"): hw.edge_plate(mb, xe, 0, hz, metal)
                if o.get("lock"): hw.deadbolt_trim(mb, T, o["lock"], xh, metal); hw.edge_plate(mb, xe, 0, o["lock"], metal)
        if o["kind"] == "craftsman":
            with mb.at(move(0, ym, 0)): hw.peephole(mb, x0 + w / 2, z0 + 1.590, T, metal)
            a, b, z = x0 + 0.098, x0 + w - 0.098, z0 + 1.664                # the craftsman shelf on the outside, on four small blocks
            mb.prism([(yf + 0.0010, z, 0), (yf - 0.0290, z, 0.0020), (yf - 0.0370, z + 0.0090, 0.0030), (yf - 0.0370, z + 0.0240, 0.0030), (yf + 0.0010, z + 0.0240, 0)], "x", a, b, "op_door_oak", 2, cb=0.0018, key="oakShelf")
            for i in range(5): c = a + 0.055 + (b - a - 0.110) * i / 4; mb.box((c - 0.017, yf + 0.0010, z - 0.030), (c + 0.017, yf - 0.0200, z), "op_door_oak", 0.0020, "x")
        if o.get("sweep"):
            mb.box((x0 + 0.004, yf + 0.004, z0 + 0.002), (xe - 0.004, yb - 0.004, z0 - 0.0035), "op_threshold", 0.0006, "x")
            for dy in (0.010, 0.020, 0.030): mb.box((x0 + 0.004, yf + dy, z0 - 0.003), (xe - 0.004, yf + dy + 0.0016, o["sweep"] + 0.0004), SEAL, 0, "x")
        if o.get("astragal"):                                               # inactive leaf: a flat strip the active leaf closes against
            mb.box((xe - 0.024, yf - 0.0110, z0 + 0.001), (xe + 0.0155, yf - 0.0001, z0 + h - 0.013), st["mf"], 0.0018, "z")
            for z in (z0 + h - 0.115, z0 + 0.115):                          # flush bolts in the edge
                mb.prism([(q[0], q[1], 0.004) for q in ((ym - 0.0100, z - 0.085), (ym + 0.0100, z - 0.085), (ym + 0.0100, z + 0.085), (ym - 0.0100, z + 0.085))], "x", xe - 0.002, xe + 0.0003, metal, 2); mb.box((xe - 0.001, ym - 0.0030, z - 0.014), (xe + 0.0020, ym + 0.0030, z + 0.014), metal, 0.0008)
            with mb.at(move(xe, 0, 0) @ MIRROR_X): hw.strike(mb, 0, ym, 0, hz, metal, lip=False)
    rest, mx = o.get("rest", 0), o.get("max", 108)
    hs = {"joint": "hinge", "axis": "z" if s > 0 else "-z", "min": -rest, "max": mx - rest, "name": o["name"], "feel": o.get("feel", "door_int"), "behavior": "door_lock", "role": "leaf"}
    for k in ("mate", "hold", "mass"):
        if o.get(k) is not None: hs[k] = o[k]
    leaf = mb.obj(ctx, o["id"] + "_leaf", parent, pin, (0, 0, s * rest), o["room"], hs); room = o["room"]
    for a, b in o.get("solid", [((0, 0), (w, h))]): col(ctx, leaf, (s * (x0 + a[0]), yf, z0 + a[1]), (s * (x0 + b[0]), yb, z0 + b[1]), room)
    marks = [(c, s * (x0 + x), z0 + z, q, a, k) for c, x, z, q, a, k in LEAF_MARKS.get(o["id"], ())]
    if marks: hl.load_asset("small/traces").on_leaf(ctx, leaf, marks, T, ym)
    if hz:
        out = "x" if s > 0 else "-x"; key = f"{int(T * 1000)}_{metal}"
        lv = place_mesh(ctx, shared(ctx, "lever_" + key, lambda: hw.lever(T, metal)), o["id"] + "_handle", leaf, (s * xh, ym, hz), (0, 0, 0 if s > 0 else 180), room)
        if not o.get("dummy"):
            ctx.hs(lv, {"joint": "rotary", "axis": "-y", "min": 0, "max": 40, "name": "door handle", "feel": "lever_handle", "behavior": "door_lock", "role": "lever"})
            place_mesh(ctx, shared(ctx, "latch" + ("" if s > 0 else "_m"), lambda: hw.latch_bolt() if s > 0 else MB("m").add(hw.latch_bolt(), MIRROR_X)), o["id"] + "_latch", leaf, (s * xe, ym, hz), (0, 0, 0), room, {"behavior": "door_lock", "role": "latch", "axis": out, "throw": 0.0112})
        if o.get("privacy"):
            p = o["privacy"]; a, b = T / 2 + 0.0078, 0 if p > 0 else 180
            place_mesh(ctx, shared(ctx, "privacy_" + metal, lambda: hw.turn_button(metal)), o["id"] + "_privacy", leaf, (s * (xh + 0.0195), ym + p * a, hz), (0, 0, b), room, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "privacy lock", "feel": "knob_click", "behavior": "door_lock", "role": "thumb"})
        if o.get("lock"):
            z = o["lock"]; place_mesh(ctx, shared(ctx, "thumb_" + metal, lambda: hw.thumb_turn(metal)), o["id"] + "_deadbolt", leaf, (s * xh, ym + T / 2 + 0.0072, z), (0, 0, 0), room, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "deadbolt", "feel": "knob_click", "behavior": "door_lock", "role": "thumb"})
            place_mesh(ctx, shared(ctx, "deadbolt", hw.dead_bolt), o["id"] + "_bolt", leaf, (s * xe, ym, z), (0, 0, 0), room, {"behavior": "door_lock", "role": "bolt", "axis": out, "throw": 0.0255})
            plug = place_mesh(ctx, shared(ctx, "plug", hw.key_plug), o["id"] + "_cylinder", leaf, (s * xh, ym - T / 2, z), (0, 0, 0), room, {"behavior": "door_lock", "role": "cylinder", "key": o["key"]})
            e = ctx.fx(o["id"] + "_keyway", {"socket": o["key"]}, (0, hw.KEYWAY_Y, 0), plug); e["room"] = room; e["id"] = o["key"]
    return leaf


# ------------------------------------------------------------------ interior doors
def door_stop_boxes(mb, W, H, y0, y1, t=0.011, z0=0.0, mat=TRIM):
    for s in (-1, 1): mb.box((s * W, y0, z0), (s * (W - t), y1, H - t), mat, 0.0020, "z", skip=("-z",))
    mb.box((-W, y0, H - t), (W, y1, H), mat, 0.0020, "x")


def jamb_strikes(mb, x, s, yb, T, hz, metal, lock=None, edge=None):
    """Strike plates on the latch jamb whose face is at x (leaf towards -s*X)."""
    with mb.at(Matrix.Identity(4) if s > 0 else MIRROR_X):
        hw.strike(mb, s * x, yb - T / 2, edge if edge is not None else yb + 0.0015, hz, metal)
        if lock: hw.strike(mb, s * x, yb - T / 2, 0, lock, metal, hole=(0.017, 0.031), h=0.070, lip=False)


def door(ctx, op, parent):
    """Single swinging door between rooms, and the outside door of the garage."""
    sp = op.spec; ext = op.exterior; heavy = ext or op.id == "door_garage_int"; T = 0.044 if heavy else 0.035; hinge = op.lx(sp["from"] if sp["hinge"] == "from" else sp["to"]); s = 1 if hinge < 0 else -1
    W, H = op.W / 2 - JI, op.H - JI; under = 0.024 if heavy else UNDER; w, h = 2 * W - 2 * GAP, H - GAP - under; yb = op.T / 2 - 0.0015; hz = 0.94; lock = 1.085 if heavy else None; metal = BRASS
    fr, out = MB(op.id + "f"), MB(op.id + "o"); y1 = yb - T - 0.0020; far = out if not ext and REST.get(op.id, 85) == 0 else fr; t = op.T / 2 + 0.001      # far: takes what lies in front of the leaf
    if far is fr: lining(fr, op)
    else: jamb_part(out, op, -t, y1 - 0.017); jamb_part(fr, op, y1 - 0.017, t)      # the joint lies behind the stop
    casing(fr, op, 1); door_stop_boxes(far, W, H, y1 - 0.034, y1)
    if op.id in SADDLE: fr.prism([(-op.T / 2, -0.002, 0), (-op.T / 2, 0.0035, 0.001), (-op.T / 2 + 0.012, 0.0080, 0.002), (op.T / 2 - 0.012, 0.0080, 0.002), (op.T / 2, 0.0035, 0.001), (op.T / 2, -0.002, 0)], "x", -W, W, "marble_white", 2, caps=False)
    if heavy:                                            # weather strip in the stop, aluminium saddle with a rubber bulb
        for q in (-1, 1): fr.box((q * (W - 0.0015), y1 - 0.004, 0.016), (q * (W - 0.0105), y1 + 0.0014, H - 0.011), SEAL, 0.0010, "z")
        fr.box((-W, y1 - 0.004, H - 0.0105), (W, y1 + 0.0014, H - 0.0015), SEAL, 0.0010, "x"); a = op.T / 2
        front, back, m = [(-a - (0.030 if ext else 0.012), -0.004 if not ext else -0.012, 0), (-a - (0.030 if ext else 0.012), 0.0045, 0.0015), (yb - T - 0.012, 0.0165, 0.003)], [(yb + 0.004, 0.0170, 0.003), (a + 0.008, 0.0040, 0.0015), (a + 0.008, -0.002, 0)], yb - T / 2
        if far is fr: fr.prism(front + back, "x", -W, W, "op_threshold", 2, caps=False)
        else: out.prism(front + [(m, 0.01675, 0), (m, -0.003, 0)], "x", -W, W, "op_threshold", 2, caps=False); fr.prism([(m, -0.003, 0), (m, 0.01675, 0)] + back, "x", -W, W, "op_threshold", 2, caps=False)
    jamb_strikes(fr, s * W, s, yb, T, hz, metal, lock)
    priv = 1 if op.id in PRIVACY else 0                  # the leaf swings into the private room, so its button is on the +Y face
    hang_leaf(ctx, parent, fr, dict(id=op.id, kind="side" if ext else "shaker2", w=w, h=h, under=under, T=T, s=s, xj=-s * W, yb=yb, rest=REST.get(op.id, 85), max=OPEN_MAX.get(op.id, 108), room=op.back, name=NAMES.get(op.id, "door"),
                                    feel="door_front" if heavy else "door_int", hz=hz, metal=metal, lock=lock, key="key_" + op.id, privacy=priv, stop=not heavy, sweep=0.0168 if heavy else None))
    fr.obj(ctx, op.id + "_frame", parent, room=op.back)
    if ext: ext_trim(out, op, sill=False)
    else: casing(out, op, -1)
    out.obj(ctx, op.id + "_casing", parent, room=op.front)
    for q in (-1, 1): col(ctx, parent, (q * W, y1 - 0.034, 0), (q * (W - 0.011), y1, H), op.back)


def door_french(ctx, op, parent):
    """Pair of glazed doors: the right-hand active leaf has the latch, the other one is held by a ball catch and carries the astragal."""
    T, W, H = 0.035, op.W / 2 - JI, op.H - JI; w, h = (2 * W - 3 * GAP) / 2, H - GAP - UNDER; yb = op.T / 2 - 0.0015; hz = 0.94; y1 = yb - T - 0.0020
    fr = MB(op.id + "f"); lining(fr, op); casing(fr, op, 1); door_stop_boxes(fr, W, H, y1 - 0.034, y1)
    for x in (-0.12, 0.12): fr.cyl(0.0105, 0.0006, BRASS, (x, yb - T / 2, H), "-z", 20); fr.lathe([(0.0055, 0.0004), (0.0040, 0.0040), (0, 0.0054)], "op_stainless", (x, yb - T / 2, H), "-z", 14)
    a, b = REST.get(op.id, (90, 90))
    for s, nm, rest in ((-1, op.id, a), (1, op.id + "_2", b)):       # active: hinges at +X
        hang_leaf(ctx, parent, fr, dict(id=nm, kind="french", w=w, h=h, under=UNDER, T=T, s=s, xj=-s * W, yb=yb, rest=rest, max=OPEN_MAX.get(nm, 108), room=op.back, name=NAMES.get(op.id, "door"), hz=hz, dummy=s > 0, astragal=s > 0,
                                        mate=(op.id if s > 0 else op.id + "_2") + "_leaf", hold=14 if s > 0 else None, stop=True))
    fr.obj(ctx, op.id + "_frame", parent, room=op.back); out = MB(op.id + "o"); casing(out, op, -1); out.obj(ctx, op.id + "_casing", parent, room=op.front)


def cased(ctx, op, parent):
    a = MB(op.id + "a"); lining(a, op); casing(a, op, 1); a.obj(ctx, op.id + "_frame", parent, room=op.back); b = MB(op.id + "b"); casing(b, op, -1); b.obj(ctx, op.id + "_casing", parent, room=op.front)


# ------------------------------------------------------------------ front entrance
def threshold(mb, op, W, y_leaf, top=0.018):
    """Bronze saddle with an oak riser, runs through under door and sidelights."""
    mb.prism([(-0.140, -0.018, 0), (-0.140, 0.0040, 0.0025), (-0.030, 0.0130, 0.002), (y_leaf[0] - 0.004, 0.0150, 0.001), (y_leaf[0] - 0.002, top, 0.001), (y_leaf[0] + 0.030, top, 0.001), (y_leaf[0] + 0.032, 0.0130, 0.001), (y_leaf[0] + 0.034, -0.004, 0)], "x", -W, W, "op_threshold", 2, caps=False)
    for i in range(6): mb.box((-W, -0.118 + i * 0.013, 0.0045 + i * 0.00106), (W, -0.1125 + i * 0.013, 0.0072 + i * 0.00106), "op_threshold", 0.0008, "x")
    mb.prism([(y_leaf[0] + 0.0335, -0.004, 0), (y_leaf[0] + 0.0335, 0.0165, 0.002), (op.T / 2 - 0.012, 0.0165, 0.004), (op.T / 2 + 0.012, 0.0030, 0.002), (op.T / 2 + 0.012, -0.004, 0)], "x", -W, W, "oak_stair", 2, caps=False)


def door_front(ctx, op, parent):
    sp = op.spec; W, H = op.W / 2, op.H; d0, d1 = sorted((op.lx(sp["door"][0]), op.lx(sp["door"][1]))); DH = sp["doorHead"] - sp["sill"]; P, J, TB = 0.062, 0.036, 0.062; T = 0.044; yb = op.T / 2 - 0.0015; yf = yb - T; ys = yf - 0.0025
    fr, ex = MB(op.id + "f"), MB(op.id + "x"); casing(fr, op, 1); ext_trim(ex, op, sill=False, z0=-0.018); ye, yi = -0.112, op.T / 2 + 0.001

    def member(x0, x1, z0, z1, grain):                    # frame member: clad outside, white from the door face inwards
        ex.box((x0, ye, z0), (x1, ys, z1), CLAD, 0.0014, grain); fr.box((x0, ys, z0), (x1, yi, z1), TRIM, 0.0012, grain)
    for s in (-1, 1): member(s * W, s * (W - J), 0, H, "z")
    member(-W + J, W - J, H - J, H, "x"); member(-W + J, W - J, DH, DH + TB, "x")
    for x, s in ((d0, -1), (d1, 1)): member(x, x + s * P, 0, DH, "z")
    # stops with a bulb seal
    for x, s in ((d0, 1), (d1, -1)): ex.box((x, ys - 0.026, 0.012), (x + s * 0.012, ys - 0.0005, DH - 0.012), CLAD, 0.0012, "z"); ex.box((x + s * 0.0015, ys - 0.004, 0.016), (x + s * 0.0105, yf + 0.0006, DH - 0.012), SEAL, 0.0014, "z")
    ex.box((d0, ys - 0.026, DH - 0.012), (d1, ys - 0.0005, DH), CLAD, 0.0012, "x"); ex.box((d0, ys - 0.004, DH - 0.0105), (d1, yf + 0.0006, DH - 0.0015), SEAL, 0.0014, "x")
    threshold(ex, op, W, (yf, yb))
    # sidelights: a small panel under one tall light; transom of three lights in line with the posts
    y0, y1 = -0.030, 0.015
    for a, b, nm in ((-W + J, d0 - P, "l"), (d1 + P, W - J, "r")):
        w, h = b - a - 0.003, DH - 0.030 - 0.0015; st = 0.046
        _light(fr, a + 0.0015, 0.030, w, h, y0, y1, [(st, 0.640, w - st, h - 0.060, "glass"), (st, 0.120, w - st, 0.560, "panel", 0.0100)])
    a, b, z, h = -W + J + 0.0015, W - J - 0.0015, DH + TB + 0.0015, H - J - DH - TB - 0.003; st = 0.044; w = b - a; ps = [d0 - P / 2 - a, d1 + P / 2 - a]
    e = [st, ps[0] - 0.026, ps[0] + 0.026, ps[1] - 0.026, ps[1] + 0.026, w - st]; _light(fr, a, z, w, h, y0, y1, [(e[i], st, e[i + 1], h - st, "glass") for i in (0, 2, 4)])
    for q in (-1, 1):                                     # inside stops of the fixed lights
        for a, b in ((-W + J, d0 - P), (d1 + P, W - J)): x = a if q < 0 else b; fr.box((x, y1, 0.030), (x - q * 0.010, y1 + 0.014, DH), TRIM, 0.002, "z")
    for a, b in ((-W + J, d0 - P), (d1 + P, W - J)): fr.box((a, y1, DH - 0.010), (b, y1 + 0.014, DH), TRIM, 0.002, "x"); fr.box((a, y1, 0.0160), (b, yi, 0.030), TRIM, 0.002, "x"); ex.box((a, ye, 0.010), (b, y0 + 0.02, 0.030), CLAD, 0.002, "x")
    fr.box((-W + J, y1, DH + TB), (W - J, y1 + 0.014, DH + TB + 0.010), TRIM, 0.002, "x"); fr.box((-W + J, y1, H - J - 0.010), (W - J, y1 + 0.014, H - J), TRIM, 0.002, "x")
    s = 1 if op.sgn > 0 else -1                           # hinges on the west side: the door opens towards the study wall
    under, hz, lock = 0.028, 0.965, 1.105; w = d1 - d0 - 2 * GAP; xj = d0 if s > 0 else d1; jamb_strikes(fr, d1 if s > 0 else d0, s, yb, T, hz, BRASS, lock)
    hang_leaf(ctx, parent, fr, dict(id=op.id, kind="craftsman", w=w, h=DH - GAP - under, under=under, T=T, s=s, xj=xj, yb=yb, rest=REST.get(op.id, 0), max=OPEN_MAX.get(op.id, 110), room=op.back, name=NAMES[op.id], feel="door_front", hz=hz,
                                    metal=BRASS, rose=BRASS, hmat=BRASS, hinge=0.102, lock=lock, key="key_front_door", sweep=0.0178))
    fr.obj(ctx, op.id + "_frame", parent, room=op.back); ex.obj(ctx, op.id + "_ext", parent, room=OUT)
    for a, b in ((-W, d0), (d1, W)): col(ctx, parent, (a, -0.10, 0), (b, 0.10, H), op.back)
    col(ctx, parent, (d0, -0.10, DH), (d1, 0.10, H), op.back)
    # doorbell beside the trim, on the latch side
    x = s * (W + 0.055 + 0.052); bell = MB(op.id + "bell"); hw.doorbell_body(bell); y = -op.T / 2 - 0.002
    o = bell.obj(ctx, "doorbell", parent, (x, y, 1.19), (0, 0, 0), OUT, {"behavior": "doorbell", "role": "body", "chime": [5.8, 2.4, 2.8]})
    place_mesh(ctx, shared(ctx, "doorbell_button", hw.doorbell_button), "doorbell_button", o, (0, -0.0370, -0.0260), (0, 0, 0), OUT, {"joint": "press", "axis": "y", "depth": 0.0016, "name": "doorbell", "feel": "button", "behavior": "doorbell", "role": "button", "group": "doorbell"})
    # dome stop on the floor where the open leaf ends
    dm = MB("dome"); a = RAD(OPEN_MAX.get(op.id, 110) + 1.5); r = w * 0.86; px, py = xj + s * r * math.cos(a), yb + hw.HINGE_R + r * math.sin(a)
    dm.lathe([(0.0225, 0), (0.0225, 0.0040), (0.0195, 0.0120), (0.0110, 0.0190), (0, 0.0205)], BRASS, (px - s * 0.012, py + 0.004, 0), "z", 28); dm.obj(ctx, "door_front_stop", parent, room=op.back)


def _light(mb, x, z, w, h, y0, y1, holes):
    """Fixed glazed frame inside a door frame: black outside, white inside."""
    with mb.at(move(x, 0, z)): slab(mb, w, h, y0, y1, holes, CLAD, TRIM, single=0)


# ------------------------------------------------------------------ windows
MULL = 0.070


def units(op):
    n = op.spec.get("units", 1); u = (op.W - (n - 1) * MULL) / n
    return [(-op.W / 2 + i * (u + MULL), -op.W / 2 + i * (u + MULL) + u) for i in range(n)]


def window_shell(op, fr, ex, y_stop):
    """What all windows share: outside trim, stool, apron, extension jambs, casings and mullions. y_stop: where the unit ends inwards."""
    casing(fr, op, 1, bottom=0.045); ext_trim(ex, op); stool(fr, op, y_stop - 0.014); W, H = op.W / 2, op.H; yi = op.T / 2 + 0.001; U = units(op)
    for s in (-1, 1): fr.box((s * (W - JI), y_stop, 0.045), (s * (W + 0.014), yi, H - JI), TRIM, 0.0010, "z", skip=("-z",))
    fr.box((-W - 0.014, y_stop, H - JI), (W + 0.014, yi, H + 0.014), TRIM, 0.0010, "x")
    for (_, a), (b, _) in zip(U, U[1:]):
        fr.box((a - JI, y_stop, 0.045), (b + JI, yi, H - JI), TRIM, 0.0010, "z", skip=("-z",)); c = (a + b) / 2
        fr.box((c - 0.032, yi - 0.0005, 0.045), (c + 0.032, op.T / 2 + CT, H + CI), TRIM, 0.0020, "z", skip=("-z",))
        ex.box((a - 0.013, -0.094, 0.010), (b + 0.013, -0.1240, H + 0.002), CLAD, 0.0015, "z")


FRAME_EXT = [(0, 0, -0.112, 0, CLAD), (1, 0, -0.112, 0.0015, CLAD), (1, 0, -0.0675, 0.0010, CLAD), (0, 0, -0.0675, 0, CLAD)]


def double_hung(ctx, op, parent):
    """Clad-wood double-hung: two sashes on balances in their own tracks, cam locks, lifts, tilt latches, half screen outside."""
    fr, ex, sc = MB(op.id + "f"), MB(op.id + "x"), MB(op.id + "s"); ys = 0.035; window_shell(op, fr, ex, ys); H = op.H; two = op.wall["b"][1] == 0 == op.wall["a"][1] or op.id in MUNTINS; W3 = (0.0335,) * 2 + (0.040, 0.0335)
    for i, (x0, x1) in enumerate(units(op)):
        rect = (x0, 0.0, x1, H); u = f"{op.id}_u{i + 1}"
        ex.ring(rect, W3, prof([(0, 0, -0.112, 0, CLAD), (1, 0, -0.112, 0.0015, CLAD), (1, 0, -0.0675, 0.0010, CLAD), (0, 0, -0.0675, 0, CLAD)], closed=False, hint=(0, -1)))
        # jamb liner, parting bead, inside stop; the bottom is the sloped sill
        for s, x in ((1, x0), (-1, x1)):
            fr.box((x, -0.0675, 0.030), (x + s * 0.0200, ys - 0.005, H), "op_jamb_liner", 0.0006, "z"); fr.box((x, -0.0262, 0.030), (x + s * 0.0310, -0.0168, H), "op_jamb_liner", 0.0014, "z"); fr.box((x, 0.0195, 0.045), (x + s * 0.0335, ys, H), TRIM, 0.0022, "z")
            for y in (-0.0560, -0.0350, -0.0090, 0.0110): fr.box((x + s * 0.0195, y - 0.0016, 0.034), (x + s * 0.0212, y + 0.0016, H - 0.02), "op_pile", 0.0004, "z")
        fr.box((x0, -0.0675, H - 0.0200), (x1, ys - 0.005, H), "op_jamb_liner", 0.0006, "x"); fr.box((x0, 0.0195, H - 0.0335), (x1, ys, H), TRIM, 0.0022, "x")
        ex.prism([(-0.0680, 0, 0), (-0.0680, 0.0330, 0.001), (0.0210, 0.0372, 0.001), (0.0210, 0, 0)], "x", x0, x1, CLAD)
        a, b = x0 + 0.0222, x1 - 0.0222; z0, z1 = 0.0385, H - 0.0222; mr = 0.036; hs_ = (z1 - z0 + mr) / 2; T = 0.0335; yl, yu = 0.0010, -0.0455; st = 0.047; room = op.back
        low = MB(u + "l"); up = MB(u + "u"); w = b - a
        sash(low, (0, 0, w, hs_), (st, st, 0.076, mr), 0, T); sash(up, (0, 0, w, hs_), (st, st, mr, 0.050), 0, T, 2 if two else 1, 1)
        low.box((0.003, -T / 2 + 0.004, -0.0032), (w - 0.003, T / 2 - 0.008, 0.001), SEAL, 0.0008, "x"); up.box((0.0105, T / 2 - 0.002, 0.012), (w - 0.0105, yl - T / 2 - yu - 0.0012, 0.024), "op_jamb_liner", 0.0010, "x"); up.box((0.0105, T / 2 + 0.006, 0.0225), (w - 0.0105, yl - T / 2 - yu - 0.0004, 0.0275), "op_pile", 0.0006, "x")
        for s, x in ((-1, 0.003), (1, w - 0.003)): hw.tilt_latch(low, x, 0.0, hs_, s)
        for x in ([w / 2] if w < 0.80 else [w * 0.25, w * 0.75]): hw.sash_lift(low, x, T / 2, 0.040)
        locks = [w / 2] if w < 0.95 else [w * 0.27, w * 0.73]
        for x in locks: hw.sash_lock_base(low, x, 0.0015, hs_); hw.sash_keeper(up, x, T / 2 - 0.0095 + 0.0010, mr)
        travel = hs_ - mr - 0.020; nm = "window"
        lo = low.obj(ctx, u + "_lower", parent, (a, yl, z0), (0, 0, 0), room, {"joint": "slide", "axis": "z", "min": 0, "max": round(travel, 4), "name": nm, "feel": "window_sash", "behavior": "window", "role": "lower", "unit": u})
        hi = up.obj(ctx, u + "_upper", parent, (a, yu, z1 - hs_), (0, 0, 0), room, {"joint": "slide", "axis": "-z", "min": 0, "max": round(travel, 4), "name": nm, "feel": "window_sash", "behavior": "window", "role": "upper", "unit": u})
        col(ctx, lo, (0, -T / 2, 0), (w, T / 2, hs_), room); col(ctx, hi, (0, -T / 2, 0), (w, T / 2, hs_), room)
        for k, x in enumerate(locks):
            place_mesh(ctx, shared(ctx, "sash_lock", hw.sash_lock_lever), f"{u}_lock{k + 1}", lo, (x, 0.0003, hs_ + 0.0098), (0, 0, 0), room, {"joint": "rotary", "axis": "z", "min": 0, "max": 165, "detents": [0, 165], "name": "window lock", "feel": "knob_click", "behavior": "window", "role": "lock", "unit": u})
        # half screen in the outside track
        a, b, z0, z1 = x0 + 0.0345, x1 - 0.0345, 0.0410, H / 2 + 0.022; F = prof([(0, 0, -0.0905, 0.0010, CLAD), (1, 0, -0.0905, 0.0010, CLAD), (1, 0, -0.0820, 0.0008, CLAD), (0, 0, -0.0820, 0.0010, CLAD)])
        ex.ring((a, z0, b, z1), 0.019, F); sc.quad([(a + 0.016, -0.0865, z0 + 0.016), (b - 0.016, -0.0865, z0 + 0.016), (b - 0.016, -0.0865, z1 - 0.016), (a + 0.016, -0.0865, z1 - 0.016)], (0, -1, 0), "op_screen")
        for s, x in ((1, a), (-1, b)): ex.box((x + s * 0.020, -0.0820, z0 + 0.010), (x + s * 0.062, -0.0795, z0 + 0.019), SEAL, 0.0008)
    fr.obj(ctx, op.id + "_frame", parent, room=op.back); ex.obj(ctx, op.id + "_ext", parent, room=OUT); sc.obj(ctx, op.id + "_screen", parent, room=OUT); wall_frame_cols(ctx, op, parent, op.back)


def casement(ctx, op, parent, fixed_only=False):
    """Casement and fixed units: sash flush in a frame that closes from outside. Three units: the outer two open, the middle one is fixed."""
    fr, ex = MB(op.id + "f"), MB(op.id + "x"); ys = 0.022; window_shell(op, fr, ex, ys); H = op.H; U = units(op); n = len(U); south = op.wall["a"][1] == op.wall["b"][1] == 0; T = 0.046; yc = -0.107 + T / 2
    for i, (x0, x1) in enumerate(U):
        opens = not fixed_only and (n != 3 or i != 1); u = f"{op.id}_u{i + 1}"; s = 1 if i < n / 2 else -1       # s = +1: hinges at -X
        ex.ring((x0, 0.0, x1, H), (0.026, 0.026, 0.034, 0.026), prof([(0, 0, -0.112, 0, CLAD), (1, 0, -0.112, 0.0015, CLAD), (1, 0, yc + T / 2 + 0.003, 0, CLAD)], closed=False, hint=(0, -1)))
        fr.ring((x0, 0.0, x1, H), (0.044, 0.044, 0.052, 0.044), prof([(0, 0, yc + T / 2 + 0.0030, 0, TRIM), (1, 0, yc + T / 2 + 0.0030, 0.0008, TRIM), (1, 0, ys, 0.0022, TRIM), (0, 0, ys, 0, TRIM)], closed=False, hint=(1, 0)))
        fr.ring((x0, 0.0, x1, H), (0.044, 0.044, 0.052, 0.044), prof([(1, -0.0125, yc + T / 2 + 0.0032, 0, SEAL), (1, -0.0125, yc + T / 2 + 0.0002, 0.0008, SEAL), (1, -0.0055, yc + T / 2 + 0.0002, 0.0008, SEAL), (1, -0.0055, yc + T / 2 + 0.0032, 0, SEAL)], closed=False, hint=(0, -1)))
        a, b, z0, z1 = x0 + 0.0285, x1 - 0.0285, 0.0370, H - 0.0285; w, h = b - a, z1 - z0; cols, rows = (2, max(1, round(h / 0.50))) if fixed_only and south else (1, 1); W4 = (0.056, 0.056, 0.066, 0.056)
        mb = MB(u + "s")
        if not opens:
            sash(mb, (a, z0, b, z1), W4, yc, T, cols, rows); mb.obj(ctx, u + "_sash", parent, room=op.back); col(ctx, parent, (a, yc - T / 2, z0), (b, yc + T / 2, z1), op.back); continue
        px = a if s > 0 else b; py = yc - T / 2                   # pivot: outside corner of the hinge stile
        sash(mb, (0, 0, w, h) if s > 0 else (-w, 0, 0, h), W4, T / 2, T)
        for z in (0.0, h):                                       # hinge tracks top and bottom, seen when it stands open
            q = 1 if z == 0 else -1; mb.box((s * 0.012, 0.010, z), (s * 0.30, 0.028, z - q * 0.0025), "op_stainless", 0.0004, "x")
        mb.box((s * (w - 0.0005), 0.012, h * 0.42), (s * (w + 0.0015), 0.030, h * 0.58), "op_stainless", 0.0004, "z")
        sh = mb.obj(ctx, u + "_sash", parent, (px, py, z0), (0, 0, 0), op.back, {"joint": "hinge", "axis": "-z" if s > 0 else "z", "min": 0, "max": 86, "name": "window", "feel": "generic", "latch": False, "behavior": "window", "role": "casement", "unit": u})
        col(ctx, sh, (0, 0, 0), (s * w, T, h), op.back)
        cx = (a + b) / 2 - s * w * 0.16; cy, cz = ys + 0.0165, 0.0448; hw.crank_base(fr, cx, cy, cz)
        place_mesh(ctx, shared(ctx, "crank", hw.crank), u + "_crank", parent, (cx, cy - 0.0020, cz + 0.0285), (-hw.CRANK_TILT, 0, 0), op.back, {"joint": "rotary", "axis": "z", "min": 0, "max": 2520, "name": "window crank", "feel": "knob", "behavior": "window", "role": "crank", "unit": u, "turns": 7})
        lx = (x1 - 0.022) if s > 0 else (x0 + 0.022); lz = 0.052 + (H - 0.1) * 0.36; hw.casement_lock_base(fr, lx, ys, lz, s)
        place_mesh(ctx, shared(ctx, "casement_lock", hw.casement_lock_lever), u + "_lock1", parent, (lx, ys + 0.0050, lz + 0.022), (0, 0, 0), op.back, {"joint": "rotary", "axis": "x", "min": 0, "max": 150, "detents": [0, 150], "name": "window lock", "feel": "knob_click", "behavior": "window", "role": "lock", "unit": u})
    fr.obj(ctx, op.id + "_frame", parent, room=op.back); ex.obj(ctx, op.id + "_ext", parent, room=OUT); wall_frame_cols(ctx, op, parent, op.back)


# ------------------------------------------------------------------ sliding patio door
def slider(ctx, op, parent):
    """Three panels, the middle one rolls behind the +X panel. A screen panel waits in the outside track."""
    fr, ex = MB(op.id + "f"), MB(op.id + "x"); casing(fr, op, 1); ext_trim(ex, op, sill=False, z0=-0.02); W, H = op.W / 2, op.H; room = op.back; J = 0.036; yo, yi = -0.112, 0.048; Z = 0.030
    y_fix, y_act, T = -0.0430, 0.0130, 0.045
    P = prof([(0, 0, yo, 0, CLAD), (1, 0, yo, 0.0015, CLAD), (1, 0, -0.0800, 0.0008, CLAD), (1, -0.0160, -0.0800, 0.0006, CLAD), (1, -0.0160, -0.0690, 0.0006, CLAD), (1, 0, -0.0690, 0.0008, CLAD), (1, 0, -0.0170, 0.0008, TRIM), (1, 0, yi, 0.0020, TRIM), (0, 0, yi, 0, TRIM)], closed=False, hint=(1, 0))
    fr.ring((-W, 0, W, H), (J, J, 0, J), P, "lrt")
    for s in (-1, 1): fr.box((s * (W - JI), yi, 0), (s * (W + 0.014), op.T / 2 + 0.001, H - JI), TRIM, 0.0010, "z", skip=("-z",))
    fr.box((-W - 0.014, yi, H - JI), (W + 0.014, op.T / 2 + 0.001, H + 0.014), TRIM, 0.0010, "x")
    # sill: black anodised with two stainless rails and a screen rail, oak nose inside
    ex.prism([(-0.142, -0.020, 0), (-0.142, 0.004, 0.002), (yo, 0.012, 0.002), (-0.0900, 0.0140, 0.001), (-0.0150, 0.0180, 0.001), (yi, 0.0220, 0.0015), (yi, -0.004, 0)], "x", -W, W, CLAD, 2, caps=False)
    ex.box((-W + J, -0.0770, 0.012), (W - J, -0.0720, 0.0250), CLAD, 0.0008, "x")
    for y in (y_fix, y_act): ex.box((-W + J, y - 0.0030, 0.016), (W - J, y + 0.0030, 0.0282), "op_stainless", 0.0012, "x")
    fr.prism([(yi - 0.0005, -0.004, 0), (yi - 0.0005, 0.0200, 0.002), (op.T / 2 - 0.010, 0.0170, 0.004), (op.T / 2 + 0.014, 0.0030, 0.002), (op.T / 2 + 0.014, -0.004, 0)], "x", -W, W, "oak_stair", 2, caps=False)
    st = 0.072; IW = 2 * (W - J); lap = 0.060; pw = (IW + 2 * lap) / 3; zt = H - J - 0.004; h = zt - Z; ww = (st, st, 0.105, 0.080)
    for x, nm in ((-W + J, "a"), (W - J - pw, "c")):
        m = MB(op.id + nm); sash(m, (x, Z, x + pw, zt), ww, y_fix, T); m.obj(ctx, f"{op.id}_fixed_{nm}", parent, room=room); col(ctx, parent, (x, y_fix - T / 2, Z), (x + pw, y_fix + T / 2, zt), room)
        s = 1 if nm == "a" else -1; xe = x + pw if s > 0 else x; fr.box((xe - s * 0.014, y_fix + T / 2 - 0.0002, Z), (xe - s * 0.009, y_act - T / 2 - 0.0008, zt), "op_pile", 0.0006, "z")      # interlock pile
        fr.box((x + 0.001, y_fix + T / 2, zt - 0.010), (x + pw - 0.001, y_act - T / 2 - 0.004, zt + 0.004), TRIM, 0.001, "x")
    m = MB(op.id + "p"); sash(m, (0, 0, pw, h), ww, 0, T); hx = st / 2; hz = 0.99 - Z; hw.pull_handle(m, hx, T / 2, hz, 1, 0.240, BLACK); hw.pull_handle(m, hx, -T / 2, hz, -1, 0.200, BLACK, off=0.030)
    m.box((0.004, -0.012, -0.0060), (pw - 0.004, 0.012, 0.0005), SEAL, 0.0006, "x")
    for x in (0.14, pw - 0.14): m.lathe([(0.004, -0.004), (0.0135, -0.004), (0.0120, 0), (0.0135, 0.004), (0.004, 0.004)], "op_stainless", (x, 0, 0.0117), "y", 18)
    leaf = m.obj(ctx, op.id + "_leaf", parent, (-pw / 2, y_act, Z), (0, 0, 0), room, {"joint": "slide", "axis": "x", "min": 0, "max": round(pw - lap - 0.012, 4), "name": NAMES.get(op.id, "sliding door"), "feel": "door_slider", "behavior": "door_lock", "role": "leaf"})
    col(ctx, leaf, (0, -T / 2, 0), (pw, T / 2, h), room)
    place_mesh(ctx, shared(ctx, "slider_latch", hw.thumb_latch), op.id + "_latch", leaf, (hx, T / 2 + 0.0060, hz), (0, 0, 0), room, {"joint": "rotary", "axis": "y", "min": 0, "max": 62, "detents": [0, 62], "name": "door latch", "feel": "knob_click", "behavior": "door_lock", "role": "thumb"})
    # rolling screen, parked over the +X panel
    m = MB(op.id + "s"); sw, sh_ = pw, zt - 0.026; m.ring((0, 0, sw, sh_), (0.044, 0.044, 0.070, 0.044), prof([(0, 0, -0.0070, 0.0012, CLAD), (1, 0, -0.0070, 0.0010, CLAD), (1, 0, 0.0070, 0.0010, CLAD), (0, 0, 0.0070, 0.0012, CLAD)]))
    m.box((0.040, -0.0070, 0.880), (sw - 0.040, 0.0070, 0.912), CLAD, 0.001, "x")
    for a, b in ((0.066, 0.884), (0.908, sh_ - 0.040)): m.quad([(0.040, 0, a), (sw - 0.040, 0, a), (sw - 0.040, 0, b), (0.040, 0, b)], (0, -1, 0), "op_screen")
    m.prism(rect2(0.010, 0.840, 0.034, 0.950, 0.004), "y", -0.0068, -0.0130, BLACK, 2, cb=0.001); m.prism(rect2(0.010, 0.840, 0.034, 0.950, 0.004), "y", 0.0068, 0.0130, BLACK, 2, cb=0.001)
    d = pw - lap; o = m.obj(ctx, op.id + "_screen", parent, (-pw / 2 + d, -0.0745, 0.0245), (0, 0, 0), OUT, {"joint": "slide", "axis": "x", "min": round(-d, 4), "max": 0, "name": "screen door", "feel": "door_slider", "mass": 6, "friction": 4, "damping": 9, "latch": False})
    col(ctx, o, (0, -0.007, 0), (sw, 0.007, sh_), OUT)
    fr.obj(ctx, op.id + "_frame", parent, room=room); ex.obj(ctx, op.id + "_ext", parent, room=OUT); wall_frame_cols(ctx, op, parent, room, (-0.112, 0.048), bottom=False, w=J)


# ------------------------------------------------------------------ garage door
class Path:
    """Line of the section joints (Y, Z): up the wall, a quarter circle, along the ceiling. p = length from the floor."""

    def __init__(self, y0, L1, R): self.y0, self.L1, self.R = y0, L1, R

    def at(self, p):
        if p <= self.L1: return self.y0, p, 0.0
        a = (p - self.L1) / self.R
        if a < math.pi / 2: return self.y0 + self.R * (1 - math.cos(a)), self.L1 + self.R * math.sin(a), a
        return self.y0 + self.R + (p - self.L1 - self.R * math.pi / 2), self.L1 + self.R, math.pi / 2

    def line(self, end, off=0.0, step=0.05):
        """Polyline (y, z); off = metres towards the inside of the curve."""
        ps = [0, self.L1] + [self.L1 + self.R * math.pi / 2 * i / 14 for i in range(1, 15)] + [end]; out = []
        for p in ps: y, z, a = self.at(p); out.append((y + off * math.cos(a), z - off * math.sin(a)))
        return out


def garage_door(ctx, op, parent):
    """Four insulated steel sections with a row of lights, 2 inch track, torsion springs, belt opener. Sections are driven by behaviors/garage_door.js."""
    W, H = op.W / 2, op.H; N, sh = 4, op.H / 4; room = op.back; face = op.T / 2; T = 0.046; y0 = face + 0.007 + T; g, zn = "op_galv", "gd_zinc"      # zn: the sheet metal on the sections. Dull zinc: as a bright metal it only showed what it mirrored, salmon on the closed door and black under the ceiling
    path = Path(y0 + 0.0065, H, 0.405); rx = 0.0275          # joint pivots; rollers run rx further in
    DW = W + 0.024; tx = DW + 0.040; fr, ex = MB(op.id + "f"), MB(op.id + "x"); ceil = op.house["levels"]["garage"]["ceil"] - op.z0
    # opening: painted jambs, outside trim, stop with vinyl flap
    lining(fr, op); ext_trim(ex, op, sill=False, z0=-0.02)
    for s in (-1, 1): ex.box((s * (W - JI), face - 0.045, 0), (s * (W - 0.018), face - 0.004, H - 0.018), CLAD, 0.002, "z"); ex.box((s * (W - 0.004), face - 0.006, 0.002), (s * (W - 0.030), face + 0.0060, H - 0.018), SEAL, 0.0010, "z")
    ex.box((-W + JI, face - 0.045, H - 0.018), (W - JI, face - 0.004, H - JI), CLAD, 0.002, "x"); ex.box((-W + 0.01, face - 0.006, H - 0.030), (W - 0.01, face + 0.0060, H - 0.004), SEAL, 0.0010, "x")
    # sections
    travel = H - 0.09; zs, yy = H + 0.360, face + 0.088     # torsion shaft: high enough for the sections to pass the curve below it
    ctrl = hl.empty(op.id + "_door", (0, 0, 0), parent); ctrl["id"] = op.id + "_door"; ctrl["room"] = room; arm = 0.74; za = H + 0.505; bracket = (N - 1, 0.036, sh - 0.150)       # opener arm: section, y from the joint line, z in the section
    ctx.hs(ctrl, {"behavior": "garage_door", "role": "door", "name": "garage door", "sections": N, "height": round(sh, 5), "path": {"y0": round(path.y0, 5), "straight": round(path.L1, 5), "radius": path.R}, "travel": round(travel, 4), "speed": 0.19,
                  "box": [round(2 * DW, 4), T, round(sh, 5)], "boxY": round(-0.0065 - T / 2, 5), "arm": {"length": arm, "z": round(za, 4), "at": list(bracket)}, "drum": 0.0535, "cable": round(zs - 0.03, 4)})

    def screw(mb, x, y, z): mb.lathe([(0.0062, 0), (0.0062, 0.0030), (0.0050, 0.0040), (0, 0.0042)], g, (x, y, z), "y", 6, sharp=30)

    def strut(mb, z, a, b, cs):
        """U profile, 40 mm high and 40 mm deep, open to the garage, screwed to every strap it crosses (they stand 1.4 mm proud)."""
        y = yb + 0.0014; mb.prism([(y, z - 0.020, 0), (y + 0.040, z - 0.020, 0.002), (y + 0.040, z - 0.017, 0.001), (y + 0.003, z - 0.017, 0.002), (y + 0.003, z + 0.017, 0.002), (y + 0.040, z + 0.017, 0.001), (y + 0.040, z + 0.020, 0.002), (y, z + 0.020, 0)], "x", a, b, zn)
        for x in cs[0::2]:
            for q in (-0.017, 0.017):
                if a < x + q < b: screw(mb, x + q, y + 0.0030, z + (0.004 if q > 0 else -0.003))
    cols = 8; mrg, st = 0.075, 0.110; cw = (2 * DW - 2 * mrg - (cols - 1) * st) / cols; yb, yf = -0.0065, -0.0065 - T
    for i in range(N):
        mb = MB(f"{op.id}{i}"); top = i == N - 1; H1 = sh - 0.0025; holes = []
        for c in range(cols): a = -DW + mrg + c * (cw + st); holes.append((a + DW, 0.090, a + DW + cw, H1 - (0.100 if top else 0.085), "glass" if top else "panel", 0.0085, 0.0030))      # the back sheet is stamped only 3 mm deep, there is foam behind it
        with mb.at(move(-DW, 0, 0)): slab(mb, 2 * DW, H1, yf, yb, holes, "op_garage_paint", "op_garage_back", edge="op_garage_paint", r=0.0040, single=0, dents=life.dents(i, mrg, cw + st))
        if i: mb.box((-DW + 0.004, yf + 0.010, -0.0045), (DW - 0.004, yb - 0.010, 0.001), SEAL, 0.0010, "x")
        else: mb.prism([(yf + 0.004, 0.001, 0), (yf - 0.002, -0.020, 0.006), (yb + 0.004, -0.020, 0.006), (yb - 0.003, 0.001, 0)], "x", -DW, DW, SEAL, 2); mb.box((-DW, yf + 0.003, -0.0015), (DW, yb - 0.002, 0.003), "aluminium", 0.0006, "x")
        cs = [-DW + mrg + (c + 1) * cw + c * st + st / 2 for c in range(cols - 1)]
        for z in (0.078, H1 - (0.088 if top else 0.075)): mb.prism([(yb - 0.0002, z - 0.0060, 0), (yb + 0.0010, z - 0.0030, 0.0008), (yb + 0.0010, z + 0.0030, 0.0008), (yb - 0.0002, z + 0.0060, 0)], "x", -DW + 0.004, DW - 0.004, "op_garage_back", 2, caps=False)      # rolled beads, 1 mm: they pass under the 1.4 mm straps
        for x in cs[0::2]: mb.box((x - 0.030, yb - 0.0002, 0.012), (x + 0.030, yb + 0.0014, H1 - 0.012), zn, 0.0006, "z")
        for s in (-1, 1): mb.box((s * (DW - 0.001), yb - 0.0002, 0.004), (s * (DW - 0.068), yb + 0.0014, H1 - 0.004), zn, 0.0006, "z")
        for x in cs[0::2]:
            if i: hw.section_hinge(mb, x, yb + 0.0014, 0)
            if not top: hw.hinge_foot(mb, x, yb + 0.0014, sh)
        for s in (-1, 1):
            x = s * (DW - 0.036)
            if i: hw.section_hinge(mb, x, yb + 0.0014, 0, 0.058); hw.roller(mb, s * tx, rx, 0, s); mb.box((x - 0.022, yb + 0.001, -0.006), (x + 0.022, rx + 0.006, 0.010), g, 0.0010)
            if not top: hw.hinge_foot(mb, x, yb + 0.0014, sh, 0.058)
            if not i: mb.box((x - 0.030, yb, 0.004), (x + 0.030, yb + 0.0022, 0.115), g, 0.0008); mb.box((x - 0.024, yb, 0.050), (x + 0.024, rx + 0.006, 0.066), g, 0.0010); hw.roller(mb, s * tx, rx, 0.058, s); mb.cyl(0.0055, 0.020, g, (s * (DW - 0.014), yb + 0.002, 0.030), "y", 12)
            if top: mb.box((x - 0.030, yb, sh - 0.110), (x + 0.030, yb + 0.0022, sh - 0.020), g, 0.0008); mb.box((x - 0.024, yb, sh - 0.063), (x + 0.024, rx + 0.006, sh - 0.047), g, 0.0010); hw.roller(mb, s * tx, rx, sh - 0.055, s)
        if top:
            mb.box((-0.030, yb, bracket[2] - 0.0345), (0.030, yb + 0.0030, sh - 0.040), g, 0.0008)      # ends where the arm still passes when the door is up
            for z in (sh - 0.051, sh - 0.076, sh - 0.101):
                for q in (-0.019, 0.019): screw(mb, q, yb + 0.0030, z)
            for s in (-1, 1): mb.box((s * 0.0105, yb, bracket[2] - 0.018), (s * 0.0135, bracket[1] + 0.012, bracket[2] + 0.018), g, 0.0008)
            mb.cyl(0.0050, 0.034, g, (-0.017, bracket[1], bracket[2]), "x", 12)
            # stiffening strut above the lights (they end 100 mm below the edge). In two halves: when the door is up, the arm of the opener lies 16 mm over the sheet right there
            for a, b in ((-DW + 0.09, -0.050), (0.050, DW - 0.09)): strut(mb, sh - 0.050, a, b, cs)
        elif i != 1: strut(mb, 0.505, -DW + 0.09, DW - 0.09, cs)      # just below the hinges: on the bottom section, which carries the weight, and under the top one
        life.section(mb, i, lambda c: -DW + mrg + c * (cw + st) + cw / 2, yb, DW, mrg)      # labels of the maker, warnings, a child's stickers
        if not top: mb.prism([(yb - 0.0220, sh - 0.0040, 0), (yb - 0.0080, sh - 0.0040, 0), (yb - 0.0080, sh + 0.0130, 0.0050), (yb - 0.0220, sh + 0.0130, 0.0050)], "x", -DW + 0.006, DW - 0.006, "op_garage_paint", 3)      # tongue: inside the section above while closed, shuts the slit where the door bends
        if i == 0:                                       # outside and inside step handles
            for y, q in ((yf, -1), (yb, 1)): mb.tube(hl.fillet_path([(-0.075, y, 0.052), (-0.075, y + q * 0.032, 0.052), (0.075, y + q * 0.032, 0.052), (0.075, y, 0.052)], 0.012, 4), (0.0055, 0.0085), BLACK, 12, 3)
        y, z, _ = path.at(i * sh); mb.obj(ctx, f"{op.id}_s{i}", ctrl, (0, y, z), (0, 0, 0), room, {"behavior": "garage_door", "index": i})
    # tracks: closed C section, brackets to the wall, hangers at the back
    end = H + 0.405 * math.pi / 2 + travel - 0.30 + 0.12; Ltrack = path.at(end)[0]
    for s in (-1, 1):
        pts = [(s * (tx + 0.004), y, z) for y, z in path.line(end, rx)]; pts[0] = (pts[0][0], pts[0][1], 0.012); fr.sweep(pts, [(-s * a, b, r) for a, b, r in hw.track_outline()], g, up=(1, 0, 0))     # open towards the door
        run = [(x, y, z) for (x, _, _), (y, z) in zip(pts, path.line(end - 0.09, rx))]; run[0] = (run[0][0], run[0][1], 0.040)      # where the rollers run (13 mm wide, 4 mm off the middle towards the door) the zinc is worn bright
        for b in (-0.0244, 0.0244): fr.sweep(run, [(-s * a, b + q, 0) for a, q in ((-0.0020, -0.0002), (0.0100, -0.0002), (0.0100, 0.0002), (-0.0020, 0.0002))], "op_track_worn", up=(1, 0, 0))
        ox = s * (tx + 0.030); yv = path.y0 + rx
        for z in (0.35, 1.05, 1.75): fr.box((ox - s * 0.003, face, z - 0.030), (ox, yv + 0.022, z + 0.030), g, 0.0006); fr.box((ox - s * 0.003, face, z - 0.030), (ox + s * 0.050, face + 0.0028, z + 0.030), g, 0.0006); fr.lathe([(0.0075, 0), (0.0075, 0.005), (0, 0.0055)], g, (ox + s * 0.026, face + 0.0028, z), "y", 6, sharp=30)
        fr.box((ox - s * 0.003, face, H - 0.20), (ox, yv + 0.06, H + 0.08), g, 0.0006); fr.box((ox - s * 0.003, face, H - 0.20), (ox + s * 0.055, face + 0.0028, H + 0.08), g, 0.0006); zt = H + 0.405 - rx
        fr.box((ox, path.y0 + 0.25, zt - 0.030), (ox + s * 0.0028, Ltrack + 0.02, zt + 0.004), g, 0.0006, "y"); yk = Ltrack - 0.10     # stiffening angle and the drop to the ceiling
        fr.box((ox + s * 0.003, yk, zt - 0.030), (ox + s * 0.006, yk + 0.034, ceil), g, 0.0005, "z"); fr.box((ox + s * 0.003, yk, ceil - 0.003), (ox + s * 0.060, yk + 0.034, ceil), g, 0.0005, "x"); fr.box((s * (tx - 0.01), Ltrack - 0.004, zt - 0.026), (s * (tx + 0.032), Ltrack + 0.0, zt + 0.026), g, 0.0006)
    # torsion shaft, springs, drums, cables
    for x in (-DW - 0.030, 0.0, DW + 0.030): fr.box((x - 0.020, face, zs - 0.075), (x + 0.020, face + 0.0030, zs + 0.075), g, 0.0008); fr.box((x - 0.0025, face, zs - 0.030), (x + 0.0005, yy + 0.026, zs + 0.030), g, 0.0008); fr.lathe([(0.0128, -0.006), (0.0215, -0.006), (0.0215, 0.006), (0.0128, 0.006)], "op_stainless", (x, yy, zs), "x", 22)
    ro = MB(op.id + "r"); ro.cyl(0.0127, 2 * DW + 0.16, g, (-DW - 0.08, 0, 0), "x", 20)
    for s in (-1, 1):
        ro.lathe([(0.0130, 0), (0.0600, 0.000), (0.0600, 0.0025), (0.0535, 0.0040), (0.0535, 0.0480), (0.0580, 0.0500), (0.0300, 0.0560), (0.0300, 0.0760), (0.0130, 0.0760)], "aluminium", (s * (DW + 0.016), 0, 0), "-x" if s > 0 else "x", 32)
        ro.lathe([(0.0130, 0), (0.0270, 0), (0.0270, 0.030), (0.0225, 0.034), (0.0225, 0.055), (0.0130, 0.055)], "aluminium", (s * 0.855, 0, 0), "-x" if s > 0 else "x", 24)
    ro.obj(ctx, op.id + "_shaft", ctrl, (0, yy, zs), (0, 0, 0), room, {"behavior": "garage_door", "role": "shaft"}); sp = MB(op.id + "sp")
    for s in (-1, 1):
        a, b = sorted((s * 0.030, s * 0.830)); sp.lathe([(0.0200, 0), (0.0262, 0), (0.0262, b - a), (0.0200, b - a)], "op_spring", (a, yy, zs), "x", 28); sp.lathe([(0.0130, 0), (0.0240, 0), (0.0240, 0.026), (0.0130, 0.026)], "aluminium", (s * 0.006, yy, zs), "x" if s > 0 else "-x", 20)
        cb = MB(op.id + "c"); cb.cyl(0.0016, zs - 0.03, g, (0, 0, 0.03 - zs), n=8, b=0); cb.obj(ctx, f"{op.id}_cable{'l' if s < 0 else 'r'}", ctrl, (s * (DW - 0.014 + 0.004), yy - 0.0535 + 0.012, zs), (0, 0, 0), room, {"behavior": "garage_door", "role": "cable"})
    sp.obj(ctx, op.id + "_springs", parent, room=room)
    # opener: header bracket, T rail with belt, trolley with arm and red release, motor unit
    ym = 3.36; zr = za + 0.020
    fr.box((-0.030, face, za - 0.045), (0.030, face + 0.004, za + 0.075), g, 0.0008); fr.box((-0.012, face, za - 0.004), (0.012, face + 0.075, za + 0.040), g, 0.001)
    fr.box((-0.0150, face + 0.050, zr + 0.0270), (0.0150, ym, zr + 0.0300), g, 0.0005, "y"); fr.box((-0.0040, face + 0.050, zr), (0.0040, ym, zr + 0.0280), g, 0.0005, "y")
    for x in (-0.0105, 0.0105): fr.box((x - 0.0015, face + 0.080, zr + 0.006), (x + 0.0015, ym, zr + 0.015), SEAL, 0, "y")
    fr.lathe([(0.004, -0.007), (0.0180, -0.007), (0.0180, 0.007), (0.004, 0.007)], "op_nylon", (0, face + 0.078, zr + 0.0105), "z", 20)
    tr = MB(op.id + "t"); tr.prism(rect2(-0.021, -0.020, 0.021, 0.034, 0.004), "y", -0.055, 0.055, "plastic_black", 2, cb=0.002); tr.box((-0.0085, -0.030, -0.052), (0.0085, 0.030, -0.018), "plastic_black", 0.002); tr.cyl(0.0050, 0.036, g, (-0.018, 0, -0.020), "x", 12)
    tr.tube([(0.004, 0.012, -0.050), (0.006, 0.014, -0.20), (0.004, 0.012, -0.36)], (0.0022, 0.0022), "op_red", 6); tr.cyl(0.0080, 0.076, "op_red", (-0.034, 0.012, -0.366), "x", 14, b=0.003)
    by, bz = path.y0 + bracket[1], (N - 1) * sh + bracket[2]; dz = za - bz; ty = by + math.sqrt(arm * arm - dz * dz); t_ = tr.obj(ctx, op.id + "_trolley", ctrl, (0, ty, za), (0, 0, 0), room, {"behavior": "garage_door", "role": "trolley"})
    am = MB(op.id + "a")
    for x in (-0.0065, 0.0065): am.sweep([(x, 0, 0), (x, 0, -arm * 0.5), (x, 0.0, -arm)], rect2(-0.0013, -0.0140, 0.0013, 0.0140, 0.0006), g)
    for z in (0, -arm): am.cyl(0.0085, 0.022, g, (-0.011, 0, z), "x", 16)
    am.obj(ctx, op.id + "_arm", ctrl, (0, ty, za), (math.degrees(-math.atan2(ty - by, dz)), 0, 0), room, {"behavior": "garage_door", "role": "arm"})
    mo = MB(op.id + "m"); mo.prism([(-0.150, -0.085, 0.030), (0.150, -0.085, 0.030), (0.150, 0.070, 0.012), (-0.150, 0.070, 0.012)], "y", ym - 0.02, ym + 0.36, "plastic_grey", 4, cb=0.010); mo.prism([(-0.105, -0.0900, 0.010), (0.105, -0.0900, 0.010), (0.105, -0.0700, 0.004), (-0.105, -0.0700, 0.004)], "y", ym + 0.03, ym + 0.31, "op_opener_lens", 3, cb=0.004)
    mo.tube([(0.11, ym + 0.355, -0.02), (0.115, ym + 0.372, -0.10), (0.112, ym + 0.371, -0.24)], (0.0012, 0.0012), "plastic_white", 6)
    for i in range(4): mo.box((0.070 + i * 0.014, ym + 0.3595, -0.030), (0.078 + i * 0.014, ym + 0.3625, -0.020), ("op_label", "op_hw_black", "op_hw_black", "op_red")[i], 0.0008)
    for s in (-1, 1): mo.box((s * 0.115 - 0.016, ym + 0.12, 0.068), (s * 0.115 + 0.016, ym + 0.123, ceil - zr), g, 0.0005, "z"); mo.box((s * 0.115 - 0.016, ym + 0.12, ceil - zr - 0.003), (s * 0.115 + 0.016, ym + 0.18, ceil - zr), g, 0.0005)
    body = mo.obj(ctx, op.id + "_motor", parent, (0, 0, zr), room=room, hs={"behavior": "garage_door", "role": "motor", "group": "garage_opener"}); body["group"] = "garage_opener"
    e = ctx.fx(op.id + "_light", {"light": {"group": "garage_opener", "type": "rect", "size": [0.20, 0.27], "watts": 9, "lumens": 900, "kelvin": 4000}}, (0, ym + 0.17, -0.093), body); e["room"] = room
    # daylight through the open door: a panel in the opening, just behind the closed door, baked as a light group of its own. Nobody switches it, behaviors/garage_door.js brings it up as far as the door is open (77 times this lamp)
    day = ctx.fx(op.id + "_day", {"light": {"group": "garage_door_day", "type": "rect", "size": [round(2 * W - 0.10, 3), 2.30], "watts": 10, "lumens": 1000, "kelvin": 8000}}, (0, path.y0 + 0.075, 1.22), parent, (90, 0, 0)); day["room"] = room
    # photo eyes
    for s in (-1, 1): fr.box((s * (tx + 0.034), yv + 0.028, 0.120), (s * (tx + 0.064), yv + 0.074, 0.190), "plastic_black", 0.003); fr.lathe([(0.011, 0), (0.011, 0.003), (0, 0.0035)], "op_lens_black" if s > 0 else "op_led_white", (s * (tx + 0.034), yv + 0.051, 0.160), "-x" if s > 0 else "x", 18); fr.box((s * (tx + 0.030), yv - 0.01, 0.146), (s * (tx + 0.034), yv + 0.070, 0.166), g, 0.0006)
    life.opener(fr, mo, tr, op, face, yv, tx, ceil, za, zr, ym, zs)
    # keypad outside
    b, k = hw.keypad(); x = W + 0.055 + 0.060; o = b.obj(ctx, op.id + "_keypad", parent, (x, -face - 0.002, 1.32), (0, 0, 0), OUT); k.obj(ctx, op.id + "_keypad_key", o, (0, -0.0290, 0), (0, 0, 0), OUT, {"joint": "press", "axis": "y", "depth": 0.0014, "name": "garage door", "feel": "button", "behavior": "garage_door", "role": "button"})
    fr.obj(ctx, op.id + "_frame", parent, room=room); ex.obj(ctx, op.id + "_ext", parent, room=OUT)
    for s in (-1, 1): col(ctx, parent, (s * W, face, 0), (s * (tx + 0.035), yv + 0.03, H), room)
    col(ctx, parent, (-0.16, ym - 0.02, zr - 0.095), (0.16, ym + 0.36, zr + 0.075), room)


def garage_button(ctx, op, parent):
    """Wall control next to the door from the house, on the garage side. op = door_garage_int."""
    b, k = hw.wall_button(); life.note(b); x = op.W / 2 + CI + CW + 0.085; o = b.obj(ctx, "garage_wall_button", parent, (x, -op.T / 2, 0.95), (0, 0, 0), op.front); k.obj(ctx, "garage_wall_button_key", o, (0, -0.0145, 0), (0, 0, 0), op.front, {"joint": "press", "axis": "y", "depth": 0.0022, "name": "garage door", "feel": "button", "behavior": "garage_door", "role": "button"})


# ------------------------------------------------------------------ all of them
MAKE = {"window": double_hung, "window_casement": casement, "window_fixed": lambda c, o, p: casement(c, o, p, True), "door": door, "door_french": door_french, "door_front": door_front, "door_slider": slider, "cased": cased, "garage_door": garage_door}


def make(ctx, spec, house, parent):
    op = Op(spec, house); o = op.root(parent); MAKE[op.type](ctx, op, o)
    if op.id == "door_garage_int": garage_button(ctx, op, o)
    return o


def load_house():
    with open(f"{hl.ROOT}/spec/house.json", encoding="utf-8") as f: return json.load(f)


def build(ctx, house=None, only=None):
    house = house or load_house(); root = ctx.root("openings")
    for spec in house["openings"]:
        if only is None or spec["id"] in only: make(ctx, spec, house, root)
    return root


# ------------------------------------------------------------------ previews (blender/assets/shell/*.py)
def demo(ctx, id, side="out", wall=0.55, rest=None, spec=None):
    """One real opening of the house in a piece of its wall, standing at the origin. side: 'out' | 'in' looks at that face from -Y."""
    house = load_house(); sp = next(o for o in house["openings"] if o["id"] == id); sp = {**sp, **(spec or {})}; op = Op(sp, house); root = ctx.root("demo_" + id)
    if rest is not None: REST[id] = rest
    turn_ = hl.empty("turn", (0, 0, max(0.0, sp["sill"] - next(v["floor"] for k, v in house["levels"].items() if k == op.level))), root, (0, 0, 0 if side == "out" else 180)); hold = hl.empty("hold", (0, 0, 0), turn_)
    o = make(ctx, sp, house, hold); hl.update(); hold.matrix_local = o.matrix_local.inverted(); W, H, t = op.W / 2, op.H, op.T / 2; z0 = -turn_.location.z
    w = MB("w"); m = "paint_wall_white"; top = H + 0.30
    for a, b, c, d in ((-W - wall, z0, -W, top), (W, z0, W + wall, top), (-W, H, W, top), (-W, z0, W, 0)):
        if c > a + 1e-3 and d > b + 1e-3: w.box((a, -t, b), (c, t, d), m, 0)
    w.obj(ctx, "stub_wall", o, room="x"); hl.update()
    return root
