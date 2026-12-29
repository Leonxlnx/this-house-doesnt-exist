"""Hand-troweled plaster range hood with a mitred white-oak band, a 3 mm shadow line between them and a stainless insert: two lamps, fan and light buttons, two framed baffle filters.
Origin: wall plane, middle, at the lower edge (world 2.90, 11.70, 1.72). 1.20 wide, 0.58 deep, up to the ceiling at 3.05."""
import sys, math, hl
from mathutils import Vector, Matrix, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "hood_plaster", "size": [1.20, 0.58, 1.33], "room": "f1_kitchen"}
W, D, B, H = sc.HOOD_W, sc.HOOD_D, sc.BAND, sc.HOOD_TOP - sc.HOOD_Z; REVEAL = 0.0034

def plaster(ctx, root):
    """Sides and front, open towards the wall. The corners were pulled by hand: their radius wanders between 4 and 9 mm and the edge is never quite straight."""
    nx, ns, m = 22, 8, 6; n1 = lambda *p: noise.noise(Vector(p))
    def path(w, d, rl, rr):
        P = [(-w, -(d - rl) * i / ns) for i in range(ns)] + [(-w + rl - rl * math.cos(math.pi / 2 * i / m), -d + rl - rl * math.sin(math.pi / 2 * i / m)) for i in range(m + 1)]
        P += [(-w + rl + (2 * w - rl - rr) * i / nx, -d) for i in range(1, nx)]; return P + [(w - rr + rr * math.sin(math.pi / 2 * i / m), -d + rr - rr * math.cos(math.pi / 2 * i / m)) for i in range(m + 1)] + [(w, -(d - rr) * (ns - 1 - i) / ns) for i in range(ns)]
    z0 = B + REVEAL; nz = 34; zs = [B + 0.74 * (i / nz) for i in range(1, nz + 1)] + [B + 0.74 + (H + 0.004 - B - 0.74) * i / 9 for i in range(1, 10)]; R, U = [], []; v = 0.0; last = None
    for inset, z in [(0.0200, z0), (0.0070, z0), (0.0024, z0 + 0.0006), (0.0006, z0 + 0.0024), (0.0, z0 + 0.0060)] + [(0.0, z) for z in zs]:
        w, d = sc.hood_section(sc.HOOD_Z + max(z, B)); f = min(1, max(0.0, (z - z0) / 0.05)); rl, rr = (0.0066 + 0.0030 * max(-1, min(1, 1.6 * n1(3.1 + s, z * 7.5, 0.5) + 0.7 * n1(s, z * 21, 7.7))) for s in (0.0, 40.0)); P = path(w - inset, d - inset, rl, rr); ring = []
        for i, (x, y) in enumerate(P):
            t = Vector(P[min(i + 1, len(P) - 1)]) - Vector(P[max(i - 1, 0)]); t.normalize(); n = Vector((t.y, -t.x)) * (1 if y < -1e-6 else 0); q = Vector((x, y, z)); near = math.exp(-(max(0.0, w - abs(x)) + max(0.0, d + y)) / 0.03) if y < -1e-6 else 0.0          # 1 at the corner
            a = (noise.noise(q * 5.0) * 0.0021 + noise.noise(q * 11 + Vector((7, 0, 0))) * 0.0010 + noise.noise(q * 24 + Vector((0, 3, 0))) * 0.00035) * (0.25 + 0.75 * f) + near * (0.0024 * n1(math.copysign(5, x), z * 9, 2.2) + 0.0012 * n1(math.copysign(9, x), z * 30, 4.4)) * f
            ring.append((x + n.x * a, y + n.y * a, z))
        c = Vector((0, -(d - inset), z)); v += (c - last).length if last else 0; last = c; s = [0.0]
        for p, q2 in zip(P, P[1:]): s.append(s[-1] + math.dist(p, q2))
        R.append(ring); U.append([(a - s[-1] / 2, v) for a in s])
    return sc.skin("plaster", R, ctx.mat("surfaces_plaster"), root, closed=False, uv=U, angle=math.radians(75))

