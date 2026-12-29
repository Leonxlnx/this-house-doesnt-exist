"""Gas range, 36 inch, professional style, invented brand. Six sealed burners, three cast grates, gas oven with infrared broiler.
Origin: floor, centre of the footprint. Back guard at y +0.355, door front at y -0.355, handle to y -0.421. Rim z 0.922, grate tops z 0.947.
Knobs: 0 = off, turn anticlockwise (axis -y): 90 = ignition and high, 270 = low. Oven knob: 40 = 200 F ... 250 = 500 F (0.7 degrees per F), 290 = broil.
"""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "range_36", "size": [0.914, 0.71, 0.965], "room": "f1_kitchen"}
W = 0.914; YB = 0.355; YF = -0.296; PAN = 0.893; RIM = 0.922; GZ = 0.947
BX = 0.287; BY = (-0.139, 0.146)
BURNERS = {"fl": (-BX, BY[0], 0.047, 5.3), "fc": (0, BY[0], 0.041, 4.4), "fr": (BX, BY[0], 0.050, 6.4), "rl": (-BX, BY[1], 0.041, 4.4), "rc": (0, BY[1], 0.034, 2.6), "rr": (BX, BY[1], 0.041, 4.4)}
NAMES = {"fl": "front left", "fc": "front centre", "fr": "front right", "rl": "back left", "rc": "back centre", "rr": "back right"}

def body(ctx, root):
    M = ctx.mat; steel = M("range_steel")
    for s in (-1, 1): hl.box("side", (0.010, 0.645, 0.766), (s * (W / 2 - 0.0052), 0.0285, 0.500), steel, root, 0.0012, grain="z", seed=3 + s)
    hl.box("back", (W - 0.02, 0.004, 0.775), (0, YB - 0.006, 0.5045), M("range_alu"), root, 0)
    hl.box("base", (W - 0.02, 0.62, 0.004), (0, 0.03, 0.119), M("range_void"), root, 0)            # dark underside: the space below the body goes black
    hl.box("lower_strip", (W - 0.004, 0.012, 0.052), (0, YF + 0.012, 0.1415), steel, root, 0.002, grain="x", seed=5)
    rc.kick_plate(ctx, root, W - 0.006, 0.0105, 0.1152, -0.270)            # stands in front of the legs, the feet show in the gap above the floor
    leg = hl.lathe("leg", [(0, 0), (0.0235, 0), (0.0250, 0.0016), (0.0250, 0.0085), (0.0200, 0.0110), (0.0200, 0.1175)], (-0.402, -0.232, 0.0003), M("range_steel_turned"), root, 16)
    for x, y in ((0.402, -0.232), (-0.394, YB - 0.062), (0.394, YB - 0.062)): hl.copy(leg, (x, y, 0.0003))

