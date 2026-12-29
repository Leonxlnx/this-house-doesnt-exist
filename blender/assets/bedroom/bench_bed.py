"""Bench for the foot of the bed: boucle seat with piping and a row of covered buttons pulled deep into it, walnut frame with turned-in legs and a stretcher. Origin: floor, middle."""
import math
import numpy as np
import hl
from bed_common import join_at, leg, noise, np_mesh, recut, smooth01, thin
META = {"id": "bench_bed", "size": [1.42, 0.44, 0.47], "room": "f2_primary"}
W, D, H = 1.42, 0.44, 0.47; BUTTONS = [(-0.44 + 0.22 * i, 0.0) for i in range(5)]
CORNER, EDGE, CROWN, DEEP = 0.030, 0.016, 0.0125, 0.0225          # plan radius, rounding of the upper edge, crown, depth of the buttons

def _pulls():
    """Folds that run out of every button: (button, angle, length). Longer along the seat than across it, never two alike."""
    r = np.random.RandomState(11); out = []
    for b in range(len(BUTTONS)):
        k = r.randint(4, 7); a0 = r.uniform(0, 6.28)
        for i in range(k): a = a0 + (i + r.uniform(-0.28, 0.28)) * 2 * math.pi / k; out.append((b, a, r.uniform(0.060, 0.100) * (0.80 + 0.30 * abs(math.cos(a)))))
    return out

def _top(x, y, hw, hd):
    """Height of the upper panel over its seam."""
    e = np.minimum(hw - np.abs(x), hd - np.abs(y)); q = 1 - np.minimum(e, EDGE) / EDGE; P = np.stack([x, y, 0 * x], 1); u, v = np.abs(x) / hw, np.abs(y) / hd
    z = 0.0105 * np.sqrt(np.maximum(1 - q * q, 0)) + CROWN * ((1 - u ** 8) * (1 - v ** 2.4)) ** 0.85; on = np.clip(e / 0.03, 0, 1); z += on * (0.0016 * noise(P, 7, 3) + 0.0007 * noise(P, 19, 4)); pucker = np.where(hw - np.abs(x) < hd - np.abs(y), y, x)
    z -= 0.0011 * np.exp(-e / 0.018) * np.clip(e / 0.006, 0, 1) * (0.5 + 0.5 * np.sin(pucker * 150 + 4 * noise(P, 5, 6))) * (0.6 + 0.6 * noise(P, 9, 8))          # small puckers behind the piping
    for i, (bx, by) in enumerate(BUTTONS): rho = np.maximum(np.hypot(x - bx, y - by), 0.0115); d = (rho - 0.0115); z -= (DEEP - 0.0065) * np.exp(-(d / 0.0185) ** 1.35) + 0.0065 * np.exp(-(d / 0.055) ** 2)
    for i, a, L in _pulls():
        dx, dy = x - BUTTONS[i][0], y - BUTTONS[i][1]; c, s = math.cos(a), math.sin(a); t, n = dx * c + dy * s, -dx * s + dy * c; n = n - 0.9 * np.maximum(t, 0) ** 2 * math.sin(a * 5 + i); w = 0.0050 + 0.055 * np.maximum(t, 0); run = smooth01(0.006, 0.020, t) * (1 - smooth01(0.35 * L, L, t))
        z += on * run * (0.0030 * np.exp(-((np.abs(n) - 1.35 * w) / w) ** 2) - 0.0046 * np.exp(-(n / (0.8 * w)) ** 2))          # a valley between two soft ridges
    return z

