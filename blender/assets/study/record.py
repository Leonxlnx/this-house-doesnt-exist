"""Long-playing record in its sleeve, a prop. n = 0..7: front from study_sleeves_a / _b (2 x 2), back from study_sleeves_back (4 x 2, upper half). 0.315 x 0.315 x 0.0036 m.
pose "stand": origin at the bottom centre, front towards -Y (leaning is done by the layout). pose "shelf": spine towards -Y, front towards +X. pose "flat": lying, front up, readable from -Y.
bend: how far the middle of the sleeve hangs behind the line from edge to edge (default 4 mm when it stands and leans, 0 else).
out > 0: the disc sticks out of the opening by that many metres. Behaviour record_player.js puts the disc on the platter when the sleeve is used on it (hs.record = n)."""
from mathutils import Matrix
import math
import hl
from study_common import disc, join_at, np_mesh
import lean
META = {"id": "record", "size": [0.315, 0.004, 0.315], "room": "f1_study"}
S, T = 0.315, 0.0036
TITLE = ["Bach, Preludes", "Quiet Waltzes", "Night Ferry", "Nocturnes", "Water Studies", "Evensong", "Porch Rags", "Lullabies from the North"]

@lean.on
def build(ctx, seed=0, n=0, pose="stand", out=0.0, bend=None):
    root = ctx.root("record"); n %= 8; fm, bm = ctx.mat("study_sleeves_a" if n < 4 else "study_sleeves_b"), ctx.mat("study_sleeves_back"); c = n % 4; e = 0.0012
    fr = lambda x, z: ((c % 2 + 0.5 + x / S * 0.996) / 2, 1 - ((c // 2) + 0.5 - z / S * 0.996) / 2); ba = lambda x, z: ((n % 4 + 0.5 + x / S * 0.994) / 4, 1 - ((n // 4) + 0.5 - z / S * 0.994) / 4)
    # sleeve: two boards, 3.6 mm thick at the spine (left), 1 mm at the opening (right), lifted by the disc inside; corners rounded and knocked in
    h = S / 2; sag = (0.0042 if pose == "stand" else 0.0) if bend is None else bend; G = [-h, -h + 0.0010, -h + 0.0045, -0.140, -0.105, -0.055, 0.0, 0.055, 0.105, 0.130, 0.147, h - 0.0045, h - 0.0010, h]; k = len(G); V, F, U, M = [], [], [], []
    def half(x, z):
        base = 0.0016 + (0.00045 - 0.0016) * (x + h) / S; r = math.hypot(x - 0.0035, z); up = 0.00135 * max(0.0, min(1.0, (0.156 - r) / 0.012)) ** 0.7 if r < 0.156 else 0.0; e = min(h - abs(x), h - abs(z)); edge = 0.35 if e < 1e-6 and not x < -h + 1e-6 else 0.62 if e < 1e-6 else 1.0 if e < 0.002 else 1.0; return max(base, min(T / 2, base * 0.55 + up)) * edge
    push = lambda x, z: sag * (1 - (z / h) ** 2) + sag * 0.25 * (x / h) * (z / h)
    def at(x, z):
        c = 0.00035 if abs(x) > h - 1e-6 and abs(z) > h - 1e-6 else 0.0; return x - math.copysign(c, x), z - math.copysign(c, z)
    for s in (1, -1):
        o = len(V); V += [(at(x, z)[0], push(x, z) - s * half(x, z), at(x, z)[1]) for z in G for x in G]
        for j in range(k - 1):
            for i in range(k - 1):
                a = o + j * k + i; f = [a, a + 1, a + k + 1, a + k]; uv = [(fr if s > 0 else (lambda x, z: ba(-x, z)))(G[i + q[0]], G[j + q[1]]) for q in ((0, 0), (1, 0), (1, 1), (0, 1))]; F.append(tuple(f if s > 0 else f[::-1])); U += uv if s > 0 else uv[::-1]; M.append(0 if s > 0 else 1)
    n0 = k * k
    def band(idx, flip):
        for a, b in zip(idx, idx[1:]): f = [a, a + n0, b + n0, b]; p = [V[q] for q in f]; uv = [fr(max(-h, min(h, q[0])), max(-h, min(h, q[2]))) for q in p]; F.append(tuple(f[::-1] if flip else f)); U.extend(uv[::-1] if flip else uv); M.append(0)
    band([i for i in range(k)], False); band([(k - 1) * k + i for i in range(k)], True); band([j * k for j in range(k)], True)
    P = [np_mesh("sleeve", V, F, U, [fm, bm], None, angle=50, mat_index=M)]
    # white paper inner sleeve: its two leaves look 1.5 mm out of the opening, and far enough with the disc when that is pulled out
    pr = ctx.mat("study_inner"); ex = max(0.0015, min(out - 0.012, 0.045)) if out > 0 else 0.0015
    for sd in (-1, 1):
        V2, F2 = [], []; zs = [-h + 0.006, -0.10, -0.04, 0.03, 0.10, h - 0.006]; xs = [h - 0.012, h - 0.004, h + ex]; w3 = len(zs)
        for x in xs: V2 += [(x + (0.0006 * math.sin(z * 40 + sd) if x > h else 0), push(min(x, h), z) + sd * (0.00020 + (0.0010 if out > 0 and x > h else 0) * max(0.0, 1 - (z / 0.150) ** 2)), z) for z in zs]
        for i in range(2): F2 += [(i * w3 + q, (i + 1) * w3 + q, (i + 1) * w3 + q + 1, i * w3 + q + 1) for q in range(w3 - 1)]
        F2 = F2 + [f[::-1] for f in F2]; P.append(np_mesh("inner", V2 + V2, [f if t < len(F2) // 2 else tuple(i + len(V2) for i in f) for t, f in enumerate(F2)], [(V2[i][0], V2[i][2]) for f in F2 for i in f], pr, None, angle=60))
    if out > 0: d = disc(ctx, n); d.data.transform(Matrix.Translation((h - 0.1525 + out, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(0.6, 4, "Z") @ Matrix.Translation((0, 0, -0.00105)) @ Matrix.Diagonal((1, 1, 0.8, 1))); P.append(d)
    o = join_at(P, "sleeve", root); M4 = Matrix.Translation((0, 0, S / 2)) if pose == "stand" else Matrix.Translation((0, 0, S / 2)) @ Matrix.Rotation(math.pi / 2, 4, "Z") if pose == "shelf" else Matrix.Translation((0, 0, T / 2)) @ Matrix.Rotation(-math.pi / 2, 4, "X"); o.data.transform(M4); o.data.update()
    size = {"stand": (S + out, T, S), "shelf": (T, S + out, S), "flat": (S + out, S, T)}[pose]; ctx.col(root, size, (out / 2 if pose != "shelf" else 0, out / 2 if pose == "shelf" else 0, size[2] / 2))
    ctx.hs(root, {"prop": True, "mass": 0.31, "mat": "paper", "name": TITLE[n], "record": n, "pose": pose}); return root
