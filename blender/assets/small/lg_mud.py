"""What waits in the mud hall. kind: boot (four of Biscuit against salt and hot asphalt, red nylon, rubber sole, a strap; he hates them; pose 0 stands, the shaft sunk in; 1 lies on its side, flat; 2 stands and leans, strap open; right = the ring on the other side),
lunchbox (Theo's camp lunch bag 240 x 130 x 190, orange with green piping, zip open, lid thrown back, an ice pack in it; NOTE = where Mom's note lies), sunscreen (tube of Shoreline SPF 50 on its cap, half empty, squeezed flat at the end).
Origin: middle of the footprint, front (toe) to -Y."""
import math
import hl
from out_kit import RAD, assembler, noise, np, ring_xy, turned
META = {"id": "lg_mud", "size": [0.065, 0.077, 0.118], "room": "f1_mudhall"}
NOTE = (0.018, -0.020, 0.0650)                            # on top of the ice pack

def boot(k, pose=0, right=False, **_):
    s = -1 if right else 1; f = 0.80 if pose == 1 else 1.0; red, dk = "red", "rubber"
    S = [(0.058, 0.068, 0.0060, 0.0), (0.062, 0.072, 0.0160, 0.0), (0.060, 0.070, 0.0300, 0.001), (0.052, 0.060, 0.0440, 0.004), (0.046, 0.051, 0.0580, 0.007), (0.046, 0.050, 0.0740, 0.008), (0.050, 0.054, 0.0920, 0.009), (0.055, 0.060, 0.1100, 0.010), (0.056, 0.061, 0.1160, 0.010)]
    O_ = [ring_xy(w * f, d, z, None, 6, 0, y) for w, d, z, y in S]; I = [ring_xy(w * f - 0.005, d - 0.005, z + (0.0008 if i == len(S) - 1 else 0), None, 6, 0, y) for i, (w, d, z, y) in reversed(list(enumerate(S))) if z > 0.02]; k.loft(red, O_ + I, angle=70, dens=0.35)
    fold = lambda P: P + np.stack([0.0016 * noise(P, 55, k.seed + 3) + (0.010 * s * np.clip((P[:, 2] - 0.070) / 0.046, 0, 1) ** 2 if pose == 2 else 0), 0.0016 * noise(P[:, ::-1], 48, k.seed + 9), -(0.016 if pose == 0 else 0.004) * np.clip((P[:, 2] - 0.066) / 0.05, 0, 1) * (0.5 + 0.5 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 2 + k.seed))], 1)
    k.bend(fold); k.loft(dk, [ring_xy(w * f, d, z, None, 6, 0, y) for w, d, z, y in ((0.052, 0.062, 0.0, 0.0), (0.0600, 0.070, 0.0022, 0.0), (0.0645, 0.0750, 0.0100, 0.0), (0.0640, 0.0745, 0.0150, 0.0), (0.0630, 0.0730, 0.0162, 0.0))], angle=60, dens=1.0)          # sole goes up the sides
    for y in (-0.018, 0.0, 0.018): k.box(dk, (0.030 * f, 0.006, 0.0020), (0, y, 0.0002), bev=0.0006, segs=1)          # tread
    w, d = 0.0485 * f, 0.0530; a0, a1 = (-40, 285) if pose != 2 else (20, 250); A = [RAD(a0 + (a1 - a0) * i / 22) for i in range(23)]; P = [((w / 2 + 0.0008) * math.cos(a), 0.0075 + (d / 2 + 0.0006) * math.sin(a), 0.0645) for a in A]
    if pose == 2: x, y, z = P[-1]; P += [(x + 0.004, y - 0.012, z - 0.002), (x + 0.012, y - 0.026, z - 0.010), (x + 0.018, y - 0.034, z - 0.024)]          # the strap hangs open
    k.sweep("grey", P, hl.rounded_rect(0.0016, 0.0170, 0.0006, 2), dens=0.3); k.box("chrome", (0.003, 0.012, 0.0195), (s * (w / 2 + 0.0024), 0.0075, 0.0645), bev=0.0010, segs=1, dens=0.5)          # strap with its ring
    if pose == 1: k.turn(turned(0, 90 * s, 0)); k.turn(hl.Matrix.Translation((-s * 0.058, 0, 0)))
    k.done(0.036, "fabric", "dog boot", collider="hull", rest="lie" if pose == 1 else "drop", friction=0.8)

