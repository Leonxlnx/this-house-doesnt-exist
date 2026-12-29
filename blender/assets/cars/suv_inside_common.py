"""Inside of the Brenner Vale (blender/assets/outside/car_suv.py): floor, dash board, steering wheel, console, seats, cargo space, ceiling, wipers, colliders and the places to sit.
c = the Suv object: c.main is what does not move, c.part() makes a moving part, c.col() a collider. Heights: carpet 0.335, seats 0.665, cargo floor 0.735."""
import math
import numpy as np
from cars_common import line, offset, panel, strip, ring_wall, loft, cap, box, cyl, ball, lathe, tube, sweep, prism, picture, smooth, unit, rounded, arc, rotm, RAD      # noqa: F401
import carfit_common as fit
from carfit_common import cushion_
import suv_cabin_common as cab
from suv_cabin_common import WHEEL, TILT, BACK, quad, flat, tray, plate, dash, steering, bead, mark, ribbon, seams      # noqa: F401

FLOOR, SEAT, CARGO, IN = 0.335, 0.665, 0.735, 0.115

def floor(c):
    p = c.main; X = [-0.785, -0.772, -0.735, -0.23, -0.19, -0.15, 0.0, 0.15, 0.19, 0.23, 0.735, 0.772, 0.785]; Z = [0.402, 0.350, 0.337, FLOOR, 0.355, 0.415, 0.430, 0.415, 0.355, FLOOR, 0.337, 0.350, 0.402]
    loft(p, np.array([[(x, y, z) for x, z in zip(X, Z)] for y in (-0.86, -0.45, -0.05, 0.35, 0.62)]), "c:pile", closed=False, toward=(0, 0, 1)); flat(p, [(-0.785, -0.862, FLOOR), (0.785, -0.862, FLOOR), (0.785, -1.030, 0.660), (-0.785, -1.030, 0.660)], (0, 0.89, 0.45), "c:pile"); flat(p, [(-0.80, -1.032, 0.650), (0.80, -1.032, 0.650), (0.80, -1.040, 1.050), (-0.80, -1.040, 1.050)], (0, 1, 0), "k:felt")
    flat(p, [(-0.80, 0.612, FLOOR), (0.80, 0.612, FLOOR), (0.80, 0.602, 0.540), (-0.80, 0.602, 0.540)], (0, -1, 0), "c:pile")
    with p.both(): flat(p, [(0.786, -1.05, FLOOR), (0.786, -0.89, FLOOR), (0.786, -0.89, 1.02), (0.786, -1.05, 1.02)], (-1, 0, 0), "k:trim_dark"); flat(p, [(0.786, -0.89, FLOOR), (0.786, -0.845, FLOOR), (0.786, -0.845, 0.640), (0.786, -0.89, 0.760)], (-1, 0, 0), "k:trim_dark")
    for x, y, w, d in ((0.470, -0.560, 0.44, 0.60), (-0.470, -0.560, 0.44, 0.60), (0.475, 0.355, 0.42, 0.34), (-0.475, 0.355, 0.42, 0.34)):          # carpet mats with a bound edge, straight in their clips
        o = rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 0.05); prism(p, o * (1 - 0.010 / w), 0.008, (x, y, FLOOR + 0.0015), "c:pile", r=0.002); tube(p, np.column_stack([o * (1 - 0.010 / w) + [x, y], np.full(len(o), FLOOR + 0.0062)]), 0.0042, "c:lea_stone", 6, closed=True); c.col((w - 0.03, d - 0.03, 0.020), (x, y, FLOOR - 0.0005), side=1)
        if y < 0: box(p, (0.150, 0.036, 0.0030), (x, y + d / 2 - 0.055, FLOOR + 0.0100), "c:lea_dark", 0.0012, seg=1); mark(p, "vale", 0.070, (x, y + d / 2 - 0.055, FLOOR + 0.0118), (-90, 0, 180)); [lathe(p, [(0.0, 0.0030), (0.0060, 0.0030), (0.0095, 0.0012), (0.0100, 0.0)], (x + u, y + d / 2 - 0.105, FLOOR + 0.0095), "k:button", "z", 14) for u in (-0.13, 0.13)]
    prism(p, rounded([(-0.040, -0.115), (0.040, -0.115), (0.040, 0.115), (-0.040, 0.115)], 0.012), 0.014, (0.690, -0.900, 0.420), "k:rubber", (63, 0, 0), r=0.004)          # foot rest on the slope of the toe board
    for part, x, y, z, w, h, nm in (("pedal_brake", 0.400, -0.835, 0.500, 0.092, 0.058, "brake pedal"), ("pedal_gas", 0.262, -0.848, 0.470, 0.052, 0.125, "gas pedal")):
        q = c.part(part, (x, y, z), {"joint": "press", "axis": "-y", "depth": 0.030, "name": nm, "feel": "button", "part": part}); R = (-24, 0, 0); box(q, (w, 0.010, h), (x, y - 0.002, z), "c:brushed", 0.004, R); n = 3 if h < 0.08 else 6          # metal plate with rubber ribs
        for k in range(n): box(q, (w - 0.016, 0.0052, h / n * 0.52), tuple(np.array((x, y, z)) + rotm(R) @ np.array([0, 0.0040, h * ((k + 0.5) / n - 0.5) * 0.92])), "k:rubber", 0.0018, R, seg=1)
        tube(q, smooth([(x, y - 0.008, z + h * 0.2), (x, y - 0.050, z + 0.11), (x + 0.010, y - 0.075, z + 0.24)], 4), 0.008, "k:gloss", 6)

