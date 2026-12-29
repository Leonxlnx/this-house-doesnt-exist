"""Upright arcade machine "Meteor Mile" (invented): black laminated sides with a printed picture and orange T-moulding, lit marquee, speaker board, 25 inch tube behind a printed bezel, control panel with a ball-top stick,
two red buttons and a hole with a coin in it where the third one was, two start buttons, a steel coin door, kick plate. 0.64 x 0.80 x 1.78 m. Behaviour arcade: parts screen, stick, fire, boost, shield, start1, start2, slot_l, slot_r.
Player stands at -Y. Group f3_loft_arcade = marquee tube."""
import math
import hl
from loft_common import *
META = {"id": "arcade_cabinet", "size": [0.646, 0.812, 1.782], "room": "f3_loft"}
W, T = 0.640, 0.019; HX = W / 2 - T; PX = 2048.0
OUTLINE = [(-0.330, 0.012), (-0.330, 0.795), (-0.415, 0.895), (-0.424, 0.992), (-0.158, 1.082), (-0.020, 1.500), (-0.252, 1.538), (-0.290, 1.755), (-0.262, 1.778), (0.250, 1.778), (0.384, 1.610), (0.384, 0.012)]
ROUND = [0.006, 0.05, 0.03, 0.022, 0.045, 0.03, 0.014, 0.012, 0.012, 0.05, 0.05, 0.006]
LEAN = math.degrees(math.atan2(0.090, 0.266)); PC, PL = (0, -0.2935, 1.0325), 0.2640                                # control panel: middle, length up the slope
BACK = math.degrees(math.atan2(0.138, 0.418)); SC, SL = (0, -0.053, 1.291), 0.412                                  # bezel: middle, length up the slope
FIRE, BOOST, SHIELD, STICK, S1, S2 = (0.0609, -0.0359), (0.1419, -0.0197), (0.2228, -0.0197), (-0.1581, -0.0254), (-0.0343, 0.0812), (0.0342, 0.0812)