def oven(ctx, root):
    M = ctx.mat; cw, ch, cd, cz = 0.740, 0.430, 0.470, 0.415
    rc.cavity(ctx, root, cw, ch, cd, cz, YF, (W - 0.012, 0.577, 0.4565))
    rungs = [0.248, 0.312, 0.376, 0.440, 0.504]; rc.ladders(ctx, root, cw, YF, cd, rungs, 0.228, 0.548)
    for i, k in enumerate((0, 2, 4)): rc.rack(ctx, root, f"rack_{i + 1}", cw - 0.022, 0.425, (0, YF + 0.026 + 0.2125, rungs[k] + 0.0057), 0.32, label=("lower", "middle", "upper")[i] + " oven rack")
    rc.loft(ctx, "bake_cover", rc.rounded([(0.690, 0.420, 0.012, 0.2003), (0.690, 0.420, 0.012, 0.2065), (0.660, 0.390, 0.008, 0.2065)], {1: 0.003}), "range_porcelain", root, (0, YF + 0.236, 0))
    rc.slots(ctx, "bake_vents", [(s * 0.312, YF + 0.236 + (i - 5) * 0.034, 0.2066, 0.034, 0.0065, 0.0003) for s in (-1, 1) for i in range(11)], root)
    bz, by, bw, bd = 0.612, YF + 0.225, 0.44, 0.27                   # infrared broiler under the roof
    for s in (-1, 1):
        hl.box("broil_side", (0.018, bd, 0.024), (s * (bw / 2 - 0.009), by, bz + 0.004), M("range_alu"), root, 0.0015); hl.box("broil_end", (bw - 0.036, 0.018, 0.024), (0, by + s * (bd / 2 - 0.009), bz + 0.004), M("range_alu"), root, 0.0015)
    el = hl.box("broil_tile", (bw - 0.034, bd - 0.034, 0.006), (0, by, bz + 0.006), M("range_ceramic"), root, 0); ctx.hs(el, {"part": "oven_element", "kind": "infrared"})
    grid = [((x, by - bd / 2 + 0.012, bz - 0.004), (x, by + bd / 2 - 0.012, bz - 0.004), 0.0008) for x in [(i - 12) * 0.0168 for i in range(25)]] + [((-bw / 2 + 0.012, by + y, bz - 0.0053), (bw / 2 - 0.012, by + y, bz - 0.0053), 0.0008) for y in [(i - 7) * 0.0168 for i in range(15)]]
    rc.rods(ctx, "broil_grid", grid, "range_element", root, n=5, caps=False)
    for s in (-1, 1): rc.lamp(ctx, root, "oven_lamp", (s * 0.262, YF + cd - 0.0005, 0.553))
    ctx.fx("oven_light", {"part": "oven_light", "light": {"group": "range_oven", "type": "point", "watts": 5, "kelvin": 2900}}, (0, YF + cd - 0.12, 0.575), root)
    rc.prints(ctx, "rating_plate", [("plate_range", -0.352, YF - 0.0004, 0.7040, 0.8)], root)
    H = 0.563; DW, plug = W - 0.0022, (0.712, 0.402, 0.243, 0.009); rc.hinge_slots(ctx, root, DW, plug[0], YF, 0.172)
    d = rc.oven_door(ctx, root, DW, H, (0.0004, YF, 0.172), 0.059, (0.690, 0.335, 0.268), (0.545, 0.225, 0.253), plug, H - 0.050, 0.862, step=(0.606, 0.262, 0.0018), border=0.018)            # hangs 0.4 mm to the right, as doors do
    hl.box("badge", (0.118, 0.0026, 0.0215), (0, -0.0601, 0.056), M("range_steel_soft"), d, 0.0008, grain="x"); rc.prints(ctx, "badge_print", [("brand", 0, -0.06155, 0.056, 1.0)], d)

