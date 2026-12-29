"""Soft and round things of the gym corner. kind:
mat_roll    yoga mat rolled up in a hurry: the turns stick out at one end, 66 cm along X, 13 cm thick
roller      foam roller 33 x 14 cm along X, bumps, dented once
floor_mat   rubber mat with flecks under the treadmill, 2.10 x 0.92 m, 6 mm, static, one corner has crept up
ball        exercise ball, 64 cm, a little soft: flat where it stands, dust ring; rolls
rope        jumping rope over a hook, origin = hook, front -Y, hangs 0.62 m
bands       three resistance bands over a hook, origin = hook
hooks       oak rail with three hooks, 42 cm, origin on the wall. HOOKS = the x of the hooks; rope goes to (x, -0.010, -0.0095), bands to (x, -0.010, -0.0125) in the frame of the rail"""
import numpy as np
import hl
from office_common import Kit, limp, math, noise, np_mesh, prop, random, sheet_mesh
META = {"id": "gym_soft", "size": [0.66, 0.135, 0.135], "room": "f2_office"}
HOOKS = (-0.140, 0.004, 0.142)

def mat_roll(ctx, seed):
    """172 cm of 6 mm foam: a spiral of 5 turns from r = 14 mm to 62 mm, which is loose, so 9 mm per turn."""
    root = ctx.root("mat_roll"); r = random.Random(seed); T, W = 0.0055, 0.610; n = 100; turns = 5.3; a = np.linspace(0, turns * 2 * math.pi, n); q = 0.0140 + 0.0088 * a / (2 * math.pi) * (1 + 0.05 * np.sin(a * 0.31)); xs = np.linspace(-W / 2, W / 2, 5); rows = []
    squash = 0.93                                               # its own weight
    for x in xs: t = (x + W / 2) / W; f = q * (1 + 0.05 * t); slide = 0.050 * (1 - a / a[-1]) ** 1.3 + 0.012 * np.sin(a * 0.5); rows.append(np.stack([x + slide, f * np.cos(a + 0.10 * t), f * np.sin(a + 0.10 * t) * squash], 1))
    P = np.array(rows); d = np.clip((a - a[-1] + 0.7) / 0.7, 0, 1); P[:, :, 1] *= 1 + 0.10 * d ** 2; P[:, :, 2] -= P[:, :, 2].min() - T / 2                                      # the end of the mat stands off a little
    o = sheet_mesh("mat", P, 1.0, ctx.mat("office_foam"), root, T, 70); R = float(q.max()); z = R * squash; ctx.col(root, (W - 0.01, 1.9 * R, 1.36 * z), (0.01, 0, z)); ctx.col(root, (W - 0.01, 1.36 * R, 2 * z - 0.001), (0.01, 0, z)); return prop(ctx, root, 0.95, "foam", "exercise mat")

def roller(ctx, seed):
    root = ctx.root("foam_roller"); k = Kit(ctx, seed); R, L = 0.0700, 0.330; p = [(0.0460, -L / 2), (R - 0.0060, -L / 2), (R - 0.0010, -L / 2 + 0.005)]
    for i in range(8): z = -L / 2 + 0.012 + i * 0.0385; p += [(R, z), (R, z + 0.027), (R - 0.0055, z + 0.030), (R - 0.0055, z + 0.0355)]
    p += [(R - 0.0010, L / 2 - 0.005), (R - 0.0060, L / 2), (0.0460, L / 2), (0.0460, -L / 2)]; k.lathe(p, (0, 0, R), "p_teal", "x", 30); k.lathe([(0.0462, -L / 2 + 0.002), (0.0462, L / 2 - 0.002), (0.0430, L / 2 - 0.002), (0.0430, -L / 2 + 0.002), (0.0462, -L / 2 + 0.002)], (0, 0, R), "p_soft", "x", 24)
    k.done("roller", root); return prop(ctx, root, 0.42, "foam", "foam roller", "hull")

