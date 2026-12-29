"""Mechanical keyboard without number block, 36 x 14 cm, 87 keys. Every key is a press joint of its own (3.5 mm travel, hs.code = KeyboardEvent.code), so it can be typed on with the mouse, with the real keyboard and with things that fall on it.
Origin: under the middle, the person types from -Y. Table of the keys: office_keys.json; the caps carry the letters from the sheet "keys" of the atlas (origin of the picture = upper left key).
cable = points of the lead (from the back edge) in the frame of the keyboard, None = none. crumbs: number of crumbs between the keys."""
import json
import numpy as np
import hl
from office_common import Kit, cell, math, np_mesh, paint, random
META = {"id": "keyboard_mech", "size": [0.3617, 0.1360, 0.0345], "room": "f2_office"}
U = 0.01905; K = json.load(open(f"{hl.ROOT}/blender/assets/office/office_keys.json", encoding="utf-8")); GW, GH = K["size"][0] * U, K["size"][1] * U
W, D, TILT, Z0 = GW + 0.0140, GH + 0.0140, 5.0, 0.0070          # 7 mm rim; the case lies 5 degrees steep, Z0 lifts its lower front edge 1 mm off the table: half depth 66.5 mm * sin 5 = 5.8 mm
PLATE, SKIRT, RIM = 0.0095, 0.0138, 0.0150                      # inside the case: plate, lower edge of the caps (3.5 mm travel leaves 0.8 mm), rim
ROW = {0: (0.0098, -7), 1.25: (0.0098, -7), 2.25: (0.0086, -3), 3.25: (0.0080, 3), 4.25: (0.0082, 8), 5.25: (0.0082, 8)}      # height of the cap and slope of its top per row (sculptured caps)
SIDE = {"l": "k_light", "g": "k_grey", "o": "k_accent"}

def cap(ctx, name, w, h, slope, side, rect):
    """Cap around the origin, its skirt at z = 0. rect: x0, y0, x1, y1 of this key on the sheet, 0..1, y down."""
    seg = 3; b = U - 0.00095; wb = w * U - 0.00095; it, id_ = 0.0058, 0.0044                                   # the top is 5.8 mm narrower and 4.4 mm shorter than the skirt, and sits 0.8 mm further back
    def ring(wd, dp, r, z, dy, dish=0.0):
        P = [(x, y + dy) for x, y in hl.rounded_rect(wd, dp, r, seg - 1)]; return [(x, y, z + math.tan(math.radians(slope)) * (y - dy) * (z / h) ** 2 - dish) for x, y in P]
    R = [ring(wb, b, 0.0011, 0.0, 0), ring(wb - 0.0006, b - 0.0006, 0.0013, h * 0.25, 0.0001), ring(wb - it + 0.0010, b - id_ + 0.0010, 0.0024, h - 0.0007, 0.0008), ring(wb - it, b - id_, 0.0022, h, 0.0008), ring((wb - it) * 0.55, (b - id_) * 0.55, 0.0014, h, 0.0008, 0.00055)]
    n = len(R[0]); V = [p for r in R for p in r]; F = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(4) for i in range(n)] + [[4 * n + i for i in range(n)]]
    o = np_mesh(name, V, F, np.zeros((sum(len(f) for f in F), 2)), None, None, 42); paint(ctx, o, side)
    top = 3 * n * 4; idx = [i for f in F for i in f]; x0, y0, x1, y1 = rect; e = 0.0016 / GW; e2 = 0.0012 / GH; hw, hd = (wb - it) / 2, (b - id_) / 2; uv = o.data.uv_layers["UVMap"].data        # the printed field reaches 1.6 mm beyond the top on each side: that is how the sheet is drawn
    for l in range(top, len(idx)):
        x, y, _ = V[idx[l]]; s, t = (x + hw) / (2 * hw), (y - 0.0008 + hd) / (2 * hd); u, v = cell("keys", (x0 + e) + s * (x1 - x0 - 2 * e), 1 - ((y1 - e2) + t * (y0 - y1 + 2 * e2))); uv[l].uv = (float(u), float(v))
    return o