def console(c):
    p = c.main; w, zt, y0, y1 = 0.118, 0.600, -0.585, -0.030; cup = [arc((x, -0.108), 0.0395, 0, 345, 23) for x in (0.047, -0.047)]; box_ = [rounded([(-0.088, -0.560), (0.088, -0.560), (0.088, -0.440), (-0.088, -0.440)], 0.018, 4)]
    with p.both(): loft(p, np.array([[(w + 0.004, y, 0.345), (w + 0.004, y, 0.560), (w, y, zt - 0.006), (w - 0.006, y, zt)] for y in (y0 - 0.03, -0.30, y1)]), "c:lea_dark", closed=False, toward=(1, 0, 0.2)); loft(p, np.array([[(w + 0.004, y, 0.345), (w + 0.004, y, 0.640), (w, y, 0.650), (w - 0.012, y, 0.652)] for y in (y1, 0.13, 0.285)]), "c:lea_dark", closed=False, toward=(1, 0, 0.2)); ribbon(p, [(w + 0.004, y, 0.552) for y in np.linspace(y0, y1, 11)], (1, 0, 0), "seam_dark", 0.0010)
    plate(p, rounded([(-w + 0.006, y0 - 0.03), (w - 0.006, y0 - 0.03), (w - 0.006, y1), (-w + 0.006, y1)], 0.0015, 1), [*cup, *box_], zt, "c:walnut")
    with p.both(): bead(p, [(w - 0.0065, y, zt + 0.0004) for y in np.linspace(y0 - 0.02, y1 - 0.001, 5)], 0.0017)
    for x in (0.047, -0.047): lathe(p, [(0.0395, 0.0), (0.0365, -0.062), (0.0, -0.062)], (x, -0.108, zt), "k:trim_dark", "z", 28, out=-1); lathe(p, [(0.0388, -0.002), (0.0390, 0.0018), (0.0410, 0.0026), (0.0432, 0.0018), (0.0436, 0.0)], (x, -0.108, zt), "c:brushed", "z", 40); lathe(p, [(0.0, 0.0008), (0.0350, 0.0008)], (x, -0.108, zt - 0.062), "k:rubber", "z", 24); [box(p, (0.0050, 0.0040, 0.018), (x + 0.0372 * math.cos(RAD(a)), -0.108 + 0.0372 * math.sin(RAD(a)), zt - 0.016), "k:rubber", 0.0018, (0, 0, a), seg=1) for a in (60, 180, 300)]          # soft fingers that hold the cup
    q = box_[0]; m = q.mean(0); f = lambda k, z: np.column_stack([m + (q - m) * k, np.full(len(q), z)]); loft(p, np.array([f(1, zt), f(0.96, zt - 0.040)]), "k:trim_dark", toward=lambda v: np.array([0, -0.5, 0.6]) - v); cap(p, f(0.96, zt - 0.040), (0, 0, 1), "k:rubber"); loft(p, np.array([f(1.028, zt), f(1.022, zt + 0.0020), f(1.0, zt + 0.0020), f(0.995, zt - 0.003)]), "c:brushed", crease=30, toward=lambda v: [0, 0, 1])
    flat(p, [(-w, y1, zt), (w, y1, zt), (w, y1, 0.652), (-w, y1, 0.652)], (0, -1, 0), "c:lea_dark"); flat(p, [(-w - 0.004, 0.285, 0.345), (w + 0.004, 0.285, 0.345), (w, 0.285, 0.652), (-w, 0.285, 0.652)], (0, 1, 0), "c:lea_dark"); cab.vent(p, 0.0, 0.2868, 0.575, 0.150, 0.046, 4, wheel=1); box(p, (0.090, 0.004, 0.026), (0, 0.2860, 0.505), "k:gloss", 0.003, seg=2); [box(p, (0.0128, 0.0022, 0.0048), (x, 0.2880, 0.505), "k:satin", 0.0018, seg=2) for x in (-0.022, 0.022)]
    tray(p, -0.094, 0.094, -0.012, 0.262, 0.450, 0.650, "k:felt"); L = 0.012; pl = [(-w + L, y1), (w - L, y1), (w - L, 0.285), (-w + L, 0.285)]; plate(p, pl, [rounded([(-0.094, -0.012), (0.094, -0.012), (0.094, 0.262), (-0.094, 0.262)], 0.0015, 1)], 0.652, "k:trim_dark")
    lid = c.part("armrest", (0.0, 0.282, 0.656), {"joint": "hinge", "axis": "-x", "min": 0, "max": 98, "name": "arm rest", "feel": "lid", "gravity": False, "mass": 1.1, "friction": 2.2, "damping": 3, "hold": 8, "part": "armrest"}); cushion_(lid, 0.232, 0.318, 0.034, (0.0, 0.122, 0.668), (0, 0, 0), "c:lea_dark", 0.0, 0, 24); c.col((0.22, 0.30, 0.03), (0, 0.13, 0.672), part=lid, side=1); box(lid, (0.050, 0.008, 0.008), (0, -0.0385, 0.668), "c:brushed", 0.003)
    for s in (1, -1): ribbon(lid, [(s * 0.074, 0.122 + y, 0.668 + float(cab.height(0.232, 0.318, 0.034, 0.0, 0.074, y))) for y in np.linspace(-0.136, 0.136, 11)], (s * 0.10, 0, 1), "seam_dark", 0.0012)
    # gear selector: P is in front
    sh = c.part("shifter", (0.0, -0.300, 0.560), {"joint": "rotary", "axis": "-x", "min": -14, "max": 14, "name": "gear selector", "feel": "knob_click", "detents": [-14, -7, 0, 7, 14], "start": -14, "friction": 2.0, "hand": 30, "part": "shifter"}); lathe(sh, [(0.0085, 0.030), (0.0075, 0.085)], (0, -0.300, 0.560), "k:chrome", "z", 16); rg = lambda z, a, b, o, n=25: [(a * math.cos(t), -0.300 + o + b * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, n)[:-1]]; loft(sh, np.array([rg(*q) for q in ((0.640, 0.011, 0.012, 0), (0.655, 0.021, 0.027, 0.002), (0.675, 0.0242, 0.0342, 0.004), (0.6845, 0.0236, 0.0336, 0.004))]), "c:lea_dark", crease=60); loft(sh, np.array([rg(*q) for q in ((0.6845, 0.0240, 0.0340, 0.004), (0.6885, 0.0236, 0.0336, 0.004), (0.6930, 0.0195, 0.0290, 0.004), (0.6950, 0.012, 0.019, 0.003))]), "c:brushed", caps=(False, True), crease=60); box(sh, (0.004, 0.015, 0.011), (0.0232, -0.292, 0.672), "k:satin", 0.0015)
    loft(p, np.array([rg(zt + 0.0002, 0.0475, 0.0695, 0), rg(zt + 0.0022, 0.0460, 0.0680, 0), rg(zt + 0.0022, 0.0420, 0.0640, 0)]), "c:brushed", crease=30); loft(p, np.array([rg(*q) for q in ((zt + 0.0015, 0.0425, 0.0645, 0), (zt + 0.009, 0.0330, 0.0500, 0), (zt + 0.0095, 0.0280, 0.0430, 0), (zt + 0.017, 0.0195, 0.0310, 0), (zt + 0.0175, 0.0165, 0.0260, 0), (zt + 0.024, 0.0115, 0.0180, 0))]), "c:lea_dark", crease=60); box(p, (0.042, 0.110, 0.0016), (0.082, -0.300, zt + 0.0004), "k:gloss", 0.0006, seg=1); picture(p, "shift", 0.034, 0.098, (0.082, -0.300, zt + 0.0014), (-90, 0, 180))

