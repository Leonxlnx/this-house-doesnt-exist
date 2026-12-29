"""Built-in microwave with 30 inch trim frame, same invented brand as the range.
Origin: back plane of the trim (the cabinet front), centre, lower edge of the trim. Trim 0.756 x 0.480, cabinet opening 0.724 x 0.450 at z 0.015.
Door hinged on the left (92 degrees, more would touch the trim), opened by the bar under the keypad. Cavity 0.41 x 0.40 x 0.25 with a glass turntable on a roller ring.
"""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc
from mathutils import Matrix
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "microwave", "size": [0.756, 0.48, 0.48], "room": "f1_kitchen"}
CZ = 0.240; UW, UH = 0.610, 0.350; YF = -0.014                # unit front: size and plane
DW = 0.468; PW = 0.139; XL = -UW / 2; TOP, BOT = 0.052, 0.056  # door and panel widths, steel bands
CX = -0.071; Y0 = 0.0215; CW, CH, CD = 0.410, 0.250, 0.400; FLOOR = 0.243 - CH / 2
KEYS = [[("popcorn", "popcorn"), ("defrost", "defrost"), ("power", "power level")], [("timer", "timer"), ("clock", "clock"), ("plus30", "add 30 seconds")],
        [("1", "1"), ("2", "2"), ("3", "3")], [("4", "4"), ("5", "5"), ("6", "6")], [("7", "7"), ("8", "8"), ("9", "9")], [("stop", "stop"), ("0", "0"), ("start", "start")]]

def strip(ctx, name, w, h, at, parent, seed, D=0.0108):
    """Brushed steel strip of the front: sheet folded 11 mm around both free edges, the grain runs around the bend. Front face at local y 0."""
    p = rc.fil([(-w / 2, D), (-w / 2, 0), (w / 2, 0), (w / 2, D)], [0, 0.0013, 0.0013, 0], 4); o = hl.extrude(name, p, h, (at[0], 0, at[1] - h / 2), ctx.mat("range_steel"), parent, 0.0006, 2, plane="xy", grain="x", seed=seed)
    me = o.data; uv = me.uv_layers["UVMap"].data
    for f in me.polygons:
        if abs(f.normal.z) > 0.6: continue
        for i in f.loop_indices: c = me.vertices[me.loops[i].vertex_index].co; uv[i].uv = (c.z + 0.31 * seed, c.x + (c.y if c.x > 0 else -c.y) + 0.47 * seed)
    return o

def front(ctx, name, w, cx, parent, window=None):
    """What door and keypad share: two steel strips, one unbroken black pane flush between them, black edge strips that hold it, an opaque print behind it with the window left clear."""
    M = ctx.mat; gz = (BOT - TOP) / 2; gh = UH - TOP - BOT - 0.0006; gw = w - 0.0030
    for z, h, s in ((UH / 2 - TOP / 2, TOP, 2), (-UH / 2 + BOT / 2, BOT, 3)): strip(ctx, name + "_band", w, h - 0.0006, (cx, z), parent, s + (0 if window else 4))
    g = hl.box(name + "_glass", (gw, 0.004, gh), (cx, 0.0022, gz), M("range_glass_oven" if window else "range_glass_inner"), parent, 0.0005)
    if not window: ctx.hs(g, {"pane": "none"})
    for s in (-1, 1): hl.box(name + "_edge", (0.0014, 0.0103, gh), (cx + s * (w / 2 - 0.0007), 0.00565, gz), M("range_key"), parent, 0.0004)
    holes = [[(x + cx, z + gz) for x, z in hl.rounded_rect(*window, 6)]] if window else []
    hl.extrude(name + "_print", [(x + cx, z + gz) for x, z in hl.rounded_rect(gw, gh, 0.001, 2)], 0.0008, (0, 0.0056, 0), M("range_frit"), parent, 0, plane="xz", holes=holes); return gz

