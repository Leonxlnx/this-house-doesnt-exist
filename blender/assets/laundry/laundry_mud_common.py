"""Shared parts of topic laundry_mud: prints and labels from one atlas, turned parts seen from inside, the front loader both machines are made of. Metres, fronts face -Y.
    import sys, hl
    sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
    import laundry_mud_common as lm
Atlas: cook/tools_b/laundry_mud_tex.mjs. Materials: materials/b_laundry_mud.json."""
import sys, json, math, random
import bpy, bmesh
import hl
from mathutils import Vector, Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
RAD = math.radians
ATLAS = json.load(open(hl.ROOT + "/assets-src/generated/b_laundry_mud/atlas.json", encoding="utf-8"))
SHEET = {"print": "laundry_mud_print", "label": "laundry_mud_label"}

# ------------------------------------------------------------------ prints
def prints(ctx, name, items, parent, at=(0, 0, 0), rot=(0, 0, 0)):
    """Flat quads that face -Y, upright. items: (cell, x, y, z[, scale[, degrees clockwise]]), all cells from the same sheet."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); sheet = ATLAS[items[0][0]]["sheet"]
    for it in items:
        key, x, y, z = it[:4]; s = it[4] if len(it) > 4 else 1.0; a = RAD(-(it[5] if len(it) > 5 else 0)); ca, sa = math.cos(a), math.sin(a); c = ATLAS[key]; u0, v0, u1, v1 = c["uv"]; w, h = c["size"][0] * s / 2, c["size"][1] * s / 2
        f = bm.faces.new([bm.verts.new((x + p * ca - q * sa, y, z + p * sa + q * ca)) for p, q in ((-w, -h), (w, -h), (w, h), (-w, h))])
        for l, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l[uvl].uv = uv
    return hl.mesh_obj(name, bm, ctx.mat(SHEET[sheet]), parent, at, rot, smooth=False, uv="keep")

def bent(ctx, name, cell, w, h, fn, parent, at=(0, 0, 0), nx=16, ny=2, crop=(0, 0, 1, 1), mat=None):
    """A print laid on a curved surface: fn(x, z) -> point for x in -w/2..w/2 and z in 0..h, readable from outside when x runs to the right."""
    u0, v0, u1, v1 = ATLAS[cell]["uv"]; U = lambda t: u0 + (u1 - u0) * (crop[0] + (crop[2] - crop[0]) * t); Q = lambda t: v0 + (v1 - v0) * (crop[1] + (crop[3] - crop[1]) * t)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(fn((i / nx - 0.5) * w, j / ny * h)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (U(a / nx), Q(b / ny))
    return hl.mesh_obj(name, bm, ctx.mat(mat or SHEET[ATLAS[cell]["sheet"]]), parent, at, uv="keep", angle=RAD(70))

def outline(pts):
    """Arc length along a closed outline [(x, y)] -> function s -> (x, y, nx, ny); s = 0 at the middle of the front (lowest y)."""
    n = len(pts); L = [0.0]
    for i in range(n): L.append(L[-1] + math.dist(pts[i], pts[(i + 1) % n]))
    y0 = min(p[1] for p in pts); s0 = None
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        if abs(a[1] - y0) < 1e-5 and abs(b[1] - y0) < 1e-5 and a[0] <= 0 <= b[0]: s0 = L[i] - a[0]
    if s0 is None: i = min(range(n), key=lambda k: (pts[k][1], abs(pts[k][0]))); s0 = L[i]
    def at(s):
        t = (s + s0) % L[-1]; i = max(0, min(n - 1, next((k for k in range(n) if L[k + 1] >= t), n - 1))); a, b = pts[i], pts[(i + 1) % n]; k = (t - L[i]) / max(L[i + 1] - L[i], 1e-9); dx, dy = b[0] - a[0], b[1] - a[1]; q = math.hypot(dx, dy) or 1
        return a[0] + dx * k, a[1] + dy * k, dy / q, -dx / q
    return at, L[-1]

def posed(x, y, z, w, a, b, c):
    """Matrix of a place and a quaternion (w a b c), as cook/tools_b/laundry_mud_settle.mjs prints them."""
    return Matrix(((1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w), x), (2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w), y), (2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b), z), (0, 0, 0, 1)))

def flip(o):
    """Turns the faces around: for skins that are only seen from the inside."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update(); return hl.smooth(o)

def ring(ctx, name, prof, mat, at=(0, 0, 0), parent=None, n=64, axis="y"):
    """Closed turned ring; prof [(r, out)], out grows towards -Y."""
    return hl.lathe(name, list(prof) + [prof[0]], at, ctx.mat(mat), parent, n, axis=axis)

def arc_bar(ctx, name, r, a0, a1, out, w, t, mat, parent=None, n=18, base=0.0):
    """Grip bar along an arc in the XZ plane, both ends dive into the surface."""
    P = []
    for i in range(n + 1):
        a = RAD(a0 + (a1 - a0) * i / n); k = min(i, n - i) / n * 6; d = out if k >= 1 else base + (out - base) * math.sin(k * math.pi / 2); P.append((r * math.cos(a), -d, r * math.sin(a)))
    return hl.sweep(name, P, [(x, y) for x, y in hl.rounded_rect(t, w, t * 0.45, 3)], (0, 0, 0), ctx.mat(mat), parent, up=(0, -1, 0))