def seat(c, x, y, s):
    """Front seat, stone leather with a perforated middle. The side towards the door is worn."""
    p = c.main
    for dx in (-0.205, 0.205): box(p, (0.034, 0.470, 0.026), (x + dx, y - 0.01, FLOOR + 0.013), "k:steel", 0.004, seg=1)
    box(p, (0.440, 0.470, 0.170), (x, y + 0.005, 0.446), "k:trim_dark", 0.03, seg=2, taper=(1.10, 1.02)); cushion_(p, 0.485, 0.520, 0.092, (x, y - 0.010, 0.560), (-5, 0, 0), "c:hide", 0.034, 0, 26); cushion_(p, 0.270, 0.440, 0.098, (x, y - 0.020, 0.5605), (-5, 0, 0), "c:perf", 0.0, 0, 18); seams(p, (x, y - 0.010, 0.560), (-5, 0, 0), 0.485, 0.520, 0.092, 0.034, 0.137, (0.270, 0.440, 0.0985, -0.010), (-0.130, -0.040, 0.050, 0.140))
    B = (x, y + 0.350, 0.945); cushion_(p, 0.490, 0.610, 0.088, B, (68, 0, 0), "c:hide", 0.040, 0, 26); cushion_(p, 0.255, 0.470, 0.093, (x, y + 0.342, 0.925), (68, 0, 0), "c:perf", 0.0, 0, 18); seams(p, B, (68, 0, 0), 0.490, 0.610, 0.088, 0.040, 0.130, (0.255, 0.470, 0.0935, -0.025), (-0.190, -0.105, -0.020, 0.065, 0.150))
    with p.fr(B, (68, 0, 0)):
        box(p, (0.440, 0.540, 0.030), (0, 0.0, -0.036), "k:trim_dark", 0.014, seg=2); box(p, (0.330, 0.230, 0.010), (0, -0.090, -0.054), "c:hide", 0.004, seg=2); tube(p, [(-0.160, 0.028, -0.0605), (0.0, 0.024, -0.0610), (0.160, 0.028, -0.0605)], 0.0035, "k:stitch", 6)          # map pocket
        for q in (-0.070, 0.070): cyl(p, 0.0055, 0.120, (q, 0.285, 0.030), "k:chrome", "y", 10)
        cushion_(p, 0.262, 0.190, 0.060, (0, 0.455, 0.030), (4, 0, 0), "c:hide", 0.010, 0, 22)
    side = 1 if x > 0 else -1; box(p, (0.022, 0.340, 0.075), (x + side * 0.248, y + 0.02, 0.500), "k:trim_dark", 0.008); box(p, (0.012, 0.085, 0.014), (x + side * 0.262, y - 0.03, 0.512), "k:satin", 0.004); box(p, (0.012, 0.016, 0.050), (x + side * 0.262, y + 0.055, 0.520), "k:satin", 0.004)
    box(p, (0.020, 0.026, 0.115), (x - side * 0.251, y + 0.150, 0.600), "k:button", 0.006, (-14, 0, 0)); box(p, (0.014, 0.018, 0.004), (x - side * 0.251, y + 0.1635, 0.6570), "k:red_cap", 0.0015, (-14, 0, 0))
    c.col((0.50, 0.50, 0.27), (x, y - 0.01, SEAT - 0.135), side=1); c.col((0.46, 0.085, 0.60), (x, y + 0.350, 0.955), (-22, 0, 0), side=1)