def door(ctx, root):
    M = ctx.mat; d = hl.empty("mw_door", (XL + 0.0003, YF, CZ), root); c = DW / 2; w = DW - 0.0006
    gz = front(ctx, "door", w, c, d, (0.392, 0.180, 0.012))
    # body behind it: the groove 12 mm behind the front is the seam between the outer panel and the choke frame
    rc.loft(ctx, "door_core", [(w - 0.020, UH - 0.021, 0.002, -0.029, c, 0), (w, UH - 0.001, 0.002, -0.029, c, 0), (w, UH - 0.001, 0.002, -0.0124, c, 0), (w - 0.0032, UH - 0.0042, 0.002, -0.0124, c, 0), (w - 0.0032, UH - 0.0042, 0.002, -0.0058, c, 0), (0.400, 0.196, 0.012, -0.0058, c, gz), (0.400, 0.196, 0.012, -0.0309, c, gz)], "range_key", d, face="front", cap1=False)
    m = kc.quad("door_screen", 0.402, 0.198, M("range_mw_mesh"), d, (c, 0.0130, gz)); hl.uv_box(m)
    R = [(w - 0.004, UH - 0.005, 0.003, 0.0285, -c, 0), (w - 0.004, UH - 0.005, 0.003, 0.0335, -c, 0), (0.412, 0.246, 0.012, 0.0335, -c, gz), (0.406, 0.240, 0.010, 0.0312, -c, gz), (0.398, 0.196, 0.010, 0.0312, -c, gz), (0.396, 0.194, 0.010, 0.0288, -c, gz), (0.402, 0.200, 0.010, 0.0285, -c, gz)]
    rc.loft(ctx, "door_choke", rc.rounded(R, {1: 0.0015, 2: 0.0012, 3: 0.001, 4: 0.0006}, 3), "range_key", d, face="back", cap1=False)
    hl.box("door_film", (0.398, 0.0012, 0.196), (c, 0.0288, gz), M("range_glass_inner"), d, 0)
    for z in (-0.105, 0.105):                                    # latch hooks
        hl.join([hl.box("latch", (0.005, 0.017, 0.012), (DW - 0.0145, 0.0410, z), M("plastic_black"), d, 0.0008), hl.box("latch", (0.005, 0.005, 0.017), (DW - 0.0145, 0.0475, z - 0.0025), M("plastic_black"), d, 0.0010)], "latch")
    ctx.col(d, (w, 0.033, UH), (c, 0.0165, 0)); ctx.hs(d, {"joint": "hinge", "axis": "-z", "min": 0, "max": 92, "name": "microwave door", "feel": "generic", "part": "door"})
    return d

def panel(ctx, root):
    """Keypad: ink on the one pane, the display shines through from behind. Only the bar that opens the door is a real button."""
    M = ctx.mat; P = hl.empty("mw_panel", (UW / 2 - PW / 2, YF, CZ), root); w = PW - 0.0006
    front(ctx, "panel", w, 0, P); hl.box("panel_core", (w - 0.0012, 0.029, UH - 0.002), (0, 0.0205, 0), M("range_key"), P, 0.001)
    q = kc.quad("display", 0.092, 0.0277, M("range_disp_mw"), P, (0, 0.0045, 0.0985)); ctx.hs(q, {"part": "display", "screen": [0.092, 0.0277]})
    for j, row in enumerate(KEYS):
        for i, (k, label) in enumerate(row): rc.touch_key(ctx, "key_" + k, "mk_" + k, label, "key_" + k, P, ((i - 1) * 0.0415, 0.0002, 0.0605 - j * 0.0300), (0.0385, 0.0270))
    b = rc.loft(ctx, "door_btn", rc.rounded([(0.112, 0.029, 0.004, -0.004), (0.112, 0.029, 0.004, 0.0030), (0.104, 0.021, 0.003, 0.0030)], {1: 0.0011}, 3), "range_steel_soft", None, face="front", grain="x", segs=3, seed=9)
    b = hl.join([b, rc.prints(ctx, "p", [("lbl_open", 0, -0.0032, 0, 1.0)], None)], "door_btn"); b.parent = P; b.location = (0, 0, -UH / 2 + BOT / 2)
    ctx.hs(b, {"joint": "press", "axis": "y", "depth": 0.0028, "name": "open the door", "feel": "button", "part": "door_btn"})
    ctx.col(root, (PW, 0.032, UH), (UW / 2 - PW / 2, YF + 0.016, CZ))

