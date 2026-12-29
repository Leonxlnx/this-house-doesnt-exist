"""Twin bed of an eight year old: beech frame, headboard with an open niche and a flat top (books hold the cave there), low footboard with round corners, slats, mattress in a fitted sheet.
Origin: middle of the footprint 1.02 x 2.146, foot to -Y, head to +Y (stands with its back 28 mm off the wall because of the baseboard). Mattress 38 x 75 in (0.965 x 1.905), 0.18 thick.
TOP = lying surface, HEAD_Y = front of the headboard, HEAD_Z = its top, NICHE = (x0, x1, z of the floor) of the two parts of the niche. Clear under the rails: 0.19."""
from kid_common import *
META = {"id": "bed_twin", "size": [1.02, 2.146, 0.95], "room": "f2_kid"}
W, L = 1.02, 2.146; Y1 = L / 2; HB = 0.200; HEAD_Y = Y1 - HB; HEAD_Z = 0.950; MW, ML, MT = 0.965, 1.905, 0.180; TOP = 0.465; MY = HEAD_Y - 0.006 - ML / 2         # middle of the mattress
RAIL = (0.190, 0.350); FOOT_Y = -Y1; T = 0.022; NZ = 0.628; NICHE = ((-W / 2 + T, 0.091, NZ), (0.109, W / 2 - T, NZ))

def mattress(ctx, seed=1):
    """Fitted sheet: soft edges, a hollow where he sleeps, wrinkles that run from the corners."""
    def form(P):
        q = P.copy(); u, v, s = P[:, 0] / (MW / 2), P[:, 1] / (ML / 2), P[:, 2] / (MT / 2); up = np.clip(s, 0, 1) ** 2; inner = np.clip(1 - np.maximum(np.abs(u), np.abs(v)) ** 6, 0, 1)
        q[:, 2] -= up * 0.007 * np.exp(-((u - 0.12) / 0.55) ** 2 - ((v - 0.15) / 0.55) ** 2); q[:, 2] += up * inner * 0.0016 * noise(P, 9, seed)
        c = np.maximum(np.exp(-np.hypot(np.abs(P[:, 0]) - MW / 2, np.abs(P[:, 1]) - ML / 2) / 0.22), 0.16); q[:, 2] += up * inner * c * 0.0045 * creases(P, (13, 5, 1), seed + 2, 0.45); side = np.maximum(np.abs(u), np.abs(v)) > 0.985
        n = 0.0035 * noise(P, (16, 16, 5), seed + 5) * (1 - s ** 2); q[:, 0] += np.sign(u) * (np.abs(u) > 0.985) * n; q[:, 1] += np.sign(v) * (np.abs(v) > 0.985) * n * side; return q
    return softbox("mattress", (MW, ML, MT), 0.038, 0.062, 3, form, ctx.mat("bed_linen_blue"), None, (0, MY, TOP - MT / 2), skip="-z", seed=3)