def belt(p, P, mat="k:belt", w=0.047, up=(1, 0, 0)): sweep(p, P, [(-w / 2, 0), (w / 2, 0), (w / 2, 0.0014), (-w / 2, 0.0014)], mat, up=up, crease=30)
def seats(c):
    p = c.main; seat(c, 0.385, 0.020, 1); seat(c, -0.385, -0.035, -1); S = c.b.S
    with p.both():                                                        # front belts, rolled up along the pillar
        x = lambda z: float(S.pos(np.array([[0.235, z]]), IN)[0, 0]); P = [(x(z) - 0.010 - 0.006 * math.sin(k), 0.250, z) for k, z in enumerate(np.linspace(1.340, 0.560, 7))]; belt(p, np.array(P + [(x(0.45) - 0.016, 0.262, 0.450)]), up=(-1, 0, 0)); box(p, (0.020, 0.060, 0.115), (x(1.34) - 0.008, 0.250, 1.345), "c:cloth", 0.007); box(p, (0.012, 0.062, 0.030), (x(0.93) - 0.017, 0.250, 0.930), "k:satin", 0.004); box(p, (0.010, 0.040, 0.034), (x(0.93) - 0.020, 0.250, 0.900), "k:button", 0.004)
    # back seat: one cushion, back in two parts that fold
    y = 0.860; box(p, (1.240, 0.470, 0.215), (0, y + 0.02, 0.440), "k:trim_dark", 0.02); cushion_(p, 1.246, 0.520, 0.092, (0, y, 0.560), (-6, 0, 0), "c:hide", 0.0, 0, 30)
    for x, w in ((0.395, 0.340), (-0.395, 0.340), (0.0, 0.240)): cushion_(p, w, 0.440, 0.098, (x, y - 0.010, 0.5605), (-6, 0, 0), "c:perf" if x else "c:hide", 0.012, 0, 18)
    c.col((1.24, 0.50, 0.27), (0, y - 0.01, SEAT - 0.135), side=1); T = 66;
    with p.both(): box(p, (0.157, 0.360, 0.440), (0.7065, 1.075, 0.580), "k:trim_dark", 0.030, seg=3)          # trim over the wheel house beside the seat
    c.col((0.157, 0.360, 0.440), (0.7065, 1.075, 0.580)); B = (0, y + 0.345, 0.930)
    for tag, x, w, heads, side in (("bench_l", 0.4225, 0.395, (0.418,), "left"), ("bench_r", -0.2100, 0.820, (-0.418, 0.0), "right")):
        q = c.part(tag, (x, y + 0.265, 0.640), {"joint": "hinge", "axis": "x", "min": 0, "max": 66, "name": f"rear seat back, {side} side", "feel": "generic", "mass": 9 if w < 0.5 else 14, "friction": 9, "damping": 9, "hold": 40, "stop": 0.05, "part": tag})
        O = (x, B[1], B[2]); cushion_(q, w, 0.590, 0.084, O, (T, 0, 0), "c:hide", 0.0, 0, 26)
        with q.fr(O, (T, 0, 0)):
            box(q, (w - 0.02, 0.560, 0.022), (0, 0, -0.040), "k:carpet", 0.006, seg=1)
            for hx in heads:
                cushion_(q, 0.330 if hx else 0.215, 0.450, 0.090, (hx - x, -0.020, 0.0005), (0, 0, 0), "c:perf" if hx else "c:hide", 0.012, 0, 18); cushion_(q, 0.240 if hx else 0.200, 0.135 if hx else 0.100, 0.052, (hx - x, 0.375 if hx else 0.340, 0.020), (4, 0, 0), "c:hide", 0.006, 0, 20)
                for d in (-0.055, 0.055): cyl(q, 0.005, 0.090, (hx - x + d, 0.262, 0.020), "k:chrome", "y", 8)
        R = rotm((T - 90, 0, 0)); c.col((w - 0.02, 0.085, 0.58), tuple(np.array(O) + R @ np.array([0, -0.02, 0])), (T - 90, 0, 0), part=q, side=1)
    for x in (0.205, 0.095, -0.150): box(p, (0.030, 0.046, 0.020), (x, y + 0.160, 0.650), "k:button", 0.005, (24, 0, 0)); box(p, (0.018, 0.004, 0.012), (x, y + 0.138, 0.656), "k:red_cap", 0.001, (24, 0, 0))
    with p.both(): belt(p, np.array([(0.655, 1.345, 1.340), (0.662, 1.330, 1.150), (0.668, 1.290, 0.960), (0.668, 1.235, 0.800)]), up=(-1, 0, 0))

