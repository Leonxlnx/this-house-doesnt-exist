"""Bath wall lights. kind 'globe': one opal glass globe on a turned cup, arm and round back plate. kind 'tube': one opal cylinder. kind 'bar': three opal cylinders on a long back plate, over a mirror.
Origin: finished wall, on the floor below the lamp; z = height of the back plate. Each lamp has its own light in the light group `group`; the glass glows with it."""
import os, sys, math, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
META = {"id": "sconce_bath", "size": [0.15, 0.19, 0.27], "room": "f2_primary_bath"}

def glow(o, z0, z1, v=None):
    """U once round, V 0 at the neck and 1 at the far end: the glow pictures are drawn for that."""
    me = o.data; uv = me.uv_layers["UVMap"].data; V = [v.co for v in me.vertices]; W = [l.vertex_index for l in me.loops]
    for f in me.polygons:
        L = list(f.loop_indices); C = [V[W[i]] for i in L]; m = math.atan2(sum(c[1] for c in C), sum(c[0] for c in C))
        for i, c in zip(L, C): a = m if math.hypot(c[0], c[1]) < 1e-6 else m + (math.atan2(c[1], c[0]) - m + math.pi) % (2 * math.pi) - math.pi; uv[i].uv = (a / (2 * math.pi), (c[2] - z0) / (z1 - z0) if v is None else v)
    return o

def glass(ctx, root, kind, at):
    """Mouth-blown opal glass: bright round the bulb and falling off to the ends, 3 mm thick, with a glass lip on the cup (globe) or a darker cut edge at the open top (tube)."""
    if kind == "globe":
        R = 0.0720; a0 = math.asin(0.0300 / R); c = 0.0130 + R * math.cos(a0); P = [(0.0285, -0.0060), (0.0300, -0.0050), (0.0300, 0.0072), (0.0310, 0.0076), (0.0324, 0.0086), (0.0329, 0.0100), (0.0325, 0.0116), (0.0320, 0.0126)] + [(R * math.sin(a), c - R * math.cos(a)) for a in [a0 + 0.055 + (math.pi - a0 - 0.055) * i / 22 for i in range(22)]] + [(0, c + R)]
        return glow(hl.lathe("shade", P, at, ctx.mat("bath_fixtures_opal_globe"), root, 52), -0.006, c + R), c
    r, h, t = 0.0430, 0.1500, 0.0030; g = ctx.mat("bath_fixtures_opal_tube"); O = [(0.0285, -0.0060), (0.0300, -0.0050), (0.0300, 0.0030), (0.0330, 0.0080), (0.0400, 0.0120), (r - 0.0006, 0.0190), (r, 0.0260), (r, h * 0.45), (r, h - 0.0014)]; E = [(r, h - 0.0014), (r - 0.0004, h - 0.0004), (r - 0.0011, h), (r - t + 0.0011, h), (r - t + 0.0004, h - 0.0004), (r - t, h - 0.0014)]; I = [(0, 0.0130), (0.0200, 0.0140), (0.0340, 0.0170), (r - t - 0.0008, 0.0230), (r - t, 0.0300), (r - t, h * 0.45), (r - t, h - 0.0014)]
    circle = lambda q, z: [(q * math.cos(2 * math.pi * i / 44), q * math.sin(2 * math.pi * i / 44), z) for i in range(44)]; o = glow(hl.lathe("shade", O, at, g, root, 44), -0.006, h); i = glow(bc.skin("shade", [circle(max(q, 0.0004), z) for q, z in I[::-1]], g, o, cap1=True), -0.006, h); e = bc.skin("shade", [circle(q, z) for q, z in E], ctx.mat("bath_fixtures_opal_rim"), o)
    bulb = glow(hl.lathe("shade", [(0, 0.0140), (0.0125, 0.0140), (0.0130, 0.0300), (0.0165, 0.0420), (0.0220, 0.0540), (0.0235, 0.0640), (0.0215, 0.0740), (0.0150, 0.0820), (0.0070, 0.0852), (0, 0.0856)], (0, 0, 0), g, o, 20), 0, 1, 0.45); return hl.join([o, i, e, bulb], "shade"), h * 0.45

def cap(m, root, x, z, y):
    """Cap nut that holds the plate on the wall."""
    return bc.turned("backplate", [(0.0052, -0.0004), (0.0052, 0.0014), (0.0048, 0.0020), (0.0044, 0.0030), (0.0040, 0.0044), (0.0028, 0.0056), (0.0012, 0.0061), (0, 0.0062)], (x, -y, z), m, root, 16, axis="y")