# ------------------------------------------------------------------ front loader (washer and dryer)
W, H, YF, YB = 0.686, 0.985, -0.370, 0.370           # width, height, face of the front panel, back sheet
ZC, HOLE, DOOR = 0.4675, 0.214, 0.262                # middle of the door, radius of the opening, radius of the door
def body(ctx, root, kind):
    M = "laundry_mud_body"; front = "laundry_mud_front"
    w = W - 0.004; z0, z1 = 0.022, 0.942
    # sheet steel wrap with a tight radius at the front, back sheet closes it; the front edge folds inwards
    rc.loft(ctx, "cabinet", [(w, z1 - z0, 0.010, -YB), (w, z1 - z0, 0.010, -YF - 0.018), (w - 0.003, z1 - z0 - 0.003, 0.009, -YF - 0.0145), (w - 0.030, z1 - z0 - 0.030, 0.004, -YF - 0.0145)], M, root, (0, 0, (z0 + z1) / 2), "front", cap0=True, cap1=False, segs=5)
    hole = hl.circle(HOLE + 0.002, 72); panel_h = (0.802, 0.1360)
    pts = [(x, z + (panel_h[0] + panel_h[1]) / 2) for x, z in hl.rounded_rect(W, panel_h[0] - panel_h[1], 0.012, 4)]
    hl.extrude("front_panel", pts, 0.0140, (0, YF + 0.0140, 0), ctx.mat(front), root, 0.0035, 3, plane="xz", holes=[[(x, z + ZC) for x, z in hole]])
    # top: separate lid, a hair wider, a flat pressed field with a soft rim
    ac.soft_box(ctx, "top", W, YB - YF + 0.004, 0.0426, 0.014, 0.0070, M, root, (0, 0, H - 0.0426), segs=5)
    # lower strip with the little door of the pump filter
    pts = [(x, z + 0.0785) for x, z in hl.rounded_rect(W, 0.1090, 0.010, 4)]; hx = 0.232
    holes = [[(x + hx, z + 0.0790) for x, z in hl.rounded_rect(0.1300, 0.0760, 0.008, 3)]] if kind == "washer" else []
    hl.extrude("kick", pts, 0.0140, (0, YF + 0.0140, 0), ctx.mat(front), root, 0.0030, 2, plane="xz", holes=holes)
    if kind == "washer":
        q = rc.loft(ctx, "filter_door", rc.rounded([(0.1270, 0.0730, 0.007, 0.002), (0.1270, 0.0730, 0.007, 0.0138), (0.1230, 0.0690, 0.005, 0.0138)], {1: 0.0016}, 2), front, root, (hx, YF, 0.0425), "front", cap0=True, segs=3); q.data.transform(Matrix.Translation((0, 0.0138, 0.0365)))
        ctx.hs(q, {"joint": "hinge", "axis": "x", "min": 0, "max": 95, "name": "pump filter door", "feel": "lid", "part": "filter_door"}); ctx.col(q, (0.127, 0.012, 0.073), (0, 0.0063, 0.0365))
        rc.slots(ctx, "coin_slot", [(0, -0.00015, 0.0655, 0.0200, 0.0003, 0.0022)], q)
        b = 0.055; flip(rc.loft(ctx, "filter_bay", [(0.1300, 0.0760, 0.008, 0), (0.1300, 0.0760, 0.008, b)], "laundry_mud_void", root, (hx, YF + 0.0130, 0.0790), "back", cap1=True, cap0=False, segs=3))
        hl.lathe("filter_cap", [(0.0260, 0), (0.0260, 0.0100), (0.0245, 0.0118), (0, 0.0118)], (hx - 0.018, YF + 0.0450, 0.0810), ctx.mat("k_plastic_grey"), root, 32, axis="y"); hl.box("filter_grip", (0.0060, 0.0140, 0.0420), (hx - 0.018, YF + 0.0280, 0.0810), ctx.mat("k_plastic_grey"), root, 0.0020)
        hl.tube("filter_hose", [(hx + 0.034, YF + 0.050, 0.060), (hx + 0.034, YF + 0.030, 0.060), (hx + 0.034, YF + 0.026, 0.088), (hx + 0.034, YF + 0.050, 0.096)], 0.0065, mat=ctx.mat("k_rubber_black"), parent=root, n=10, fillet=0.010)
    for sx in (-1, 1):
        for y in (YF + 0.07, YB - 0.06): hl.lathe("foot", [(0, 0), (0.0200, 0), (0.0215, 0.0030), (0.0215, 0.0090), (0.0120, 0.0120), (0.0075, 0.0130), (0.0075, 0.0240), (0, 0.0240)], (sx * 0.285, y, 0), ctx.mat("k_rubber_black"), root, 20)
    ctx.col(root, (W, YB - YF, 0.04), (0, 0, H - 0.020)); ctx.col(root, (W, 0.016, z1 - z0), (0, YB - 0.008, (z0 + z1) / 2))
    for s in (-1, 1): ctx.col(root, (0.040, YB - YF, z1 - z0), (s * (W / 2 - 0.020), 0, (z0 + z1) / 2))
    ctx.col(root, (W, 0.10, ZC - 0.205 - z0), (0, YF + 0.05, (ZC - 0.205 + z0) / 2 + 0.0)); ctx.col(root, (W, 0.10, z1 - ZC - 0.215), (0, YF + 0.05, (z1 + ZC + 0.215) / 2))

