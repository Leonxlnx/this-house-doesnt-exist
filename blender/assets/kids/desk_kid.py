"""Where an eight year old draws. kind:
desk (1.10 x 0.55, top at H = 0.560 so that it fits below the window stool, beech top on white legs, one shallow drawer on the right), chair (small wooden chair, painted orange years ago, worn to the wood where hands and heels go; seat at SEAT = 0.332; a prop one can sit on).
DRAWER = (x, y front, z of its floor, inner width, inner depth). Origin: middle of the footprint, front to -Y."""
from kid_common import *
META = {"id": "desk_kid", "size": [1.10, 0.55, 0.56], "room": "f2_kid"}
H, W, D = 0.560, 1.10, 0.55; SEAT = 0.332; AP = 0.082; DW, DH = 0.420, AP - 0.012; DX = 0.262; DRAWER = (DX, -D / 2 + 0.030, drawer_floor(H - 0.022 - AP / 2, DH), DW - 0.050, 0.36)

def desk(ctx, k, root, **_):
    b, m = ctx.mat("kid_beech"), ctx.mat("wood_painted_white"); zt = H - 0.022; lx, ly = W / 2 - 0.050, D / 2 - 0.048
    P = [board_top("top", hl.rounded_rect(W, D, 0.030, 6), 0.022, 5, b, b, None, (0, 0, H), edge=0.0035, seed=4, grain="x")]
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(leg("leg", zt, (0.046, 0.046), (0.030, 0.030), m, None, (sx * lx, sy * ly, 0), (sx * 0.012, sy * 0.008), 0.004, 3))
    za = zt - AP / 2; P += [panel("apron", (2 * lx - 0.046, 0.016, AP), (0, ly + 0.004, za), m, "x", 5)] + [panel("apron", (0.016, 2 * ly - 0.046, AP), (s * (lx + 0.004), 0, za), m, "y", 6 + s) for s in (-1, 1)]
    x0, x1 = -lx + 0.023, DX - DW / 2 - 0.004; P.append(panel("front", (x1 - x0, 0.016, AP), ((x0 + x1) / 2, -ly - 0.004, za), m, "x", 9)); x2, x3 = DX + DW / 2 + 0.004, lx - 0.023; P.append(panel("front", (x3 - x2, 0.016, AP), ((x2 + x3) / 2, -ly - 0.004, za), m, "x", 10)); P.append(panel("under", (DW + 0.008, 0.016, 0.008), (DX, -ly - 0.004, zt - AP + 0.004), m, "x", 11))
    for s in (-1, 1): P.append(panel("runner", (0.014, 2 * ly - 0.007, 0.020), (DX + s * (DW / 2 + 0.002), 0, zt - AP + 0.012), m, "y", 12 + s, 0))
    join_at(P, "desk_kid_body", root); drawer(k, root, "desk_kid_drawer", DW - 0.004, DH, 0.40, (DX, -ly - 0.0125, za + 0.002), "wood_painted_white", "cabinet_white", 0.26, "desk drawer", seed=21)
    ctx.col(root, (W, D, 0.022), (0, 0, H - 0.011)); ctx.col(root, (2 * lx, 0.018, AP), (0, ly + 0.004, za)); ctx.col(root, (x1 - x0, 0.018, AP), ((x0 + x1) / 2, -ly - 0.004, za))
    for sx in (-1, 1):
        ctx.col(root, (0.018, 2 * ly, AP), (sx * (lx + 0.004), 0, za))
        for sy in (-1, 1): ctx.col(root, (0.044, 0.044, zt), (sx * (lx + 0.005), sy * (ly + 0.003), zt / 2))
    return root

def chair(ctx, k, root, **_):
    c = "porange"; P = []; so = hl.rounded_rect(0.330, 0.320, 0.055, 6); P.append(k.c(hl.extrude("seat", so, 0.020, (0, 0, SEAT - 0.020), None, None, 0.006, 3), c)); co = coords(P[0]); hol = np.exp(-(co[:, 0] / 0.11) ** 2 - ((co[:, 1] + 0.01) / 0.11) ** 2); co[:, 2] -= np.where(co[:, 2] > SEAT - 0.004, 0.006 * hol, 0); set_coords(P[0], co)
    foot = {(-1, -1): (-0.150, -0.150), (1, -1): (0.150, -0.150), (-1, 1): (-0.145, 0.165), (1, 1): (0.145, 0.165)}; top = {q: (q[0] * 0.118, q[1] * 0.112) for q in foot}
    at = lambda q, z: tuple(foot[q][i] + (top[q][i] - foot[q][i]) * z / (SEAT - 0.012) for i in (0, 1)) + (z,)
    for q in foot: P += [k.c(hl.tube("leg", [at(q, z) for z in (0.004, 0.10, 0.20, SEAT - 0.012)], 0.0145, n=12, scale=[0.72, 0.95, 1.06, 0.92]), c), k.c(hl.cyl("glide", 0.0100, 0.0045, (*at(q, 0)[:2], 0), None, None, 0.001, 12), "kfelt")]
    for a, b, z in (((-1, -1), (-1, 1), 0.135), ((1, -1), (1, 1), 0.135), ((-1, 1), (1, 1), 0.170)): P.append(k.c(hl.tube("rung", [at(a, z), at(b, z)], 0.0085, n=10), c))
    # back: two posts through the seat, leaning, two curved boards between them
    post = lambda s, z: (s * 0.128, 0.118 + max(0, z - SEAT) * 0.20, z)
    for s in (-1, 1): P.append(k.c(hl.tube("post", [post(s, z) for z in (SEAT - 0.016, SEAT + 0.12, SEAT + 0.24, 0.640)], 0.0120, n=12, scale=[1.0, 1.0, 0.95, 0.80]), c))
    for z, h, col in ((0.475, 0.050, c), (0.595, 0.070, c)):
        x = np.linspace(-0.122, 0.122, 13); y = 0.118 + (z - SEAT) * 0.20 + 0.020 * (1 - (x / 0.122) ** 2); o = sheet("slat", np.stack([np.stack([x, y + q * 0.2, np.full(13, z + q)], 1) for q in np.linspace(-h / 2, h / 2, 5)]), t=0.011, angle=40); P.append(k.c(o, col))
    # paint rubbed off: beech shows through on the edge of the seat, on the top slat and where the heels sit
    for (x, y, z, sx, sy, sz) in ((0.02, -0.158, SEAT - 0.006, 0.075, 0.0035, 0.0060), (-0.09, -0.1555, SEAT - 0.005, 0.022, 0.0035, 0.0050), (0.03, 0.1905, 0.6290, 0.052, 0.0062, 0.0024)): P.append(k.c(hl.sphere("worn", 1, (x, y, z), None, None, 12, (sx, sy, sz)), "kbeech"))
    k.one(root, P, "chair_kid", 2.7, "wood", "chair", cols=[((0.320, 0.310, 0.022), (0, 0, SEAT - 0.011)), ((0.270, 0.026, 0.320), (0, 0.153, SEAT + 0.155), (-11.3, 0, 0))] + [((0.030, 0.030, SEAT - 0.02), at(q, (SEAT - 0.02) / 2 + 0.0005), (0, 0, 0)) for q in foot]); ctx.fx("seat", {"seat": True, "eye": 0.72, "name": "chair"}, (0, -0.01, SEAT + 0.004), root); return root

build = assembler({"desk": desk, "chair": chair})