def floor_mat(ctx, seed):
    root = ctx.root("floor_mat"); W, D, T = 0.920, 2.100, 0.0060; X, Y = np.meshgrid(np.linspace(-W / 2, W / 2, 12), np.linspace(-D / 2, D / 2, 22)); d = np.clip((-X + Y - 1.40) / 0.11, 0, 1)                             # the corner at -X, +Y
    o = sheet_mesh("mat", np.stack([X + 0.006 * d, Y - 0.006 * d, T + 0.013 * d ** 1.7], 2), 1.0, ctx.mat("office_fleck"), root); hl.solidify(o, T - 0.0004, -1); hl.smooth(o, 45); ctx.col(root, (W, D, T), (0, 0, T / 2)); return ctx.hs(root, {"name": "rubber mat", "mat": "rubber"})

def ball(ctx, seed):
    """Skin with fine ribs around its waist and a plug. Pressed flat by 14 mm: the circle on the floor is 19 cm wide."""
    root = ctx.root("exercise_ball"); R, flat = 0.3200, 0.0140; N, M = 40, 26; T = np.linspace(0, 2 * math.pi, N, endpoint=False); V = [(0, 0, 0)]; F, UV = [], []; A = [math.pi * j / M for j in range(1, M)]
    for a in A:
        rib = 0.0008 * (1 if round(a / math.pi * M) % 2 else -1) * (math.exp(-((a - math.pi / 2) / 0.62) ** 4)); r = R + rib; z = R - flat - r * math.cos(a) ; bulge = 1 + 0.010 * math.exp(-((z - 0.10) / 0.12) ** 2)
        V += [(r * math.sin(a) * bulge * math.cos(t), r * math.sin(a) * bulge * math.sin(t), max(z, 0.0004)) for t in T]
    top = len(V); V.append((0, 0, 2 * R - flat)); uv = lambda i, j: (i / N * 2 * math.pi * R, j / M * math.pi * R)
    for i in range(N):
        i2 = (i + 1) % N; F.append([0, 1 + i2, 1 + i]); UV += [uv(i, 0), uv(i + 1, 1), uv(i, 1)]; b = 1 + (M - 2) * N; F.append([b + i, b + i2, top]); UV += [uv(i, M - 1), uv(i + 1, M - 1), uv(i, M)]
        for j in range(M - 2): p, q = 1 + j * N, 1 + (j + 1) * N; F.append([p + i, p + i2, q + i2, q + i]); UV += [uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j + 2), uv(i, j + 2)]
    o = np_mesh("ball", V, F, UV, None, None, 80); k = Kit(ctx, seed); k.add(o, "office_ball"); a = math.radians(104); p = (R * math.sin(a), 0, R - flat - R * math.cos(a)); k.cyl(0.0085, 0.0030, (p[0] - 0.0016, p[1], p[2]), "p_white", "x", 0.0008, 14)
    o = k.done("ball", root, (0, 0, 0)); o.rotation_euler = (0, 0, math.radians(40)); return prop(ctx, root, 1.15, "rubber", "exercise ball", "sphere", restitution=0.62, rolls=True, friction=0.7, soft=0.02, com=[0, 0, R - flat])

def rope(ctx, seed):
    """A PVC cord of 2.7 m laid double, both handles hang side by side in front, one lower than the other."""
    root = ctx.root("jump_rope"); k = Kit(ctx, seed); r = 0.0026; c = "p_orange"; P = []
    for i, (w, y, d, x0) in enumerate(((0.052, -0.030, 0.470, -0.004), (0.064, -0.025, 0.560, 0.004), (0.045, -0.038, 0.400, 0.000))): P += [(x0 - 0.010, y + 0.004, 0.004 + 0.0055 * (i == 1)), (x0 - w * 0.62, y - 0.004, -d * 0.30), (x0 - w, y - 0.004, -d * 0.68), (x0 - w * 0.55, y - 0.005, -d * 0.95), (x0 + w * 0.10, y - 0.006, -d), (x0 + w * 0.62, y - 0.005, -d * 0.93), (x0 + w, y - 0.004, -d * 0.62), (x0 + w * 0.60, y - 0.003, -d * 0.26), (x0 + 0.011, y + 0.004, 0.004 + 0.0055 * (i == 2))]
    a = [(-0.034, -0.046, -0.330), (-0.031, -0.045, -0.140), (-0.017, -0.040, -0.020)]; b = [(0.018, -0.040, -0.024), (0.029, -0.046, -0.120), (0.036, -0.048, -0.236)]; k.tube(hl.catmull(a + P + b, 4), r, c, 7)
    for (x, y, z), m in ((a[0], "p_black"), (b[-1], "p_black")): k.lathe([(0.0055, 0.004), (0.0105, 0), (0.0135, -0.010), (0.0125, -0.050), (0.0142, -0.085), (0.0135, -0.120), (0.0100, -0.127), (0, -0.128)][::-1], (x, y, z), m, n=16)
    k.done("rope", root); ctx.col(root, (0.110, 0.030, 0.500), (0, -0.036, -0.290)); ctx.col(root, (0.030, 0.012, 0.030), (0, -0.030, -0.014)); return prop(ctx, root, 0.24, "plastic", "jump rope", hang=[0, -0.028, 0.0])

