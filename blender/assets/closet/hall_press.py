"""Cupboards for halls without a closet in the wall. kind:
linen: low painted linen press from Carol's old house, 86 x 38 x 118 cm: a deep drawer below, two doors, two shelves. One knob was lost and replaced by a porcelain one.
store: white shaker cupboard of the mud hall, 124 x 34 x 198 cm: two doors, a middle wall, five compartments on the left, a tall one with two shelves above it on the right.
Free standing on the floor, front -Y, origin at the middle of the footprint. Doors: "left door", "right door" (0..112 degrees), drawer: "drawer".
Numbers for the layout (all in the frame of the asset): shelves(kind) -> [(z of the upper side, x0, x1, clear height)], DEEP[kind] = (y front, y back) of what may stand on them, DRAWER = (w, d, h, z of its floor, y middle)."""
import math
import hl
from hall_kit import Kit, assembler
META = {"id": "hall_press", "size": [0.89, 0.40, 1.18], "room": "f2_hall"}
T, DT = 0.018, 0.020                                   # boards 18 mm, doors 20 mm
CASE = {"linen": (0.86, 0.38, 1.18), "store": (1.24, 0.34, 1.98)}
PLINTH = {"linen": 0.070, "store": 0.090}; TOP = {"linen": 0.024, "store": 0.022}
LEVELS = {"linen": [(0.318, -1, 1), (0.598, -1, 1), (0.872, -1, 1)],          # upper side of the shelves, from (0 = the middle wall)
          "store": [(0.108, -1, 0), (0.500, -1, 0), (0.840, -1, 0), (1.170, -1, 0), (1.480, -1, 0), (0.108, 0, 1), (1.300, 0, 1), (1.610, 0, 1)]}
def _y(kind): w, d, h = CASE[kind]; return -d / 2 + DT + 0.0015, d / 2                 # the case between the doors and the wall
DEEP = {k: (_y(k)[0] + 0.012, _y(k)[1] - 0.010) for k in CASE}
FRONT_H = 0.222; DRAWER = (0.790, 0.296, 0.150, 0.093, -0.0155)
def shelves(kind):
    w, d, h = CASE[kind]; out = []
    for z, a, b in LEVELS[kind]:
        x0 = {-1: -w / 2 + T, 0: T / 2}[a]; x1 = {1: w / 2 - T, 0: -T / 2}[b]; up = min([q - T for q, a2, b2 in LEVELS[kind] if q > z + 0.01 and (a2, b2) == (a, b)] + [h - TOP[kind]]); out.append((z, x0, x1, up - z))
    return out

def knob(k, cell, x, z, y=-DT, r=0.0145):
    """Turned knob on a front that looks to -Y, screwed on at (x, y, z)."""
    k.lathe(cell, [(0.0062, -0.0004), (0.0056, 0.006), (0.0068, 0.011), (r * 0.92, 0.0155), (r, 0.0205), (r * 0.86, 0.0255), (r * 0.42, 0.0280), (0, 0.0284)], (x, y, z), axis="y", n=18, dens=0)

def door(k, name, side, w, h, at, paint, knob_at, cell, note=None, rail=0.057):
    """Shaker door in front of the case; the pivot is its outer edge behind (concealed hinge), so it swings clear of the side."""
    d = k.child(name.replace(" ", "_"), at); d.keep(hl.shaker_front(k.ctx, "p", w, h, None, (0, 0, 0), None, DT, rail, 0.008, "left" if side < 0 else "right"), paint); knob(d, cell, knob_at[0], knob_at[1])
    for z in (-h / 2 + 0.11, h / 2 - 0.11): d.cyl("steel_brushed", 0.0175, 0.0030, (-side * 0.0345, 0.0016, z), axis="y", n=16, bev=0.0006, dens=0)          # cup of the hinge
    if note: note(d, w, h)
    d.col((w, DT, h), (-side * w / 2, -DT / 2, 0)); d.col((0.022, 0.026, 0.022), (knob_at[0], -DT - 0.013, knob_at[1]))
    d.joint(joint="hinge", axis="-z" if side < 0 else "z", min=0, max=112, name=name, feel="cabinet_soft"); return d