def console(ctx, root, kind):
    """Control panel: glossy plastic, drawer or name plate, knob with its ring of programmes, black glass with the display, two round keys."""
    front = "laundry_mud_front"; zc, h = 0.8740, 0.1360; y = YF; dx, dw, dh = -0.2290, 0.1880, 0.1060
    pts = [(px, pz + zc) for px, pz in hl.rounded_rect(W, h, 0.012, 4)]; hole = [(px + dx, pz + zc) for px, pz in hl.rounded_rect(dw, dh, 0.007, 3)]
    hl.extrude("console", pts, 0.0140, (0, y + 0.0140, 0), ctx.mat(front), root, 0.0035, 3, plane="xz", holes=[hole] if kind == "washer" else [])
    if kind == "washer":
        gw, gh, gz = dw - 0.030, 0.0230, -0.0330; d = hl.extrude("drawer", hl.rounded_rect(dw - 0.0032, dh - 0.0032, 0.006, 4), 0.0240, (0, 0, 0), ctx.mat(front), root, 0.0020, 3, plane="xz", holes=[[(px, pz + gz) for px, pz in hl.rounded_rect(gw, gh, 0.005, 4)]]); d.data.transform(Matrix.Translation((0, 0.0100, 0))); d.location = (dx, y + 0.0138, zc)
        # grip: a scoop along the lower edge, 21 mm deep, that the fingers reach into from below, with a bright lip above it
        flip(rc.loft(ctx, "grip_scoop", rc.rounded([(gw, gh, 0.005, 0), (gw - 0.002, gh - 0.001, 0.005, 0.0110), (gw - 0.014, gh - 0.010, 0.004, 0.0185, 0, 0.002)], 0.005, 3), front, d, (0, -0.0120, gz), "back", cap1=True, cap0=False, segs=4)); hl.sweep("grip_lip", [(-(dw - 0.026) / 2, -0.0140, -0.0215), ((dw - 0.026) / 2, -0.0140, -0.0215)], [(-0.0012, -0.0030), (0.0080, -0.0014), (0.0092, 0.0006), (0.0080, 0.0022), (-0.0012, 0.0030)], (0, 0, 0), ctx.mat("laundry_mud_ring"), d, up=(0, 0, 1))
        prints(ctx, "maker", [("maker", 0, -0.01425, 0.0240, 0.98)], d)
        bw, bd, bh = dw - 0.012, 0.270, 0.072; z = -0.050; t = 0.0024; P = [hl.box("tray", (bw, bd, t), (0, bd / 2 + 0.010, z + t / 2), ctx.mat("laundry_mud_hdpe"), None, 0.0006)]
        for sx in (-1, 1): P.append(hl.box("tray", (t, bd, bh), (sx * (bw - t) / 2, bd / 2 + 0.010, z + bh / 2), ctx.mat("laundry_mud_hdpe"), None, 0.0008))
        for x, a, b in ((-0.024, 0.010, bd + 0.008), (0.030, 0.010, bd + 0.008)): P.append(hl.box("tray", (t, b - a, bh - 0.006), (x, (a + b) / 2, z + (bh - 0.006) / 2), ctx.mat("laundry_mud_hdpe"), None, 0.0008))
        P.append(hl.box("tray", (bw, t, bh), (0, bd + 0.010 - t / 2, z + bh / 2), ctx.mat("laundry_mud_hdpe"), None, 0.0008)); ac.one(P, "drawer_tray", d)
        cup = rc.loft(ctx, "softener_lid", rc.rounded([(0.050, 0.120, 0.006, 0), (0.050, 0.120, 0.006, 0.008), (0.044, 0.114, 0.004, 0.008)], {1: 0.002}, 2), "laundry_mud_hdpe_blue", d, (0.0582, 0.105, z + bh - 0.0125), "up", cap0=True); prints(ctx, "cup_marks", [("max", 0, 0, 0)], d, (0.0582, 0.150, z + bh - 0.0040), (-90, 0, 0))
        prints(ctx, "cups", [("cups", 0, 0, 0, 0.98)], d, (-0.012, 0.030, z + bh + 0.00035), (-90, 0, 0)); hl.box("tray_brow", (bw - 0.004, 0.034, 0.0020), (0, 0.030, z + bh - 0.0008), ctx.mat("laundry_mud_hdpe"), d, 0.0006)
        for s in (-1, 1): ctx.col(d, (0.004, bd, bh), (s * bw / 2, bd / 2, z + bh / 2))
        ctx.col(d, (bw, bd, 0.004), (0, bd / 2 + 0.01, z)); ctx.col(d, (dw - 0.004, 0.024, dh - 0.004), (0, -0.002, 0)); ctx.col(d, (bw, 0.004, bh), (0, bd + 0.008, z + bh / 2))
        ctx.hs(d, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.205, "name": "detergent drawer", "feel": "drawer_soft", "part": "drawer"})
        t2 = rc.loft(ctx, "drawer_bay", [(dw, dh, 0.007, 0), (dw, dh, 0.007, 0.300)], "laundry_mud_void", root, (dx, y + 0.0130, zc), "back", cap1=True, segs=3); flip(t2)
    else: prints(ctx, "maker", [("maker", dx, y - 0.00025, zc + 0.0240, 0.98)], root)
    kx = -0.0200; prints(ctx, "programmes", [("w_ring" if kind == "washer" else "d_ring", kx, y - 0.00025, zc)], root)
    # knob: chrome skirt, white body, clear mark; twelve clicks
    rc.bezel(ctx, "knob_ring", 0.0275, root, (kx, y, zc))
    k = ac.one([hl.lathe("knob", [(0.0252, 0.0006), (0.0275, 0.0014), (0.0275, 0.0060), (0.0268, 0.0220), (0.0258, 0.0246), (0.0236, 0.0258), (0, 0.0262)], (0, 0, 0), ctx.mat(front), None, 56, axis="y"), ring(ctx, "knob", [(0.0279, 0.0030), (0.0284, 0.0040), (0.0284, 0.0068), (0.0279, 0.0078), (0.0268, 0.0060)], "laundry_mud_ring", n=56), hl.box("knob", (0.0022, 0.0004, 0.0110), (0, -0.0262, 0.0165), ctx.mat("laundry_mud_dark"), None, 0)] + [hl.box("knob", (0.0009, 0.0007, 0.0006), (0.02725 * math.sin(RAD(a)), -0.0140, 0.02725 * math.cos(RAD(a))), ctx.mat("k_plastic_grey"), None, 0, rot=(0, a, 0)) for a in range(0, 360, 30)], "knob_cycle", root)
    k.location = (kx, y, zc); ctx.hs(k, {"joint": "rotary", "axis": "y", "min": 0, "max": 360, "endless": True, "detents": [36 * i for i in range(10)], "name": "cycle knob", "feel": "knob_click", "part": "knob_cycle"}); ctx.col(k, (0.055, 0.026, 0.055), (0, -0.013, 0))
    # black glass
    gx, gw, gh = 0.1820, 0.1660, 0.0960; rc.loft(ctx, "glass", rc.rounded([(gw, gh, 0.009, -0.001), (gw, gh, 0.009, 0.0022), (gw - 0.003, gh - 0.003, 0.008, 0.0022)], {1: 0.0009}, 2), "laundry_mud_dark", root, (gx, y, zc), "front", segs=4)
    q = kc.quad("display", 0.1120, 0.0420, ctx.mat("laundry_mud_display"), root, (gx, y - 0.00245, zc + 0.0160)); ctx.hs(q, {"part": "display", "screen": [0.112, 0.042]})
    kn = "w_keys" if kind == "washer" else "d_keys"; prints(ctx, "key_names", [(kn, gx, y - 0.00245, zc - 0.0280, 0.98)], root)
    # the values that are chosen now: small lamps behind the glass
    lamp = ac.one([hl.lathe("lamps", [(0.00092, 0), (0, 0)], (gx + 0.98 * u, y - 0.00250, zc - 0.0280 + 0.98 * v), ctx.mat("laundry_mud_led"), None, 10, axis="y") for u, v in ATLAS[kn]["lamps"]], "lamps", root); ctx.hs(lamp, {"part": "lamps"})
    for i, (n, x, z, r, cell, label) in enumerate((("btn_power", 0.3020, zc + 0.0250, 0.0120, "ic_power", "power"), ("btn_start", 0.3020, zc - 0.0190, 0.0165, "ic_play", "start"))):
        rc.bezel(ctx, n + "_ring", r, root, (x, y, z)); o = ac.one([hl.lathe(n, [(r - 0.0004, 0.0003), (r, 0.0008), (r, 0.0030), (r - 0.0008, 0.0040), (r - 0.0030, 0.0044), (0, 0.0042)], (0, 0, 0), ctx.mat(front), None, 40, axis="y"), prints(ctx, n, [(cell, 0, -0.00455, 0, 1.0 if i == 0 else 1.15)], None)], n, root)
        o.location = (x, y, z); ctx.hs(o, {"joint": "press", "axis": "y", "depth": 0.0018, "name": label, "feel": "button", "part": n}); ctx.col(o, (2 * r, 0.005, 2 * r), (0, -0.0025, 0))

