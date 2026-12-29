"""Porch chairs. kind: rocker (rocking chair 62 x 84 x 109 cm, seat 42 cm high in front; tone 0 painted like the swing, 1 the older one, bare wood gone grey, one slat replaced; it really rocks: it rests on two arcs of radius R under its centre of mass),
pad (tie-on cushion 42 x 40 x 5 cm, flattened in the middle, one tie undone; lies on the seat: SEAT = its place in the frame of the rocker and the tilt), table (round steel side table 42 cm, 47 high, faded teal, rust at the foot)."""
import math
import numpy as np
import hl
from out_kit import RAD, assembler, noise, turned
META = {"id": "lg_rocker", "size": [0.62, 0.86, 1.09], "room": "ext_house"}
R, YC = 1.05, 0.0650                                    # arc of the rockers; its lowest point lies under the centre of mass (0.36 above the floor)
SLOPE = 5.0                                             # the seat falls to the back by 5 degrees
def _arc(y): return R - math.sqrt(R * R - (y - YC) ** 2)
def _post(z): return 0.150 + 0.2222 * (z - 0.045)       # middle of the rear post at height z: 12.5 degrees
def _seat(y): return 0.418 - math.tan(RAD(SLOPE)) * (y + 0.290)          # upper side of the slats
SEAT = ((0.0, -0.055, _seat(-0.055) + 0.0008), -SLOPE)

def rocker(k, tone=0, **_):
    m = ("@ext_swing_paint", "@garage_lumber_old")[tone % 2]; r = k.r; Y = [YC + (i - 7.5) * 0.0573 for i in range(16)]          # the flat piece in the middle lies under the centre of mass: there it stands still
    for s in (-1, 1):
        x = s * 0.270; low = [(y, _arc(y)) for y in Y]; top = [(y, _arc(y) + (0.046 if -0.35 < y < 0.48 else 0.030)) for y in Y[::-1]]; k.extrude(m, low + top, 0.034, (x - 0.017, 0, 0), plane="yz", bev=0.0030, segs=2)
        c = k.extrude(m, low + top, 0.034, (x - 0.017, 0, 0), plane="yz", bev=0); k.col_of(c, n=99); k.parts.pop(); k.weights.pop(); hl.delete(c)          # collider with every corner of the arc
        z0 = _arc(-0.262) + 0.040; k.box(m, (0.034, 0.044, 0.632 - z0), (x, -0.262, (z0 + 0.632) / 2), bev=0.0035); k.col((0.034, 0.044, 0.632 - z0), (x, -0.262, (z0 + 0.632) / 2))          # front leg
        zb, zt = _arc(_post(0.055)) + 0.038, 1.085; k.extrude(m, [(_post(zb) - 0.022, zb), (_post(zb) + 0.022, zb), (_post(zt) + 0.017, zt), (_post(zt) - 0.017, zt)], 0.032, (x - 0.016, 0, 0), plane="yz", bev=0.0040, segs=2); L = (zt - zb) / math.cos(RAD(12.53)); k.col((0.032, 0.042, L), (x, _post((zb + zt) / 2), (zb + zt) / 2), (-12.53, 0, 0))          # rear post
        ya, yb = -0.330, _post(0.642) - 0.018; k.extrude(m, [(x - s * 0.026, yb), (x + s * 0.024, yb), (x + s * 0.030, -0.05), (x + s * 0.040, -0.24), (x + s * 0.034, ya + 0.012), (x + s * 0.010, ya), (x - s * 0.022, ya + 0.004), (x - s * 0.036, ya + 0.040), (x - s * 0.030, -0.08)][::s], 0.020, (0, 0, 0.632), bev=0.0050, segs=2); k.col((0.072, yb - ya, 0.020), (x + s * 0.002, (ya + yb) / 2, 0.642))          # arm
        a, b = -0.262, _post(0.36); k.box(m, (0.022, b - a, 0.055), (s * 0.243, (a + b) / 2, _seat((a + b) / 2) - 0.0180 - 0.0275 - 0.0004), (-SLOPE, 0, 0), bev=0.0025); k.rod(m, (x, -0.262, 0.170), (x, _post(0.150), 0.150), 0.0105, 10)          # side rail, stretcher
    for y, z in ((-0.262, 0.215), (_post(0.200), 0.200)): k.rod(m, (-0.262, y, z), (0.262, y, z), 0.0105, 10)
    n = 8; w = 0.056
    for i in range(n):          # seat slats lie on the rails between the legs
        y = -0.290 + w / 2 + i * 0.0655; k.box(m, (0.500, w, 0.018), (r.uniform(-0.0015, 0.0015), y, _seat(y) - 0.0090), (-SLOPE, 0, r.uniform(-0.25, 0.25)), bev=0.0035)
    k.box(m, (0.488, 0.018, 0.050), (0, -0.262, _seat(-0.262) - 0.018 - 0.027), bev=0.0025); d = 0.520; ym = -0.290 + d / 2; k.col((0.500, d, 0.018), (0, ym, _seat(ym) - 0.0090), (-SLOPE, 0, 0))
    for z, h, t in ((0.450, 0.055, 0.024), (1.030, 0.078, 0.024)): k.box(m, (0.510, t, h), (0, _post(z), z), (-12.53, 0, 0), bev=0.0050)
    for i in range(7):          # back slats, the third of the old chair is new wood
        x = -0.207 + 0.069 * i; z0, z1 = 0.470, 0.998; c = "@garage_lumber" if tone % 2 and i == 2 else m; k.box(c, (0.046, 0.012, (z1 - z0) / math.cos(RAD(12.53))), (x, _post((z0 + z1) / 2), (z0 + z1) / 2), (-12.53, 0, 0), bev=0.0030)
    k.col((0.510, 0.024, 0.640 / math.cos(RAD(12.53))), (0, _post(0.750), 0.750), (-12.53, 0, 0)); k.fx("seat", {"seat": True, "eye": 0.72, "name": "rocking chair"}, (0, -0.040, _seat(-0.04) + 0.004)); k.done(9.4 if tone % 2 else 10.2, "wood", "rocking chair", heavy=True, friction=0.75)