def _seat(fab, yarn, zc, h):
    hw, hd, hh = W / 2, D / 2, h / 2; line = lambda half, fine: np.concatenate([[0, 0.0025, 0.006, 0.0105, 0.016], np.linspace(0.024, 2 * half - 0.024, int((2 * half - 0.048) / fine) + 1), 2 * half - np.array([0.016, 0.0105, 0.006, 0.0025, 0])]) - half; X, Y = line(hw, 0.0085), line(hd, 0.0080); nx, ny = len(X), len(Y)
    def plan(x, y):                                       # square corners bent into quarter circles
        qx, qy = np.clip(x, -hw + CORNER, hw - CORNER), np.clip(y, -hd + CORNER, hd - CORNER); dx, dy = x - qx, y - qy; k = np.maximum(np.abs(dx), np.abs(dy)) / np.maximum(np.hypot(dx, dy), 1e-9); return qx + dx * k, qy + dy * k
    gx, gy = (g.ravel() for g in np.meshgrid(X, Y)); seam = hh - 0.0105; px, py = plan(gx, gy); V = [np.stack([px, py, seam + _top(gx, gy, hw, hd)], 1)]; F, U = [], []; uv = lambda k: (float(gx[k]), float(gy[k]))
    for j in range(ny - 1):
        for i in range(nx - 1): f = [j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i]; F.append(f); U += [uv(k) for k in f]
    ring = [i for i in range(nx)] + [j * nx + nx - 1 for j in range(1, ny)] + [(ny - 1) * nx + i for i in range(nx - 2, -1, -1)] + [j * nx for j in range(ny - 2, 0, -1)]; R = V[0][ring]; m = len(ring); nxt = np.roll(R, -1, 0) - np.roll(R, 1, 0); out = np.stack([nxt[:, 1], -nxt[:, 0], 0 * nxt[:, 0]], 1); out /= np.linalg.norm(out, axis=1, keepdims=True); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(R, -1, 0) - R, axis=1))])
    rows = (0.0, 0.10, 0.30, 0.5, 0.70, 0.90, 1.0); b0 = nx * ny; wob = noise(np.stack([R[:, 0], R[:, 1], 0 * R[:, 0]], 1), 6, 21)
    for t in rows: q = R + out * (0.0072 * (1 - (2 * t - 1) ** 2) ** 0.8 * (1 + 0.3 * wob))[:, None]; q[:, 2] = seam - 2 * seam * t; V.append(q)
    for k in range(len(rows) - 1):
        for i in range(m): n = (i + 1) % m; F.append([b0 + (k + 1) * m + i, b0 + (k + 1) * m + n, b0 + k * m + n, b0 + k * m + i]); z = lambda r: -2 * seam * rows[r]; U += [(acc[i], z(k + 1)), (acc[i + 1], z(k + 1)), (acc[i + 1], z(k)), (acc[i], z(k))]
    c0 = b0 + (len(rows) - 1) * m; c1 = c0 + m; q = R - out * 0.012; q[:, 2] = -hh; V.append(q)
    for i in range(m): n = (i + 1) % m; F.append([c1 + i, c1 + n, c0 + n, c0 + i]); U += [(acc[i], -0.13), (acc[i + 1], -0.13), (acc[i + 1], -0.12), (acc[i], -0.12)]
    F.append([c1 + i for i in range(m)][::-1]); U += [(float(q[i, 0]), float(q[i, 1])) for i in range(m)][::-1]; P = [np_mesh("seat", np.concatenate(V), F, U, fab, None, (0, 0, zc), angle=180)]; thin(P[0], 0.42)
    for z in (seam, -seam): P.append(hl.tube("piping", [(p[0] + o[0] * 0.0011, p[1] + o[1] * 0.0011, z + (0.0004 if z > 0 else -0.0004) + 0.0003 * w) for p, o, w in list(zip(R, out, wob))[::2]], 0.00235, (0, 0, zc), fab, None, 8, closed=True))
    # low domes, nowhere steeper than 45 degrees: one patch of baked light each instead of a crown of chips
    for x, y in BUTTONS: z = float(_top(np.array([x]), np.array([y]), hw, hd)[0]) + seam; P.append(hl.lathe("button", [(0, 0.0064), (0.0045, 0.0060), (0.0085, 0.0045), (0.0115, 0.0023), (0.0138, 0.0004)], (x, y, zc + z + 0.0004), fab, None, 20))
    # loops of yarn that stand out of the outline, 1 to 2 mm: along the piping and over the round of the edge
    r = np.random.RandomState(5); V, F, U = [], [], []; count = 340
    for k in range(count):
        s = (k + r.uniform(0, 1)) / count * acc[-1]; i = min(int(np.searchsorted(acc, s)) - 1, m - 1); i = max(i, 0); n = (i + 1) % m; t = (s - acc[i]) / max(acc[i + 1] - acc[i], 1e-6); p, o = R[i] * (1 - t) + R[n] * t, out[i]; el = r.uniform(-0.25, 1.35); nn = o * math.cos(el) + np.array([0, 0, 1.0]) * math.sin(el)
        base = p + (np.array([0, 0, 0.0005]) + nn * 0.0026 if el < 0.75 else o * -r.uniform(0.002, 0.012) + np.array([0, 0, 0.0062])); al = np.cross(o, [0, 0, 1.0]); al = al * math.cos(q0 := r.uniform(0, 3.14)) + np.cross(nn, al) * math.sin(q0); rad = r.uniform(0.0010, 0.0019); y = r.uniform(0.00038, 0.00055); si = np.cross(al, nn); b = len(V)
        for a in range(5):
            w = math.pi * a / 4 + 0.0; c = base + al * rad * math.cos(w) + nn * (rad * (0.75 + 0.35 * r.uniform(0, 1)) * math.sin(w) - 0.0004); d = al * math.cos(w) + nn * math.sin(w)
            for g in range(3): h_ = 2.094 * g; V.append(c + d * y * math.cos(h_) + si * y * math.sin(h_)); U.append((0.002 * g, 0.002 * a))
        for a in range(4):
            for g in range(3): F.append([b + a * 3 + g, b + (a + 1) * 3 + g, b + (a + 1) * 3 + (g + 1) % 3, b + a * 3 + (g + 1) % 3])
    P.append(np_mesh("loops", np.array(V), F, [U[i] for f in F for i in f], yarn, None, (0, 0, zc))); return P