def fascia(ctx, root):
    M = ctx.mat; steel = M("range_steel")
    p = rc.fil([(-0.300, 0.8805), (-0.3455, 0.8805), (-0.3455, RIM), (-0.2984, RIM)], [0, 0.003, 0.0125, 0.0008], 5)
    hl.extrude("front_roll", p, W, (-W / 2, 0, 0), steel, root, 0.0009, 2, plane="yz", grain="x", seed=8)
    p = rc.fil([(-0.298, 0.7485), (-0.3445, 0.7485), (-0.326, 0.8775), (-0.298, 0.8775)], [0, 0.0032, 0.002, 0], 4)
    hl.extrude("control_panel", p, W, (-W / 2, 0, 0), steel, root, 0.0009, 2, plane="yz", grain="x", seed=9)
    P = hl.empty("panel", (0, -0.33525, 0.813), root, (-math.degrees(math.atan2(0.0185, 0.129)), 0, 0)); zk = -0.0035
    km = rc.knob_mesh(ctx); km.parent = P; items = []
    for i, (b, x) in enumerate({"fl": -0.391, "rl": -0.303, "fc": -0.215, "rc": 0.215, "fr": 0.303, "rr": 0.391}.items()):
        k = hl.copy(km, parent=P) if i else km; k.name = "knob_" + b; k.location = (x, -0.0004, zk)
        if b == "rc": k.rotation_euler = (0, math.radians(1.4), 0)          # nobody leaves all knobs perfectly straight
        ctx.hs(k, {"joint": "rotary", "axis": "-y", "min": 0, "max": 270, "detents": [0, 90], "name": NAMES[b] + " burner", "feel": "knob", "part": "knob_" + b, "burner": "burner_" + b})
        rc.bezel(ctx, "bezel", 0.0235, P, (x, 0, zk)); items += [("knob_burner", x, -0.0003, zk, 1.0), ("pic_" + b, x, -0.0003, zk + 0.0515, 0.85)]
    xo = 0.106; ko = rc.knob_mesh(ctx, 0.0275, 0.034, "knob_oven"); ko.parent = P; ko.location = (xo, -0.0004, zk); rc.bezel(ctx, "bezel_oven", 0.0275, P, (xo, 0, zk)); items.append(("knob_oven", xo, -0.0003, zk, 0.98))
    ctx.hs(ko, {"joint": "rotary", "axis": "-y", "min": 0, "max": 290, "detents": [0, 40, 75, 110, 145, 180, 215, 250, 290], "name": "oven temperature", "feel": "knob", "part": "knob_oven", "scale": {"200": 40, "500": 250, "broil": 290}})
    xd = -0.052; rc.loft(ctx, "display_bezel", rc.rounded([(0.158, 0.058, 0.005, 0), (0.158, 0.058, 0.005, 0.0034), (0.150, 0.050, 0.003, 0.0034), (0.150, 0.050, 0.003, 0.0018)], {1: 0.0012, 2: 0.0008}), "stainless_polished", P, (xd, 0, 0), "front", cap1=False)
    yd = rc.touch_glass(ctx, "display_glass", 0.1508, 0.0508, 0.0025, P, -0.0027, xd, t=0.0014, gap=0.0004); q = kc.quad("display", 0.140, 0.0421, M("range_disp_range"), P, (xd, yd, 0)); ctx.hs(q, {"part": "display", "screen": [0.140, 0.0421]})
    xb = -0.152; b = hl.lathe("btn_light", [(0.0062, 0), (0.0062, 0.0042), (0.0055, 0.0052), (0.0025, 0.0050), (0, 0.0048)], (xb, 0, 0.006), M("range_steel_turned"), P, 28, axis="y"); hl.lathe("btn_ring", [(0.0088, 0), (0.0088, 0.0012), (0.0078, 0.0019), (0.0067, 0.0016), (0.0066, 0), (0.0088, 0)], (xb, 0, 0.006), M("stainless_polished"), P, 32, axis="y")
    ctx.hs(b, {"joint": "press", "axis": "y", "depth": 0.0025, "name": "oven light", "feel": "button", "part": "btn_light"}); items.append(("lbl_ovenlight", xb, -0.0003, -0.0115, 1.0))
    rc.prints(ctx, "legends", items, P)

