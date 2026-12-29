"""Under the sink. kind: tabs (tub of dishwasher tabs), dish_soap (squeeze bottle, level), bowl (old plastic bowl under the trap; water=True: 9 mm of water that dripped into it), vinegar (gallon-ish jug), rag (dried stiff on the pipe side), brush_long (dish brush), caddy (carrier with a handle)."""
import math
import hl
import st_common as st
from inside_parts import assembler
META = {"id": "inside_sink", "size": [0.246, 0.246, 0.092], "room": "f1_kitchen"}

def tabs(k, **_):
    w, d, h = 0.124, 0.098, 0.116; R = lambda e, z, r=0.018: [(x, y, z) for x, y in hl.rounded_rect(w * e, d * e, r, 3)]; k.loft("$navy", [R(0.94, 0), R(0.97, 0.003), R(1.0, h - 0.006), R(1.0, h)], dens=0.9); k.loft("white", [R(1.024, h - 0.004), R(1.028, h + 0.002), R(1.028, h + 0.020), R(0.98, h + 0.0235)]); k.picture("$tabs", 0.100, 0.0765, (0, -d / 2 * 0.985 - 0.0008, 0.058), (-1.0, 0, 0)); k.box("$pill_red", (0.0400, 0.0060, 0.0100), (0, -d / 2 - 0.0020, h + 0.0100), bev=0.0014, segs=1)
    k.col((w, d, h + 0.022), (0, 0, (h + 0.022) / 2)); k.done(0.62, "plastic", "dishwasher tabs", heavy=True, com=(0, 0, 0.045))

def dish_soap(k, level=0.4, **_):
    E = lambda w, d, z: [(w / 2 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), d / 2 * math.copysign(abs(math.sin(a)) ** 0.85, math.sin(a)), z) for a in [2 * math.pi * i / 20 for i in range(20)]]; k.loft("mint", [E(0.070, 0.042, 0), E(0.076, 0.046, 0.004), E(0.078, 0.047, 0.070), E(0.066, 0.042, 0.120), E(0.072, 0.044, 0.158), E(0.044, 0.034, 0.182), E(0.026, 0.026, 0.188)], dens=0.4 + 0.5 * level)
    k.picture("$dish_soap", 0.0560, 0.0728, (0, -0.0243, 0.0560), nx=6, fn=lambda P: P + [0, 1, 0] * (0.0060 * (P[:, 0:1] / 0.028) ** 2)); k.lathe("white", [(0.0145, 0.1870), (0.0150, 0.1880), (0.0145, 0.2060), (0.0070, 0.2110), (0.0058, 0.2260), (0, 0.2270)], n=16); k.col((0.074, 0.044, 0.170), (0, 0, 0.085)); k.col((0.028, 0.028, 0.058), (0, 0, 0.199)); k.done(0.09 + 0.62 * level, "plastic", "dish soap", heavy=True, com=(0, 0, 0.030 + 0.060 * level))

def bowl(k, water=True, **_):
    C = ["aged_white", "$coral", "sky"][k.seed % 3]; k.lathe(C, [(0, 0.0014), (0.0640, 0.0012), (0.0660, 0.0), (0.0700, 0.0008), (0.0840, 0.0160), (0.1060, 0.0560), (0.1170, 0.0880), (0.1210, 0.0890), (0.1212, 0.0870), (0.1150, 0.0868), (0.1040, 0.0560), (0.0820, 0.0170), (0.0690, 0.0034), (0, 0.0034)], n=36)
    if water: k.lathe("@k_water", [(0, 0.0041), (0.0690, 0.0041), (0.0765, 0.0125), (0.0700, 0.0122), (0, 0.0122)], n=30, dens=0)          # closed, so that its upper side looks up
    k.cup(0.112, 0.086, 0.006, 12, 0.0, 0.0040); k.done(0.210 + (0.12 if water else 0), "plastic", "bowl")

