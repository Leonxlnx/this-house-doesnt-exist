"""Medicine and first aid out of a drawer. kind: plasters (box, stands, lid open), plasters_flat (box lies), strip (one plaster in its paper, n), blister (used, two pockets empty), syrup (brown bottle), pain, allergy (flat boxes, lie), ointment (tube, pressed),
drops (bag of throat drops), bandage (elastic roll, lies), thermometer, vitamins (stands), cold_pack (gel), dropper (small brown bottle)."""
import math
import numpy as np
import hl
from inside_parts import assembler
META = {"id": "inside_medicine", "size": [0.10, 0.04, 0.07], "room": "f1_kitchen"}

def plasters(k, flat=False, **_):
    w, d, h = 0.100, 0.034, 0.0665; k.carton("$plasters", w, d, h, "$paper", back="$plasters", dent=0.003)
    if flat: k.lay_down(90); k.middle(); k.col((w, h, d))
    else: k.box("$paper", (w - 0.002, 0.0008, 0.020), (0, d / 2 + 0.0012, h + 0.0005 - 0.010), (-6, 0, 0), bev=0, segs=1); k.col((w, d, h), (0, 0, h / 2))
    k.done(0.045, "cardboard", "plasters")

def strip(k, n=0, **_):
    k.print_flat("$strip", 0.070, 0.0185, h=0.0010, curl=0.0012); k.slim(0.070, 0.0185, 0.0020); k.done(0.001, "paper", "plaster")

def blister(k, n=0, **_):
    w, d = 0.092, 0.0400; gone = {(1, 0), (3, 1)}; k.box("$foil_plain", (w, d, 0.0005), (0, 0, 0.0054), bev=0, segs=1); k.picture("$blister", w - 0.0004, d - 0.0004, (0, 0, 0.0058), (-90, 0, 0))          # lies on its pockets, the printed foil up
    for i in range(5):
        for j in range(2): x, y = -0.0342 + 0.0169 * i, 0.0093 - 0.0186 * j; k.lathe("$pill_white" if (i, j) not in gone else "@dt_film", [(0, 0.0004), (0.0040, 0.0007), (0.0058, 0.0028), (0.0062, 0.0052)], (x, y, 0), n=10, dens=0.6)
    k.slim(w, d, 0.0058); k.done(0.007, "plastic", "pain tablets")

def syrup(k, **_):
    e = lambda r, z, q=1.0: [(r * math.cos(a), r * 0.60 * q * math.sin(a), z) for a in [2 * math.pi * i / 20 for i in range(20)]]
    k.loft("$brown_glass", [e(0.0270, 0.0), e(0.0300, 0.003), e(0.0305, 0.040), e(0.0305, 0.092), e(0.0280, 0.104), e(0.0170, 0.115, 1.2), e(0.0115, 0.121, 1.67), e(0.0115, 0.126, 1.67)], angle=45, dens=1.5); k.cyl("white", 0.0145, 0.022, (0, 0, 0.1235), n=18, bev=0.0012)
    def fn(P): P = P.copy(); u = np.clip(P[:, 0] / 0.0305, -1, 1); P[:, 1] = -0.0183 * np.sqrt(1 - u * u) - 0.0003; return P
    k.picture("$syrup", 0.0540, 0.0500, (0, 0, 0.0610), nx=8, fn=fn); k.col((0.058, 0.034, 0.108), (0, 0, 0.054)); k.col((0.028, 0.028, 0.030), (0, 0, 0.131)); k.done(0.215, "glass", "cough syrup", heavy=True, com=(0, 0, 0.045))

def flat_box(front, w, d, h, side, mass, name):
    def f(k, **_): k.box(side, (w, d, h), (0, 0, h / 2), bev=0.0007, segs=1); k.picture(front, w - 0.0016, d - 0.0016, (0, 0, h + 0.00025), (-90, 0, 0)); k.box("$paper", (0.0008, d - 0.003, h - 0.004), (w / 2 + 0.0007, 0, h / 2 + 0.001), (0, 7, 0), bev=0, segs=1); k.col((w, d, h), (0, 0, h / 2)); k.done(mass, "cardboard", name)
    return f