def cargo(c):
    p, sh, b, D = c.main, c.sh, c.b, c.sh.D; box(p, (1.56, 1.082, 0.030), (0, 1.724, CARGO - 0.015), "k:carpet", 0.004, seg=1); box(p, (1.150, 0.105, 0.026), (0, 2.300, 0.7415), "k:trim_dark", 0.008); box(p, (0.62, 0.004, 0.0008), (0, 1.80, CARGO + 0.0004), "k:gap", 0.0002, seg=1); box(p, (0.105, 0.030, 0.005), (0, 1.830, CARGO + 0.001), "k:button", 0.002)          # lid of the spare wheel well with its finger pull
    R, L = sh.outline("quarter"); H = line(("g", sh.window("q")), hole=True, step=0.10); I = offset(L, 0.004, "gs"); lo, up = sh.halves(I, 0.0)
    with p.both():
        box(p, (0.235, 0.565, 0.085), (0.700, 1.4825, 0.7775), "k:carpet", 0.030, seg=2); panel(p, R, lo, "k:trim_dark", step=(0.16, 0.12), lift=-0.095, inside=True); panel(p, R, up, "c:cloth", [H], step=(0.14, 0.09), lift=-0.095, inside=True); ring_wall(p, R, H, 0.004, H, 0.095, "k:trim_light", "out"); box(p, (0.030, 0.075, 0.075), (0.735, 1.430, 1.030), "k:trim_dark", 0.010)
    cyl(p, 0.030, 1.400, (-0.700, 1.430, 1.030), "k:trim_dark", "x", 14, bev=0.004); box(p, (1.360, 0.016, 0.006), (0, 1.466, 1.028), "k:satin", 0.002, seg=1); flat(p, [(-0.66, 1.452, 1.036), (0.66, 1.452, 1.036), (0.66, 1.462, 1.031), (-0.66, 1.462, 1.031)], (0, 0.2, 1), "k:felt")          # roller of the cargo cover, rolled up
    tube(p, [(0.665, 1.90, 0.780), (0.640, 1.90, 0.792), (0.640, 1.94, 0.792), (0.665, 1.94, 0.780)], 0.004, "k:chrome", 6); c.col((1.55, 1.10, 0.42), (0, 1.720, CARGO - 0.21), side=1); c.col((0.235, 0.565, 0.085), (0.700, 1.4825, 0.7775))