def door(ctx, root, kind, hand=None):
    """Round door on a hinge: chrome rim, black ring, bowl of glass, grip on the free side. hand: side of the hinge as one stands in front of it, "left" or "right"; a washer is always left, a dryer leaves the factory right and can be changed over."""
    s = -1 if (hand or ("left" if kind == "washer" else "right")) == "left" else 1; hx = s * 0.274; deep = 0.132 if kind == "washer" else 0.046; F = "laundry_mud_front"
    P = [ring(ctx, "door", [(0.2470, 0.0015), (0.2585, 0.0015), (0.2620, 0.0050), (0.2620, 0.0230), (0.2600, 0.0290), (0.2555, 0.0325), (0.2500, 0.0330), (0.2465, 0.0310)], "laundry_mud_ring", n=96),
         hl.lathe("door", [(0.2468, 0.0220), (0.2468, 0.0316), (0.2440, 0.0345), (0.2300, 0.0385), (0.2050, 0.0420), (0.1850, 0.0425), (0.1730, 0.0405), (0.1670, 0.0360), (0.1660, 0.0230)], (0, 0, 0), ctx.mat("laundry_mud_dark"), None, 96, axis="y")]
    # inner side: white liner ring that closes the shell, with the rim the gasket seals on
    P.append(hl.lathe("door", [(0.2575, 0.0016), (0.2400, 0.0014), (0.2090, 0.0014), (0.2040, 0.0004), (0.2020, -0.0030), (0.1985, -0.0205), (0.1950, -0.0235), (0.1800, -0.0235), (0.1700, -0.0180), (0.1660, 0.0060), (0.1660, 0.0230)], (0, 0, 0), ctx.mat(F if kind == "dryer" else "laundry_mud_gasket"), None, 96, axis="y"))
    # grip: dark hollow with a bright bar in front of it on the free side
    a0 = 180 if s > 0 else 0; P.append(arc_bar(ctx, "door", 0.2170, a0 - 25, a0 + 25, 0.0600, 0.0170, 0.0090, "laundry_mud_ring", base=0.0360))
    d = ac.one(P, "door", root)
    if kind == "washer": bowl = [(0.1668, 0.0180), (0.1668, 0.0225), (0.1600, 0.0240), (0.1470, 0.0180), (0.1360, 0.0020), (0.1290, -0.0400), (0.1190, -0.0900), (0.1080, -0.1160), (0.0850, -deep + 0.004), (0.0400, -deep), (0, -deep - 0.001), (0, -deep - 0.006), (0.0420, -deep - 0.005), (0.0880, -deep - 0.001), (0.1120, -0.1190), (0.1235, -0.0910), (0.1338, -0.0405), (0.1405, 0.0000), (0.1500, 0.0140), (0.1610, 0.0185)]
    else: bowl = [(0.1668, 0.0180), (0.1668, 0.0225), (0.1600, 0.0245), (0.1200, 0.0290), (0.0600, 0.0315), (0, 0.0320), (0, 0.0275), (0.0600, 0.0270), (0.1200, 0.0245), (0.1600, 0.0200)]
    b = hl.lathe("door_glass", bowl + ([bowl[0]] if kind == "washer" else [bowl[0]]), (0, 0, 0), ctx.mat("laundry_mud_bowl"), d, 72, axis="y")
    d.data.transform(Matrix.Translation((-hx, 0, 0))); b.location = (-hx, 0, 0); d.location = (hx, YF - 0.0020, ZC)
    # latch hook, hinge arm, screws, note at the hook
    lx = -s * 0.2280 - hx; hl.box("latch", (0.0060, 0.0260, 0.0200), (lx, 0.0120, 0), ctx.mat("k_steel"), d, 0.0020); hl.box("latch_plate", (0.0140, 0.0016, 0.0560), (lx, -0.0006, 0), ctx.mat("k_steel"), d, 0.0006)
    hl.box("hinge_leaf", (0.0320, 0.0016, 0.1300), (s * 0.2400 - hx, -0.0006, 0), ctx.mat("k_steel"), d, 0.0006)
    for z in (-0.045, 0.045): rc.small_screw(ctx, "door_screw", 0.0040, (s * 0.2380 - hx, 0.0002, z), ctx.mat("k_steel"), d, "y")
    prints(ctx, "door_note", [("door_note" if kind == "washer" else "lint_note", 0, 0, 0, 0.8)], d, (-hx, 0.02375, -0.1880) if kind == "washer" else (-hx, 0.02375, -0.1880), (0, 0, 180))
    for a in range(0, 360, 24):        # the ring stays a ring for things that hit it: boxes around the glass
        q = RAD(a); ctx.col(d, (0.092, 0.032, 0.100), (0.212 * math.cos(q) - hx, -0.018, 0.212 * math.sin(q)), (0, -a, 0))
    ctx.col(d, (0.30, 0.006, 0.30), (-hx, -0.020, 0)); gx = -s * 0.217 - hx; ctx.col(d, (0.022, 0.022, 0.18), (gx, -0.054, 0))
    ctx.hs(d, {"joint": "hinge", "axis": "-z" if s < 0 else "z", "min": 0, "max": 114, "name": f"{kind} door", "feel": "fridge_door", "part": "door"})
    # what stays on the cabinet: the two knuckles, the strike
    [hl.cyl("hinge_knuckle", 0.0050, 0.0320, (s * 0.2740, YF - 0.0050, ZC + z - 0.0160), ctx.mat("laundry_mud_ring"), root, 0.0012, 18) for z in (-0.045, 0.045)]; hl.extrude("strike_plate", hl.rounded_rect(0.0190, 0.0460, 0.0040, 3), 0.0012, (-s * 0.2290, YF + 0.0002, ZC), ctx.mat("k_steel"), root, 0.0004, 1, plane="xz", holes=[hl.rounded_rect(0.0088, 0.0290, 0.0030, 3)]); rc.slots(ctx, "strike", [(-s * 0.2290, YF - 0.0002, ZC, 0.0096, 0.0002, 0.0300)], root); return d