def build(ctx, seed=0, fabric="bed_boucle", wood="walnut"):
    root = ctx.root("bench_bed"); fab, wd = ctx.mat(fabric), ctx.mat({"walnut": "bed_walnut", "oak": "oak_furniture"}[wood]); h = 0.112; hw, hd, hh = W / 2, D / 2, h / 2; zc = H - 0.0155 - hh
    join_at(_seat(fab, ctx.mat("bed_boucle_yarn"), zc, h), "bench_seat", root); F = []; zt = zc - hh - 0.002; r = 0.050
    for sy in (-1, 1): F.append(hl.box("apron", (W - 2 * r - 0.05, 0.022, r), (0, sy * (hd - 0.036), zt - r / 2), wd, None, 0.002, 2, grain="x", seed=5 + sy))
    for sx in (-1, 1): F.append(hl.box("apron", (0.022, D - 0.13, r), (sx * (hw - 0.056), 0, zt - r / 2), wd, None, 0.002, 2, grain="y", seed=9 + sx))
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): F.append(leg("leg", zt, (0.040, 0.040), (0.024, 0.024), wd, None, (sx * (hw - 0.056), sy * (hd - 0.036), 0), (sx * 0.016, sy * 0.006), 0.003, 20 + i))
    for sx in (-1, 1): F.append(hl.box("tie", (0.020, D - 0.10, 0.024), (sx * (hw - 0.052), 0, 0.135), wd, None, 0.002, 2, grain="y", seed=30 + sx))
    F.append(hl.box("stretcher", (W - 0.115, 0.024, 0.020), (0, 0, 0.135), wd, None, 0.002, 2, grain="x", seed=33)); recut(join_at(F, "bench_frame", root), seed + 4)
    ctx.col(root, (W, D, h + 0.010), (0, 0, zc + 0.005)); ctx.col(root, (W - 0.05, 0.03, 0.03), (0, 0, 0.135)); ctx.hs(root, {"soft": "sofa", "name": "bench"})
    for sx in (-1, 1):
        for sy in (-1, 1): ctx.col(root, (0.04, 0.04, zt), (sx * (hw - 0.050), sy * (hd - 0.034), zt / 2))
        ctx.fx(f"bench_seat_{sx}", {"seat": True, "eye": 0.75, "name": "bench"}, (sx * 0.34, -0.02, H - 0.006), root)
    return root