def inside(ctx, root):
    M = ctx.mat; cz = FLOOR + CH / 2; yb = Y0 + CD; xr = CX + CW / 2
    R = [(UW + 0.012, UH + 0.012, 0.002, -0.012, 0, CZ), (UW + 0.012, UH + 0.012, 0.002, 0, 0, CZ), (CW, CH, 0.018, 0, CX, cz), (CW, CH, 0.018, -CD, CX, cz), (CW - 0.10, CH - 0.10, 0.012, -CD, CX, cz)]
    rc.loft(ctx, "mw_cavity", rc.rounded(R, {1: 0.0015, 2: 0.0035, 3: 0.016}, 4), "range_mw_paint", root, (0, Y0, 0), "front", segs=5)
    rc.loft(ctx, "casing", [(UW - 0.004, UH - 0.004, 0.003, Y0 + 0.012, 0, CZ), (UW - 0.004, UH - 0.004, 0.003, yb + 0.03, 0, CZ)], "range_alu", root, face="back")
    rc.loft(ctx, "back_panel", rc.rounded([(0.300, 0.150, 0.016, 0), (0.292, 0.142, 0.014, 0.0035), (0.270, 0.120, 0.010, 0.0035)], {1: 0.0025}), "range_mw_paint", root, (CX, yb + 0.0004, cz + 0.01), "front")
    for z in (-0.105, 0.105): hl.box("latch_slot", (0.0085, 0.0006, 0.024), (XL + DW - 0.0145, Y0 - 0.0001, CZ + z - 0.001), M("range_void"), root, 0)
    rc.prints(ctx, "rating_plate", [("plate_mw", -0.06, Y0 - 0.0004, 0.0920, 0.84)], root)
    rc.prints(ctx, "vents", [("holes", 0, 0, 0, 0.9)], root, (xr - 0.0005, Y0 + 0.095, cz + 0.055), (0, 0, -90))
    hl.box("wave_cover", (0.0016, 0.120, 0.098), (xr - 0.0004, Y0 + 0.245, cz + 0.045), M("range_mica"), root, 0.0004)
    for y, z in ((-0.050, 0.038), (0.050, -0.038)): hl.cyl("wave_pin", 0.0045, 0.002, (xr - 0.0030, Y0 + 0.245 + y, cz + 0.045 + z), M("range_mw_paint"), root, 0.0006, 16, axis="x")
    # lamp: a frosted plate behind a perforated patch of the wall (2 mm holes, 3.1 mm apart)
    ly, lz = Y0 + 0.110, cz - 0.012; holes = [[(u + (i - 6) * 0.0031 + (j % 2) * 0.00155, v + (j - 4.5) * 0.00268) for u, v in hl.circle(0.0010, 6)] for j in range(10) for i in range(13 - j % 2)]
    rc.one_sided(hl.extrude("lamp_grille", hl.rounded_rect(0.0460, 0.0340, 0.004, 3), 0.0011, (xr + 0.0001, ly, lz), M("range_mw_paint"), root, 0, rot=(0, 0, -90), plane="xz", holes=holes), (0, 1, 0))
    hl.box("mw_lamp", (0.0003, 0.0420, 0.0290), (xr - 0.00035, ly, lz), M("range_lamp"), root, 0)
    ctx.fx("mw_light", {"part": "light", "light": {"group": "microwave", "type": "point", "watts": 4, "kelvin": 2900}}, (xr - 0.030, ly, lz), root)
    tc = (CX, Y0 + CD / 2 + 0.002)                               # turntable: coupler, roller ring, glass plate
    hl.lathe("coupler", [(0.017, 0), (0.017, 0.006), (0.011, 0.008), (0.011, 0.0145), (0.0095, 0.0158), (0, 0.0158)], (*tc, FLOOR), M("plastic_white"), root, 24)
    ring = hl.tube("roller_ring", [(x, y, 0) for x, y in hl.circle(0.094, 40)], 0.0032, mat=M("plastic_white"), n=8, closed=True); ring.data.transform(Matrix.Diagonal((1, 1, 1.5, 1))); P = [ring]
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.4; P.append(hl.cyl("roller", 0.0082, 0.009, (0.0945 * math.cos(a), 0.0945 * math.sin(a), 0), M("plastic_white"), None, 0.001, 20, axis="x", rot=(0, 0, math.degrees(a)), origin="center"))
    ring = hl.join(P, "roller_ring"); ring.parent = root; ring.location = (*tc, FLOOR + 0.0088)
    r = 0.178; prof = [(0, 0), (0.030, 0), (0.032, -0.0016), (0.035, -0.0016), (0.037, 0), (0.088, 0), (0.089, -0.0014), (0.100, -0.0014), (0.101, 0), (r - 0.018, 0), (r - 0.008, 0.0026), (r - 0.0015, 0.0092), (r, 0.0114), (r - 0.0012, 0.0130), (r - 0.0036, 0.0124), (r - 0.0098, 0.0076), (r - 0.0185, 0.0054), (0, 0.0054)]
    t = hl.lathe("turntable", prof, (*tc, FLOOR + 0.0186), M("range_mw_plate"), root, 72)
    ctx.hs(t, {"joint": "rotary", "axis": "z", "min": 0, "max": 360, "endless": True, "driven": True, "name": "turntable", "feel": "generic", "part": "turntable"})
    for i in range(3): ctx.col(t, (2 * r * 0.966, 2 * r * 0.2588 * 1.0, 0.0054), (0, 0, 0.0027), (0, 0, 60 * i)); ctx.col(t, (2 * r * 0.2588, 2 * r * 0.966, 0.0054), (0, 0, 0.0027), (0, 0, 60 * i))
    th = 0.03; yc = Y0 + CD / 2
    for s in (-1, 1): ctx.col(root, (th, CD, CH), (CX + s * (CW + th) / 2, yc, cz)); ctx.col(root, (CW, CD, th), (CX, yc, cz + s * (CH + th) / 2))
    ctx.col(root, (CW, th, CH), (CX, yb + th / 2, cz)); ctx.col(root, (0.130, CD, UH), (UW / 2 - 0.066, yc, CZ))

