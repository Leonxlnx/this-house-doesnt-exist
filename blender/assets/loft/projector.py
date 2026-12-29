"""Home cinema projector on a ceiling mount: white housing 0.34 x 0.27 x 0.105 m, hung upside down as usual, lens in a recessed ring, intake grilles, connections and two cables at the back that go up the pipe.
Origin: ceiling plane, the lens looks to -Y. drop = ceiling to the middle of the housing. Behaviour projector; parts lens, led (screen materials, dark when off), power (press joint on the side that hangs down)."""
import math
import hl
from loft_common import *
META = {"id": "projector", "size": [0.340, 0.300, 0.300], "room": "f3_loft"}
W, D, H = 0.340, 0.262, 0.104; LX = 0.082                                  # housing; the lens sits beside the middle

def build(ctx, seed=0, drop=0.235, cable=True):
    m = ctx.mat; root = ctx.root("projector"); white, black, dark, steel, print_ = m("loft_white_plastic"), m("loft_arc_black"), m("loft_dark"), m("stainless_brushed"), m("loft_shorts_blue"); zc = -drop; P = []
    # two shells with a shadow gap, softly rounded in plan and across the edges
    plan = [(x, y) for x, y in hl.rounded_rect(W, D, 0.034, 9)]
    def shell(name, z0, z1, up):
        h = z1 - z0; prof = [(0.0, 0.0), (0.0, 0.62), (0.0012, 0.76), (0.0045, 0.88), (0.0105, 0.965), (0.0190, 1.0)]; V, F, U = [], [], []; N = out_normals(plan); n = len(plan)
        for ins, k in prof: V += [(p[0] - q[0] * ins, p[1] - q[1] * ins, z0 + h * (k if up else 1 - k)) for p, q in zip(plan, N)]
        L = [0.0]
        for i in range(n): L.append(L[-1] + math.dist(plan[i], plan[(i + 1) % n]))
        for j in range(len(prof) - 1):
            for i in range(n):
                k = (i + 1) % n; f = [(j * n + i, (L[i], j * 0.012)), (j * n + k, (L[i + 1], j * 0.012)), ((j + 1) * n + k, (L[i + 1], (j + 1) * 0.012)), ((j + 1) * n + i, (L[i], (j + 1) * 0.012))]; f = f if up else f[::-1]; F.append(tuple(a for a, _ in f)); U += [b for _, b in f]
        t = (len(prof) - 1) * n; f = list(range(t, t + n)); f = f if up else f[::-1]; F.append(tuple(f)); U += [(V[a][0], V[a][1]) for a in f]; return np_mesh(name, V, F, U, white, None, angle=40)
    P += [shell("upper", zc + 0.0008, zc + H / 2, True), shell("lower", zc - H / 2, zc - 0.0008, False)]; P.append(hl.extrude("gap", hl.rounded_rect(W - 0.0030, D - 0.0030, 0.0325, 6), 0.0030, (0, 0, zc - 0.0015), dark, None, 0, 0))
    # face: lens ring, glass, focus ring; intake grille beside it
    yf = -D / 2; P.append(hl.lathe("bezel", [(0.0500, -0.0004), (0.0505, 0.0014), (0.0490, 0.0026), (0.0452, 0.0020), (0.0420, -0.0040), (0.0400, -0.0100)], (LX, yf, zc), steel, None, 44, rot=(90, 0, 0))); P.append(hl.lathe("well", [(0.0402, -0.0090), (0.0392, -0.0160), (0.0370, -0.0175)], (LX, yf - 0.0002, zc), black, None, 56, rot=(90, 0, 0)))
    P.append(hl.cyl("wellfloor", 0.0405, 0.0008, (LX, yf - 0.0004, zc), dark, None, 0, 48, rot=(90, 0, 0)))
    P.append(hl.lathe("barrel", [(0.0385, 0.0004), (0.0385, 0.0100), (0.0378, 0.0112), (0.0345, 0.0116), (0.0322, 0.0090), (0.0300, 0.0036)], (LX, yf, zc), black, None, 44, rot=(90, 0, 0))); [P.append(hl.box("rib", (0.0011, 0.0060, 0.0016), (LX + 0.0386 * math.cos(a), yf - 0.0055, zc + 0.0386 * math.sin(a)), black, None, 0, 1, rot=(0, -math.degrees(a) + 90, 0))) for a in [2 * math.pi * i / 40 for i in range(40)]]
    gx0, gx1, gz = -W / 2 + 0.040, LX - 0.070, 0.030; P.append(hl.extrude("grille_bed", [(x + (gx0 + gx1) / 2, z + zc) for x, z in hl.rounded_rect(gx1 - gx0 + 0.006, 2 * gz + 0.006, 0.0060, 4)], 0.0009, (0, yf - 0.0003, 0), dark, None, 0.0002, 1, plane="xz"))
    n = 25; [P.append(hl.box("fin", (0.0026, 0.0034, 2 * gz), (gx0 + (gx1 - gx0) * i / (n - 1), yf - 0.0012, zc), white, None, 0.0009, 1)) for i in range(n)]
    for s in (-1, 1):                                                      # sides: air slots
        x = s * W / 2; [P.append(hl.box("slot", (0.0010, 0.0034, 0.050), (x + s * 0.0001, -0.070 + 0.0082 * i, zc), dark, None, 0, 1)) for i in range(18)]
    # back: connections
    yb = D / 2; P.append(hl.extrude("panel", [(x, z + zc) for x, z in hl.rounded_rect(0.236, 0.050, 0.0050, 4)], 0.0009, (0, yb + 0.0006, 0), black, None, 0.0003, 1, plane="xz"))
    for x, w, h, mt in ((-0.092, 0.0150, 0.0055, steel), (-0.068, 0.0150, 0.0055, steel), (-0.044, 0.0128, 0.0052, m("loft_port_blue"))): P.append(hl.box("port", (w, 0.0012, h), (x, yb + 0.0011, zc + 0.006), mt, None, 0.0005, 1)); P.append(hl.box("hole", (w - 0.0022, 0.0014, h - 0.0022), (x, yb + 0.0012, zc + 0.006), dark, None, 0.0003, 1))
    P.append(hl.cyl("jack", 0.0042, 0.0016, (-0.018, yb + 0.0002, zc + 0.006), steel, None, 0.0004, 18, rot=(-90, 0, 0))); P.append(hl.cyl("jackhole", 0.0019, 0.0020, (-0.018, yb + 0.0002, zc + 0.006), dark, None, 0, 12, rot=(-90, 0, 0))); P.append(hl.box("inlet", (0.028, 0.0030, 0.021), (0.088, yb + 0.0012, zc), black, None, 0.0020, 2))
    # controls on the lid, which hangs down
    zl = zc - H / 2; [P.append(hl.cyl("key", 0.0042, 0.0010, (0.040 + 0.0135 * math.cos(a), 0.062 + 0.0135 * math.sin(a), zl - 0.0008), white, None, 0.0003, 20)) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]; P.append(hl.cyl("ok", 0.0052, 0.0010, (0.040, 0.062, zl - 0.0008), white, None, 0.0003, 22))
    P.append(at_rot(flat(hl.text("brand", "orvane", 0.0125, 0.0002, (0, 0, 0), m("loft_plastic_black"), None, (90, 0, 0))), (-0.085, yf - 0.0002, zc + 0.0415), (0, 180, 0)))       # upside down like the housing
    # mount: plate on the ceiling, pipe, spider with four arms into the feet
    P.append(hl.lathe("canopy", [(0.0620, 0), (0.0620, -0.0060), (0.0605, -0.0090), (0.0560, -0.0105), (0.0240, -0.0120), (0.0215, -0.0150), (0.0215, -0.0270), (0.0190, -0.0285)][::-1], (0, 0.030, 0), white, None, 48)); zt = zc + H / 2 + 0.0260; P.append(hl.cyl("pipe", 0.0175, -zt - 0.010, (0, 0.030, zt), white, None, 0.0006, 32)); P.append(hl.lathe("joint", [(0.0175, 0.018), (0.0250, 0.016), (0.0260, 0.010), (0.0260, -0.002), (0.0245, -0.006), (0.0, -0.006)][::-1], (0, 0.030, zt), white, None, 36))
    P.append(hl.extrude("hub", hl.circle(0.034, 32), 0.0040, (0, 0.030, zt - 0.0095), white, None, 0.0008, 2))
    for x, y in ((-0.118, -0.082), (0.118, -0.082), (-0.118, 0.090), (0.118, 0.090)):
        a = math.atan2(y - 0.030, x); q = (0.026 * math.cos(a), 0.030 + 0.026 * math.sin(a)); l = math.dist(q, (x, y)); P.append(hl.box("arm", (l + 0.016, 0.0190, 0.0030), ((q[0] + x) / 2, (q[1] + y) / 2, zt - 0.0110), white, None, 0.0009, 2, rot=(0, 0, math.degrees(a)))); z = zc + H / 2 - 0.0010; P.append(hl.cyl("stud", 0.0042, zt - 0.0110 - z, (x, y, z), steel, None, 0.0003, 14)); P.append(hl.cyl("pad", 0.0095, 0.0050, (x, y, z), black, None, 0.0008, 22)); P.append(hl.cyl("nut", 0.0060, 0.0040, (x, y, zt - 0.0095), steel, None, 0.0004, 6))
    if cable:
        for x, y0, r, mt in ((-0.092, yb + 0.0016, 0.0032, black), (0.088, yb + 0.0030, 0.0036, black)):
            s = 1 if x > 0 else -1; P.append(hl.box("plug", (0.0200, 0.0260, 0.0115) if x < 0 else (0.0260, 0.0300, 0.0190), (x, y0 + (0.013 if x < 0 else 0.015), zc + (0.006 if x < 0 else 0)), mt, None, 0.0024, 2)); z = zc + (0.006 if x < 0 else 0)
            path = hl.catmull([(x, y0 + 0.024, z), (x * 0.96, y0 + 0.050, z + 0.004), (x * 0.70, y0 + 0.048, z + 0.050), (x * 0.36, 0.085, zt - 0.010), (s * 0.0225, 0.052, zt + 0.030), (s * 0.0100, 0.0510, zt + 0.052), (s * 0.0060, 0.0512, -0.050), (s * 0.0060, 0.0512, -0.0120)], 6); P.append(hl.tube("cable", path, r, mat=mt, n=7))
        for z in (zt + 0.052, -0.050): P.append(hl.tube("tie", [(0.0182 * math.cos(t) * (1.0 if abs(math.sin(t)) < 2 else 1), 0.034 + (0.0225 if math.sin(t) > 0 else 0.0230) * math.sin(t), z) for t in [2 * math.pi * i / 14 for i in range(14)]], 0.0013, mat=black, n=4, closed=True))
    one(P, "projector_body", root); ctx.col(root, (W, D, H), (0, 0, zc)); ctx.col(root, (0.050, 0.050, -zt), (0, 0.030, zt / 2))
    # glass, a shallow dome whose picture runs 0 to 1
    r0, n, k = 0.0305, 40, 6; V, F, U = [(LX, yf - 0.0082, zc)], [], []
    for j in range(1, k + 1): V += [(LX + r0 * j / k * math.cos(2 * math.pi * i / n), yf - 0.0082 + 0.0052 * (j / k) ** 2, zc + r0 * j / k * math.sin(2 * math.pi * i / n)) for i in range(n)]
    uv = lambda q: (0.5 + (V[q][0] - LX) / (2 * r0), 0.5 + (V[q][2] - zc) / (2 * r0))
    for i in range(n): i2 = (i + 1) % n; f = (0, 1 + i, 1 + i2); F.append(f); U += [uv(q) for q in f]; [(F.append(g), U.extend(uv(q) for q in g)) for g in [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + i2, 1 + j * n + i2) for j in range(k - 1)]]
    g = np_mesh("lens", V, F, U, m("loft_lens"), root, angle=60); ctx.hs(g, {"part": "lens"})
    led = hl.cyl("led", 0.0016, 0.0006, (0.070, 0.092, zl - 0.0005), m("loft_led"), root, 0, 14); ctx.hs(led, {"part": "led"})
    b = join_at([hl.cyl("power", 0.0062, 0.0014, (0, 0, -0.0010), white, None, 0.0004, 26), hl.tube("sign", [(0.0026 * math.sin(a), 0.0026 * math.cos(a), -0.0011) for a in [0.6 + (2 * math.pi - 1.2) * i / 16 for i in range(17)]], 0.00028, mat=m("loft_plastic_black"), n=4), hl.box("sign2", (0.00055, 0.0030, 0.0003), (0, 0.0020, -0.0011), m("loft_plastic_black"), None, 0, 0)], "power_key", root, (0.070, 0.078, zl)); ctx.hs(b, {"joint": "press", "axis": "z", "depth": 0.0010, "feel": "button", "part": "power", "name": "power"}); ctx.col(b, (0.020, 0.020, 0.0060), (0, 0, -0.0030))
    ctx.hs(root, {"behavior": "projector", "name": "projector", "mat": "plastic"}); return root
