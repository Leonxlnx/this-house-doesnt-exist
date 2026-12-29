"""What neighbours hang out: the block party sign on corrugated plastic (24 x 18 inch, on a wire stake beside the lamp, one cable tie since the wind took it), the poster of the cat that is found again, taped round the lamp post, three numbers torn off, the list on a clipboard with a pencil on a string, screwed to a piece of plywood on two battens (cook/FAMILY.md, ext_street 4, 5, 11).
Prints, folds (normal map) and the places of the cuts and tears (notice_tabs.json): cook/lanes/C_tools/site_notice.mjs. Origin: middle of the print; party and cat: on the axis of a post with the radius r, list: on the face of a square post. The print looks to -Y. build(ctx, kind="party" | "cat" | "list", r, tie=radius of the post at the cable tie, foot=height of the origin over the ground, seed)."""
import json, math, os
import numpy as np
import site_common as S
META = {"id": "notice", "size": [0.610, 0.28, 1.06], "room": "ext_street"}
PX = {"cat": (0, 0, 1020, 1320), "list": (1028, 0, 1020, 1320)}          # pixels in notice.png, 2048 x 2048; the party sign has its own picture
TABS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets-src", "generated", "site", "notice_tabs.json"), encoding="utf-8")); CT, CL = (np.array(TABS[k]) / 1020 for k in ("top", "low")); TORN = {int(k): np.array(q) / 1320 for k, q in TABS["torn"].items()}
STRIP = 1 - TABS["y"] / 1320                                             # the tear-off strips at the foot of the cat poster
CURL = (17, 33, 0, 11, 26, 0, 0, 35)                                      # how far each strip stands off at its end, degrees

def uv(kind, a, b):
    if kind == "party": return np.stack([0.002 + 0.996 * a, 0.002 + 0.996 * b], -1)
    x, y, w, h = PX[kind]; return np.stack([(x + 2 + (w - 4) * a) / 2048, 1 - (y + 2 + (h - 4) * (1 - b)) / 2048], -1)
def leaf(M, kind, f, n, m, back="site_paper", t=0.0002, A=(0, 1), B=(0, 1), low=None, side=None):
    """Thin sheet: f(a, b) -> x, y, z for a to the right and b up, both 0..1. Print in front, plain paper behind. A, B: part of the print. low(a): lower edge, for torn paper. side(b): left and right edge, for strips cut at an angle."""
    a, b = np.meshgrid(np.linspace(*A, n), np.linspace(*B, m), indexing="ij"); b = b if low is None else low(a) + (b - B[0]) / (B[1] - B[0]) * (B[1] - low(a)); q = None if side is None else side(b); a = a if q is None else q[0] + (a - A[0]) / (A[1] - A[0]) * (q[1] - q[0]); P = np.stack(f(a, b), 2); i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")); F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1); U = uv(kind, a, b).reshape(-1, 2); V = P.reshape(-1, 3)
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)).reshape(-1, 3); M.add(V, F, U[F], "site_notice_party" if kind == "party" else "site_notice", sharp=80); F = F[:, [0, 3, 2, 1]]; M.add(V - S.unit(N) * t, F, np.stack([a, b], 2).reshape(-1, 2)[F], back, sharp=80); return P          # same diagonal on both sides, or the back comes through a rolled corner