def barrel(ctx, root, kind):
    """The drum: rotary, driven by the machine. Skins are seen from inside only."""
    R = 0.262; y0, y1 = -0.262, 0.232; n = 72; wash = kind == "washer"; pl = "laundry_mud_drum_plain"; mt = "laundry_mud_drum" if wash else pl; lip = 0.206 if wash else 0.222
    # profile from the lip at the front around the inside to the back plate (out = -y)
    A = flip(hl.lathe("drum", [(lip, -y0 - 0.004), (lip - 0.004, -y0), (lip - 0.001, -y0 - 0.010), (R - 0.030, -y0 - 0.026), (R - 0.008, -y0 - 0.040), (R, -y0 - 0.062)], (0, 0, 0), ctx.mat(pl), None, n, axis="y"))
    B = flip(hl.lathe("drum", [(R, -y0 - 0.062), (R, -y0 - 0.200), (R + 0.0020, -y0 - 0.206), (R, -y0 - 0.212), (R, -y1 + 0.030)], (0, 0, 0), ctx.mat(mt), None, n, axis="y"))
    C = flip(hl.lathe("drum", [(R, -y1 + 0.030), (R - 0.006, -y1 + 0.012), (R - 0.022, -y1 + 0.002), (R - 0.050, -y1), (0.196, -y1 + 0.004), (0.186, -y1 + 0.010), (0.080, -y1 + 0.012), (0.062, -y1 + 0.020), (0.030, -y1 + 0.026), (0, -y1 + 0.027)], (0, 0, 0), ctx.mat(pl), None, n, axis="y")); P = [A, B, C]
    for k in range(3):                       # three shallow pressings with holes in the back plate, three paddles
        a = RAD(90 + 120 * k); e = [(0.052 * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)) * (1.25 if wash else 1.0), 0.030 * math.sin(t)) for t in (2 * math.pi * i / 28 for i in range(28))]
        rows = []
        for f_, out in ((1.0, -y1 + 0.0115), (0.94, -y1 + 0.0150), (0.86, -y1 + 0.0160)): rows.append([((0.132 + v * f_) * math.cos(a) - u * f_ * math.sin(a), -out, (0.132 + v * f_) * math.sin(a) + u * f_ * math.cos(a)) for u, v in e])
        P.append(ac.skin(ctx, "drum", rows, "laundry_mud_drum", cap0=False, cap1=True))
        a = RAD(30 + 120 * k); L = y1 - y0 - 0.115; S = []
        for t, hgt, wid in ((0, 0.010, 0.050), (0.06, 0.040, 0.062), (0.5, 0.052, 0.068), (0.94, 0.040, 0.062), (1, 0.010, 0.050)):
            y = y0 + 0.075 + L * t; sec = [(-wid / 2, 0.004), (-wid * 0.36, -hgt * 0.45), (-wid * 0.17, -hgt * 0.90), (0, -hgt), (wid * 0.17, -hgt * 0.90), (wid * 0.36, -hgt * 0.45), (wid / 2, 0.004)]
            S.append([((R + v) * math.cos(a) - u * math.sin(a), y, (R + v) * math.sin(a) + u * math.cos(a)) for u, v in sec])
        P.append(ac.skin(ctx, "drum", S, "laundry_mud_gasket" if wash else "laundry_mud_front", cap0=True, cap1=True, angle=60))
    d = ac.one(P, "drum", root); d.location = (0, 0, ZC)
    m = 14
    for i in range(m):                       # clothes lie in it: ring of boxes, floor plates at both ends
        a = 360 * i / m; ctx.col(d, (0.012, y1 - y0, 2 * R * math.tan(math.pi / m) * 1.02), ((R + 0.005) * math.cos(RAD(a)), (y0 + y1) / 2, (R + 0.005) * math.sin(RAD(a))), (0, -a, 0))
    for i in range(m): a = 360 * i / m; ctx.col(d, (0.046, 0.010, 0.120), ((R - 0.022) * math.cos(RAD(a)), y0 + 0.012, (R - 0.022) * math.sin(RAD(a))), (0, -a, 0))
    ctx.col(d, (2 * R, 0.012, 2 * R), (0, y1 - 0.004, 0))
    for k in range(3): a = 30 + 120 * k; ctx.col(d, (0.052, y1 - y0 - 0.115, 0.036), ((R - 0.024) * math.cos(RAD(a)), (y0 + y1) / 2, (R - 0.024) * math.sin(RAD(a))), (0, -a, 0))
    ctx.hs(d, {"joint": "rotary", "axis": "y", "min": 0, "max": 360, "endless": True, "driven": True, "name": "drum", "feel": "generic", "part": "drum"}); return d