def cooktop(ctx, root):
    M = ctx.mat; steel = M("range_steel"); y0, y1 = -0.2975, 0.3055; yc = (y0 + y1) / 2; dy = y1 - y0
    rc.loft(ctx, "deck", rc.rounded([(W - 0.04, dy - 0.04, 0.002, 0.8845, 0, yc), (W, dy, 0.002, 0.8845, 0, yc), (W, dy, 0.002, RIM, 0, yc), (0.874, dy - 0.012, 0.018, RIM, 0, yc + 0.001), (0.8732, dy - 0.0128, 0.0172, 0.906, 0, yc + 0.001)], {1: 0.0008, 2: 0.0012, 3: 0.0022}), steel, root, cap1=False, segs=6, grain="y")
    rc.loft(ctx, "pan", rc.rounded([(0.8752, dy - 0.0108, 0.0185, 0.9125, 0, yc + 0.001), (0.862, dy - 0.024, 0.016, PAN, 0, yc + 0.001), (0.80, dy - 0.086, 0.004, PAN, 0, yc + 0.001)], {1: 0.012}, 5), "range_enamel", root, segs=6)
    for s in (-1, 1): hl.box("pan_rib", (0.0035, dy - 0.07, 0.004), (s * BX / 2, yc, PAN + 0.0008), M("range_enamel"), root, 0.0017, 3)
    guard = [(W - 0.002, 0.049, 0.002, 0.884), (W - 0.002, 0.049, 0.002, 0.965), (W - 0.026, 0.026, 0.003, 0.965), (W - 0.028, 0.024, 0.003, 0.950)]
    rc.loft(ctx, "back_guard", rc.rounded(guard, {1: 0.003, 2: 0.0012}, 4), steel, root, (0, 0.3305, 0), cap1=False, grain="x", segs=3)
    holes = [[(u + (i - 17.5) * 0.0238, v) for u, v in rc.fil([(-0.0085, -0.007), (0.0085, -0.007), (0.0085, 0.007), (-0.0085, 0.007)], 0.003, 2)] for i in range(36)]
    rc.one_sided(hl.extrude("guard_grille", hl.rounded_rect(W - 0.027, 0.025, 0.002, 2), 0.0016, (0, 0.3305, 0.9612), steel, root, 0, plane="xy", holes=holes, grain="x"), (0, 0, -1))
    for s in (-1, 1): rc.screw(ctx, "guard_screw", 0.0032, (s * 0.4468, 0.3305, 0.9650), M("range_screw"), root, "z")
    hl.box("guard_dark", (W - 0.03, 0.023, 0.001), (0, 0.3305, 0.951), M("range_void"), root, 0)
    made = {}
    for b, (x, y, R, kw) in BURNERS.items():
        hl.lathe("dome", [(0.094, 0.0002), (0.084, 0.0012), (0.076, 0.0042), (0.070, 0.0056), (0.062, 0.006), (0, 0.006)], (x, y, PAN), M("range_enamel"), root, 36)
        if R in made: hl.copy(made[R], (x, y, PAN + 0.006))
        else: o = rc.burner(ctx, "burner", R); o.parent = root; o.location = (x, y, PAN + 0.006); made[R] = o
        ctx.fx("burner_" + b, {"part": "burner_" + b, "fx": "flame", "ring": round(R + 0.0005, 4), "kw": kw, "ports": rc.ports_of(R)}, (x, y, PAN + 0.006 + 0.0142), root)
        ctx.col(root, (R * 1.75, R * 1.75, 0.034), (x, y, PAN + 0.017))
    g = rc.grate(ctx, "grate_l", 0.1423, 0.2885, [BY[0] - yc, BY[1] - yc]); g.parent = root; g.location = (-BX, yc, PAN); ctx.hs(g, {"part": "grate_l"})
    for n, x, off in (("grate_c", 0.0003, -0.0009), ("grate_r", BX, 0.0002)): o = hl.copy(g, (x, yc + off, PAN)); o.name = n; ctx.hs(o, {"part": n})            # the middle one sits a millimetre further forward
    for x in (-BX, 0, BX): rc.grate_cols(ctx, g, root, (x, yc, PAN))
    return yc, dy

@lean.tight(0.00025, 0.25)
def build(ctx, seed=0):
    root = ctx.root("range_36"); ctx.hs(root, {"behavior": "range", "fuel": "gas"})
    body(ctx, root); oven(ctx, root); fascia(ctx, root); yc, dy = cooktop(ctx, root)
    ctx.col(root, (W, 0.60, PAN - 0.640), (0, 0.0, (PAN + 0.640) / 2)); ctx.col(root, (W, 0.048, RIM - 0.7485), (0, -0.3205, (RIM + 0.7485) / 2)); ctx.col(root, (W, 0.05, 0.845), (0, 0.3305, 0.5425))
    for s in (-1, 1): ctx.col(root, (0.020, dy, 0.040), (s * (W / 2 - 0.010), yc, RIM - 0.020)); ctx.col(root, (0.05, 0.60, 0.55), (s * (W / 2 - 0.025), 0.016, 0.40))
    ctx.col(root, (W, 0.585, 0.050), (0, 0.0085, 0.1425)); ctx.col(root, (W - 0.006, 0.571, 0.116), (0, 0.0155, 0.0590))
    return root