def lunchbox(k, **_):
    """Insulated bag: a soft box with walls of 8 mm, silver inside. The lid hangs back over the rear edge, the handle has fallen to the front."""
    w, d, h, t = 0.240, 0.130, 0.150, 0.008; c, g = "orange", "green"; s = k.seed
    S = [(w - 0.020, d - 0.020, 0.0, 0.020), (w - 0.004, d - 0.004, 0.006, 0.024), (w, d, 0.050, 0.026), (w - 0.002, d + 0.004, 0.110, 0.026), (w - 0.006, d + 0.002, h, 0.026)]; out = [ring_xy(a, b, z, r, 4) for a, b, z, r in S]; ins = [ring_xy(a - 2 * t, b - 2 * t, max(z, 0.010) + (0.0016 if i == 4 else 0), max(r - t, 0.004), 4) for i, (a, b, z, r) in reversed(list(enumerate(S)))]; out = [[(0, 0, 0)] * len(out[0])] + out; ins = ins + [[(0, 0, 0.010)] * len(ins[0])]          # both skins are closed below only: the ring in one point is the floor, the top stays open
    soft = lambda P: P + np.stack([0.0022 * noise(P, 16, s + 1), 0.0030 * noise(P[:, ::-1], 14, s + 2) - 0.004 * np.sin(P[:, 0] / w * math.pi + math.pi / 2) * np.sign(P[:, 1]) * np.clip(P[:, 2] / h, 0, 1) * 0.6, 0.0014 * noise(P, 18, s + 5) * (P[:, 2] > 0.02)], 1)
    k.loft(c, out, caps=False, angle=60, dens=0.25); k.bend(soft); k.loft("grey", ins, caps=False, angle=60, dens=0.02); o = k.parts[-1]; o.data.flip_normals(); k.bend(soft)          # the inside is a second skin that looks inwards
    rim = [(x, y, z + 0.0008) for x, y, z in ring_xy(w - 0.006 - t, d + 0.002 - t, h, 0.024, 4)]; k.sweep(c, rim, hl.rounded_rect(t + 0.0016, 0.0050, 0.002, 2), closed=True, dens=0.3); k.sweep("black", [(x * 1.026, y * 1.045, z - 0.006) for x, y, z in rim], hl.rounded_rect(0.0030, 0.0070, 0.001, 1), closed=True, dens=0)          # rim, open zip
    lid = lambda P: np.stack([P[:, 0], d / 2 + 0.0035 + 0.018 * np.sin(np.clip((P[:, 1] + d / 2) / d, 0, 1) * math.pi * 0.62), h + 0.004 - (P[:, 1] + d / 2) * 0.93 + 0.0], 1) + np.stack([0 * P[:, 0], P[:, 2] * 0.95, P[:, 2] * 0.25], 1)
    k.soft(c, (w - 0.012, d, 0.012), (0, 0, 0), r=0.0050, step=0.014, segs=2, deform=lid, dens=0.25)          # the lid hangs down behind
    k.box(g, (w - 0.060, 0.0014, 0.030), (0, -d / 2 - 0.0008, 0.075), (0, 0, 0), bev=0.0006, segs=1, dens=0); k.text("cream", "THEO", 0.0210, (0, -d / 2 - 0.0017, 0.075), (90, 2.0, 0), 0.0002)
    k.tube(g, [(-0.070, -d / 2 + 0.002, 0.118), (-0.064, -d / 2 - 0.014, 0.112), (-0.035, -d / 2 - 0.021, 0.094), (0.0, -d / 2 - 0.022, 0.089), (0.040, -d / 2 - 0.020, 0.096), (0.067, -d / 2 - 0.013, 0.113), (0.070, -d / 2 + 0.002, 0.118)], 0.0050, 7, smooth=4, dens=0.4)
    k.box("sky", (0.165, 0.092, 0.028), (0.014, -0.004, 0.0500), (0, 0, 4), bev=0.0090, segs=3, dens=1.0); k.box("white", (0.075, 0.050, 0.0006), (0.014, -0.004, 0.0643), (0, 0, 4), bev=0, dens=0); k.box("kraft_paper", (0.185, 0.094, 0.026), (0, 0, 0.0232), (0, 0, -2), bev=0.004, dens=0.15)          # ice pack, a flat paper bag below it
    k.tub(w - 0.004, d + 0.002, h, 0.010, 0.010); k.col((0.185, 0.094, 0.054), (0.006, 0, 0.037)); k.col((w - 0.016, 0.018, 0.112), (0, d / 2 + 0.018, 0.092)); k.done(0.62, "fabric", "lunch bag", friction=0.7, inside=["stone", "wrapper"])          # what he takes out of it: the wrapper of the bar, a stone

def sunscreen(k, **_):
    """Tube 52 wide, 150 high, stands on its cap: round at the cap, flat at the crimped end."""
    P = [ring_xy(0.034, 0.033, 0.022, None, 6), ring_xy(0.046, 0.034, 0.028, None, 6), ring_xy(0.0485, 0.031, 0.050, None, 6), ring_xy(0.0500, 0.021, 0.085, None, 6, 0.0, 0.001), ring_xy(0.0520, 0.011, 0.118, None, 6, 0.0, 0.002), ring_xy(0.0530, 0.0030, 0.142, None, 6, 0.0, 0.003), ring_xy(0.0530, 0.0026, 0.151, None, 6, 0.0, 0.003)]
    k.loft("orange", P, angle=60, dens=0.6); k.bend(lambda Q: Q + np.stack([0 * Q[:, 0], 0.0016 * noise(Q, 30, k.seed + 1), 0 * Q[:, 0]], 1)); k.lathe("white", [(0, 0), (0.0205, 0), (0.0215, 0.001), (0.0215, 0.021), (0.0205, 0.0225), (0, 0.0225)], n=26)
    f = lambda z: -(np.interp(z, [0.028, 0.050, 0.085, 0.118], [0.0170, 0.0155, 0.0095, 0.0035])) - 0.0010; k.text("white", "SHORELINE", 0.0062, (0, f(0.088), 0.088), (73, 0, 0), 0.0002); k.text("white", "50", 0.0160, (0, f(0.062) - 0.0004, 0.062), (76, 0, 0), 0.0002); k.tube("white", [(-0.017, f(0.043) + 0.0024, 0.040), (-0.008, f(0.044) - 0.0002, 0.045), (0.002, f(0.041) - 0.0002, 0.040), (0.010, f(0.044) + 0.0002, 0.045), (0.018, f(0.042) + 0.0028, 0.041)], 0.0008, 4, smooth=3, dens=0)
    k.col((0.042, 0.036, 0.080), (0, 0, 0.040)); k.col((0.052, 0.014, 0.072), (0, 0.001, 0.115)); k.done(0.098, "plastic", "sunscreen", com=(0, 0, 0.045))

build = assembler({"boot": boot, "lunchbox": lunchbox, "sunscreen": sunscreen})