def cord_and_pipes(ctx, root, kind, gap=0.10):
    """Behind the machine: hoses or the exhaust pipe, down into the wall side. gap = distance to the wall."""
    y = YB; g = gap - 0.012
    if kind == "washer":
        w = y + gap - 0.001                  # the wall
        for i, (x, dot) in enumerate(((-0.170, "k_silicone_red"), (-0.090, "ceramic_glaze_blue"))):          # hose from the machine down in a loop and up to its bib
            hl.lathe("valve", [(0.0150, 0), (0.0150, 0.018), (0.0110, 0.020), (0, 0.020)], (x + 0.030, y, 0.905), ctx.mat("k_plastic_white"), root, 18, rot=(180, 0, 0), axis="y"); z = 0.860
            hl.tube("fill_hose", [(x + 0.030, y + 0.016, 0.905), (x + 0.030, y + 0.034, 0.905), (x + 0.040, y + 0.040, 0.640), (x + 0.012, y + g - 0.034, 0.520 + 0.03 * i), (x, w - 0.034, 0.650), (x, w - 0.034, z - 0.020)], 0.0085, mat=ctx.mat("range_steel_soft"), parent=root, n=12, fillet=0.030)
            b = [hl.lathe("bib", [(0.0270, 0), (0.0268, 0.0020), (0.0130, 0.0050), (0.0100, 0.0060), (0.0100, 0.0260), (0, 0.0260)], (x, w, z + 0.006), ctx.mat("k_brass"), None, 24, axis="y"), hl.lathe("bib", [(0.0125, 0), (0.0135, 0.0010), (0.0135, 0.0100), (0.0110, 0.0120), (0.0110, 0.0400), (0.0085, 0.0430), (0, 0.0430)], (x, w - 0.034, z - 0.024), ctx.mat("k_brass"), None, 22)]
            b += [hl.box("bib", (0.0420, 0.0110, 0.0065), (x, w - 0.034, z + 0.0220), ctx.mat(dot), None, 0.0022, 2, rot=(0, 0, 18 - 41 * i))]; ac.one(b, "bib", root)
        hl.tube("drain_hose", [(0.120, y - 0.004, 0.860), (0.120, y + 0.034, 0.860), (0.140, y + 0.040, 0.500), (0.060, y + 0.044, 0.420), (0.010, w - 0.032, 0.560), (0.010, w - 0.032, 0.860), (0.010, w + 0.004, 0.905)], 0.0130, mat=ctx.mat("k_plastic_grey"), parent=root, n=14, fillet=0.030)
    else:
        p = hl.fillet_path([(0.0, y - 0.004, 0.100), (0.0, y + g * 0.5, 0.100), (0.0, y + g * 0.5, 0.012)], 0.030, 8); q = [(0.0, y - 0.004, 0.110), (0, y + 0.030, 0.110)]
        hl.tube("exhaust", q, 0.0510, mat=ctx.mat("k_aluminium"), parent=root, n=28)
        n = 34; path = [(0.0, y + 0.028 + 0.052 * math.sin(i / n * math.pi / 2), 0.110 + 0.0 * i) for i in range(n + 1)]
        hl.sweep("exhaust_flex", path, hl.circle(0.0530, 28), mat=ctx.mat("k_aluminium"), parent=root, scale=[1 + 0.035 * (i % 2) for i in range(n + 1)])
    hl.tube("power_cord", [(0.250, y - 0.004, 0.820), (0.250, y + 0.030, 0.820), (0.260, y + 0.045, 0.400), (0.300, y + g - 0.010, 0.300), (0.300, y + g - 0.006, 0.420)], 0.0045, mat=ctx.mat("k_plastic_grey"), parent=root, n=8, fillet=0.035)
    w = y + gap - 0.0008; ac.one([hl.box("plug", (0.070, 0.0050, 0.114), (0.300, w - 0.0025, 0.440), ctx.mat("k_plastic_white"), None, 0.0016), hl.box("plug", (0.028, 0.0220, 0.0300), (0.300, w - 0.0158, 0.434), ctx.mat("k_plastic_grey"), None, 0.0050, 3)], "plug", root)