def _case(k, kind, paint, inside):
    """Sides, top, floor, shelves, plinth, back: everything that stands still, with a collider of its own for each board."""
    w, d, h = CASE[kind]; y0, y1 = _y(kind); dy, ym = y1 - y0, (y0 + y1) / 2; zt = h - TOP[kind]; zp = PLINTH[kind]
    def board(size, at, cell=paint, bev=0.0012, grain="long"): k.box(cell, size, at, bev=bev, segs=2, grain=grain); k.col(size, at)
    for s in (-1, 1): board((T, dy, zt), (s * (w - T) / 2, ym, zt / 2), grain="z")
    board((w + 0.030, d + 0.014, TOP[kind]), (0, -0.007, h - TOP[kind] / 2), bev=0.005)
    k.sweep(paint, [(-w / 2, y1, zt - 0.0002), (-w / 2, y0 - 0.0005, zt - 0.0002), (w / 2, y0 - 0.0005, zt - 0.0002), (w / 2, y1, zt - 0.0002)], [(0.0, 0.0), (0.0, -0.016), (0.003, -0.016), (0.0055, -0.010), (0.0100, -0.006), (0.0115, 0.0)], up=(0, 0, 1))          # small cove below the top; the doors end under it
    k.box(paint, (w - 2 * T + 0.002, 0.016, zp - 0.002), (0, y0 + 0.030, zp / 2), bev=0.0008, segs=1); k.col((w - 2 * T, 0.016, zp), (0, y0 + 0.030, zp / 2))
    k.box(inside, (w - 2 * T + 0.004, 0.006, zt - zp), (0, y1 - 0.0045, (zt + zp) / 2), bev=0, segs=1); k.col((w - 2 * T, 0.006, zt - zp), (0, y1 - 0.0045, (zt + zp) / 2))
    for z, x0, x1, _c in shelves(kind): board((x1 - x0 + 0.002, dy - 0.018, T), ((x0 + x1) / 2, ym + 0.002, z - T / 2), inside, 0.0012)