def pad(k, colour="#red_faded", **_):
    w, d, h = 0.420, 0.400, 0.046; s = k.seed; f = lambda P: np.stack([P[:, 0] * (1 + 0.02 * np.cos(P[:, 1] * 7)), P[:, 1], P[:, 2] * (0.62 + 0.38 * np.clip(np.hypot(P[:, 0] / 0.20, (P[:, 1] + 0.02) / 0.18), 0, 1) ** 2) * np.where(P[:, 2] > 0, 1, 0.55) + 0.0022 * noise(P, 9, s) * (P[:, 2] > 0)], 1)
    k.soft(colour, (w, d, h), (0, 0, 0), r=0.021, step=0.030, segs=3, deform=f, dens=0.06); k.sweep(colour, [(x, y, -0.002) for x, y in hl.rounded_rect(w * 1.006, d * 1.004, 0.030, 5)], hl.circle(0.0032, 6), closed=True, dens=0)          # piping round the edge
    for x, y in ((-0.09, 0.075), (0.10, 0.070), (-0.085, -0.090), (0.095, -0.085)): k.sphere("dark_grey", 0.0065, (x, y, 0.0125 + 0.0012), 8, scale=(1, 1, 0.5), dens=0)
    for i, p in enumerate(([(0.19, 0.19, -0.004), (0.207, 0.228, -0.008), (0.176, 0.254, -0.0105), (0.118, 0.262, -0.0105)], [(-0.19, 0.19, -0.004), (-0.212, 0.226, -0.008), (-0.236, 0.218, -0.0105), (-0.240, 0.168, -0.0105)])): k.tube(colour, p, 0.0030, 5, smooth=4, dens=0)          # both ties end on the last slat of the seat (it reaches to y 0.28 of this frame, 0.25 to each side)
    k.col((w - 0.02, d - 0.02, 0.026), (0, 0, 0.0005)); k.done(0.52, "fabric", "chair cushion", friction=0.8)

def table(k, **_):
    H, q = 0.470, 0.210; c = "#teal_faded"; k.lathe(c, [(0, H - 0.0140), (q - 0.012, H - 0.0140), (q - 0.0010, H - 0.0125), (q, H - 0.0080), (q, H - 0.0010), (q - 0.0012, H), (q - 0.0028, H - 0.0010), (q - 0.0036, H - 0.0095), (q - 0.0120, H - 0.0118), (0, H - 0.0118)], n=44, dens=7.0)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.35; u = lambda rr, z: (rr * math.cos(a), rr * math.sin(a), z); k.tube(c, [u(0.150, H - 0.0140), u(0.135, H - 0.090), u(0.105, 0.250), u(0.150, 0.080), u(0.188, 0.0075), u(0.205, 0.0075)], 0.0065, 8, smooth=5, dens=5.0); k.rod("steel_dark", u(0.186, 0.0075), u(0.208, 0.0075), 0.0072, 8, dens=0)          # rusty foot
        k.col((0.012, 0.012, 0.246), u(0.1475, 0.132), (0, -17.5, math.degrees(a))); k.col((0.034, 0.014, 0.0145), u(0.191, 0.00725), (0, 0, math.degrees(a)))
    k.tube(c, [(0.106 * math.cos(2 * math.pi * i / 24), 0.106 * math.sin(2 * math.pi * i / 24), 0.250) for i in range(24)], 0.0045, 6, closed=True, dens=5.0); [k.col((w, d, 0.030), (0, 0, H - 0.0268)) for w, d in ((0.386, 0.165), (0.165, 0.386), (0.297, 0.297))]; k.col((0.21, 0.21, 0.012), (0, 0, 0.250), kind="cylinder"); k.done(3.1, "metal_thin", "side table", com=(0, 0, 0.31))

build = assembler({"rocker": rocker, "pad": pad, "table": table})