@lean.tight(0.0003, 0.2)
def build(ctx, seed=0):
    root = ctx.root("microwave"); ctx.hs(root, {"behavior": "microwave", "watts": 1100})
    R = [(0.740, 0.464, 0.003, 0.0003, 0, CZ), (0.756, 0.480, 0.0035, 0.0003, 0, CZ), (0.756, 0.480, 0.0035, 0.0205, 0, CZ), (UW + 0.010, UH + 0.010, 0.0055, 0.0205, 0, CZ), (UW + 0.007, UH + 0.007, 0.005, -0.010, 0, CZ)]
    rc.loft(ctx, "trim", rc.rounded(R, {1: 0.0008, 2: 0.0042, 3: 0.0018}, 4), "range_steel", root, face="front", cap1=False, grain="x", segs=4, seed=1)
    rc.loft(ctx, "trim_dark", [(UW + 0.0076, UH + 0.0076, 0.005, -0.0092, 0, CZ), (UW + 0.0076, UH + 0.0076, 0.005, -Y0 - 0.001, 0, CZ)], "range_void", root, face="front", cap1=False)
    inside(ctx, root); door(ctx, root); panel(ctx, root)
    for z, h in ((0.032, 0.064), (0.448, 0.064)): ctx.col(root, (0.756, 0.021, h), (0, -0.0105, z))
    for s in (-1, 1): ctx.col(root, (0.072, 0.021, 0.352), (s * 0.342, -0.0105, CZ))
    return root