def build(ctx, seed=0, cable=None, crumbs=9):
    root = ctx.root("keyboard"); k = Kit(ctx, seed); r = random.Random(seed + 3); body = hl.empty("body", (0, 0, Z0), root, (TILT, 0, 0)); hd = D / 2
    k.ext(hl.rounded_rect(W, D, 0.006, 4), PLATE, (0, 0, 0), "case_dark", "xy", 0.0022); hole = hl.rounded_rect(GW + 0.0016, GH + 0.0016, 0.002, 2)[::-1]; k.ext(hl.rounded_rect(W, D, 0.006, 4), RIM - PLATE + 0.0004, (0, 0, PLATE - 0.0004), "case_dark", "xy", 0.0016, holes=(hole,))
    gx = lambda u: -GW / 2 + u * U; gy = lambda v: GH / 2 - v * U
    # the case closes the gaps between the groups of keys
    for u0, u1, v0, v1 in ((0, 15, 1.03, 1.22), (15.03, 15.22, 0, 6.25), (15.24, 18.25, 1.03, 1.22), (15.24, 18.25, 3.28, 4.22), (15.24, 16.22, 4.22, 5.22), (17.28, 18.25, 4.22, 5.22)): k.box((gx(u0) - (0.0008 if u0 == 0 else 0), gy(v1) - (0.0008 if v1 == 6.25 else 0), PLATE - 0.0004), (gx(u1) + (0.0008 if u1 == 18.25 else 0), gy(v0) + (0.0008 if v0 == 0 else 0), RIM), "case_dark", 0.0008, 1)
    for i in range(3): k.box((gx(15.75 + i) - 0.0016, gy(3.62) - 0.0005, RIM - 0.0001), (gx(15.75 + i) + 0.0016, gy(3.62) + 0.0005, RIM + 0.0002), "p_soft" if i else "dsk_led", 0, 1)
    k.box((-0.0055, hd - 0.0008, 0.0030), (0.0055, hd + 0.0004, 0.0072), "p_soft", 0.0004, 1)
    for i in range(crumbs):                                  # Mark eats at his desk
        u, v = r.uniform(0.6, 14.5), r.choice((1.12, 2.25, 3.25, 4.25)) ; z = RIM if v == 1.12 else PLATE; s = r.uniform(0.0005, 0.0011); k.ball(s, (gx(u), gy(v), z + s * 0.6), "crumb", 6, (1.3, 0.9, 0.7))
    k.done("case", body)
    for s in (-1, 1):                                        # rubber feet in front, the folded out feet at the back (they stand on the table, so they are not part of the tilted case)
        k.box((s * 0.145 - 0.016, -hd + 0.006, 0), (s * 0.145 + 0.016, -hd + 0.012, 0.0030), "rubber_black", 0.0008, 1); k.box((s * 0.145 - 0.012, hd - 0.020, 0), (s * 0.145 + 0.012, hd - 0.015, 0.0125), "p_black", 0.0010, 1)
    if cable: k.tube(hl.catmull([(0, hd + 0.0005, Z0 + 0.0112)] + [tuple(p) for p in cable], 6), 0.0021, "p_black", 8); k.box((-0.0052, hd * 0.9962 - 0.0002, Z0 + 0.0084), (0.0052, hd * 0.9962 + 0.0180, Z0 + 0.0148), "p_black", 0.0018)
    k.done("feet", root); keys = 0
    for v, row in K["rows"]:
        u = 0.0; h, slope = ROW[v]
        for q in row:
            if not isinstance(q, list): u += q; continue
            label, w, code, tone = q; rect = (u / K["size"][0], v / K["size"][1], (u + w) / K["size"][0], (v + 1) / K["size"][1]); o = cap(ctx, "key_" + code, w, h, slope, SIDE[tone], rect); keys += 1
            o.parent = body; o.location = (gx(u + w / 2), gy(v + 0.5), SKIRT); name = (label if label else "space") + " key"
            ctx.hs(o, {"joint": "press", "axis": "-z", "depth": 0.0035, "feel": "generic", "part": "key", "code": code, "name": name}); ctx.col(o, (w * U - 0.004, U - 0.004, h), (0, 0.0004, h / 2)); u += w
    ctx.col(body, (W, D, PLATE), (0, 0, PLATE / 2)); ctx.col(root, (0.32, D - 0.02, 0.0060), (0, 0, 0.0030))
    for s in (-1, 1): ctx.col(body, (0.0060, D, 0.0055), (s * (W / 2 - 0.0030), 0, RIM - 0.00275)); ctx.col(body, (W, 0.0060, 0.0055), (0, s * (hd - 0.0030), RIM - 0.00275))
    assert keys == 87; return ctx.hs(root, {"prop": True, "mass": 0.86, "mat": "plastic", "collider": "compound", "name": "keyboard", "behavior": "keyboard"})
