"""Mark's model of the Mill Street Bridge, 1:480, out of basswood sticks 3.2 mm square: one span, bowed upper chord, ten panels of 34 mm, on a strip of plywood. The deck is laid only half
way, he stopped there in 2024. kind "truss" (385 x 74 x 87 mm, length along X, 0.17 kg), kind "sticks": three left over sticks, every one a prop.
kind "scale": his engineer's scale, 12 in, three-edged with hollow sides, lies along X on two of its edges, 10, 20 and 30 parts to the inch.

Heights: board 6 mm, blocks 12 mm, so the lower chord lies at 18.0 to 21.2 mm. Node heights of the upper chord above the lower one (middle to middle): 38, 50, 57, 61, 62 mm and back."""
from ls_common import ATLAS, MAT, Kit, RAD, cell, child, hl, join, math, move, np, np_mesh, paint, prop, random  # noqa: F401
META = {"id": "ls_truss", "size": [0.385, 0.074, 0.084], "room": "f2_office"}
S, PAN, N = 0.0032, 0.034, 10
RISE = [0, 0.038, 0.050, 0.057, 0.061, 0.062, 0.061, 0.057, 0.050, 0.038, 0]

def truss(ctx, seed):
    root = ctx.root("ls_truss"); k = Kit(ctx, seed); r = random.Random(seed + 41); z0 = 0.0180 + S / 2; X = lambda i: (i - N / 2) * PAN; Y = 0.0245; W = S * 0.94
    def stick(a, b, y, m="balsa", bev=0.0003, w=S, off=0.0):                       # between two points of a truss plane, 1 mm of it inside the chords
        L = math.hypot(b[0] - a[0], b[1] - a[1]); g = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); k.box((c[0] - L / 2, y - w / 2 + off, c[1] - w / 2), (c[0] + L / 2, y + w / 2 + off, c[1] + w / 2), m, bev, 1, rot=(0, -g, 0))
    k.box((-0.1925, -0.037, 0), (0.1925, 0.037, 0.006), "ply", 0.0006, 1)
    for s in (-1, 1): k.box((s * 0.170 - 0.009, -0.031, 0.0058), (s * 0.170 + 0.009, 0.031, 0.0180), "balsa_dark", 0.0006, 1, rot=(0, 0, s * 1.2))
    for y in (-Y, Y):
        stick((X(0) - 0.006, z0), (X(N) + 0.006, z0), y)
        for i in range(N): stick((X(i), z0 + RISE[i]), (X(i + 1), z0 + RISE[i + 1]), y)              # end posts and upper chord
        for i in range(1, N):
            stick((X(i), z0), (X(i), z0 + RISE[i]), y, w=W, bev=0.0002)
            if i != N // 2: stick((X(i), z0 + RISE[i]), (X(i + (1 if i < N / 2 else -1)), z0), y, "balsa_dark" if (y < 0 and i == 7) else "balsa", 0, W * 0.92, 0.0002)                                        # diagonals fall towards the middle; one was replaced
        for i in (1, 3, 4, 6, 9): g = hl.sphere("glue", 0.0026, (X(i) + r.uniform(-0.001, 0.001), y - math.copysign(0.0010, -y), z0 + RISE[i] - 0.0015), None, None, 6, (1.0, 0.5, 0.8)); k.add(g, "glue")
    for i in range(N + 1): k.box((X(i) - W / 2, -Y, z0 - S * 1.35), (X(i) + W / 2, Y, z0 - S * 0.4), "balsa", 0, 1)                                                                                                     # floor beams, below the chords
    for i in range(1, N): k.box((X(i) - W / 2, -Y, z0 + RISE[i] - S * 0.1), (X(i) + W / 2, Y, z0 + RISE[i] + S * 0.75), "balsa", 0, 1)
    for i in (1, 3, 5, 7): a, b = (X(i), -Y), (X(i + 1), Y); L = math.hypot(PAN, 2 * Y); zt = z0 + (RISE[i] + RISE[i + 1]) / 2 + S * 0.3; k.box(((a[0] + b[0]) / 2 - L / 2, -W / 2, zt - W / 2), ((a[0] + b[0]) / 2 + L / 2, W / 2, zt + W / 2), "balsa", 0, 1, rot=(0, -math.degrees(math.atan2(RISE[i + 1] - RISE[i], L)), math.degrees(math.atan2(2 * Y, PAN)) * (1 if i % 4 == 1 else -1)))
    for j in range(7): y = -0.0180 + j * 0.0060; e = X(5) + r.uniform(-0.012, 0.030); k.box((X(0) + 0.002, y - 0.0028, z0 - S * 0.4), (e, y + 0.0028, z0 + 0.0003), "balsa" if j % 3 else "balsa_dark", 0, 1)            # deck boards on the floor beams, cut later
    k.done("truss_body", root); ctx.col(root, (0.385, 0.074, 0.006), (0, 0, 0.003)); ctx.col(root, (0.300, 0.0530, 0.058), (0, 0, 0.0180 + 0.029)); ctx.col(root, (0.180, 0.0530, 0.012), (0, 0, 0.0780)); [ctx.col(root, (0.030, 0.0620, 0.0125), (s * 0.170, 0, 0.0118)) for s in (-1, 1)]
    return prop(ctx, root, 0.17, "wood", "model of the bridge")