def linen(k, paint="@decor_paint_mist", inside="@decor_paint_cream", notes=True, **_):
    kind = "linen"; w, d, h = CASE[kind]; y0, y1 = _y(kind); _case(k, kind, paint, inside); zt = h - TOP[kind]
    k.box(inside, (w - 2 * T + 0.002, y1 - y0 - 0.012, T), (0, (y0 + y1) / 2 + 0.003, PLINTH[kind] - 0.004), bev=0.0012); k.col((w - 2 * T, y1 - y0 - 0.012, T), (0, (y0 + y1) / 2 + 0.003, PLINTH[kind] - 0.004))          # floor under the drawer, upper side z 0.075
    if notes:                                          # masking tape on the shelf edges, in her hand; the third has come half off
        e = y0 + 0.0106; sh = shelves(kind)
        for cell, lv, x, tw, r in (("%tape_misc", 0, -0.250, 0.076, 0.6), ("%tape_guest", 1, -0.290, 0.062, -0.8), ("%tape_kids", 1, 0.010, 0.052, 1.0), ("%tape_us", 1, 0.265, 0.040, -0.4), ("%tape_queen", 2, -0.270, 0.080, 0.5), ("%tape_twin", 2, 0.090, 0.068, -3.5)): k.stick(cell, (x, e, sh[lv][0] - T / 2), (0, r, 0), w=tw)
    k.fixed("linen press")
    a = (w - 0.004 - 0.003) / 2; z0, z1 = 0.302, zt - 0.018; hh, zc = z1 - z0, (z0 + z1) / 2; yf = y0 - 0.0010
    def note(q, _w, _h): q.stick("%note_press", (0.193, -0.0016, 0.235), (0, 1.5, 180), w=0.140); q.picture("$paper", 0.030, 0.012, (0.195, -0.0012, 0.292), (0, -4, 180))
    door(k, "left door", -1, a, hh, (-(w / 2 - 0.002), yf, zc), paint, (a - 0.029, 0.060), "brass", note); door(k, "right door", 1, a, hh, (w / 2 - 0.002, yf, zc), paint, (-(a - 0.029), 0.0585), "aged_white")          # her replacement sits a little lower
    dz = 0.078; q = k.child("drawer", (0, yf, dz)); fw, bw, bd, bh = w - 0.004, DRAWER[0] + 0.024, DRAWER[1] + 0.024, 0.160; q.box(paint, (fw, DT, FRONT_H), (0, -DT / 2, FRONT_H / 2), bev=0.003, segs=2, grain="x")
    wood = "@garage_lumber"
    for s in (-1, 1): q.box(wood, (0.012, bd, bh), (s * (bw - 0.012) / 2, bd / 2, 0.004 + bh / 2), bev=0.001, segs=1, grain="y"); q.col((0.012, bd, bh), (s * (bw - 0.012) / 2, bd / 2, 0.004 + bh / 2)); knob(q, "brass", s * 0.235, FRONT_H / 2 + 0.004)
    q.box(wood, (bw - 0.022, 0.012, bh - 0.010), (0, bd - 0.006, 0.004 + bh / 2 - 0.004), bev=0.001, segs=1, grain="x"); q.col((bw, 0.012, bh), (0, bd - 0.006, 0.004 + bh / 2)); q.box(wood, (bw - 0.022, bd - 0.010, 0.006), (0, bd / 2, 0.012), bev=0, segs=1, grain="x"); q.col((bw, bd, 0.010), (0, bd / 2, 0.010)); q.col((fw, DT, FRONT_H), (0, -DT / 2, FRONT_H / 2))
    q.joint(joint="slide", axis="-y", min=0, max=0.24, name="linen drawer", feel="drawer_old")

def store(k, paint="@cabinet_white", inside="@cabinet_white", notes=True, **_):
    kind = "store"; w, d, h = CASE[kind]; y0, y1 = _y(kind); _case(k, kind, paint, inside); zt = h - TOP[kind]; zp = PLINTH[kind]; dy = y1 - y0
    k.box(inside, (T, dy - 0.014, zt - zp - 0.004), (0, (y0 + y1) / 2 + 0.001, (zt + zp) / 2), bev=0.0012, grain="z"); k.col((T, dy - 0.014, zt - zp), (0, (y0 + y1) / 2 + 0.001, (zt + zp) / 2))
    if notes:
        e = y0 + 0.0106; sh = shelves(kind)
        for cell, lv, x, tw, r in (("%tape_paper", 1, -0.420, 0.068, 0.5), ("%tape_ball", 2, -0.300, 0.060, -1.1), ("%tape_picnic", 3, -0.470, 0.060, 0.9)): k.stick(cell, (x, e, sh[lv][0] - T / 2), (0, r, 0), w=tw)
    k.fixed("hall cupboard")
    a = (w - 0.004 - 0.003) / 2; z0, z1 = zp + 0.004, zt - 0.018; hh, zc = z1 - z0, (z0 + z1) / 2; yf = y0 - 0.0010
    def note(q, _w, _h): q.stick("%note_power", (0.290, -0.0016, 0.330), (0, -1.2, 180), w=0.130); q.picture("$paper", 0.030, 0.012, (0.252, -0.0012, 0.374), (0, 38, 180)); q.picture("$paper", 0.030, 0.012, (0.330, -0.0012, 0.376), (0, -44, 180))          # Mark's list for the night without power, taped inside at eye level
    door(k, "left door", -1, a, hh, (-(w / 2 - 0.002), yf, zc), paint, (a - 0.030, 0.045), "steel_brushed", note if notes else None); door(k, "right door", 1, a, hh, (w / 2 - 0.002, yf, zc), paint, (-(a - 0.030), 0.045), "steel_brushed")

build = assembler({"linen": linen, "store": store})
TRY = [{"kind": "linen"}, {"kind": "store"}]