def ceiling(c):
    p, sh, b, D = c.main, c.sh, c.b, c.sh.D; T, L = sh.outline("roof"); A, LC = sh.outline("cant"); d = 0.045
    with p.both():
        panel(p, T, L, "c:cloth", step=(0.16, 0.14), lift=-d, inside=True); panel(p, A, LC, "c:cloth", step=(0.12, 0.035), lift=-d, inside=True); hd = D["hd"]; q = T.inv(hd); strip(p, T.pos(q, 0.006), T.pos(q + [0, 0.012], d + 0.002), "c:cloth", (0, -1, -0.4), closed=False); k = A.inv(D["k_w"]); foot = lambda Q: np.vstack([Q[:1] + [0.0, -0.060, -0.040], Q]); strip(p, foot(A.pos(k, 0.006)), foot(A.pos(k, d + 0.001)), "c:cloth", (-1, 0.2, -0.2), closed=False); re = T.inv(D["re"]); strip(p, T.pos(re, 0.050), T.pos(re - [0, 0.01], 0.086), "k:trim_light", (0, 1, -0.4), closed=False)
        for y in (0.02, 0.86): P = T.pos(np.array([[0.560, y - 0.085], [0.560, y + 0.085]]), d) ; tube(p, smooth([P[0], P[0] + [0.004, 0.012, -0.030], P[1] + [0.004, -0.012, -0.030], P[1]], 5), 0.0075, "k:trim_light", 8)          # grab handles
    cl = lambda x, y, e=0.0: T.pos(np.array([[abs(x), y]]), d + e)[0] * [1 if x >= 0 else -1, 1, 1]
    for s, tag, nm in ((1, "visor_l", "sun visor"), (-1, "visor_r", "sun visor, right side")):
        x = 0.360 * s; y0 = -0.150; O = cl(x, y0, 0.014); v = c.part(tag, tuple(O), {"joint": "hinge", "axis": "-x", "min": 0, "max": 112, "name": nm, "feel": "lid", "gravity": False, "mass": 0.35, "friction": 2.4, "damping": 1.2, "latch": False, "part": tag}, rot=(0, 6.2 * s, 0)); e = cl(x, y0 + 0.165, 0.014); tilt = math.degrees(math.atan2(e[2] - O[2], 0.165))
        with v.fr(O, (tilt, 6.2 * s, 0)): prism(v, rounded([(-0.180, -0.004), (0.180, -0.004), (0.180, 0.150), (0.120, 0.165), (-0.120, 0.165), (-0.180, 0.150)], 0.018), 0.018, (0, 0, -0.012), "k:headliner", r=0.006, seg=2); picture(v, "airbag", 0.140, 0.045, (0.045 * s, 0.108, 0.0064), (-90, 0, 0)); cyl(v, 0.0045, 0.030, (0.180 * s - (0.030 if s < 0 else 0), 0.0, -0.003), "k:trim_light", "x", 8)
        if s > 0:          # the opener of the garage door on its spring clip, where every driver has it: 36 x 58 mm, one big key and a small lamp
            F = (tilt, 6.2 * s, 0); U = (-0.118, 0.118, -0.0125)
            with v.fr(O, F):
                box(v, (0.036, 0.058, 0.0135), np.add(U, (0, 0, -0.0072)), "k:plastic", 0.0045, seg=3); box(v, (0.0365, 0.0585, 0.0008), np.add(U, (0, 0, -0.0076)), "k:gap", 0.0002, seg=1); cyl(v, 0.0013, 0.0012, np.add(U, (0.011, 0.022, -0.0148)), "k:button", "z", 10)
                loft(v, np.array([[(U[0] + x, y, z) for y, z in ((0.108, -0.0132), (0.150, -0.0136), (0.1665, -0.0110), (0.1700, -0.0030), (0.1665, 0.0060), (0.150, 0.0078), (0.112, 0.0068))] for x in (-0.009, 0.009)]), "k:steel", closed=False, toward=lambda m: m - [U[0], 0.140, -0.003]); loft(v, np.array([[(U[0] + x, y, z) for y, z in ((0.108, -0.0126), (0.150, -0.0130), (0.1660, -0.0106), (0.1693, -0.0030), (0.1660, 0.0055), (0.150, 0.0072), (0.112, 0.0062))] for x in (-0.009, 0.009)]), "k:steel", closed=False, toward=lambda m: [U[0], 0.140, -0.003] - m)
            K = O + rotm(F) @ np.add(U, (0, -0.006, -0.0150)); rk = c.part("remote", tuple(K), {"joint": "press", "axis": "z", "depth": 0.0014, "name": "garage remote", "feel": "button", "part": "remote"}, v)
            with rk.fr(O, F): box(rk, (0.026, 0.030, 0.0040), np.add(U, (0, -0.006, -0.0143)), "k:button", 0.0014, seg=2); box(rk, (0.012, 0.0014, 0.0006), np.add(U, (0, -0.006, -0.0163)), "k:white", 0.0002, seg=1)
    O = cl(0.0, -0.060); box(p, (0.150, 0.210, 0.030), O + [0, 0, -0.010], "k:trim_light", 0.010, seg=3); dl = c.part("dome", tuple(O + [0, 0.045, -0.0255]), {"joint": "press", "axis": "z", "depth": 0.0025, "name": "reading light", "feel": "button", "part": "dome"}, group="car_suv_dome"); box(dl, (0.105, 0.052, 0.008), O + [0, 0.045, -0.0265], "cars_glow_white", 0.003); picture(p, "roofkeys", 0.092, 0.0414, O + [0, -0.045, -0.0254], (90, 0, 180))
    cab.glass_edge(c); cab.mirror_inside(c)