def board(ctx, root, name, a, b, prof, e0, e1, seed):
    """One board of the band from a to b (outer line, counter-clockwise seen from below the ceiling), 45 degree mitres where e0/e1. prof: (depth into the hood, z). Own piece of veneer, eased arrises, a hairline at the mitre."""
    A, E = Vector(a), Vector(b); L = (E - A).length; t = (E - A) / L; inn = Vector((-t.y, t.x)); g = 0.00012; R, U = [], []; acc = [0.0]; ou, ov = 0.13 * seed + 0.02, 0.61 * seed
    for p, q in zip(prof, prof[1:] + prof[:1]): acc.append(acc[-1] + math.dist(p, q))
    c = 0.0013; ease = lambda dp: max(0.0, 1 - dp / c)          # the outer corner of the mitre is rounded like the other arrises
    for s, extra in ((0.0, 0.0), (0.0, c * 0.35), (0.0, c), (1.0, c), (1.0, c * 0.35), (1.0, 0.0)):
        mit = e0 if s == 0.0 else e1; ring, row = [], []
        for i, (dp, z) in enumerate(prof):
            k = (dp + g if mit else 0.0) + extra; off = 0.0
            if mit and extra < c * 0.9: off = (c * 0.42 if extra == 0 else c * 0.13) * ease(dp)
            x = k if s == 0.0 else L - k; q = A + t * x + inn * (dp + off); ring.append((q.x, q.y, z)); row.append((acc[i] + ou, x + ov))
        R.append(ring); U.append(row)
    return sc.skin(name, R, ctx.mat("surfaces_oak"), root, cap0=True, cap1=True, uv=U, angle=math.radians(40), flip=True)

def band(ctx, root):
    t, r = 0.022, 0.0013; k = r * (1 - math.sqrt(0.5)); prof = [(t, 0.0010), (t - 0.0010, 0), (r, 0), (k, k), (0, r), (0, B - r), (k, B - k), (r, B), (t, B)]
    for a, b, e0, e1, s in (((-W, -0.0005), (-W, -D), 0, 1, 1), ((-W, -D), (W, -D), 1, 1, 2), ((W, -D), (W, -0.0005), 1, 0, 3)): board(ctx, root, "band", a, b, prof, e0, e1, s)
    y = 0.0050; hl.sweep("reveal", [(-W + 0.009 + y, -0.0005, 0), (-W + 0.009 + y, -D + 0.009 + y, 0), (W - 0.009 - y, -D + 0.009 + y, 0), (W - 0.009 - y, -0.0005, 0)], [(-0.004, B - 0.004), (0, B - 0.004), (0, B + REVEAL + 0.004), (-0.004, B + REVEAL + 0.004)], mat=ctx.mat("surfaces_reveal"), parent=root)          # bottom of the shadow line

