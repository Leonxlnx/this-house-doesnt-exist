"""Desk chair: five feet on castors, gas spring, black net on a bent frame, padded seat, arms. 66 x 66 x 104 cm, seat 47 cm high. Origin: floor under the column, front -Y.
It rolls and spins by physics (hs casters, player_seat.js); behaviour chair_office keeps the star standing while the seat turns, lets the castors trail and moves the seat up and down (lever on the right).
Parts: star (feet), castor (five, each turns around its stem), upper (what goes up and down, -5 to +4.5 cm, by the behaviour), lever (joint).
back_y(x, z), OUT: form of the back for things that hang over it (jacket_chair.py)."""
import numpy as np
import hl
from office_common import Kit, math, np_mesh, softbox
META = {"id": "office_chair", "size": [0.66, 0.66, 1.045], "room": "f2_office"}
R = 0.300                                              # stems of the castors stand on this circle; with the wheels the star reaches 33 cm, usual for a 26 inch base
SEAT = 0.470
OUT = hl.catmull([(x, z, 0) for x, z in ((0, 0.566), (0.120, 0.570), (0.190, 0.600), (0.219, 0.690), (0.225, 0.810), (0.212, 0.930), (0.180, 1.008), (0.100, 1.034), (0, 1.038), (-0.100, 1.034), (-0.180, 1.008), (-0.212, 0.930), (-0.225, 0.810), (-0.219, 0.690), (-0.190, 0.600), (-0.120, 0.570))], 4, True)

def back_y(x, z):
    """Middle of the net: comes forward in the small of the back, leans back above it, holds the shoulders from the sides."""
    x, z = np.asarray(x, float), np.asarray(z, float); return 0.262 - 0.030 * np.exp(-((z - 0.685) / 0.110) ** 2) + 0.085 * np.clip((z - 0.70) / 0.34, 0, 1) ** 1.25 - 0.046 * (x / 0.225) ** 2

def castor(ctx, k):
    """Origin in the stem at the height of the foot, the wheel trails to +Y by 22 mm."""
    for s in (-1, 1): k.cyl(0.0290, 0.0180, (s * 0.0135 - 0.0090, 0.022, -0.0440), "p_black", "x", 0.0050, 18); k.cyl(0.0150, 0.0010, (s * 0.0228 - (0.0004 if s > 0 else 0.0006), 0.022, -0.0440), "p_dark", "x", 0, 14)
    k.box((-0.0036, -0.0040, -0.0560), (0.0036, 0.0420, -0.0130), "p_black", 0.0030); k.box((-0.0225, -0.0060, -0.0200), (0.0225, 0.0400, -0.0120), "p_black", 0.0040); k.cyl(0.0055, 0.0140, (0, 0, -0.0130), "steel", n=8, bev=0)

def star(ctx, k):
    k.lathe([(0, 0.060), (0.036, 0.060), (0.0400, 0.066), (0.0390, 0.108), (0.0340, 0.121), (0, 0.121)], (0, 0, 0), "office_plastic", n=28)
    for i in range(5):
        a = math.radians(90 + 72 * i); c, s = math.cos(a), math.sin(a); P = [(c * r, s * r, z) for r, z in ((0.020, 0.0920), (0.110, 0.0960), (0.220, 0.0890), (R + 0.004, 0.0815))]; k.sweep(hl.catmull(P, 3), hl.rounded_rect(0.050, 0.030, 0.009, 3), "office_plastic", (0, 0, 1), False, [1.0 - 0.036 * j for j in range(10)]); k.cyl(0.0165, 0.0160, (c * R, s * R, 0.0735), "office_plastic", n=18, bev=0.003)
    k.cyl(0.0255, 0.1900, (0, 0, 0.115), "p_black", n=28); k.lathe([(0.0262, 0), (0.0300, 0.002), (0.0300, 0.012), (0.0262, 0.014), (0.0262, 0)], (0, 0, 0.294), "p_soft", n=24)