def front_loader(ctx, kind, gap=0.10, hand=None):
    root = ctx.root(kind); body(ctx, root, kind); console(ctx, root, kind); d = door(ctx, root, kind, hand); barrel(ctx, root, kind); cord_and_pipes(ctx, root, kind, gap); wash = kind == "washer"
    if wash:                                 # bellows between front panel and tub, with the fold that always keeps a coin, three drain holes at the bottom
        g = flip(hl.lathe("gasket", [(HOLE + 0.004, -YF + 0.0008), (HOLE - 0.002, -YF - 0.0010), (HOLE - 0.009, -YF - 0.0060), (0.2010, -YF - 0.0200), (0.2060, -YF - 0.0290), (0.2220, -YF - 0.0330), (0.2260, -YF - 0.0420), (0.2220, -YF - 0.0510), (0.2040, -YF - 0.0540), (0.1950, -YF - 0.0600), (0.1935, -YF - 0.0700), (0.1980, -YF - 0.0770), (0.2160, -YF - 0.0820), (0.2280, -YF - 0.0960), (0.2300, -YF - 0.1140)], (0, 0, ZC), ctx.mat("laundry_mud_gasket"), root, 80, axis="y"))
        rc.slots(ctx, "gasket_holes", [(x, YF + 0.0420, ZC - 0.2235, 0.0050, 0.0060, 0.0010) for x in (-0.014, 0, 0.014)], root); prints(ctx, "plate", [("plate", 0, YF - 0.0003, ZC - 0.2375, 0.54), ("warn", 0.0040, YF - 0.0003, ZC + 0.2390, 0.78, 1.2)], root)
        flip(hl.lathe("tub_front", [(0.2300, -YF - 0.1140), (0.2300, -YF - 0.1300)], (0, 0, ZC), ctx.mat("laundry_mud_void"), root, 48, axis="y"))
    else:                                    # fixed front ring of the dryer with the slot of the lint screen and a lamp
        flip(hl.lathe("bulkhead", [(HOLE + 0.004, -YF + 0.0008), (HOLE - 0.003, -YF - 0.0020), (HOLE - 0.006, -YF - 0.0120), (HOLE - 0.004, -YF - 0.0700), (HOLE + 0.004, -YF - 0.0980), (0.2320, -YF - 0.1080)], (0, 0, ZC), ctx.mat("laundry_mud_front"), root, 80, axis="y"))
        lint_screen(ctx, root)
    ctx.hs(root, {"behavior": kind, "name": kind, "body": "static"}); return root