def art(x, y): return x / PX, 1 - y / PX
def card(name, x, y, w, h, size, mat):
    """A printed piece out of the atlas, standing in the plane XZ, facing -Y, middle at the origin."""
    a, b = size[0] / 2, size[1] / 2; u0, v0 = art(x, y + h); u1, v1 = art(x + w, y); return plate(name, [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat)

def rim_ring(r, mat, at): return hl.lathe("rim", [(r * 0.70, 0.0002), (r, 0.0002), (r * 1.0, 0.0016), (r * 0.96, 0.0040), (r * 0.88, 0.0052), (r * 0.78, 0.0050), (r * 0.735, 0.0040), (r * 0.73, 0.0004)], at, mat, None, 36)
def cap(r, mat): return hl.lathe("cap", [(r, -0.0040), (r, 0.0072), (r * 0.96, 0.0086), (r * 0.88, 0.0090), (r * 0.70, 0.0082), (r * 0.40, 0.0073), (0, 0.0070)], (0, 0, 0), mat, None, 32)

def build(ctx, seed=0, group="f3_loft_arcade", watts=11):
    m = ctx.mat; root = ctx.root("arcade_cabinet"); blk, side, front, tm = m("loft_arc_black"), m("loft_arc_side"), m("loft_arc_front"), m("loft_tmold"); steel, chrome, dark, pw = m("stainless_brushed"), m("chrome"), m("loft_dark"), m("loft_powder"); line = round_poly(OUTLINE, ROUND, 6); P, A = [], []
    uv = lambda y, z: ((y + 0.42) / 0.84, z / 1.80); mirror = lambda y, z: ((0.42 - y) / 0.84 * 1.0, z / 1.80)
    # sides: the picture shows the rock flying to the front; seen from the right side front is left, the left side has its own print with the rock on the other side
    A += side_faces("side_r", line, HX, W / 2, (blk, side), uv); A += side_faces("side_l", line, -HX, -W / 2, (blk, m("loft_arc_side_l")), mirror); P += [edge_band("tmold", line, HX, W / 2, tm), edge_band("tmold", line, -W / 2, -HX, tm)]
    bx = lambda n, a, b, mat=blk, bev=0.0012: B(P, n, a, b, mat, bev, 2); I = HX - 0.0004
    # boards between the sides
    bx("front", (-I, -0.312, 0.030), (I, -0.296, 0.800)); P.append(hl.extrude("under", [(-I, 0), (I, 0), (I, 0.1290), (-I, 0.1290)], 0.012, (0, -0.3080, 0.7960), blk, None, 0.001, 2, rot=(90 + 39.0, 0, 0)))
    P.append(at_rot(hl.box("bridge", (2 * I, 0.060, 0.012), (0, 0, 0), blk, None, 0.001, 2), (0, -0.1410, 1.0800), (22, 0, 0))); bx("top", (-I, -0.268, 1.752), (I, 0.248, 1.768)); bx("back", (-I, 0.350, 0.030), (I, 0.366, 1.600)); P.append(at_rot(hl.box("back_top", (2 * I, 0.016, 0.200), (0, 0, 0), blk, None, 0.001, 2), (0, 0.303, 1.683), (38.6, 0, 0))); bx("floor", (-I, -0.300, 0.030), (I, 0.352, 0.046))
    P.append(merged("vents", (hl.box("v", (0.110, 0.0010, 0.0055), (0, 0, 0), dark, None, 0.0004, 1), [Matrix.Translation((sx * 0.085, 0.3662, 1.20 + 0.016 * i)) for sx in (-1, 1) for i in range(14)]), dark))
    # kick plate and screws
    bx("kick", (-I + 0.004, -0.3138, 0.034), (I - 0.004, -0.3120, 0.150), steel, 0.0004); P.append(slotted("kick_screws", [((sx * 0.280, -0.3139, z), (0, -1, 0), 30 * sx + 700 * z) for sx in (-1, 0, 1) for z in (0.050, 0.134)], 0.0042, 0.0012, steel))
    for sx in (-1, 1):
        for y in (-0.26, 0.31): P.append(hl.lathe("foot", [(0, 0), (0.017, 0), (0.018, 0.003), (0.016, 0.007), (0.006, 0.009), (0.006, 0.030)], (sx * 0.27, y, 0.0), m("loft_plastic_black"), None, 20))
    # control panel: a steel plate with the print, one hole without a button, wrapped over the front edge
    M = frame_m(PC, (LEAN, 0, 0)); hole = [(SHIELD[0] + 0.0126 * math.cos(2 * math.pi * i / 32), SHIELD[1] + 0.0126 * math.sin(2 * math.pi * i / 32)) for i in range(32)]
    top = hl.extrude("panel", [(-I, -PL / 2 + 0.008), (I, -PL / 2 + 0.008), (I, PL / 2), (-I, PL / 2)], 0.0030, (0, 0, -0.0030), front, None, 0.0003, 1, holes=[hole]); flat(top)
    ov = lambda x, y: ((x + 0.301) * 2100 / PX, 1 - (460 + (PL / 2 - y) * 2100) / PX); planar(top, lambda x, y, z: ov(x, y)); A.append(put(top, M))
    n, r = 8, 0.010; pts = [(-PL / 2 + 0.008 - r * math.sin(a), -r + r * math.cos(a)) for a in [RAD(90 - LEAN) * i / n for i in range(n + 1)]]; e = pts[-1]; d = (-math.cos(RAD(90 - LEAN)), -math.sin(RAD(90 - LEAN))); pts += [(e[0] + d[0] * 0.026 * k, e[1] + d[1] * 0.026 * k) for k in (0.5, 1.0)]; s, V, F, U = 0.0, [], [], []
    for i, (a, b) in enumerate(pts): s += math.dist(pts[i - 1], (a, b)) if i else 0; V += [(-I, a, b), (I, a, b)]; q = ov(0, -PL / 2 + 0.008 - s)[1]; U.append(max(q, 1 - 1058 / PX))
    for i in range(len(pts) - 1): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    lo, hi = ov(-I, 0)[0], ov(I, 0)[0]; A.append(put(np_mesh("panel_edge", V, F, [c for i in range(len(pts) - 1) for c in ((lo, U[i]), (lo, U[i + 1]), (hi, U[i + 1]), (hi, U[i]))], front, None, angle=60), M)); bx("apron", (-I, -0.4120, 0.8920), (I, -0.3980, 0.9620)); K = []
    K.append(put(slotted("bolts", [((x, y, 0.0002), (0, 0, 1), 40 * i) for i, (x, y) in enumerate([(-0.286, 0.112), (0.286, 0.112), (-0.286, -0.100), (0.286, -0.100), (0, 0.118)])], 0.0048, 0.0016, pw), M))
    red, white, bk = m("loft_red"), m("loft_white_plastic"), m("loft_plastic_black")
    for c, (x, y), mt, r in (("fire", FIRE, red, 0.0168), ("boost", BOOST, red, 0.0168), ("start1", S1, white, 0.0148), ("start2", S2, white, 0.0148)): K.append(put(rim_ring(r, mt, (x, y, 0)), M))
    # the empty hole: a black cup with the back of the switch in it, and the quarter that has sat there since they bought it
    K.append(put(hl.lathe("well", [(0.0127, 0.0), (0.0127, -0.022), (0, -0.022)], (SHIELD[0], SHIELD[1], -0.0005), dark, None, 28), M)); K.append(put(hl.lathe("washer", [(0.0275, 0.0003), (0.0270, 0.0012), (0.0085, 0.0014), (0.0070, 0.0014), (0.0070, -0.006)][::-1], (STICK[0], STICK[1], 0.0), bk, None, 40), M)); A += K
    btn = lambda name, xy, obj, col, hs: (lambda o: (ctx.hs(o, hs), ctx.col(o, (0.026, 0.026, 0.014), (0, 0, 0.002))))(join_at(obj, name, root, tuple(M @ Vector((xy[0], xy[1], 0))), (LEAN, 0, 0)))
    press = lambda part, name: {"joint": "press", "axis": "-z", "depth": 0.0040, "feel": "button", "part": part, "name": name}
    btn("button_fire", FIRE, [cap(0.0118, red)], None, press("fire", "fire button")); btn("button_boost", BOOST, [cap(0.0118, red)], None, press("boost", "boost button")); btn("button_start1", S1, [cap(0.0104, white)], None, press("start1", "one player button")); btn("button_start2", S2, [cap(0.0104, white)], None, press("start2", "two players button"))
    coin = [hl.lathe("coin", [(0, 0.0005), (0.0104, 0.0005), (0.0106, 0.0009), (0.0116, 0.0009), (0.0119, 0.0006), (0.0119, -0.0006), (0.0116, -0.0009), (0, -0.0009)][::-1], (0, 0, -0.0030), nickel(m), None, 40), hl.lathe("bust", [(0.0052, 0.0002), (0.0048, 0.0006), (0.0020, 0.0009), (0, 0.0009)][::-1], (0.0006, -0.0010, -0.0026), nickel(m), None, 18)]
    btn("button_coin", SHIELD, coin, None, press("shield", "coin in the button hole"))
    st = [hl.cyl("shaft", 0.0048, 0.0640, (0, 0, -0.012), chrome, None, 0.0004, 20), hl.lathe("collar", [(0.0048, 0.040), (0.0075, 0.041), (0.0080, 0.047), (0.0048, 0.049)], (0, 0, 0), chrome, None, 20), hl.sphere("ball", 0.0175, (0, 0, 0.0645), red, None, 32)]
    k = join_at(st, "stick", root, tuple(M @ Vector((STICK[0], STICK[1], -0.004))), (LEAN, 0, 0)); ctx.hs(k, {"part": "stick", "name": "stick"}); ctx.col(k, (0.034, 0.034, 0.080), (0, 0, 0.044))
    # tube: a print with a rounded window, a black funnel behind it, then the curved glass
    N = frame_m(SC, (90 - BACK, 0, 0)); ww, wh = 0.452, 0.344; oy = 0.004; win = hl.rounded_rect(ww, wh, 0.030, 6); win = [(x, y + oy) for x, y in win]
    bz = hl.extrude("bezel", [(-I, -SL / 2), (I, -SL / 2), (I, SL / 2), (-I, SL / 2)], 0.0030, (0, 0, -0.0030), front, None, 0.0004, 1, holes=[win]); flat(bz); planar(bz, lambda x, y, z: ((x + 0.301) * 2100 / PX, 1 - (1070 + 924 / 2 - y * 2100) / PX)); A.append(put(bz, N))
    fr = [(x * 0.962, (y - oy) * 0.955 + oy) for x, y in win]; n = len(win); V = [(x, y, -0.0010) for x, y in win] + [(x, y, -0.026) for x, y in fr]; F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; fu = np_mesh("funnel", V, F, [(0, 0)] * (4 * n), bk, None, angle=40); fu.data.flip_normals(); A.append(put(fu, N))
    g = hl.grid("screen", ww * 0.975, wh * 0.972, 24, 18, lambda u, v: -0.0165 - 0.23 * (((u - 0.5) * ww) ** 2 + ((v - 0.5) * wh) ** 2), (0, oy, 0), m("loft_crt")); flat(g); planar(g, lambda x, y, z: (x / (ww * 0.975) + 0.5, (y - oy) / (wh * 0.972) + 0.5))
    sc = join_at([g], "screen", root, tuple(N @ Vector((0, 0, 0))), (90 - BACK, 0, 0)); ctx.hs(sc, {"part": "screen", "name": "screen"}); ctx.col(sc, (ww * 0.97, wh * 0.97, 0.012), (0, oy, -0.0090))
    A.append(put(slotted("bezel_screws", [((sx * 0.288, sy * 0.190, 0.0002), (0, 0, 1), 60 * sx + 20 * sy) for sx in (-1, 1) for sy in (-1, 1)], 0.0040, 0.0014, pw), N))
    # speaker board under the marquee: from the top of the bezel forward and down
    a, b = Vector((0, 0.004, 1.489)), Vector((0, -0.2460, 1.530)); d = b - a; ang = math.degrees(math.atan2(d.z, -d.y)); Q = frame_m(tuple((a + b) / 2), (180 - ang, 0, 0)); L = d.length; A.append(put(hl.box("speaker_board", (2 * I, L, 0.012), (0, 0, -0.006), blk, None, 0.001, 2), Q))
    dots = [(sx * 0.170 + r * math.cos(t), r * math.sin(t)) for sx in (-1, 1) for r, k in ((0, 1), (0.0105, 6), (0.021, 12), (0.0315, 18), (0.042, 24)) for t in [2 * math.pi * i / k for i in range(k)]]; A.append(put(merged("holes", (hl.cyl("h", 0.0027, 0.0003, (0, 0, 0), dark, None, 0, 6), [Matrix.Translation((x, y, 0.0)) for x, y in dots]), dark), Q)); A.append(put(slotted("sp_screws", [((sx * 0.170 + 0.054 * cx, 0.054 * cy, 0.0002), (0, 0, 1), 33 * cx + 20 * sx) for sx in (-1, 1) for cx in (-1, 1) for cy in (-1, 1)], 0.0036, 0.0012, pw), Q))
    # marquee: print on opal acrylic between two aluminium rails, a tube behind it
    a, b = Vector((0, -0.2440, 1.5405)), Vector((0, -0.2790, 1.7520)); d = b - a; f = math.degrees(math.atan2(-d.y, d.z)); R = frame_m(tuple((a + b) / 2), (90 + f, 0, 0)); L = d.length; mq = plate("marquee", [(-I, -L / 2, 0), (I, -L / 2, 0), (I, L / 2, 0), (-I, L / 2, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)], m("loft_arc_marquee")); put(mq, R)
    mo = join_at([mq], "marquee", root, (0, 0, 0)); mo["group"] = group; ctx.hs(mo, {"part": "marquee", "group": group})
    for s in (-1, 1): A.append(put(hl.extrude("retainer", [(-0.0016, 0), (0.0032, 0.0), (0.0040, 0.0010), (0.0040, 0.0150), (0.0032, 0.0158), (-0.0016, 0.0158)], 2 * I, (-I, 0, 0), m("loft_powder"), None, 0.0003, 1, rot=(90, 0, 90)), R @ Matrix.Translation((0, s * (L / 2 - 0.0079) - 0.0079, 0))))
    ctx.fx("light0", {"light": {"group": group, "type": "rect", "size": [0.56, 0.17], "watts": watts, "kelvin": 4300}}, tuple(R @ Vector((0, 0, 0.012))), root, rot=tuple(math.degrees(v) for v in (R @ Matrix.Rotation(math.pi, 4, "X")).to_euler()))
    # coin door: frame, door, two slots with lit return buttons, two flaps, lock
    y = -0.3125; z0 = 0.500; fw, fh = 0.330, 0.330; P.append(hl.extrude("cd_frame", hl.rounded_rect(fw, fh, 0.012, 4), 0.0040, (0, y, z0), pw, None, 0.0010, 2, plane="xz", holes=[hl.rounded_rect(fw - 0.050, fh - 0.050, 0.005, 3)])); P.append(hl.extrude("cd_door", hl.rounded_rect(fw - 0.0525, fh - 0.0525, 0.004, 3), 0.0030, (0, y + 0.0008, z0), pw, None, 0.0007, 2, plane="xz")); yf = y - 0.0024
    P.append(slotted("cd_bolts", [((sx * 0.1525, y - 0.0040, z0 + sy * 0.1525), (0, -1, 0), 50 * sx + 30 * sy) for sx in (-1, 1) for sy in (-1, 1)], 0.0050, 0.0020, pw))
    for i, sx in enumerate((-1, 1)):
        x = sx * 0.066; P.append(hl.box("coin_plate", (0.072, 0.0040, 0.110), (x, yf - 0.0012, z0 + 0.052), steel, None, 0.0012, 3)); P.append(hl.box("insert_bezel", (0.0530, 0.0060, 0.0400), (x, yf - 0.0045, z0 + 0.0260), pw, None, 0.0012, 2)); c = card("insert", 1290, 490, 360, 250, (0.0460, 0.0325), m("loft_arc_insert")); c = join_at([put(c, Matrix.Translation((x, yf - 0.0078, z0 + 0.0260)))], f"insert_{i}", root); c["group"] = group; ctx.hs(c, {"group": group})
        s = [hl.lathe("ring", [(0.0125, 0), (0.0140, 0.0010), (0.0132, 0.0050), (0.0105, 0.0060), (0.0100, 0.0040), (0, 0.0040)], (0, 0, 0), chrome, None, 32, rot=(90, 0, 0)), hl.box("slit", (0.0026, 0.0012, 0.0265 * 0.66), (0, -0.0040, 0), dark, None, 0.0004, 1)]; o = join_at(s, f"slot_{'lr'[i]}", root, (x, yf - 0.0030, z0 + 0.0800)); ctx.hs(o, {"part": f"slot_{'lr'[i]}", "name": "coin slot"}); ctx.col(o, (0.040, 0.010, 0.040), (0, 0, 0))
        P.append(hl.box("return_frame", (0.060, 0.0060, 0.058), (x, yf - 0.0020, z0 - 0.080), steel, None, 0.0014, 3)); P.append(hl.box("flap", (0.044, 0.0020, 0.040), (x, yf - 0.0055, z0 - 0.081), pw, None, 0.0010, 2)); P.append(hl.box("flap_pin", (0.048, 0.0030, 0.0030), (x, yf - 0.0060, z0 - 0.0605), steel, None, 0.0008, 2))
    P.append(hl.lathe("lock", [(0.0090, 0), (0.0095, 0.0008), (0.0090, 0.0035), (0.0060, 0.0042), (0, 0.0042)], (0, yf, z0 - 0.010), chrome, None, 28, rot=(90, 0, 0))); P.append(hl.box("keyway", (0.0014, 0.0006, 0.0070), (0, yf - 0.0043, z0 - 0.010), dark, None, 0, 1))
    # card on the bezel, plate at the back, the tape
    A.append(put(put(card("how_to", 1290, 0, 744, 470, (0.0790, 0.0500), front), Matrix.Rotation(RAD(-90), 4, "X")), N @ Matrix.Translation((-0.2580, -0.1660, 0.0004))))
    A.append(put(card("serial", 1670, 490, 364, 250, (0.090, 0.062), front), Matrix.Translation((0.20, 0.3665, 1.05)) @ Matrix.Rotation(RAD(180), 4, "Z")))
    A.append(put(put(card("tape", 1290, 760, 744, 150, (0.150, 0.0302), front), Matrix.Rotation(RAD(-90), 4, "X")), N @ Matrix.Translation((0.020, -0.1905, 0.0005)) @ Matrix.Rotation(RAD(1.4), 4, "Z")))
    one(P, "body", root); one(A, "print", root)
    c = lambda s, at, rot=(0, 0, 0): ctx.col(root, s, at, rot); c((2 * I, 0.694, 0.880), (0, 0.037, 0.452)); c((W, 0.360, 0.900), (0, 0.204, 1.330)); c((W, 0.270, 0.236), (0, -0.140, 1.658)); c((2 * I, PL, 0.080), tuple(M @ Vector((0, 0, -0.041))), (LEAN, 0, 0)); c((2 * I, 0.100, 0.100), (0, -0.362, 0.930)); c((2 * I, 0.030, SL), tuple(N @ Vector((0, 0, -0.030))), (-BACK, 0, 0))
    for sx in (-1, 1): c((T, 0.714, 0.880), (sx * (W / 2 - T / 2), 0.027, 0.452)); c((T, 0.300, 0.600), (sx * (W / 2 - T / 2), 0.060, 1.230)); c((T, 0.270, 0.110), (sx * (W / 2 - T / 2), -0.280, 0.960))
    ctx.hs(root, {"behavior": "arcade", "name": "Meteor Mile", "mat": "wood", "group": group}); return root

def nickel(m): return m("nickel_brushed")