def insert(ctx, root):
    """Stainless liner, seen from the cooktop."""
    st, inn, blk = ctx.mat("k_steel_brushed"), ctx.mat("k_steel"), ctx.mat("k_plastic_black"); X, Y0, Y1 = 0.432, -0.540, -0.070; t = 0.020; P = []
    hl.extrude("soffit", [(-W + t, -D + t), (W - t, -D + t), (W - t, -0.0005), (-W + t, -0.0005)], 0.012, (0, 0, 0.014), ctx.mat("paint_trim_white"), root, 0, holes=[[(-X, Y0), (X, Y0), (X, Y1), (-X, Y1)]])
    P.append(hl.sweep("liner", [(-X, Y0, 0), (X, Y0, 0), (X, Y1, 0), (-X, Y1, 0)], [(0.0150, 0.0140), (0.0150, 0.0128), (0.0000, 0.0126), (-0.0012, 0.0132), (-0.0020, 0.0146), (-0.0090, 0.0640), (-0.0078, 0.0642), (-0.0006, 0.0150)], mat=st, parent=root, closed=True))
    zf, yf = 0.0284, Y0 + 0.0440; LX = (-0.290, 0.290); BX = (-0.026, 0.026)
    P.append(hl.extrude("liner", [(-X + 0.005, Y0 + 0.003), (X - 0.005, Y0 + 0.003), (X - 0.005, Y0 + 0.085), (-X + 0.005, Y0 + 0.085)], 0.0012, (0, 0, zf), st, root, 0, grain="x", holes=[[(x + a, yf + b) for a, b in hl.circle(r, 40)] for x, r in ((LX[0], 0.0315), (LX[1], 0.0315), (BX[0], 0.0104), (BX[1], 0.0104))]))
    P.append(hl.box("liner", (2 * X - 0.012, 0.0012, 0.030), (0, Y0 + 0.0850, 0.0436), st, root, 0.0002, grain="x")); P.append(hl.box("liner", (2 * X - 0.02, Y1 - Y0 - 0.02, 0.0012), (0, (Y0 + Y1) / 2, 0.0640), blk, root, 0)); hl.join(P, "liner")
    # two cassettes: 18 mm frame that stands 4 mm lower than its baffles, 3 mm of dark between them, 13 baffles every 29.5 mm with turned-up edges, a second row above covers the gaps
    gap, y0, y1 = 0.0030, Y0 + 0.0890, Y1 - 0.0100; fw = X - 0.0100 - gap / 2; fd = y1 - y0; fr = 0.0180; zl = 0.0330
    for k, sx in enumerate((-1, 1)):
        F = []; cx = sx * (fw / 2 + gap / 2); cy = (y0 + y1) / 2; n = 13; pitch = (fw - 2 * fr - 0.004) / n
        sec = [(0, 0.0010), (0.0010, 0), (fr - 0.0010, 0), (fr, 0.0010), (fr, 0.0040), (fr - 0.0008, 0.0040), (fr - 0.0010, 0.0012), (0.0012, 0.0012), (0.0010, 0.0130), (0, 0.0130)]
        x0, x1 = cx - fw / 2, cx + fw / 2; F.append(hl.sweep("filter", [(x0, y0, zl), (x0, y1, zl), (x1, y1, zl), (x1, y0, zl)], sec, mat=st, parent=root, closed=True))
        for px, py in ((x0, y0), (x0, y1), (x1, y0), (x1, y1)):          # the welded mitre of the frame
            ux, uy = (1 if px == x0 else -1), (1 if py == y0 else -1); F.append(hl.box("filter", (fr * 1.30, 0.0004, 0.0002), (px + ux * fr / 2, py + uy * fr / 2, zl - 0.00004), blk, root, 0, rot=(0, 0, 45 * ux * uy)))
        low = [(-0.0092, 0.0062), (-0.0092, 0.0012), (-0.0084, 0.0002), (0.0084, 0.0002), (0.0092, 0.0012), (0.0092, 0.0062), (0.0070, 0.0070), (0.0070, 0.0062), (0.0084, 0.0055), (0.0084, 0.0016), (0.0078, 0.0010), (-0.0078, 0.0010), (-0.0084, 0.0016), (-0.0084, 0.0055), (-0.0070, 0.0062), (-0.0070, 0.0070)]
        X0 = cx - fw / 2 + fr + 0.002; a = hl.sweep("filter", [(0, fr - 0.003, 0), (0, fd - fr + 0.003, 0)], low, (X0 + pitch / 2, y0, zl + 0.0042), st, root); F += [a] + [hl.copy(a, at=(X0 + pitch * (i + 0.5), y0, zl + 0.0042)) for i in range(1, n)]
        up = hl.sweep("filter", [(0, fr - 0.003, 0), (0, fd - fr + 0.003, 0)], [(x * 1.12, -z) for x, z in low][::-1], (X0 + pitch, y0, zl + 0.0205), st, root); F += [up] + [hl.copy(up, at=(X0 + pitch * (i + 1), y0, zl + 0.0205)) for i in range(1, n - 1)]
        for s in (-1, 1): F.append(hl.box("filter", (0.0022, 0.0030, 0.0002), (cx + s * 0.09, y0 + fr - 0.0005, zl + 0.0043), blk, root, 0))
        # latch knob: turned steel, 14 mm, on a round plate
        F.append(hl.lathe("filter", [(0, 0.0165), (0.0045, 0.0164), (0.0064, 0.0156), (0.0070, 0.0140), (0.0068, 0.0110), (0.0050, 0.0078), (0.0042, 0.0050), (0.0046, 0.0018), (0.0078, 0.0012), (0.0082, 0.0004), (0.0082, 0.0)], (cx, y0 + fr / 2, zl), inn, root, 28, rot=(180, 0, 0))); hl.join(F, f"filter{k}")
    hl.box("shade", (2 * X - 0.022, 0.0010, 0.012), (0, y1 + 0.0050, 0.0420), blk, root, 0)
    # lamps: 68 mm steel bezel, frosted glass 3 mm inside it
    for i, x in enumerate(LX):
        hl.lathe("lamp", [(0.0312, -0.0010), (0.0338, 0.0000), (0.0342, 0.0008), (0.0340, 0.0018), (0.0328, 0.0026), (0.0308, 0.0028), (0.0292, 0.0022), (0.0284, 0.0010), (0.0282, -0.0014)], (x, yf, zf), inn, root, 60, rot=(180, 0, 0))
        l = hl.lathe("lens", [(0.0284, -0.0010), (0.0200, -0.0004), (0, 0.0)], (x, yf, zf), ctx.mat("surfaces_lamp"), root, 48, rot=(180, 0, 0)); l["group"] = "hood_l"; l.visible_shadow = False
        ctx.fx(f"light_{i + 1}", {"part": f"light_{i + 1}", "light": {"group": "hood_l", "type": "spot", "watts": 20, "kelvin": 2850, "angle": 80, "blend": 0.65, "dir": [0, 0, -1], "size": [0.05, 0.05]}}, (x, yf, zf - 0.0030), root)
    # buttons: 17.4 mm in a ring, 0.6 mm of dark around them, the sign etched 4.6 mm high
    pr = ctx.mat("k_print_dark")
    for x, part, name in ((BX[0], "btn_fan", "hood fan"), (BX[1], "btn_light", "hood light")):
        hl.lathe("bezel", [(0.0102, -0.0030), (0.0114, 0.0), (0.0118, 0.0006), (0.0117, 0.0013), (0.0110, 0.0018), (0.0100, 0.0018), (0.0094, 0.0012), (0.0093, 0.0002), (0.0093, -0.0050)], (x, yf, zf), inn, root, 44, rot=(180, 0, 0)); hl.lathe("bezel_gap", [(0.0070, -0.0020), (0.0094, -0.0020)], (x, yf, zf), blk, root, 32, rot=(180, 0, 0))
        b = hl.lathe(part, [(0.0087, -0.0040), (0.0087, 0.0028), (0.0084, 0.0036), (0.0077, 0.0040), (0.0050, 0.0040), (0, 0.0040)], (0, 0, 0), inn, None, 44); b.data.transform(Matrix.Rotation(math.pi, 4, "X")); b.location = (x, yf, zf); b.parent = root
        ctx.hs(b, {"part": part, "joint": "press", "axis": "z", "depth": 0.0022, "name": name, "feel": "button"}); ctx.col(b, (0.018, 0.018, 0.008), (0, 0, 0)); I = []; zi = -0.00405; F2 = lambda pts, at=(0, 0): I.append(hl.extrude("mark", [(p + at[0], q + at[1]) for p, q in pts], 0.00016, (0, 0, zi - 0.0001), pr, b, 0))
        if part == "btn_fan":        # three curved blades and a hub
            F2(hl.circle(0.00045, 14))
            for a in (90, 210, 330):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); bl = [(0.00035 + 0.0022 * u, 0.0) for u in (0,)] + [(0.0004 + 0.0021 * u, 0.00095 * math.sin(math.pi * u ** 0.75)) for u in (0.2, 0.4, 0.6, 0.8, 0.95)] + [(0.0024, -0.0001), (0.0016, -0.0003)]; F2([(p * ca - q * sa, p * sa + q * ca) for p, q in bl])
        else:                        # a bulb with its rays
            ring = hl.circle(0.00115, 24); I.append(hl.extrude("mark", [(p, q + 0.0002) for p, q in ring], 0.00016, (0, 0, zi - 0.0001), pr, b, 0, holes=[[(p * 0.68, q * 0.68 + 0.0002) for p, q in ring]])); F2([(-0.0005, -0.0016), (0.0005, -0.0016), (0.0005, -0.0011), (-0.0005, -0.0011)]); F2([(-0.0004, -0.0021), (0.0004, -0.0021), (0.0004, -0.0018), (-0.0004, -0.0018)])
            for a in (0, 45, 90, 135, 180): I.append(hl.box("mark", (0.0008, 0.0003, 0.00016), (0.00195 * math.cos(math.radians(a)), 0.0002 + 0.00195 * math.sin(math.radians(a)), zi), pr, b, 0, rot=(0, 0, a)))
        for o in I: o.data.transform(Matrix.Diagonal((1, -1, 1, 1))); o.data.flip_normals()
        for o in I: o.location.y *= -1; o.rotation_euler.z *= -1
        hl.join(I, "mark")

@lean.tight(0.0003, 0.3, only=("filter", "lamp", "liner"))
def build(ctx, seed=0):
    root = ctx.root("hood_plaster"); ctx.hs(root, {"behavior": "hood", "id": "hood", "name": "range hood", "group": "hood_l", "air": [0, -0.25, 0.03]}); band(ctx, root); plaster(ctx, root); insert(ctx, root)
    ctx.col(root, (2 * W, D, 0.10), (0, -D / 2, 0.07)); ctx.col(root, (1.04, 0.47, 0.16), (0, -0.235, 0.20)); ctx.col(root, (0.90, 0.36, 0.30), (0, -0.18, 0.43)); ctx.col(root, (0.80, 0.31, 0.75), (0, -0.155, 0.955))
    return root