def build(ctx, seed=0):
    root = ctx.root("bed_twin"); m = ctx.mat("kid_beech"); hz = HEAD_Z - T; P = []
    # headboard: two sides to the floor, closed below the niche, thin back
    for s in (-1, 1): P.append(panel("side", (T, HB, hz), (s * (W - T) / 2, Y1 - HB / 2, hz / 2), m, "z", 3 + s, 0.003))
    iw = W - 2 * T; P += [panel("top", (W + 0.008, HB + 0.006, T), (0, Y1 - HB / 2 - 0.003, HEAD_Z - T / 2), m, "x", 6, 0.005), panel("floor", (iw, HB - 0.010, 0.018), (0, Y1 - HB / 2 - 0.004, NZ - 0.009), m, "x", 7), panel("front", (iw, 0.018, NZ - 0.018 - RAIL[0]), (0, HEAD_Y + 0.012, (RAIL[0] + NZ - 0.018) / 2), m, "x", 8), panel("back", (iw, 0.006, hz - RAIL[0]), (0, Y1 - 0.006, (RAIL[0] + hz) / 2), m, "x", 9, 0), panel("post", (0.018, HB - 0.022, hz - NZ), (0.100, Y1 - HB / 2 - 0.002, (NZ + hz) / 2), m, "z", 10)]
    # footboard: board with round upper corners between two posts
    fh, r = 0.545, 0.060; o = [(-W / 2 + 0.02, 0.120), (W / 2 - 0.02, 0.120)] + [(W / 2 - 0.02 - r + r * math.cos(a), fh - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 8)] + [(-W / 2 + 0.02 + r - r * math.sin(a), fh - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 8)]
    P.append(hl.extrude("foot", [(float(a), float(b)) for a, b in o], 0.022, (0, FOOT_Y + 0.025, 0), m, None, 0.004, 3, plane="xz", grain="x"))
    for s in (-1, 1): P.append(panel("leg", (0.042, 0.042, 0.470), (s * (W / 2 - 0.021), FOOT_Y + 0.021, 0.235), m, "z", 12 + s, 0.004))
    # rails, ledgers, slats 70 x 18 mm, bowed up a little by nobody lying there
    y0, y1 = FOOT_Y + 0.041, HEAD_Y; ry, rl = (y0 + y1) / 2, y1 - y0; rz = sum(RAIL) / 2
    for s in (-1, 1): P += [panel("rail", (T, rl, RAIL[1] - RAIL[0]), (s * (W - T) / 2, ry, rz), m, "y", 15 + s, 0.003), panel("ledger", (0.020, rl - 0.02, 0.024), (s * (W / 2 - T - 0.010), ry, TOP - MT - 0.018 - 0.012), m, "y", 18 + s, 0.001)]
    n = 13
    for i in range(n): y = MY - ML / 2 + 0.06 + (ML - 0.12) * i / (n - 1) + (0.013 if i == 4 else 0); P.append(panel("slat", (W - 2 * T - 0.006, 0.070, 0.018), (0, y, TOP - MT - 0.009), m, "x", 30 + i, 0.001, (0, 0, 1.2 if i == 4 else 0)))
    join_at(P, "bed_twin_body", root); b = mattress(ctx); b.parent = root; ctx.hs(b, {"soft": "bed", "behavior": "seat", "name": "bed"})
    ctx.col(root, (W - 0.006, ML, TOP - RAIL[0] - 0.03), (0, MY, (TOP + RAIL[0] + 0.03) / 2)); ctx.col(root, (W, 0.022, fh - 0.12), (0, FOOT_Y + 0.014, (fh + 0.12) / 2))
    for s in (-1, 1): ctx.col(root, (T, rl, RAIL[1] - RAIL[0]), (s * (W - T) / 2, ry, rz)); ctx.col(root, (0.042, 0.042, 0.470), (s * (W / 2 - 0.021), FOOT_Y + 0.021, 0.235)); ctx.col(root, (T, HB, hz), (s * (W - T) / 2, Y1 - HB / 2, hz / 2))
    ctx.col(root, (W + 0.008, HB + 0.006, T), (0, Y1 - HB / 2 - 0.003, HEAD_Z - T / 2)); ctx.col(root, (iw, HB, 0.020), (0, Y1 - HB / 2, NZ - 0.010)); ctx.col(root, (iw, 0.020, NZ - RAIL[0]), (0, HEAD_Y + 0.012, (NZ + RAIL[0]) / 2)); ctx.col(root, (iw, 0.010, hz - RAIL[0]), (0, Y1 - 0.007, (RAIL[0] + hz) / 2)); ctx.col(root, (0.018, HB - 0.02, hz - NZ), (0.100, Y1 - HB / 2, (NZ + hz) / 2))
    for i, y in enumerate((-0.45, 0.10)): ctx.fx(f"bed_seat_{i}", {"seat": True, "eye": 0.72, "name": "bed"}, (MW / 2 - 0.22, y, TOP + 0.02), root, (0, 0, 90))
    ctx.fx("bed_lie", {"seat": True, "lie": True, "eye": 0.17, "name": "bed"}, (0, 0.50, TOP + 0.05), root); ctx.hs(root, {"soft": "bed", "name": "bed"}); return root