def build(ctx, kind="party", r=0.0625, tie=0.0, foot=0.0, seed=0):
    root = ctx.root("notice"); M = S.Mesh(); G = S.rng("notice", kind, seed); rt = tie or r; ctx.hs(root, {"write": True})          # a pen writes on it: sign the list (use_write.js)
    if kind == "party":
        w, h, t = 0.610, 0.457, 0.004; y = -(r + 0.0015); f = lambda a, b: ((a - 0.5) * w, y - t - 0.009 * (2 * a - 1) ** 2 - 0.004 * (2 * b - 1) ** 2 * (2 * a - 1) - 0.0016 * np.exp(-((a - 0.5) / 0.05) ** 2) * (b > 0.8), (b - 0.5) * h); P = leaf(M, kind, f, 19, 9, back="site_board", t=t)
        E = np.concatenate([P[:, 0], P[-1, 1:], P[-2::-1, -1], P[0, -2:0:-1]]); M.loft(np.stack([E + (0, t, 0), E]), "site_board", closed=True, sharp=40)
        k = np.arange(1, 151); X = -w / 2 + k * w / 151; V, F = [], []          # open ends of the flutes, above and below
        for s, b in ((1, 1.0), (-1, 0.0)):
            yy = f(k / 151, np.full(len(k), b))[1] + t / 2; o = len(V) * 4 * len(k); c = np.array([(-0.0014, -0.0013), (0.0014, -0.0013), (0.0014, 0.0013), (-0.0014, 0.0013)]); V.append(np.stack([np.stack([X + a, yy + d, np.full(len(k), s * (h / 2 + 0.00015))], 1) for a, d in c], 1).reshape(-1, 3)); q = np.arange(len(k))[:, None] * 4 + np.array([0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]); F.append(q + o)
        V, F = np.concatenate(V), np.concatenate(F); M.add(V, F, S.box_uv(V, F), "site_flute", sharp=20)
        z = 0.172; q = np.linspace(math.radians(-62), math.radians(242), 26); L = np.stack([(rt + 0.0016) * np.cos(q), (rt + 0.0016) * np.sin(q), np.full(26, z)], 1); x = 0.052; L = np.concatenate([[(x, y - t - 0.0016, z), (x, y + 0.006, z)], L, [(-x, y + 0.006, z), (-x, y - t - 0.0016, z)]]); M.tube(L, 0.0021, "site_tie", 6, flat=0.45); M.tube([(-x, y - t - 0.0030, z), (x, y - t - 0.0030, z)], 0.0021, "site_tie", 6, flat=0.45)
        M.box((0.0070, 0.0050, 0.0062), (x - 0.006, y - t - 0.0044, z), "site_tie", 0.0008, seed=1); k = G.uniform(0.06, 0.09); M.tube([(x - 0.004, y - t - 0.005, z), (x + k * 0.35, y - t - 0.011, z + 0.006), (x + k, y - t - 0.028, z - 0.012)], 0.0016, "site_tie", 5, flat=0.5)
        if foot:                             # stake of 4 mm wire: two legs up into the flutes, two bars across; it stands in the grass in front of the concrete foot of the lamp and the tie has pulled the sign back to the post
            lean = lambda d: -0.092 * (d / (foot - h / 2)) ** 0.85
            for s in (-1, 1): X = s * 0.127; yy = f(0.5 + X / w, 0.0)[1] + t / 2; M.tube([(X, yy, -h / 2 + 0.002), *[(X + s * d * 0.012, yy + lean(d), -h / 2 - d) for d in (0.012, 0.045, 0.13, foot - h / 2 - 0.10, foot - h / 2 + 0.05)]], 0.0019, "site_wire", 7)
            for d in (0.045, 0.250): yy = f(0.5, 0.0)[1] + t / 2 + lean(d) - 0.0036; M.tube([(-0.134, yy, -h / 2 - d), (0.134, yy, -h / 2 - d + 0.002)], 0.0019, "site_wire", 7)
        S.obj(ctx, M, "party_sign", root); S.col(ctx, root, (w, 0.010, h), (0, y - 0.006, 0), mat="plastic"); return root
    if kind == "cat":                        # letter paper round the post, clear tape above and below, strips to tear off, each with its own curl
        w, h = 0.216, 0.279; R = r + 0.0007; b0 = STRIP; at = lambda q, rad, z: (rad * np.sin(q), -rad * np.cos(q), z); turns = ((0.108, 1.0), (-0.058, -0.5))      # tape: height, slant
        def off(a, z):                       # how far the paper stands off: flat below the tape; between the turns the two free edges belly out, the corner above the tape has rolled itself up
            e = np.abs(2 * a - 1); belly = np.where(a > 0.5, 0.0085, 0.0050) * S.smooth((e - 0.52) / 0.48) * np.cos(np.clip((z - 0.024) / 0.046, -1, 1) * math.pi / 2) ** 2
            return 0.0006 * np.sin(z * 75 + a * 9) ** 2 + belly + 0.0125 * S.smooth((0.24 - a) / 0.24) * np.clip((z - 0.1240) / 0.0155, 0, 1) ** 1.6 + 0.0030 * S.smooth((e - 0.6) / 0.4) * np.clip((-0.0885 - z) / 0.0045, 0, 1) ** 1.5
        def f(a, b): z = (b - 0.5) * h; return at((a - 0.5) * w / R, R + off(a, z), z)
        leaf(M, kind, f, 33, 31, B=(b0, 1)); gap = 0.0009
        for k in range(8):
            side = lambda b, k=k: [CT[k + s] + (CL[k + s] - CT[k + s]) * (b0 - b) / b0 + (gap if s == 0 else -gap) for s in (0, 1)]; A = (CT[k], CT[k + 1]); am = (A[0] + A[1]) / 2
            if k in TORN: leaf(M, kind, f, 17, 3, A=A, B=(b0 - 0.02, b0), side=side, low=lambda a, k=k, A=A: b0 - np.interp((a - A[0]) / (A[1] - A[0]), np.linspace(0, 1, 9), TORN[k])); continue
            c, tw = math.tan(math.radians(CURL[k])) * b0 * h / 1.8, G.uniform(-0.09, 0.09)
            def g(a, b, c=c, tw=tw, am=am): u = np.clip((b0 - b) / b0, 0, 1); z = (b - 0.5) * h; return at((a - 0.5) * w / R + tw * u ** 2, R + off(a, np.maximum(z, (b0 - 0.5) * h)) + c * u ** 1.8 + 0.035 * tw * (a - am) * 8 * u ** 2, z + 0.22 * c * u ** 2)
            leaf(M, kind, g, 5, 10, A=A, B=(0, b0), side=side)
        for z, e in turns:                   # packing tape: one turn and a hand's breadth more
            q = np.linspace(-0.4, S.TAU + 0.35, 60); lap = 0.0010 + 0.0006 * (q > S.TAU - 0.4); T = np.stack([np.stack([(R + lap) * np.cos(q), (R + lap) * np.sin(q), z + v + e * 0.012 * np.sin(q + 1)], 1) for v in (-0.024, 0.0, 0.024)], 1); M.patch(T, 0, "site_tape_clear", grid=(1, 1))
        S.obj(ctx, M, "cat_poster", root); S.col(ctx, root, (0.130, 0.130, 0.270), (0, 0, 0.004), mat="paper"); return root
    w, h, t = 0.229, 0.318, 0.0032; M.prism(S.rounded(w, h, 0.012, 4), 0.0, t, "site_hardboard", bev=0.0008, M=S.move(rx=90), bottom=True)                                              # clipboard: print towards -Y
    f = lambda a, b: ((a - 0.5) * 0.216, -(t + 0.0008) - 0.012 * S.smooth((0.30 - b) / 0.30) * (0.3 + 0.7 * a) - 0.010 * S.smooth((a - 0.86) / 0.14) * S.smooth((0.16 - b) / 0.16) - 0.007 * S.smooth((0.10 - a) / 0.10) * S.smooth((0.12 - b) / 0.12) - 0.0008 * np.sin(a * 7) ** 2 * (1 - S.smooth((b - 0.8) / 0.1)) + 0.0006 * np.exp(-((b - 0.93) / 0.02) ** 2) * (np.abs(a - 0.5) < 0.26), (b - 0.5) * 0.279 - 0.008); leaf(M, "list", f, 23, 29); z = h / 2 - 0.022
    M.box((0.110, 0.0016, 0.034), (0, -t - 0.0030, z), "site_steel", 0.0005, seed=5); M.tube([(-0.055, -t - 0.0060, z + 0.013), (0.055, -t - 0.0060, z + 0.013)], 0.0044, "site_steel", 10); M.box((0.062, 0.0012, 0.020), (0, -t - 0.0110, z + 0.024), "site_steel", 0.0004, M=None, seed=6)
    for x, zz in ((-0.024, -h / 2 + 0.016), (0.024, -h / 2 + 0.018), (-0.103, h / 2 - 0.011), (0.101, h / 2 - 0.012)): M.nut((x, -t - 0.0005, zz), 0.0040, 0.0018, "site_steel", 6, axis=(90, 0, 0))
    s = np.linspace(0, 1, 15)[:, None]; A, B = np.array([0.050, -t - 0.010, z + 0.013]), np.array([0.128, -t - 0.008, -0.075]); L = A + (B - A) * s; L[:, 2] -= 0.030 * np.sin(s[:, 0] * math.pi); L[:, 1] -= 0.004 * np.sin(s[:, 0] * 9); M.tube(L, 0.0009, "site_paper", 5); d = S.unit(np.array([0.05, 0.03, -1.0])); e = B + d * 0.128; M.tube([B - d * 0.006, e], 0.0036, "site_pencil", 6); M.tube([e, e + d * 0.013, e + d * 0.017], [0.0035, 0.0012, 0.0003], "site_carton", 6); M.tube([B - d * 0.016, B - d * 0.006], 0.0037, "site_tape", 8); M.tube([B + d * 0.001, B + d * 0.006], 0.0046, "site_paper", 7)
    bt, bw, bh, d = 0.015, 0.262, 0.352, 0.0345                          # the plywood: 15 mm, on two battens of 19 mm; everything so far moves in front of it
    for p in M.parts: p[0][:, 1] -= d
    M.box((bw, bt, bh), (0, -0.019 - bt / 2, 0), "site_ply_board", 0.0018, seed=21)
    for z, x in ((0.112, 0.001), (-0.115, -0.002)): M.box((0.250, 0.0185, 0.038), (x, -0.0004 - 0.0185 / 2, z), "site_batten", 0.0018, seed=22 + int(z > 0), round_=True); [M.nut((s * 0.1215 + x * 0.5, -0.019 - bt + 0.0004, z + s * 0.004), 0.0042, 0.0017, "site_steel", 12, axis=(90, 0, 0)) for s in (-1, 1)]
    S.obj(ctx, M, "party_list", root); S.col(ctx, root, (bw, 0.046, bh), (0, -0.0232, 0), mat="wood"); return root
