"""Treadmill Stridewell T4, 0.79 x 1.73 m, console 1.29 m high. Origin: floor, middle of the footprint. The person runs towards -Y (motor and console there), the belt runs towards +Y.
Static thing with moving parts (hs.part): deck (hinge: the front comes up, 0 to 5 degrees), belt (loop, UV v = way in 1/3 of the loop, moved by app/src/behaviors/treadmill.js), screen, keys start, stop, up, down, inc_up, inc_down, key (red safety key).
BELT = (half width, y front, y back, height): the running surface in the frame of the asset. RAIL: the two hand rails run along Y with their upper side at RAIL[1]; BAR: the cross bar in front of the runner, along X."""
import numpy as np
import hl
from office_common import Kit, lay, math, np_mesh, screen, slab
META = {"id": "treadmill", "size": [0.810, 1.740, 1.300], "room": "f2_office"}
BELT = (0.250, -0.500, 0.800, 0.150)
RAIL = (0.385, 0.9915, -0.390, 0.020)                      # x, upper side, from y to y
BAR = (0.9915, -0.392)                                      # upper side, y
P0, P1, R, ZR = -0.620, 0.805, 0.030, 0.120                 # rollers

def belt(ctx, parent):
    """Closed loop around both rollers, seen from inside the deck frame of the asset. UV u = across (0.5 m), v = 3 per turn, so the picture closes and the behaviour can shift it."""
    top = [(P0 + (P1 - P0) * i / 24, ZR + R) for i in range(25)]; end = [(P1 + R * math.sin(a), ZR + R * math.cos(a)) for a in np.linspace(0, math.pi, 9)[1:]]; low = [(P1 + (P0 - P1) * i / 4, ZR - R) for i in range(1, 5)]; front = [(P0 - R * math.sin(a), ZR - R * math.cos(a)) for a in np.linspace(0, math.pi, 7)[1:]]
    Q = top + end + low + front; s = [0.0]
    for a, b in zip(Q, Q[1:]): s.append(s[-1] + math.dist(a, b))
    k = 3.0 / s[-1]; w = BELT[0]; V = [(x, y, z) for y, z in Q for x in (-w, w)]; F, UV = [], []
    for i in range(len(Q) - 1): F.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]); UV += [(0, s[i] * k), (0.5, s[i] * k), (0.5, s[i + 1] * k), (0, s[i + 1] * k)]
    o = np_mesh("belt", V, F, UV, ctx.mat("office_belt"), parent, 50); ctx.hs(o, {"part": "belt", "loop": round(s[-1], 4), "turns": 3}); return o