def sticks(ctx, seed):
    root = ctx.root("ls_sticks"); r = random.Random(seed + 7)
    for i, (L, x, y, a) in enumerate(((0.168, 0, 0, 8), (0.094, 0.014, -0.026, -12), (0.047, -0.058, -0.036, 61))):
        e = child(ctx, root, f"stick_{i}", (x, y, 0), (0, 0, a)); o = paint(ctx, hl.box("stick", (L, S, S), (0, 0, S / 2), None, None, 0.0002, 1), "balsa_dark" if i == 2 else "balsa", seed=seed + i); move(o); o.parent = e; ctx.col(e, (L, S, S), (0, 0, S / 2)); prop(ctx, e, round(L * S * S * 420, 5), "wood", "basswood stick", behavior="use_target")
    del r; return root

def scale(ctx, seed):
    """Section: three edges 14.5 mm from the middle, three grooves 5 mm from it. Every side has two strips, each with its own division; the ticks are at the edge."""
    root = ctx.root("ls_scale"); L, zc = 0.312, 0.0145 * 0.5; S = []
    for i in range(6): a, q = RAD(90 + 60 * i), 0.0145 if i % 2 == 0 else 0.0050; S.append((q * math.cos(a), q * math.sin(a) + zc))
    V = [(x, y, z) for x in (-L / 2, L / 2) for y, z in S]; F, U = [], []; u8 = lambda n, q, v: tuple(map(float, cell(n, q, v)))
    for i in range(6):
        j = (i + 1) % 6; e, g = (i, j) if i % 2 == 0 else (j, i); f = i % 3; v0, v1 = 1 - (f + 1) / 3 + 0.004, 1 - f / 3 - 0.004           # e = edge (ticks, lower side of its strip in the picture), g = groove
        up = np.array(S[g]) - np.array(S[e]); m = (np.array(S[g]) + np.array(S[e])) / 2 - np.array([0, zc]); out = np.array([-up[1], up[0]]); out = out if out @ m > 0 else -out      # (y, z)
        right = 1 if up[0] * out[1] - up[1] * out[0] > 0 else -1; q = [(e, -1, v0), (e, 1, v0), (g, 1, v1), (g, -1, v1)]; q = q if right > 0 else q[::-1]          # x to the right when up x out = +x
        F.append([(6 if x > 0 else 0) + c for c, x, _ in q]); U += [u8("scale", 0.5 + right * x * 0.5, v) for _, x, v in q]
    for x in (0, 6): c = [x + i for i in range(6)]; c = c[::-1] if x == 0 else c; F.append(c); U += [u8("nylon", 0.5 + S[i % 6][0] * 20, 0.5 + (S[i % 6][1] - zc) * 20) for i in c]
    o = np_mesh("scale_body", V, F, U, ctx.mat(MAT), root, 20); ctx.col_hull(o, root); return prop(ctx, root, 0.062, "plastic", "engineer's scale", behavior="use_target")

def build(ctx, seed=0, kind="truss", **_): return {"truss": truss, "sticks": sticks, "scale": scale}[kind](ctx, seed)
