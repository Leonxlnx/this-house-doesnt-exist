"""Woven seagrass basket for the wall cubbies, rounded box shape, wider at the rim, with a leather pull in front. Every row goes in front of one upright and behind the next one. Origin: middle of the footprint, front -Y.
FLOOR = height of the inside, IN = free width and depth there, RIM = height."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
META = {"id": "cubby_basket", "size": [0.292, 0.274, 0.213], "room": "f1_mudhall"}
W0, D0, W1, D1, H = 0.246, 0.218, 0.272, 0.244, 0.212; U, ROWS = 40, 14; FLOOR = 0.0135; IN = (W0 - 0.026, D0 - 0.026); RIM = H

def build(ctx, seed=0):
    r = __import__("random").Random(seed); m, le = ctx.mat("laundry_mud_seagrass"), ctx.mat("leather_cognac"); P = []; z0 = 0.0070; dz = (H - 0.014 - z0) / ROWS
    def ringpt(z):
        """Outline at height z, walked by its length from the middle of the front."""
        t = max(0.0, min(1.0, (z - z0) / (H - z0))); k = t ** 0.8; e = 0.0035 * math.sin(math.pi * t); at, L = mk.lm.outline([(x, y) for x, y in hl.rounded_rect(W0 + (W1 - W0) * k + 2 * e, D0 + (D1 - D0) * k + 2 * e, 0.045, 6)]); return lambda q, out=0.0: (lambda p: (p[0] + p[2] * out, p[1] + p[3] * out, z))(at(q * L))
    for j in range(ROWS):
        z = z0 + dz * (j + 0.5); g = ringpt(z); n = 2 * U; pts = []
        for i in range(n):
            s = 0.0027 * math.cos(math.pi * (i / 2 + j)) if i % 2 == 0 else 0.0; x, y, _ = g(i / n, s + r.uniform(-0.0005, 0.0005)); pts.append((x, y, z + r.uniform(-0.0008, 0.0008)))
        f = r.uniform(0.92, 1.10)            # flat round strand, blunt outside and inside; each row takes another stretch of it, so no colour stands in columns
        o = hl.sweep("row", pts, [(0.0040, dz * 0.24 * f), (0.0, dz * 0.55 * f), (-0.0040, 0.0), (0.0, -dz * 0.55 * f), (0.0040, -dz * 0.24 * f)], (0, 0, 0), m, None, closed=True, smooth_angle=hl.RAD(110)); q0 = r.random() * 0.384
        for l in o.data.uv_layers[0].data: l.uv[1] += q0
        P.append(o)
    G = [ringpt(z) for z in (z0, H * 0.35, H * 0.70, H - 0.008)]
    for i in range(U): P.append(hl.tube("upright", [g(i / U) for g in G], 0.0026, mat=m, n=4))
    for q, z, rr in ((0.0046, H - 0.0105, 0.0052), (-0.0046, H - 0.0100, 0.0052), (0.0, H - 0.0046, 0.0046)): g = ringpt(z); P.append(hl.tube("rim", [(lambda p: (p[0], p[1], p[2] + 0.0008 * math.sin(i * 1.7 + q * 900)))(g(i / 56, q)) for i in range(56)], rr, mat=m, n=6, closed=True))
    g = ringpt(z0); P.append(hl.tube("foot", [(lambda p: (p[0], p[1], 0.0046))(g(i / 44, -0.003)) for i in range(44)], 0.0046, mat=m, n=6, closed=True)); P.append(hl.extrude("floor", hl.rounded_rect(W0 - 0.004, D0 - 0.004, 0.043, 5), 0.0050, (0, 0, 0.0080), m, None, 0, 1))
    # leather pull: a strap folded over, one end each side of the third row, two brass rivets
    y = ringpt(H - 0.062)(0.0)[1] - 0.0052; pts = [(-0.034, y + 0.0004, H - 0.060), (-0.030, y - 0.0040, H - 0.066), (-0.018, y - 0.0110, H - 0.077), (0.0, y - 0.0135, H - 0.081), (0.018, y - 0.0110, H - 0.077), (0.030, y - 0.0040, H - 0.066), (0.034, y + 0.0004, H - 0.060)]
    P.append(hl.sweep("pull", [(-0.047, y + 0.0002, H - 0.0575)] + hl.catmull(pts, 4) + [(0.047, y + 0.0002, H - 0.0575)], hl.rounded_rect(0.0030, 0.0170, 0.0009, 2), (0, 0, 0), le, None, up=(0, 0, 1), smooth_angle=hl.RAD(50)))
    for s in (-1, 1): P.append(hl.lathe("rivet", [(0.0042, -0.0012), (0.0042, 0.0004), (0.0030, 0.0014), (0, 0.0017)], (s * 0.0420, y - 0.0012, H - 0.0580), ctx.mat(mk.BRASS), None, 14, axis="y"))
    root = mk.ac.one(P, "cubby_basket"); a, b = (W0 + W1) / 2, (D0 + D1) / 2; t = 0.0110
    ctx.col(root, (W0, D0, 0.0130), (0, 0, 0.0066))
    for s in (-1, 1): ctx.col(root, (a, t, H - 0.004), (0, s * (b / 2), H / 2), (s * -math.degrees(math.atan2((D1 - D0) / 2, H)), 0, 0)); ctx.col(root, (t, b, H - 0.004), (s * (a / 2), 0, H / 2), (0, s * math.degrees(math.atan2((W1 - W0) / 2, H)), 0))
    return mk.kc.prop(ctx, root, 0.62, "fabric", "basket", "compound", part="basket")