def lint_screen(ctx, root):
    """Lint screen in the lower lip of the door opening, pulled up by its lip: cap that follows the round opening, grey frame, fine mesh on both sides, a coat of lint."""
    w, h, t = 0.1300, 0.1600, 0.0110; y = YF + 0.0480; Rr = 0.2085; z = ZC - Rr
    def arc(r, half, k=14): return [(r * math.sin(RAD(-half + 2 * half * i / k)), 0, Rr - r * math.cos(RAD(-half + 2 * half * i / k))) for i in range(k + 1)]
    P = [hl.sweep("lint", arc(Rr - 0.0040, 20.0), [(x, q) for x, q in hl.rounded_rect(0.0240, 0.0072, 0.0026, 3)], (0, 0, 0), ctx.mat("k_plastic_grey"), None, up=(0, 0, 1)), hl.box("lint", (0.0560, 0.0085, 0.0110), (0, 0, 0.0110), ctx.mat("k_plastic_grey"), None, 0.0030)]
    for sx in (-1, 0, 1): x = sx * (w / 2 - 0.003); top = Rr - math.sqrt(Rr * Rr - x * x) + 0.001; P.append(hl.box("lint", (0.0060, t, h + top), (x, 0, (top - h) / 2), ctx.mat("k_plastic_grey"), None, 0.0012))
    P.append(hl.box("lint", (w, t, 0.0060), (0, 0, -h + 0.003), ctx.mat("k_plastic_grey"), None, 0.0012))
    P += [hl.box("lint", (w / 2 - 0.006, 0.0006, h - 0.007), (sx * w / 4, sy * 0.0036, -h / 2), ctx.mat("laundry_mud_mesh"), None, 0) for sx in (-1, 1) for sy in (-1, 1)]
    o = ac.one(P, "lint", root); o.location = (0, y, z)
    fl = hl.grid("fluff", w - 0.020, h - 0.040, 18, 12, lambda u, v: ((u - 0.5) * (w - 0.020), -0.0008 - 0.0055 * max(0.0, math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.5 * (0.6 + 0.5 * math.sin(9 * u + 5 * v) * math.sin(7 * v - 3 * u)), -h + 0.012 + v * (h - 0.030)), (0, -0.0040, 0), mat=ctx.mat("laundry_mud_felt"), parent=o); ctx.hs(fl, {"part": "felt"})
    ctx.col(o, (w, t, h), (0, 0, -h / 2)); ctx.col(o, (w, 0.024, 0.018), (0, 0, 0.007)); ctx.hs(o, {"joint": "slide", "axis": "z", "min": 0, "max": 0.150, "name": "lint screen", "feel": "drawer_old", "part": "lint"})
    hl.sweep("lint_slot", arc(Rr - 0.0003, 21.5), [(-0.0140, -0.0004), (0.0140, -0.0004), (0.0140, 0.0004), (-0.0140, 0.0004)], (0, y, z), ctx.mat("laundry_mud_void"), root, up=(0, 0, 1))

# ------------------------------------------------------------------ small building parts
def toe_grille(ctx, name, w, h, at, parent, mat="laundry_mud_blue"):
    """Louvred register cover in a toe kick, back at at[1], face 4 mm in front of it: pressed frame, two rows of slots, dark behind."""
    n = int((w - 0.030) / 0.0125); sl = (h - 0.026) / 2; rows = [[(x + (i - (n - 1) / 2) * 0.0125, z + s * (sl / 2 + 0.003)) for x, z in hl.rounded_rect(0.0060, sl, 0.0028, 2)] for i in range(n) for s in (-1, 1)]
    P = [hl.extrude(name, hl.rounded_rect(w, h, 0.006, 3), 0.0030, (0, -0.0010, 0), ctx.mat(mat), None, 0.0010, 2, plane="xz", holes=rows), hl.box(name, (w - 0.010, 0.0008, h - 0.010), (0, -0.0004, 0), ctx.mat("laundry_mud_void"), None, 0)]
    o = ac.one(P, name, parent); o.location = at
    for s in (-1, 1): rc.small_screw(ctx, name + "_screw", 0.0030, (at[0] + s * (w / 2 - 0.007), at[1] - 0.0040, at[2]), ctx.mat("k_steel"), parent)
    return o

def twine(ctx, name, a, b, n=8, r=0.0011, mat="k_cardboard"): return hl.tube(name, [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(n + 1)], r, mat=ctx.mat(mat), n=6)
