"""Laser printer (Norwell LP 220), 40 x 40 x 27 cm, pale grey. Origin: under the middle, front -Y. Two pages of the bus plan came out (own things: office/office_paper), the third is stuck in the slot (part of this one).
Parts: cassette (paper drawer), door (front flap over the toner), ok, cancel, power (keys). FLAT = height of the flat rear part, on which a catalog finds room; page(i) = place and turn of page i in the output tray."""
import numpy as np
import hl
from office_common import Kit, lay, math, slab
META = {"id": "printer", "size": [0.400, 0.400, 0.270], "room": "f2_office"}
W, D, FLAT, SLOT, S0, S1, Y0 = 0.400, 0.400, 0.270, 0.030, 0.1900, 0.2225, -0.200          # front edge of the hump, height of the tray at the slot and at the front edge
SLOPE = math.atan((S1 - S0) / (SLOT - Y0))

def page(i, dx=0.0, dy=0.0):
    """Sheet i (0 = lowest) on the sloping tray, print up, its head at the slot: middle of the sheet and turn (x, y, z) in the frame of the printer."""
    y = SLOT - 0.1395 - 0.006 + dy; return (-0.065 + dx, y, S0 + (SLOT - y) * math.tan(SLOPE) + 0.0008 + 0.0009 * i), (-math.degrees(SLOPE), 0, 0)