def frame(ctx, k):
    """Everything that turns with the person, without cushion and net."""
    k.cyl(0.0140, 0.2400, (0, 0, 0.150), "chrome", n=20); k.box((-0.085, -0.120, 0.374), (0.085, 0.150, 0.418), "office_plastic", 0.010, 3)            # rod of the gas spring (it dives into the column), mechanism
    # shell under the cushion
    o = softbox("shell", (0.470, 0.450, 0.040), 0.018, 0.075, 2, lambda P: np.stack([P[:, 0], P[:, 1], P[:, 2] - 0.022 * np.clip((-P[:, 1] - 0.12) / 0.105, 0, 1) ** 2], 1), at=(0, -0.012, 0.421)); k.add(o, "office_plastic")
    # spine: from the mechanism up behind the net, the yoke holds the frame at two places
    k.sweep(hl.catmull([(0, 0.100, 0.392), (0, 0.215, 0.400), (0, 0.282, 0.470), (0, 0.292, 0.600), (0, 0.290, 0.720)], 5), hl.rounded_rect(0.072, 0.026, 0.010, 3), "office_plastic", (0, 1, 0.2), False, [1 - 0.018 * i for i in range(21)])
    yk = [(x, float(back_y(x, 0.725)) + 0.020 + 0.012 * (1 - (x / 0.222) ** 2), 0.725 - 0.020 * (x / 0.222) ** 2) for x in np.linspace(-0.2215, 0.2215, 13)]; k.sweep(yk, hl.rounded_rect(0.030, 0.012, 0.005, 2), "office_plastic", (0, 1, 0))
    k.sweep([(x, float(back_y(x, z)), z) for x, z, _ in OUT], hl.rounded_rect(0.0190, 0.0240, 0.007, 2), "office_plastic", (0, -1, 0), True)                      # bent tube around the net
    # support for the small of the back: a pad that slides up and down on the yoke
    k.sweep([(x, float(back_y(x, 0.665)) + 0.012, 0.665) for x in np.linspace(-0.130, 0.130, 9)], hl.rounded_rect(0.075, 0.009, 0.004, 2), "p_dark", (0, 1, 0)); k.box((-0.014, 0.254, 0.652), (0.014, 0.290, 0.690), "office_plastic", 0.003)
    for s in (-1, 1):                                    # arms: foot under the shell, post, pad. The left pad sits one notch lower than the right one
        d = -0.012 if s < 0 else 0.0; k.box((s * 0.080, -0.020, 0.386), (s * 0.270, 0.045, 0.400), "office_plastic", 0.003); k.sweep(hl.catmull([(s * 0.262, 0.0125, 0.393), (s * 0.285, 0.0125, 0.430), (s * 0.290, 0.0140, 0.520), (s * 0.290, 0.0140, 0.648 + d)], 4), hl.rounded_rect(0.058, 0.026, 0.008, 3), "office_plastic", (1, 0, 0))
        o = softbox("arm", (0.088, 0.258, 0.026), 0.011, 0.045, 2, lambda P: np.stack([P[:, 0], P[:, 1], P[:, 2] - 0.010 * (np.abs(P[:, 1]) / 0.129) ** 3], 1), at=(s * 0.288, -0.020, 0.660 + d), rot=(0, 0, 4 * s)); k.add(o, "p_black")
        k.cyl(0.0060, 0.0040, (s * 0.3030 - 0.0040 * (s < 0), 0.0140, 0.560), "p_mid", "x", 0, 12)

def cushion(ctx):
    def form(P):
        x, y, z = P[:, 0] / 0.25, P[:, 1] / 0.235, P[:, 2]; up = np.clip(z / 0.032, 0, 1); q = P.copy()
        q[:, 2] += up * (0.014 * (1 - np.abs(x) ** 3) * (1 - np.abs(y) ** 3) - 0.0085 * np.exp(-((x / 0.42) ** 2 + ((y - 0.15) / 0.42) ** 2) * 1.6)) - 0.030 * np.clip((-P[:, 1] - 0.125) / 0.110, 0, 1) ** 2          # crown, the hollow of a person, front edge falls off
        q[:, 0] *= 1 - 0.05 * np.clip(y, 0, 1) ** 2; return q
    return softbox("cushion", (0.500, 0.470, 0.064), 0.022, 0.036, 2, form, ctx.mat("office_fabric"), None, (0, -0.012, SEAT - 0.0375), seed=4)