def bands(ctx, seed):
    root = ctx.root("bands"); k = Kit(ctx, seed)
    for i, (m, w, d, h) in enumerate((("p_teal", 0.022, 0.505, 0.0008), ("p_yellow", 0.014, 0.488, 0.0044), ("p_red", 0.030, 0.518, 0.0080))):          # endless flat bands: up behind, over the hook, down in front
        y = -0.030; e = 0.0046 + h; s = 0.010 + 0.006 * i; P = [(e, y, -0.012), (e * 0.7, y, e * 0.55 - 0.001), (0, y, e), (-e * 0.7, y, e * 0.55 - 0.001), (-e, y, -0.012), (-e - s * 0.5, y - 0.003, -d * 0.45), (-e - s * 0.4, y - 0.004 - 0.003 * i, -d * 0.85), (-0.002, y - 0.004 - 0.004 * i, -d), (e + s * 0.5, y - 0.002 - 0.003 * i, -d * 0.88), (e + s * 0.8, y - 0.002, -d * 0.4)]
        k.sweep(hl.catmull(P, 4, True), hl.rounded_rect(0.0024, w, 0.0008, 1), m, (0, 1, 0), True)              # the hook sticks out of the wall, so the strands hang left and right of it
    k.done("bands", root); ctx.col(root, (0.050, 0.030, 0.490), (0, -0.034, -0.262)); ctx.col(root, (0.030, 0.012, 0.028), (0, -0.030, -0.010)); return prop(ctx, root, 0.31, "rubber", "resistance bands", hang=[0, -0.030, 0.0])

def hooks(ctx, seed):
    root = ctx.root("hook_rail"); k = Kit(ctx, seed); k.box((-0.210, -0.0180, -0.034), (0.210, -0.0002, 0.034), "oak_furniture", 0.0030, 3, "x")
    for x in HOOKS:
        k.lathe([(0, 0), (0.0110, 0), (0.0120, 0.001), (0.0120, 0.0024), (0.0100, 0.0034), (0, 0.0036)], (x, -0.0180, 0.004), "metal_black", "y", 20); k.tube(hl.catmull([(x, -0.0200, 0.004), (x, -0.0300, -0.010), (x, -0.0400, -0.0125), (x, -0.0490, -0.004), (x, -0.0520, 0.010)], 4), 0.0040, "metal_black", 10); k.ball(0.0058, (x, -0.0522, 0.012), "metal_black", 12)
    for x in (-0.185, 0.188): k.lathe([(0, 0), (0.0040, 0), (0.0036, 0.0010), (0, 0.0014)], (x, -0.0180, 0.001), "zinc", "y", 12)
    k.done("rail", root); ctx.col(root, (0.420, 0.018, 0.068), (0, -0.0090, 0)); [ctx.col(root, (0.008, 0.034, 0.010), (x, -0.036, -0.010)) for x in HOOKS]; return ctx.hs(root, {"name": "hooks"})

def build(ctx, seed=0, kind="mat_roll"): return {f.__name__: f for f in (mat_roll, roller, floor_mat, ball, rope, bands, hooks)}[kind](ctx, seed)