def ointment(k, **_):
    L = 0.112; S = []
    for i in range(9): t = i / 8; b = 0.0115 * (1 - t) ** 0.7 + 0.0008; b *= 1 - 0.35 * math.exp(-((t - 0.6) / 0.2) ** 2); a = 0.0125 + 0.0085 * t; S.append([(-0.046 + L * t, a * math.cos(q), b * math.sin(q) + 0.0020 * math.sin(t * 5)) for q in [2 * math.pi * j / 12 for j in range(12)]])
    k.loft("$paper", S, angle=60); zs = [0.0115 * (1 - t) ** 0.7 for t in np.linspace(0, 1, 9)]
    def fn(P): P = P.copy(); t = np.clip((P[:, 0] + 0.056) / L, 0, 1); b = (0.0115 * (1 - t) ** 0.7 + 0.0008) * (1 - 0.35 * np.exp(-((t - 0.6) / 0.2) ** 2)); a = 0.0125 + 0.0085 * t; P[:, 1] = -(b * np.sqrt(np.clip(1 - (P[:, 2] / a) ** 2, 0, 1)) + 0.0020 * np.sin(t * 5) + 0.0004); return P
    k.picture("$ointment", 0.096, 0.0230, (0.010, 0, 0), (-90, 0, 0), 10, 6, fn); k.cyl("$pill_red", 0.0100, 0.0180, (-0.064, 0, 0), n=16, axis="x", bev=0.0008); k.middle(); k.done(0.026, "plastic", "first aid ointment", rest="lie")

def drops(k, **_):
    w, d = 0.108, 0.090
    S = [[(x, y * e, 0.0110 + z * s) for x, z in hl.circle(w / 2 * a, 12, 0.0100)] for y, a, s, e in ((-d / 2, 0.99, 0.05, 1), (-d / 2 + 0.006, 1.0, 0.08, 1), (-0.024, 0.97, 0.90, 1), (0.010, 0.97, 1.0, 1), (0.030, 0.99, 0.5, 1), (d / 2 - 0.004, 1.0, 0.08, 1), (d / 2, 0.99, 0.05, 1))]; k.loft("yellow", S, angle=60, dens=0.8)
    ys, ss = np.array([-d / 2, -d / 2 + 0.006, -0.024, 0.010, 0.030, d / 2 - 0.004, d / 2]), np.array([0.05, 0.08, 0.90, 1.0, 0.5, 0.08, 0.05])
    def fn(P): P = P.copy(); u = np.clip(P[:, 0] / (w / 2 * 0.97), -1, 1); P[:, 1] = -(0.0110 + 0.0100 * np.interp(P[:, 2], ys, ss) * np.sqrt(1 - u * u) + 0.0006); return P
    k.picture("$drops", w * 0.94, d * 0.96, (0, 0, 0), (-90, 0, 0), 10, 12, fn); k.done(0.085, "plastic", "throat drops", collider="hull")

def bandage(k, **_):
    r = 0.0235; L = 0.075; k.lathe("$bandage", [(0.0040, -L / 2), (r, -L / 2 + 0.0004), (r + 0.0003, 0.0), (r, L / 2 - 0.0004), (0.0040, L / 2)], (0, 0, r), axis="x", n=20, dens=0.4); k.sweep("$bandage", [(0, -r * 0.2, 2 * r + 0.0004), (0, -r * 0.75, 1.72 * r), (0, -r * 1.06, 1.18 * r), (0, -r * 1.12, 0.80 * r)], [(-L / 2, 0), (L / 2, 0), (L / 2, 0.0012), (-L / 2, 0.0012)], up=(0, -1, 0.3))
    for s in (-1, 1): k.box("steel", (0.0100, 0.0040, 0.0016), (s * 0.016, -r * 0.95, 1.40 * r), (62, 0, 0), bev=0.0004, segs=1)
    k.done(0.032, "fabric", "elastic bandage", collider="hull")