WIPE = (("wiper_l", (0.60, -1.000), (0.22, -0.962), [(-0.09, -0.999), (0.52, -0.926)], 87), ("wiper_r", (-0.07, -1.010), (-0.42, -0.930), [(-0.67, -0.870), (-0.17, -0.975)], 74))          # part, foot, end of the arm, blade, sweep in degrees
def wipers(c, n=14):
    """Both arms turn about their foot. The glass bends sideways, so a plain hinge would lift the blade 4 cm off: for n + 1 angles the turn that lays arm and blade onto the glass best is written into hs "table"
    (quaternions x, y, z, w in the axes of three.js); car.js goes through that table."""
    T, b = c.b.T, c.b; k = 0.845; worst = 0.0                             # k: cosine of the slope of the glass, so that the arm keeps its length in the flat map
    for tag, base, tip, blade, sweep in WIPE:
        O = T.pos(np.array([base]))[0]; q = np.array([tip, *blade, (np.array(blade[0]) + blade[1]) / 2]); d = (q - base) / [1, k]; P0 = T.pos(q) - O; N0 = b.normal(T.pos(q)) * 0.15; table = []
        for i in range(n + 1):
            a = -RAD(sweep * i / n); r = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); m = (d @ r.T) * [1, k] + base; S = T.pos(m); P1, N1 = S - O, b.normal(S) * 0.15; U, _, V = np.linalg.svd(np.concatenate([P0, N0]).T @ np.concatenate([P1, N1])); R = V.T @ np.diag([1, 1, np.linalg.det(V.T @ U.T)]) @ U.T
            off = ((P0 @ R.T - P1) * b.normal(S)).sum(1); worst = max(worst, float(np.abs(off).max())); w = math.sqrt(max(0.0, 1 + np.trace(R))) / 2; x, y, z = (R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w); table.append([round(float(v), 5) for v in (x, z, -y, w)])
        g = c.part(tag, tuple(O), {"part": tag, "table": table}); fit.wiper(c.sh, g, T, base, tip, blade)
    c.wiper_error = worst

