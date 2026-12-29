"""Dart board in a wall cabinet: sisal board 451 mm with wires and a ring of wire numbers, walnut cabinet 0.61 x 0.70 m, two panelled doors that open flat against the wall, chalk boards on their inner sides, a rail with holes for three darts on each.
Hangs on a wall at +Y (back at y = 0); origin: floor level, the bull is 1.73 m high (BULL). Joints "left door", "right door". Behaviour dart_board; the part "board" catches the darts."""
import math
import hl
from loft_common import *
META = {"id": "dart_board", "size": [0.615, 0.115, 0.700], "room": "f3_loft"}
BULL, W, H, D, T = 1.730, 0.610, 0.700, 0.0750, 0.018; FACE = 0.0500; ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
DIGIT = {"0": [[(0.5, 1), (0.12, 0.8), (0.0, 0.5), (0.12, 0.2), (0.5, 0), (0.88, 0.2), (1, 0.5), (0.88, 0.8), (0.5, 1)]], "1": [[(0.25, 0.78), (0.55, 1), (0.55, 0)]], "2": [[(0.05, 0.75), (0.2, 0.95), (0.5, 1), (0.85, 0.92), (0.95, 0.7), (0.7, 0.42), (0.05, 0), (1, 0)]], "3": [[(0.08, 0.88), (0.45, 1), (0.88, 0.85), (0.85, 0.62), (0.45, 0.53), (0.92, 0.40), (0.95, 0.16), (0.5, 0), (0.05, 0.12)]], "4": [[(0.72, 0), (0.72, 1), (0.0, 0.3), (1, 0.3)]],
         "5": [[(0.92, 1), (0.2, 1), (0.1, 0.55), (0.5, 0.62), (0.92, 0.48), (0.95, 0.18), (0.5, 0), (0.05, 0.12)]], "6": [[(0.8, 1), (0.3, 0.75), (0.03, 0.35), (0.2, 0.05), (0.55, 0), (0.95, 0.15), (0.92, 0.45), (0.5, 0.56), (0.1, 0.4)]], "7": [[(0.02, 1), (0.98, 1), (0.35, 0)]], "8": [[(0.5, 0.54), (0.12, 0.72), (0.2, 0.95), (0.5, 1), (0.82, 0.94), (0.88, 0.72), (0.5, 0.54), (0.06, 0.34), (0.1, 0.06), (0.5, 0), (0.9, 0.06), (0.95, 0.34), (0.5, 0.54)]], "9": [[(0.2, 0), (0.7, 0.25), (0.97, 0.65), (0.8, 0.95), (0.45, 1), (0.05, 0.85), (0.08, 0.55), (0.5, 0.44), (0.9, 0.6)]]}

