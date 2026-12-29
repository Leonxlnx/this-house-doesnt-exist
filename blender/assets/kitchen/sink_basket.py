"""Wire caddy for the sponge, held by two suction cups on the inside wall of the sink: domed clear cups with a neck and a knob, two wire loops hang over the necks.
Origin: middle of the suction cups on that wall (back y=0), z=0 = wire floor. Inside 0.142 x 0.056."""
import sys, math, hl
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
META = {"id": "sink_basket", "size": [0.150, 0.082, 0.075], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.150, d=0.062, h=0.062):
    root = ctx.root("sink_basket"); m = ctx.mat("k_steel"); P = []; W = []; yb, yf = -0.0195, -0.0195 - d; cy = (yb + yf) / 2; r, R = 0.0011, 0.0020; zc = 0.0470; xs = (-0.043, 0.043)
    def ring(z, g, c): return [(x, y + cy, z) for x, y in hl.rounded_rect(w - 2 * g, d - 2 * g, c, 6)]
    for z, g, c, rr, n in ((h, 0, 0.012, R, 12), (0.0010, 0.004, 0.010, R * 0.85, 10), (h * 0.5, 0.002, 0.011, r, 8)): P.append(hl.tube("basket", ring(z, g, c), rr, mat=m, parent=root, n=n, closed=True))
    N = 9
    for i in range(N):            # wires run down the front, under the floor and up the back, welded to the inside of the rings
        x = -w / 2 + 0.015 + (w - 0.030) * i / (N - 1); P.append(hl.tube("basket", [(x, yf + 0.0024, h + 0.0004), (x, yf + 0.0064, 0.0028), (x, yb - 0.0064, 0.0028), (x, yb - 0.0024, h + 0.0004)], r, mat=m, parent=root, n=8, fillet=0.006)); W += [(x, yf + 0.0014, h), (x, yb - 0.0014, h), (x, yf + 0.0052, 0.0020), (x, yb - 0.0052, 0.0020)]
    for i in range(3):
        y = yf + d * (i + 1) / 4; P.append(hl.tube("basket", [(-w / 2 + 0.0024, y, h + 0.0004), (-w / 2 + 0.0064, y, 0.0006), (w / 2 - 0.0064, y, 0.0006), (w / 2 - 0.0024, y, h + 0.0004)], r, mat=m, parent=root, n=8, fillet=0.006)); W += [(-w / 2 + 0.0014, y, h), (w / 2 - 0.0014, y, h)]
    for x, y, z in W: P.append(hl.sphere("basket", 0.0021, (x, y, z), m, root, 8, (1.0, 1.0, 0.72)))          # the flattened welds
    for x in xs:                  # hooks: from the middle ring up and over the neck of the cup
        e = 0.0066; T = [(x - e, yb - 0.0018, h * 0.5), (x - e, yb + 0.0010, h * 0.5 + 0.007), (x - e, -0.0142, zc - 0.002)] + [(x - e * math.cos(math.pi * i / 10), -0.0142, zc + e * math.sin(math.pi * i / 10) - 0.0016) for i in range(11)] + [(x + e, -0.0142, zc - 0.002), (x + e, yb + 0.0010, h * 0.5 + 0.007), (x + e, yb - 0.0018, h * 0.5)]
        P.append(hl.tube("basket", T, 0.0012, mat=m, parent=root, n=8))
    hl.join(P, "basket"); C = []; cu = ctx.mat("surfaces_cup")
    for x in xs:                  # 50 mm dome, its pressed rim, neck and 11 mm knob
        C.append(hl.lathe("cups", [(0.0250, 0.0002), (0.0252, 0.0008), (0.0246, 0.0015), (0.0225, 0.0028), (0.0185, 0.0052), (0.0135, 0.0078), (0.0085, 0.0096), (0.0055, 0.0106), (0.0046, 0.0118), (0.0045, 0.0162), (0.0054, 0.0170), (0.0057, 0.0182), (0.0054, 0.0196), (0.0040, 0.0204), (0, 0.0206)], (x, 0, zc), cu, root, 40, rot=(90, 0, 0)))
        C.append(hl.lathe("cups", [(0.0248, 0.0003), (0.0205, 0.0003), (0.0198, 0.0009), (0.0150, 0.0040), (0.0060, 0.0070), (0, 0.0074)], (x, 0, zc), cu, root, 40, rot=(90, 0, 0)))          # underside: the flat ring that is pressed on the glaze
    hl.join(C, "cups"); ctx.col(root, (w, d, 0.004), (0, cy, 0.0005)); ctx.col(root, (w, 0.004, h), (0, yf, h / 2)); ctx.col(root, (w, 0.004, h), (0, yb, h / 2))
    for s in (-1, 1): ctx.col(root, (0.004, d, h), (s * w / 2, cy, h / 2))
    return root