def lamp(ctx, root, kind, x, z, m, group, watts, out=0.1060, old=lambda o: o, wall=0.0120):
    """Arm out of the back plate, swan-necked up into the cup, glass on top."""
    zc = z + 0.0460; P = [hl.sweep("arm", hl.fillet_path([(x, -wall + 0.002, z - 0.004), (x, -out, z - 0.004), (x, -out, zc - 0.0125)], 0.0185, 9), hl.circle(0.0062, 14), (0, 0, 0), m, root), hl.lathe("arm", [(0.0130, 0.0), (0.0125, 0.0040), (0.0090, 0.0060), (0.0062, 0.0065)], (x, -wall, z - 0.004), m, root, 20, axis="y")]
    P.append(bc.turned("arm", [(0, -0.0140), (0.0068, -0.0140), (0.0084, -0.0120), (0.0084, -0.0080), (0.0070, -0.0060), (0.0080, -0.0030), (0.0160, 0.0010), (0.0290, 0.0060), (0.0330, 0.0095), (0.0338, 0.0125), (0.0338, 0.0290), (0.0330, 0.0300), (0.0318, 0.0300), (0.0312, 0.0290), (0.0312, 0.0150), (0, 0.0140)], (x, -out, zc), m, root, 64))
    for i in range(3): a = 2 * math.pi * i / 3 + 0.5; P.append(hl.lathe("arm", [(0.0020, 0.0), (0.0020, 0.0030), (0.0034, 0.0034), (0.0036, 0.0060), (0.0030, 0.0072), (0, 0.0075)], (x + 0.0330 * math.cos(a), -out + 0.0330 * math.sin(a), zc + 0.0225), m, root, 8, rot=(0, 90, math.degrees(a))))
    old(hl.join(P, "arm")); s, c = glass(ctx, root, kind, (x, -out, zc + 0.0230)); s.name = "shade"; ctx.fx("light", {"light": {"group": group, "type": "point", "size": [0.05, 0.05], "watts": watts, "kelvin": 2700}}, (x, -out, zc + 0.0230 + c), root)
    r = 0.072 if kind == "globe" else 0.043; h = 0.150; ctx.col(root, (2 * r, 2 * r, h), (x, -out, zc + 0.023 + h / 2)); ctx.col(root, (0.020, out, 0.040), (x, -out / 2, z + 0.006))

def build(ctx, seed=0, kind="globe", mat="k_brass", z=1.700, group="f2_primary_bath_accent", watts=7.0, w=0.560):
    root = ctx.root("sconce_bath"); m = ctx.mat(mat); old = (lambda o: bc.sc.aged(ctx, o)) if mat == "k_brass" else (lambda o: o)
    if kind == "bar":
        S = lambda d, y: [(x, y, z + q) for x, q in hl.rounded_rect(w - 2 * d, 0.1100 - 2 * d, 0.0540 - d, 12)]
        R = [S(0, 0), S(0, -0.0140), S(0.0006, -0.0160), S(0.0022, -0.0176), S(0.0050, -0.0182), S(0.0300, -0.0182)]; n = len(R[0]); a = sum(R[0][i][0] * R[0][(i + 1) % n][2] - R[0][(i + 1) % n][0] * R[0][i][2] for i in range(n)); P = [bc.skin("backplate", R, m, root, cap1=True, flip=a > 0)] + [cap(m, root, s * w * 0.178, z, 0.0180) for s in (-1, 1)]; hl.join(P, "backplate"); ctx.col(root, (w, 0.018, 0.11), (0, -0.009, z))
        for s in (-1, 0, 1): lamp(ctx, root, "tube", s * w * 0.355, z, m, group, watts, 0.1050, wall=0.0178)
    else:
        old(hl.join([bc.turned("backplate", [(0.0580, 0), (0.0590, 0.0010), (0.0590, 0.0080), (0.0580, 0.0098), (0.0545, 0.0110), (0.0480, 0.0116), (0.0465, 0.0126), (0.0440, 0.0134), (0, 0.0136)], (0, 0, z), m, root, 56, axis="y")] + [cap(m, root, s * 0.0350, z, 0.0132) for s in (-1, 1)], "backplate")); ctx.col(root, (0.118, 0.014, 0.118), (0, -0.007, z)); lamp(ctx, root, kind, 0, z, m, group, watts, old=old, wall=0.0130)
    return root