def places(c):
    for tag, x, y in (("seat_driver", 0.385, 0.115), ("seat_passenger", -0.385, 0.060), ("seat_rear", 0.420, 0.960)): c.part(tag, (x, y, SEAT), {"seat": True, "eye": 0.70 if y < 0.5 else 0.68, "soft": "chair", "name": "seat", "part": tag})
    c.part("eye_head", (0.0, -2.36, 0.84), {"part": "eye_head"}); c.part("eye_dome", (0.0, 0.10, 1.50), {"part": "eye_dome"}); c.part("horn_at", (0.0, -2.05, 0.50), {"part": "horn_at"}); c.part("motor_at", (0.0, -1.62, 0.70), {"part": "motor_at"}); c.part("radio_at", (0.0, -0.60, 0.70), {"part": "radio_at"})
    c.col((1.52, 0.36, 0.42), (0, -0.790, 0.835), side=1); c.col((0.236, 0.560, 0.205), (0, -0.310, 0.435), side=1); c.col((0.236, 0.310, 0.110), (0, 0.130, 0.395), side=1); c.col((0.022, 0.310, 0.202), (0.107, 0.130, 0.551)); c.col((0.190, 0.018, 0.202), (0, -0.021, 0.551), side=1); c.col((0.190, 0.022, 0.202), (0, 0.274, 0.551), side=1)          # bin under the arm rest
    c.col((0.172, 0.116, 0.022), (0, -0.500, 0.549), side=1); c.col((0.236, 0.280, 0.062), (0, -0.300, 0.569), side=1); c.col((0.030, 0.150, 0.062), (0.103, -0.515, 0.569))          # tray in front, plate round the selector
    for s in (1, -1): c.col((0.012, 0.090, 0.062), (0.047 * s + 0.0445 * s, -0.108, 0.569), side=1)
    c.col((0.090, 0.012, 0.062), (0.047, -0.154, 0.569)); c.col((0.090, 0.012, 0.062), (0.047, -0.062, 0.569))

def inside(c): floor(c); dash(c); steering(c); console(c); seats(c); cargo(c); ceiling(c); wipers(c); places(c)