def build(ctx, seed=0, wall=None):
    root = ctx.root("printer"); k = Kit(ctx, seed); m = "office_plastic_pale"; h = W / 2; F = -D / 2
    k.box((-h + 0.004, F + 0.020, 0.004), (h - 0.004, D / 2 - 0.004, 0.090), "p_dark", 0.003)                                    # inner body around the cassette
    for sx in (-1, 1):
        for y in (-0.150, 0.150): k.cyl(0.0105, 0.0050, (sx * 0.165, y, 0), "rubber_black", n=14)
    k.box((-h, SLOT, 0.088), (h, D / 2, FLAT), m, 0.010, 3); k.box((-h, F + 0.012, 0.088), (h, SLOT + 0.012, 0.186), m, 0.004)       # hump with the fuser, middle part
    k.ext([(SLOT + 0.012, 0.178), (SLOT + 0.012, S0), (Y0 + 0.004, S1), (Y0 + 0.001, S1 - 0.004), (Y0 + 0.001, 0.180)][::-1], 0.250, (-0.190, 0, 0), m, "yz", 0.0015)            # tray: a wedge that rises towards the front
    k.box((-h, F + 0.001, 0.180), (-0.1895, SLOT + 0.012, 0.2420), m, 0.005); k.box((0.0595, F + 0.001, 0.180), (h, SLOT + 0.012, 0.2420), m, 0.006)                             # cheeks left and right of it
    k.box((-0.183, SLOT - 0.0012, 0.2020), (0.053, SLOT + 0.0040, 0.2230), "p_soft", 0.001, 1)                                           # the slot
    for i in range(9): k.box((-0.170 + i * 0.026, SLOT - 0.0040, 0.2000), (-0.164 + i * 0.026, SLOT - 0.0006, 0.2065), "p_dark", 0.0008, 1)
    for i in range(16): k.box((0.198 + 0.0000, 0.060 + i * 0.0075, 0.120), (0.2003, 0.0635 + i * 0.0075, 0.190), "p_mid", 0.0002, 1)
    k.box((-0.050, D / 2 - 0.002, 0.110), (0.170, D / 2 + 0.0004, 0.225), "p_mid", 0.001, 1); k.print("spec", 0.070, 0.044, (-0.130, D / 2 + 0.0001, 0.150), "y")
    # panel, lies on the right cheek
    k.box((0.070, F + 0.010, 0.2410), (0.190, F + 0.075, 0.2470), "p_black", 0.002); o = hl.box("face", (0.100, 0.046, 0.0004), (0.130, F + 0.0425, 0.2471), None, None, 0, 1); k.add(o, "p_black"); lay(ctx, o, "p_panel", "z"); k.done("body", root)
    for name, x, y in (("ok", 0.168, 0.0385), ("cancel", 0.154, 0.0385), ("power", 0.142, 0.0385)):          # keys lie on the printed circles: cell 100 x 46 mm, circles at 88, 74 and 62 mm from the left, 27 mm from the top
        x = 0.080 + {"ok": 0.088, "cancel": 0.074, "power": 0.062}[name]; y = F + 0.0425 + 0.023 - 0.027; k.cyl(0.0040, 0.0016, (0, 0, -0.0004), {"ok": "b_green", "cancel": "b_red", "power": "p_mid"}[name], bev=0.0005, n=18); b = k.done("key_" + name, root, (x, y, 0.2473)); ctx.hs(b, {"joint": "press", "axis": "-z", "depth": 0.0009, "feel": "button", "part": name, "name": "printer " + name}); ctx.col(b, (0.0085, 0.0085, 0.0030), (0, 0, 0.0002))
    # paper drawer
    k.box((-h + 0.001, F, 0.0070), (h - 0.001, F + 0.021, 0.0860), m, 0.004); k.box((-0.075, F - 0.0004, 0.0100), (0.075, F + 0.006, 0.0270), "p_soft", 0.004); k.box((-0.170, F + 0.020, 0.0120), (0.170, 0.150, 0.0150), "p_dark", 0.001); k.box((-0.170, F + 0.020, 0.0120), (-0.166, 0.150, 0.0560), "p_dark", 0.0008); k.box((0.166, F + 0.020, 0.0120), (0.170, 0.150, 0.0560), "p_dark", 0.0008); k.box((-0.170, 0.147, 0.0120), (0.170, 0.150, 0.0560), "p_dark", 0.0008)
    k.box((-0.108, F + 0.026, 0.0152), (0.108, 0.105, 0.0310), "paper", 0.0006, 1); c = k.done("cassette", root); ctx.hs(c, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.280, "feel": "drawer_old", "mass": 1.6, "part": "drawer", "name": "paper drawer"}); ctx.col(c, (W, 0.021, 0.079), (0, F + 0.0105, 0.0465)); ctx.col(c, (0.340, 0.330, 0.020), (0, -0.015, 0.0220))
    # flap over the toner, hinge at its lower edge
    k.box((-h + 0.0012, -0.0110, 0.0008), (h - 0.0012, 0.0000, 0.0915), m, 0.005); k.box((-0.040, -0.0128, 0.0790), (0.040, -0.0090, 0.0855), "p_mid", 0.0016); f = k.done("door", root, (0, F + 0.0125, 0.0885)); ctx.hs(f, {"joint": "hinge", "axis": "x", "min": 0, "max": 88, "feel": "lid", "gravity": False, "part": "door", "name": "printer door"}); ctx.col(f, (W - 0.003, 0.0110, 0.090), (0, -0.0055, 0.0460))
    # page 3, crumpled at its front edge, looks out of the slot
    def jam(x, y): return x + 0.004 * np.sin(y * 70), y * 0.90, 0.0065 * np.sin(y * 105 + x * 16) * np.clip((y + 0.045) / 0.05, 0, 1) * 0.8 + 0.0100 * np.clip((-y - 0.01) / 0.035, 0, 1) ** 1.5 * np.sin(x * 38 + 0.6) + 0.004
    s = slab(ctx, "stuck", 0.205, 0.074, "bus1", fn=jam, nx=16, ny=10, crop=(0.03, 0.0, 0.97, 0.26), parent=root); s.location = (-0.063, SLOT - 0.028, 0.2085); s.rotation_euler = (0, 0, math.radians(-3.5))
    if wall: x, y, z = wall; k.tube(hl.catmull([(0.110, D / 2, 0.060), (0.112, D / 2 + 0.022, 0.050), (0.105, y - 0.030, -0.050), (x + 0.03, y - 0.032, z + 0.16), (x, y - 0.060, z + 0.020), (x, y - 0.040, z)], 6), 0.0034, "p_black", 8); k.box((x - 0.0130, y - 0.046, z - 0.016), (x + 0.0130, y - 0.0065, z + 0.016), "p_black", 0.005); k.done("lead", root)
    ctx.col(root, (W, D - 0.016, 0.082), (0, 0.008, 0.045)); ctx.col(root, (W, D / 2 - SLOT, FLAT - 0.086), (0, (D / 2 + SLOT) / 2, (FLAT + 0.086) / 2)); ctx.col(root, (W, SLOT - F - 0.014, 0.094), (0, (SLOT + F + 0.014) / 2, 0.135)); ctx.col(root, (0.250, 0.232, 0.010), (-0.065, -0.085, (S0 + S1) / 2 - 0.0050), (-math.degrees(SLOPE), 0, 0)); ctx.col(root, (0.0105, 0.240, 0.060), (-0.1948, -0.080, 0.212)); ctx.col(root, (0.140, 0.240, 0.066), (0.130, -0.080, 0.2140))
    ctx.fx("paper_out", {"fx": "paper_out"}, (-0.065, SLOT - 0.004, 0.212), root); return ctx.hs(root, {"prop": True, "mass": 7.6, "mat": "plastic", "collider": "compound", "name": "printer", "breakable": False})