def thermometer(k, **_):
    k.loft("white", [[(x, y, 0.0060 + z) for x, z in hl.rounded_rect(w, t, t * 0.42, 1)] for y, w, t in ((-0.064, 0.0120, 0.0060), (-0.062, 0.0170, 0.0100), (-0.010, 0.0190, 0.0110), (0.008, 0.0120, 0.0080), (0.040, 0.0060, 0.0050), (0.052, 0.0045, 0.0042))]); k.cyl("chrome", 0.0019, 0.0140, (0, 0.065, 0.0060), axis="y", n=8, bev=0.0006); k.box("dark_grey", (0.0145, 0.0290, 0.0004), (0, -0.032, 0.0115), bev=0, segs=1); k.picture("$lcd", 0.0220, 0.0095, (0, -0.032, 0.0119), (-90, 0, 90))
    k.box("sky", (0.0080, 0.0060, 0.0008), (0, -0.054, 0.0113), bev=0.0003, segs=1); k.done(0.012, "plastic", "thermometer", collider="hull")

def vitamins(k, **_):
    r = 0.0245; k.lathe("white", [(0, 0), (r - 0.002, 0), (r, 0.002), (r, 0.066), (r - 0.003, 0.0715), (0.0195, 0.0735), (0, 0.0735)], n=22); k.wrap("$vitamins", r + 0.0002, 0.060, (0, 0, 0.004), -96, 191, 18); k.lathe("orange", [(0.0212, 0.0730), (0.0220, 0.0738), (0.0220, 0.0930), (0.0205, 0.0945), (0, 0.0945)], n=22); k.col((0.046, 0.046, 0.094), (0, 0, 0.047), kind="cylinder"); k.done(0.105, "plastic", "vitamins", heavy=True, com=(0, 0, 0.034))

def cold_pack(k, **_):
    k.lobe("sky", 0.246, 0.116, 0.0160, nx=8, segs=2, wave=0.0022, dens=1.0); k.box("white", (0.090, 0.050, 0.0003), (0.02, 0.0, 0.0166), bev=0, segs=1); k.done(0.280, "foam", "cold pack", collider="hull")

def dropper(k, **_):
    r = 0.0140; k.lathe("$brown_glass", [(0, 0), (r - 0.001, 0), (r, 0.0012), (r, 0.0400), (r - 0.004, 0.0465), (0.0080, 0.0500), (0, 0.0500)], n=16, dens=1.5); k.lathe("$paper", [(r + 0.0002, 0.008), (r + 0.0002, 0.034)], n=16, dens=0.0); k.lathe("black", [(0.0100, 0.0495), (0.0100, 0.0600), (0.0062, 0.0610), (0.0058, 0.0720), (0.0044, 0.0790), (0, 0.0800)], n=14); k.col((0.0275, 0.0275, 0.0480), (0, 0, 0.0240), kind="cylinder"); k.col((0.0180, 0.0180, 0.0320), (0, 0, 0.0640), kind="cylinder"); k.done(0.046, "glass", "eye drops", heavy=True, com=(0, 0, 0.022))

build = assembler({"plasters": plasters, "plasters_flat": lambda k, **p: plasters(k, flat=True), "strip": strip, "blister": blister, "syrup": syrup, "pain": flat_box("$pain", 0.098, 0.051, 0.0250, "$paper", 0.022, "ibuprofen"), "allergy": flat_box("$allergy", 0.092, 0.043, 0.0210, "$paper", 0.016, "allergy tablets"),
                   "ointment": ointment, "drops": drops, "bandage": bandage, "thermometer": thermometer, "vitamins": vitamins, "cold_pack": cold_pack, "dropper": dropper})