def build(ctx, seed=0):
    root = ctx.root("treadmill"); k = Kit(ctx, seed); pw = "office_plastic"; st = "p_dark"
    # frame on the floor and uprights
    for s in (-1, 1):
        k.box((s * 0.352, -0.850, 0.012), (s * 0.394, -0.250, 0.052), st, 0.004); k.cyl(0.0300, 0.0240, (s * 0.3700 - 0.0120, -0.846, 0.0300), "p_black", "x", 0.004, 22); k.box((s * 0.350, -0.300, 0), (s * 0.396, -0.262, 0.0130), "p_soft", 0.003); k.box((s * 0.350, -0.560, 0), (s * 0.396, -0.520, 0.0130), "p_soft", 0.003)
        k.sweep(hl.catmull([(s * 0.373, -0.600, 0.050), (s * 0.373, -0.585, 0.400), (s * 0.373, -0.545, 0.800), (s * 0.372, -0.500, 1.080)], 4), hl.rounded_rect(0.040, 0.078, 0.012, 3), st, (0, 1, 0)); k.box((s * 0.349, -0.665, 0.050), (s * 0.397, -0.530, 0.150), pw, 0.008, 3)
        # rail: foam over a tube, bends into the upright at the front; the left one has a cut in the foam from a belt buckle
        P = hl.catmull([(s * 0.374, -0.505, 0.985), (s * 0.385, -0.440, 0.977), (s * RAIL[0], RAIL[2], 0.975), (s * RAIL[0], -0.180, 0.975), (s * RAIL[0], RAIL[3], 0.975)], 4); k.tube(P, 0.0140, "steel_dark", 14); k.tube(P[7:], 0.0165, "p_soft", 16); k.ball(0.0172, (s * RAIL[0], RAIL[3] + 0.002, 0.975), "p_black", 14)
        for y in (-0.780, -0.330): k.bolt((s * 0.394, y, 0.032), "zinc", 0.0060, "x" if s > 0 else "-x")
    k.box((-0.352, -0.800, 0.016), (0.352, -0.760, 0.048), st, 0.004); k.rod((-RAIL[0], BAR[1], 0.975), (RAIL[0], BAR[1], 0.975), 0.0160, "steel_dark", 16)
    for s in (-1, 1): k.lathe([(0.0163, 0), (0.0182, 0.001), (0.0182, 0.1090), (0.0163, 0.110)], (s * 0.150 - 0.055, BAR[1], 0.975), "steel", "x", 18)                         # plates for the pulse
    k.done("frame", root)
    for s in (-1, 1): ctx.col(root, (0.044, 0.600, 0.052), (s * 0.373, -0.550, 0.026)); ctx.col(root, (0.040, 0.080, 1.010), (s * 0.373, -0.552, 0.575), (-5.2, 0, 0)); ctx.col(root, (0.032, 0.500, 0.0320), (s * RAIL[0], -0.230, 0.9755))
    ctx.col(root, (0.700, 0.040, 0.034), (0, -0.780, 0.032)); ctx.col(root, (0.740, 0.032, 0.0320), (0, BAR[1], 0.9755))
    # deck: everything that comes up in front, turning around the feet at the back
    deck = hl.empty("deck", (0, 0.800, 0.020), root)
    def D(name): return k.done(name, deck, pivot=(0, 0.800, 0.020))
    for s in (-1, 1):
        k.box((s * 0.300, -0.700, 0.066), (s * 0.336, 0.790, 0.146), st, 0.003); k.box((s * 0.256, -0.500, 0.146), (s * 0.348, 0.800, 0.158), pw, 0.0045, 3); k.box((s * 0.262, 0.786, 0.062), (s * 0.350, 0.856, 0.1605), pw, 0.010, 3); k.box((s * 0.290, 0.772, 0.0), (s * 0.340, 0.828, 0.0640), "p_soft", 0.004)
        for i in range(9): y = -0.420 + i * 0.140; k.box((s * 0.268, y, 0.1576), (s * 0.336, y + 0.090, 0.1588), "p_soft", 0.0003, 1)                                               # rough strips to stand on
        k.bolt((s * 0.306, 0.8562, 0.112), "zinc", 0.0052, "y")
    k.box((-0.300, -0.480, 0.128), (0.300, 0.770, 0.1470), "p_black", 0.001, 1); k.box((-0.300, -0.300, 0.070), (0.300, -0.260, 0.128), st, 0.002, 1); k.box((-0.300, 0.400, 0.070), (0.300, 0.440, 0.128), st, 0.002, 1)
    for y in (P0, P1): k.cyl(R - 0.0016, 0.590, (-0.295, y, ZR), "steel", "x", 0.001, 20)
    H = [(-0.720, 0.060), (-0.742, 0.075), (-0.746, 0.120), (-0.728, 0.176), (-0.690, 0.214), (-0.630, 0.232), (-0.560, 0.229), (-0.512, 0.205), (-0.494, 0.170), (-0.492, 0.1535), (-0.540, 0.1535), (-0.640, 0.1580), (-0.680, 0.120), (-0.660, 0.060)]                 # section of the hood: open below, 3 mm over the belt
    k.ext(H, 0.690, (-0.345, 0, 0), pw, "yz", 0.0050, 2)
    for s in (-1, 1): k.box((s * 0.345, -0.700, 0.062), (s * 0.300, -0.500, 0.1560), pw, 0.004)
    k.print("warn", 0.090, 0.060, (0.225, -0.594, 0.2314), "z", 0.0003, 0.002); D("deck_frame"); b = belt(ctx, deck); b.location = (0, -0.800, -0.020)
    ctx.hs(deck, {"joint": "hinge", "axis": "-x", "min": 0, "max": 5, "feel": "generic", "friction": 900, "damping": 90, "mass": 60, "stop": 0, "part": "deck", "name": "treadmill"})
    ctx.col(deck, (0.520, 1.330, 0.040), (0, -0.640, 0.110)); [ctx.col(deck, (0.098, 1.350, 0.098), (s * 0.301, -0.620, 0.089)) for s in (-1, 1)]; ctx.col(deck, (0.690, 0.250, 0.170), (0, -1.418, 0.125))
    # console: own frame, x = to the right of the runner, y = up the panel, z = towards the runner
    T = math.radians(50); at = (0, -0.505, 1.150); con = hl.empty("console", at, root, (50, 0, 180)); W = lambda x, y, z: (at[0] - x, at[1] - y * math.cos(T) + z * math.sin(T), at[2] + y * math.sin(T) + z * math.cos(T))
    k.box((-0.330, -0.118, -0.044), (0.330, 0.112, -0.0002), pw, 0.014, 3); k.box((-0.236, -0.100, -0.082), (0.236, 0.080, -0.040), pw, 0.012, 3); k.print("console", 0.430, 0.170, (0, 0, 0), "z", 0.0004, 0.006); k.box((-0.150, -0.112, -0.004), (0.150, -0.096, 0.018), pw, 0.004)                      # ledge for a phone
    for s in (-1, 1): k.lathe([(0.036, -0.034), (0.0385, -0.032), (0.0385, 0.004), (0.0420, 0.006), (0.0420, 0.0085), (0.0360, 0.0085), (0.0350, 0.004), (0.0350, -0.030), (0, -0.030)], (s * 0.274, 0.010, 0), "p_black", n=26); k.box((s * 0.322, -0.105, -0.0420), (s * 0.393, 0.050, -0.0080), pw, 0.006)       # brackets on the uprights, cup holders
    k.done("panel", con); screen(ctx, con, 0.236, 0.080, (0, 0.025, 0.0006), (0, 0, 0), "screen", "screen", 0.002, 0.0006); ctx.col(con, (0.660, 0.230, 0.044), (0, -0.003, -0.022)); ctx.col(con, (0.470, 0.180, 0.040), (0, -0.010, -0.062))
    for part, px, py, w, h, label in (("start", 149, 141, 0.050, 0.026, "start"), ("stop", 281, 141, 0.050, 0.026, "stop"), ("inc_up", 48, 64, 0.036, 0.032, "incline up"), ("inc_down", 48, 110, 0.036, 0.032, "incline down"), ("up", 382, 64, 0.036, 0.032, "faster"), ("down", 382, 110, 0.036, 0.032, "slower")):
        x, y = px / 1000 - 0.215, 0.085 - py / 1000; o = hl.extrude("key", hl.rounded_rect(w, h, 0.006, 4), 0.0026, (x, y, 0.0), None, None, 0.0008, 2); lay(ctx, o, "console", "z", rect=(-0.215, -0.085, 0.215, 0.085), rest="p_dark"); k.add(o); b = k.done("key_" + part, con, (x, y, 0.0004), pivot=(x, y, 0)); ctx.hs(b, {"joint": "press", "axis": "-z", "depth": 0.0014, "feel": "button", "part": part, "name": label}); ctx.col(b, (w, h, 0.0040), (0, 0, 0.0010))
    k.box((-0.0150, -0.0095, 0.0002), (0.0150, 0.0095, 0.0110), "p_red", 0.0030, 3); k.cyl(0.0035, 0.0020, (0.0095, 0, 0.0108), "p_white", n=12, bev=0.0004); q = k.done("key_safety", con, (0, -0.056, 0.0004)); ctx.hs(q, {"joint": "press", "axis": "-z", "depth": 0.0016, "feel": "button", "part": "key", "name": "safety key"}); ctx.col(q, (0.030, 0.019, 0.011), (0, 0, 0.0055))
    a = W(0.0095, -0.056, 0.0125); C = [a, (a[0], a[1] + 0.020, a[2] - 0.004), (a[0] - 0.055, a[1] + 0.082, a[2] - 0.060), (a[0] - 0.072, a[1] + 0.096, a[2] - 0.215), (a[0] - 0.084, a[1] + 0.094, a[2] - 0.330), (a[0] - 0.090, a[1] + 0.093, a[2] - 0.366)]; k.tube(hl.catmull(C, 5), 0.0013, "p_red", 6); e = C[-1]; k.box((e[0] - 0.008, e[1] - 0.004, e[2] - 0.044), (e[0] + 0.008, e[1] + 0.004, e[2] + 0.002), "p_black", 0.002); k.done("cord", root)
    return ctx.hs(root, {"behavior": "treadmill", "name": "treadmill", "belt": list(BELT)})