def net(ctx):
    P = np.array([(x, z) for x, z, _ in OUT]); c = np.array([0.0, 0.80]); n = len(P); rings = 9; V = [(0.0, float(back_y(0, 0.80)) - 0.002, 0.80)]; F = []
    for j in range(1, rings + 1):
        q = c + (P - c) * (j / rings); y = back_y(q[:, 0], q[:, 1]) + 0.006 * (1 - (j / rings) ** 2) - 0.002; V += [(float(a), float(b), float(d)) for a, b, d in zip(q[:, 0], y, q[:, 1])]                  # hangs 6 mm through in the middle: it has carried somebody
    for i in range(n): F.append([0, 1 + (i + 1) % n, 1 + i])
    for j in range(rings - 1):
        for i in range(n): a, b = 1 + j * n, 1 + (j + 1) * n; F.append([a + i, a + (i + 1) % n, b + (i + 1) % n, b + i])
    return np_mesh("net", V, F, [(V[i][0], V[i][2]) for f in F for i in f], ctx.mat("office_net"), None, 90)

def build(ctx, seed=0, spread=0.0):
    root = ctx.root("office_chair"); k = Kit(ctx, seed); base = hl.empty("star", (0, 0, 0), root, (0, 0, 17)); star(ctx, k); k.done("feet", base); ctx.hs(base, {"part": "star"}); castor(ctx, k); first = k.done("castor", base)
    for i in range(5):
        a = math.radians(90 + 72 * i); at = (R * math.cos(a), R * math.sin(a), 0.0730); turn = (35, -110, 160, 62, -20)[(i + seed) % 5]
        if i == 0: first.location = at; first.rotation_euler = (0, 0, math.radians(turn)); c = first
        else: c = hl.copy(first, at, (0, 0, turn))
        c.name = f"castor_{i}"; ctx.hs(c, {"part": "castor"})
    up = hl.empty("upper", (0, 0, 0), root); frame(ctx, k); k.done("frame", up); s = cushion(ctx); s.parent = up; ctx.hs(s, {"behavior": "seat", "soft": "chair"}); n = net(ctx); n.parent = up
    k.rod((0.070, -0.040, 0.398), (0.255, -0.060, 0.398), 0.0045, "steel_dark", 10); k.box((0.248, -0.082, 0.3945), (0.292, -0.042, 0.4015), "p_black", 0.003); l = k.done("lever", up, (0.080, -0.041, 0.398), pivot=(0.080, -0.041, 0.398)); ctx.hs(l, {"joint": "rotary", "axis": "-y", "min": 0, "max": 9, "feel": "lever_handle", "part": "lever", "name": "seat lever"}); ctx.col(l, (0.110, 0.040, 0.014), (0.160, -0.018, 0))
    ctx.hs(hl.empty("seat", (0, -0.020, SEAT - 0.004), up), {"seat": True, "eye": 0.74})
    ctx.hs(up, {"part": "upper", "min": -0.050, "max": 0.045})                             # no joint: a chair is one body one sits on, pushes and lifts; the behaviour moves this node and its boxes
    ctx.col(up, (0.490, 0.460, 0.070), (0, -0.012, 0.431)); ctx.col(up, (0.430, 0.040, 0.300), (0, 0.246, 0.720), (-3, 0, 0)); ctx.col(up, (0.400, 0.040, 0.180), (0, 0.308, 0.945), (-14, 0, 0))
    for q in (-1, 1): ctx.col(up, (0.088, 0.258, 0.030), (q * 0.288, -0.020, 0.655)); ctx.col(up, (0.030, 0.060, 0.250), (q * 0.290, 0.014, 0.520))
    for a in (0, 45): ctx.col(root, (0.480, 0.480, 0.064), (0, 0, 0.0320 + 0.0006 * (a > 0)), (0, 0, a))
    ctx.col(root, (0.080, 0.080, 0.300), (0, 0, 0.215)); return ctx.hs(root, {"prop": True, "mass": 14.5, "mat": "plastic", "collider": "compound", "casters": True, "name": "office chair", "behavior": "chair_office", "com": [0, 0, 0.22]})