def build(ctx, seed=0):
    m = ctx.mat; root = ctx.root("dart_board"); wood, felt, steel, wire, white, brass = m("loft_wood_dark"), m("loft_felt_dark"), m("stainless_brushed"), m("loft_wire"), m("loft_wire_white"), m("loft_brass"); P = []; z0, z1 = BULL - H / 2, BULL + H / 2; y1 = -0.0040
    # box
    for s in (-1, 1): a, b = sorted((s * (W / 2 - T), s * W / 2)); B(P, "side", (a, -D, z0), (b, y1, z1), wood, 0.0018, grain="z", seed=3 + s)
    B(P, "top", (-W / 2 + T, -D, z1 - T), (W / 2 - T, y1, z1), wood, 0.0018, grain="x", seed=7); B(P, "low", (-W / 2 + T, -D, z0), (W / 2 - T, y1, z0 + T), wood, 0.0018, grain="x", seed=8); B(P, "back", (-W / 2 + T, -0.0100, z0 + T), (W / 2 - T, y1, z1 - T), felt, 0.0005)
    B(P, "stop", (-0.018, -D + 0.0010, z1 - T - 0.0100), (0.018, -D + 0.0180, z1 - T), wood, 0.0010); one(P, "box", root)
    # board: a drum of sisal in a steel band, picture on the face
    R = 0.2255; f = lambda r, a: (r * math.sin(a), r * math.cos(a)); n = 96; K = [hl.lathe("drum", [(R - 0.0010, 0.0000), (R, 0.0010), (R, 0.0370), (R - 0.0010, 0.0380)], (0, -FACE, BULL), steel, None, n, rot=(-90, 0, 0)), hl.lathe("rimwood", [(R - 0.0100, 0.0380), (R - 0.0010, 0.0380)][::-1], (0, -FACE, BULL), m("loft_sisal"), None, n, rot=(-90, 0, 0))]
    ang = [2 * math.pi * i / n for i in range(n)]; V = [(0, -FACE, BULL)] + [(R * math.sin(a), -FACE, BULL + R * math.cos(a)) for a in ang]; K.append(np_mesh("face", V, [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)][0:0] + [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], [c for i in range(n) for c in ((0.5, 0.5), (0.5 + R * math.sin(ang[i]) / 0.46, 0.5 + R * math.cos(ang[i]) / 0.46), (0.5 + R * math.sin(ang[(i + 1) % n]) / 0.46, 0.5 + R * math.cos(ang[(i + 1) % n]) / 0.46))], m("loft_dart_face"), None, angle=30))
    yw = -FACE - 0.0006
    for r in (0.00635, 0.0159, 0.099, 0.107, 0.162, 0.170): c = max(16, int(64 * (r / 0.17) ** 0.5)); K.append(hl.tube("ring", [(r * math.sin(2 * math.pi * i / c), yw, BULL + r * math.cos(2 * math.pi * i / c)) for i in range(c)], 0.00065, mat=wire, n=3, closed=True))
    for i in range(20): a = math.pi * (i + 0.5) / 10; K.append(hl.tube("ray", [(0.0159 * math.sin(a), yw, BULL + 0.0159 * math.cos(a)), (0.176 * math.sin(a), yw, BULL + 0.176 * math.cos(a))], 0.00065, mat=wire, n=3))
    # number ring: two wires and bent numbers between them
    yn = -FACE - 0.0016; K.append(hl.tube("nring", [(0.2160 * math.sin(a), yn, BULL + 0.2160 * math.cos(a)) for a in ang], 0.0011, mat=white, n=6, closed=True))
    for i, v in enumerate(ORDER):
        t = str(v); a = math.pi * i / 10; h, w = 0.0230, 0.0118
        for j, ch in enumerate(t):
            x0 = (j - len(t) / 2) * (w + 0.0040) + 0.0020 + (0 if ch != "1" or len(t) > 1 else 0)
            for path in DIGIT[ch]:
                q = [(x0 + p[0] * w, 0.1885 + p[1] * h) for p in path]; q = q if len(q) < 4 else [(b[0], b[1]) for b in hl.catmull([(u, v_, 0) for u, v_ in q], 2)]; K.append(hl.tube("num", [(u * math.cos(a) + v_ * math.sin(a), yn, BULL + v_ * math.cos(a) - u * math.sin(a)) for u, v_ in q], 0.0010, mat=white, n=4))
    o = one(K, "board", root, (0, -FACE, BULL)); ctx.hs(o, {"part": "board", "name": "dart board", "mat": "cork"}); [ctx.col(o, (2 * R * math.cos(RAD(x)) , 0.037, 2 * R * math.sin(RAD(x))), (0, 0.0190, 0)) for x in (25, 45, 65)];
    # doors: frame and panel, chalk board inside, rail with holes
    for s, name in ((-1, "left door"), (1, "right door")):
        w = W / 2 - 0.0010; px, py = s * (W / 2 + 0.0025), -D; X = lambda a, b: sorted((s * a, s * b)); Q = []; yo, yi = -D - 0.0190, -D - 0.0008; e = lambda n_, a, b, z2, z3, g, sd, y2=yo, y3=yi: B(Q, n_, (X(a, b)[0], y2, z2), (X(a, b)[1], y3, z3), wood, 0.0020, grain=g, seed=sd)
        r = 0.048; e("stile", 0.0010, r, z0, z1, "z", 11 + s); e("stile", w - r, w, z0, z1, "z", 13 + s); e("rail", r, w - r, z1 - r, z1, "x", 15 + s); e("rail", r, w - r, z0, z0 + r, "x", 17 + s); e("panel", r - 0.004, w - r + 0.004, z0 + r - 0.004, z1 - r + 0.004, "z", 19 + s, yo + 0.0075, yi - 0.0012)
        c = [(r - 0.0005, z0 + r), (w - r + 0.0005, z0 + r), (w - r + 0.0005, z1 - r), (r - 0.0005, z1 - r)]; cb = [(X(c[0][0], c[1][0])[1 - k], z) for k, z in ((0, c[0][1]), (1, c[0][1]), (1, c[2][1]), (0, c[2][1]))]; u0 = 0.0 if s < 0 else 0.5; Q.append(plate("chalk", [(x, yi - 0.0010, z) for x, z in cb], [(u0, 0), (u0 + 0.5, 0), (u0 + 0.5, 1), (u0, 1)], m("loft_chalkboard")))
        x0, x1 = X(r + 0.020, w - r - 0.020); B(Q, "dart_rail", (x0, yi - 0.0010, z0 + 0.0640), (x1, yi + 0.0185, z0 + 0.0740), wood, 0.0015, grain="x", seed=23); [Q.append(hl.cyl("hole", 0.0042, 0.0004, ((x0 + x1) / 2 + 0.036 * i, yi + 0.0100, z0 + 0.0740), m("loft_dark"), None, 0, 14)) for i in (-1, 0, 1)]
        for z in (z0 + 0.10, z1 - 0.10): Q.append(hl.cyl("barrel", 0.0030, 0.050, (px, py - 0.0005, z - 0.025), brass, None, 0.0004, 14)); Q.append(hl.box("leaf", (0.0010, 0.0140, 0.050), (s * (W / 2 + 0.0006), py - 0.0085, z), brass, None, 0.0002, 1))
        Q.append(hl.lathe("knob", [(0.0060, 0), (0.0060, 0.0020), (0.0035, 0.0050), (0.0040, 0.0100), (0.0085, 0.0140), (0.0095, 0.0180), (0.0070, 0.0215), (0, 0.0225)], (s * 0.0240, yo, BULL), brass, None, 24, rot=(90, 0, 0))); d = one(Q, "door_l" if s < 0 else "door_r", root, (px, py, BULL))
        ctx.hs(d, {"joint": "hinge", "axis": "z" if s > 0 else "-z", "min": 0, "max": 172, "feel": "cabinet_soft", "name": name, "part": "door_l" if s < 0 else "door_r"}); ctx.col(d, (w - 0.002, 0.0180, H - 0.002), (-s * (w / 2 + 0.0020), -0.0100, 0))
    c = lambda s_, at: ctx.col(root, s_, at); c((W - 0.002, 0.0060, H), (0, -0.0070, BULL)); [c((T, D, H), (s * (W / 2 - T / 2), -D / 2, BULL)) for s in (-1, 1)]; [c((W - 2 * T, D, T), (0, -D / 2, BULL + s * (H / 2 - T / 2))) for s in (-1, 1)]; ctx.hs(root, {"behavior": "dart_board", "name": "dart cabinet", "mat": "wood"}); return root