def vinegar(k, **_):
    w, d = 0.104, 0.076; R = lambda e, z: [(x, y, z) for x, y in hl.rounded_rect(w * e, d * e, 0.020 * e, 3)]; k.loft("aged_white", [R(0.95, 0), R(1.0, 0.004), R(1.0, 0.165), R(0.80, 0.205), R(0.36, 0.232)], dens=0.8); k.cyl("red", 0.0170, 0.0180, (0, 0, 0.2320), n=18, bev=0.0008); k.box("$paper", (0.078, 0.0004, 0.085), (0, -d / 2 - 0.0003, 0.085), bev=0, segs=1); k.box("$pill_red", (0.078, 0.0004, 0.020), (0, -d / 2 - 0.0006, 0.117), bev=0, segs=1); k.text("$pill_red", "WHITE", 0.0150, (0, -d / 2 - 0.0007, 0.0930)); k.text("$pill_red", "VINEGAR", 0.0135, (0, -d / 2 - 0.0007, 0.0760)); k.text("dark_grey", "5% acidity  1/2 gal", 0.0050, (0, -d / 2 - 0.0007, 0.0570))
    k.tube("aged_white", [(w / 2 - 0.010, 0, 0.196), (w / 2 + 0.001, 0, 0.180), (w / 2 + 0.002, 0, 0.140), (w / 2 - 0.006, 0, 0.118)], 0.0070, n=8, smooth=3, dens=0.6); k.col((w, d, 0.180), (0, 0, 0.090)); k.col((0.050, 0.044, 0.066), (0, 0, 0.212)); k.done(1.150, "plastic", "vinegar", heavy=True, com=(0, 0, 0.070))

def rag(k, n=0, **_):
    """A cleaning cloth thrown in: one crumpled heap from a wavy sheet, front and back."""
    r = k.r; p = [r.uniform(0, 6.28) for _ in range(6)]
    def f(u, v):
        x, y = (u - 0.5) * 0.30, (v - 0.5) * 0.27; q = math.hypot(x, y); s = 0.72; z = 0.0020 + 0.020 * (1 - min(1, q / 0.15)) + 0.0110 * (1 + math.sin(26 * x + p[0] + 2 * math.sin(19 * y + p[1]))) * (0.4 + 0.6 * math.exp(-(q / 0.11) ** 2)) * 0.8 + 0.0050 * (1 + math.sin(44 * y + p[2] + 14 * x)); return (x * s + 0.006 * math.sin(30 * y + p[3]), y * s + 0.006 * math.sin(28 * x + p[4]), z)
    k.sheet(hl.grid("p", 0.30, 0.27, 16, 14, f), ["terry_yellow", "$towel_check", "terry_blue"][n % 3], 0.0022); k.done(0.040, "fabric", "rag", collider="hull")

def brush_long(k, **_):
    k.loft("white", [[(x, y, z + q) for x, q in hl.rounded_rect(w, t, t * 0.45, 1)] for y, w, t, z in ((-0.120, 0.0120, 0.0080, 0.0050), (-0.112, 0.0190, 0.0110, 0.0060), (-0.020, 0.0150, 0.0110, 0.0190), (0.050, 0.0180, 0.0120, 0.0330), (0.066, 0.0300, 0.0120, 0.0370))]); k.cyl("white", 0.0300, 0.0100, (0, 0.0900, 0.0340), n=22, bev=0.0024); k.cyl("bristle_green", 0.0260, 0.0335, (0, 0.0900, 0.0005), n=18, r2=0.0240, bev=0.0010, dens=0.2); k.done(0.062, "plastic", "dish brush", collider="hull")

def caddy(k, **_):
    w, d, h = 0.256, 0.176, 0.090; k.keep(st.tray_mesh("p", [(w - 0.020, d - 0.020, 0.0, 0.016), (w - 0.014, d - 0.014, 0.004, 0.018), (w, d, h, 0.020)], 0.0024), "sky"); k.box("sky", (0.0030, d - 0.016, h * 0.86), (0, 0, h * 0.45), bev=0.0008, segs=1); k.tube("white", [(0, -d / 2 + 0.006, h - 0.012), (0, -d / 2 + 0.010, 0.170), (0, -0.040, 0.196), (0, 0.040, 0.196), (0, d / 2 - 0.010, 0.170), (0, d / 2 - 0.006, h - 0.012)], 0.0060, n=8, fillet=0.020)
    k.tub(w - 0.006, d - 0.006, h, 0.004, 0.0040); k.col((0.004, d - 0.016, h * 0.86), (0, 0, h * 0.45)); k.col((0.012, 0.100, 0.012), (0, 0, 0.196)); [k.col((0.012, 0.012, 0.100), (0, s * (d / 2 - 0.009), 0.130)) for s in (-1, 1)]; k.done(0.340, "plastic", "cleaning caddy")

build = assembler({"tabs": tabs, "dish_soap": dish_soap, "bowl": bowl, "vinegar": vinegar, "rag": rag, "brush_long": brush_long, "caddy": caddy})
