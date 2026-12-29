"""What is screwed to a body (carbody_common.py): wheels, lamps, grille, mirrors, handles, rails, wipers, plates, underside, and the plain inside of a car that only stands in the street.
Every function takes a Part (cars_common.py) and the Shell, writes the left half or, where it says so, both."""
import math
import numpy as np
from cars_common import *                                                 # noqa: F401,F403
from cars_common import _rr
from carbody_common import Shell                                          # noqa: F401

# ------------------------------------------------------------------ wheels. Local frame: middle of the wheel, axle along x, +x looks out of the car
def _band(p, prof, n, mat, uv, flat=None, a0=0.0, crease=40, side=1.0):
    """Turned band with a normal and a picture place per corner. prof: [(r, x)], uv(i, j) -> (u, v) of profile point i at step j. side: +1 faces away from the axis side of the profile's left."""
    q = np.asarray(prof, float); e = np.diff(q, axis=0); nr = np.stack([e[:, 1], -e[:, 0]], 1); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9); c = math.cos(RAD(crease)); lo, hi = nr.copy(), nr.copy()
    for i in range(1, len(nr)):
        if nr[i] @ nr[i - 1] > c: m = unit(nr[i] + nr[i - 1]); lo[i] = m; hi[i - 1] = m
    t = np.linspace(0, 2 * math.pi, n + 1) + a0; P, N, U = [], [], []
    for i in range(len(nr)):
        for k, (ii, nn) in enumerate(((i, lo[i]), (i, lo[i]), (i + 1, hi[i]), (i + 1, hi[i]))):
            jj = np.arange(n) + (1 if k in (1, 2) else 0); r, x = q[ii]; P.append(np.stack([np.full(n, x), r * np.cos(t[jj]), r * np.sin(t[jj])], 1)); N.append(np.stack([np.full(n, nn[1]), nn[0] * np.cos(t[jj]), nn[0] * np.sin(t[jj])], 1) * side); U.append(np.array([uv(ii, j, j0) for j, j0 in zip(jj, range(n))], float))
    P, N, U = np.concatenate(P), np.concatenate(N), np.concatenate(U); m = len(nr); F = np.array([[(4 * i + k) * n + j for k in range(4)] for i in range(m) for j in range(n)])
    if flat: low = np.maximum(0, -flat - P[:, 2]); near = np.exp(-((P[:, 2] + flat) / 0.045) ** 2) * (np.hypot(P[:, 1], P[:, 2]) > 0.25); P[:, 2] += low; P[:, 0] *= 1 + 0.05 * near
    p.add(P, F, N, U, mat)
def tyre(p, R=0.3696, W=0.235, rim=0.2286, lod=0, flat=None):
    """235/60 R18 by default. flat: height of the hub above the ground, the tyre is pressed flat there."""
    n = (48, 32, 24)[lod]; h = W / 2; k = R - rim; side = [(rim + 0.008, 0.82 * h), (rim + 0.18 * k, 0.93 * h), (rim + 0.40 * k, 1.0 * h), (rim + 0.62 * k, 0.99 * h), (rim + 0.80 * k, 0.93 * h), (rim + 0.93 * k, 0.82 * h)]; side = side if lod == 0 else [side[0], side[2], side[4], side[5]]; v = [(r - side[0][0]) / (side[-1][0] - side[0][0]) for r, _ in side]
    for s in (1, -1):
        if s < 0 and lod == 2: continue
        q = [(r, s * x) for r, x in side]; _band(p, q[::-1] if s > 0 else q, n, "#tyre_side" if s > 0 else "k:tyre", (lambda i, j, j0: (j / n, v[len(q) - 1 - i])) if s > 0 else (lambda i, j, j0: (j * 0.05, v[i] * 0.09)), flat)
    tr = [(side[-1][0], -side[-1][1]), (R - 0.004, -0.66 * h), (R, -0.35 * h), (R, 0.35 * h), (R - 0.004, 0.66 * h), side[-1]]; w = [0, 0.13, 0.32, 0.68, 0.87, 1]; g = 4 if lod == 0 else 2; tr = tr if lod < 2 else [tr[0], tr[2], tr[3], tr[5]]; w = w if lod < 2 else [0, 0.3, 0.7, 1]
    _band(p, tr, n, "#tread", lambda i, j, j0: (((j0 % g) + (j - j0)) / g, w[i]), flat)
def spoke(p, a, r0, r1, x0, x1, w0, w1, t0, t1, mat, lean=0.0, crown=0.004, n=4):
    """Spoke at angle a (degrees) from radius r0 to r1; x0, x1: height of its face; w: width, t: depth."""
    R = []; ca, sa = math.cos(RAD(a)), math.sin(RAD(a))
    for i in range(n + 1): s = i / n; r = r0 + (r1 - r0) * s; w = w0 + (w1 - w0) * s; t = t0 + (t1 - t0) * s; x = x0 + (x1 - x0) * s ** 1.6; off = lean * s; q = [(-w / 2, x - t), (-w / 2, x - 0.004), (-w * 0.32, x), (0, x + crown), (w * 0.32, x), (w / 2, x - 0.004), (w / 2, x - t)]; R.append([(b, r * ca - (o + off) * sa, r * sa + (o + off) * ca) for o, b in q])
    loft(p, np.array(R), mat, crease=50)
def rim(p, r=0.2286, W=0.19, style="twin5", lod=0, mat="k:alloy", cap="k:gloss", off=0.02):
    """Wheel of an 18 inch car by default. off: how far the outer lip lies outside of the middle of the tyre."""
    n = (40, 28, 20)[lod]; h = W / 2; x1 = h + 0.004
    _band(p, [(r - 0.013, x1 - 0.018), (r - 0.004, x1 - 0.004), (r + 0.006, x1), (r + 0.012, x1 - 0.005), (r + 0.011, x1 - 0.016)], n, mat, lambda i, j, j0: (j * 0.036, i * 0.006), side=-1.0)
    _band(p, [(r - 0.013, x1 - 0.018), (r - 0.022, 0.0), (r - 0.022, -h)], n, "k:alloy_dark", lambda i, j, j0: (j * 0.036, i * 0.08), side=1.0)
    x = x1 - 0.020
    if style == "twin5":
        for k in range(5):
            for d in (-13, 13): spoke(p, 90 + 72 * k + d, 0.050, r - 0.010, x - 0.028, x, 0.034, 0.026, 0.030, 0.022, mat, lean=(0.010 if d > 0 else -0.010), n=4 if lod == 0 else 2)
    elif style == "ten":
        for k in range(10): spoke(p, 90 + 36 * k, 0.045, r - 0.010, x - 0.018, x, 0.026, 0.018, 0.026, 0.016, mat, n=3 if lod == 0 else 2)
    elif style == "six":
        for k in range(6): spoke(p, 90 + 60 * k, 0.060, r - 0.010, x - 0.022, x - 0.004, 0.060, 0.072, 0.034, 0.024, mat, crown=0.002, n=4 if lod == 0 else 2)
    elif style == "cover":                                                # steel wheel with a plastic cover: a shallow dish with nine slots
        _band(p, [(0.0, x - 0.006), (0.040, x - 0.004), (0.110, x + 0.004), (r - 0.030, x + 0.006), (r - 0.006, x - 0.004)], n, "k:hubcap", lambda i, j, j0: (j * 0.036, i * 0.05), side=-1.0)
        for k in range(9):
            with p.fr((x + 0.0065, 0, 0), (40 * k, 0, 0)): box(p, (0.002, 0.030, 0.052), (0, 0, r - 0.062), "k:gap", 0.0008, seg=1, rc=0.0008)
    if style != "cover":
        cyl(p, 0.064, 0.030, (x - 0.050, 0, 0), mat, "x", n // 2 + 4, bev=0.006); cyl(p, 0.029, 0.007, (x - 0.021, 0, 0), cap, "x", 16, bev=0.002)
        for k in range(5): a = RAD(90 + 36 + 72 * k); cyl(p, 0.0095, 0.014, (x - 0.030, 0.047 * math.cos(a), 0.047 * math.sin(a)), "k:steel", "x", 6, bev=0.001) if lod < 2 else None
def brake(p, r=0.150, x=0.030, lod=0, a=20):
    """Disc and caliper, they do not turn with the wheel here. a: where the caliper sits (degrees from the rear)."""
    cyl(p, r, 0.024, (x - 0.012, 0, 0), "k:disc", "x", 32 if lod == 0 else 18, bev=0.001); cyl(p, 0.085, 0.030, (x + 0.004, 0, 0), "k:iron", "x", 20 if lod == 0 else 12, bev=0.003)
    if lod < 2:
        with p.fr((x, 0, 0), (a, 0, 0)): box(p, (0.095, 0.075, 0.150), (-0.004, r - 0.028, 0), "k:iron", 0.010)

# ------------------------------------------------------------------ front and rear
def lens(sh, p, chart, L, mat, depth=0.0, step=(0.06, 0.03)):
    """Smooth cover inside an outline."""
    q = offset(L, GAP + 0.001); V, F, _ = fill(q, [], steps(q.q[:, 0].min(), q.q[:, 0].max(), step[0]), steps(q.q[:, 1].min(), q.q[:, 1].max(), step[1])); S = chart.pos(V, depth); p.add(S, F, sh.b.normal(chart.pos(V)), V, mat); sh.log.append((mat, chart, L, ())) if depth < 0.004 else None
    return q
def bucket(sh, p, chart, L, depth, mat, back=None, look="in"):
    """Open box behind an outline: walls and a floor."""
    q = offset(L, GAP + 0.001); ring_wall(p, chart, q, 0.0015, offset(q, 0.004), depth, mat, look, keep="g"); lens(sh, p, chart, offset(L, 0.004), back or mat, depth, (0.12, 0.06))
def along(chart, pts):
    """Height of a line over u, as a function."""
    q = chart.inv(pts); q = q[np.argsort(q[:, 0])]; return lambda u: float(np.interp(u, q[:, 0], q[:, 1]))
def headlamp_line(sh): D = sh.D; r = lambda q: D[q][::-1]; F = sh.b.F; return sh.L(F, ("g", D["lin"]), ("g", D["lh"]), ("g", D["tip"]), ("g", D["lbot"]))
def headlamp(sh, p, low=None, drl=None, turn=None, glass=True):
    """Left lamp. low, drl, turn: parts that light up on their own (else everything goes into p in plain colours)."""
    F, D, n = sh.b.F, sh.D, sh.n; L = headlamp_line(sh); w0, w1 = (("cars_glow_white", "cars_glow_amber") if low else ("k:lamp_white", "k:amber")); hot = low or p
    if sh.lod == 0 or glass: lens(sh, p, F, L, "cars_lens"); bucket(sh, p, F, L, 0.055, "k:lamp_black")
    else: lens(sh, p, F, L, "k:lens_grey")
    zt, zb = along(F, D["lh"]), along(F, D["lbot"])
    ph = lambda a: F.e * (F.cy + F.r * RAD(a))
    for a, rr in ((74, 0.031), (57, 0.029)):                              # two projector lenses, as large as the lamp allows
        u = ph(a); z = 0.52 * zb(u) + 0.48 * zt(u); r = min(rr, 0.42 * (zt(u) - zb(u))); dep = 0.040 if glass or sh.lod == 0 else -0.0005; O = F.pos(np.array([[u, z]]), dep)[0]
        with p.fr(O, (90, 0, 0)): cyl(p, r * 1.22, 0.010, (0, 0, -0.004), "k:chrome", "z", 20 if sh.lod == 0 else 10, bev=0.003)
        with hot.fr(O, (90, 0, 0)): ball(hot, r, (0, 0, 0.004), w0, 16 if sh.lod == 0 else 8, (1, 1, 0.45), a0=0)
    t = np.linspace(ph(80), ph(30), 18 if sh.lod == 0 else 7); q = np.stack([t, [zb(u) + 0.014 for u in t]], 1); rail(drl or p, F, q, 0.008, 0.006, w0, lift=-0.016 if glass or sh.lod == 0 else 0.0, foot=0.002, r=0.002)
    t = np.linspace(ph(27), ph(14), 6 if sh.lod == 0 else 3); q = np.stack([t, np.interp(t, [ph(27), ph(14)], [0.5 * (zb(ph(27)) + zt(ph(30))), n["lamp_tip"][-1][1] - 0.006])], 1); rail(turn or p, F, q, 0.016, 0.006, w1, lift=-0.014 if glass or sh.lod == 0 else 0.0, foot=0.002, r=0.002)
def grille(sh, p, bars=5, chrome=0.772, mat="k:gloss"):
    """Dark opening with bars across, a plain chrome bar without a badge, and the lower intake. Both halves are written by the caller."""
    F, D, n = sh.b.F, sh.D, sh.n; r = lambda q: D[q][::-1]; near = sh.lod == 0; dep = 0.045 if near else 0.012; L = sh.L(F, ("g", D["grille"]), ("g", D["lin"]), ("g", r("ln")), ("c", np.array([D["ln"][0], D["grille"][0]]))); sh.log.append((mat, F, L, ()))
    q = offset(L, GAP); ring_wall(p, F, q, 0.0, q, dep, mat, "in", keep="g"); lens2(sh, p, F, L, "k:gap", dep)
    z0, z1 = n["grille"][0][1], n["nose_z"]; edge = np.concatenate([D["grille"], D["lin"]]); xe = lambda z: float(np.interp(z, edge[:, 2], edge[:, 0])) - 0.004
    for k in range(bars): z = z0 + (z1 - z0) * (k + 0.7) / (bars + 0.4); bar(sh, p, z, xe(z), 0.013, 0.014, mat, -dep * 0.55)
    if chrome: bar(sh, p, chrome, xe(chrome), 0.026, 0.020, "k:chrome", -0.012)
    if n["intake"]:
        L = sh.L(F, ("g", D["intake"]), ("c", np.array([D["intake"][-1], D["intake"][0]]))); sh.log.append((mat, F, L, ())); q = offset(L, GAP); ring_wall(p, F, q, 0.0, q, dep, sh.clad, "in", keep="g"); lens2(sh, p, F, L, "k:gap", dep); z0, z1 = n["intake"][0][1], n["intake"][-1][1]; full = D["intake"]
        for k in range(3): z = z0 + (z1 - z0) * (k + 0.8) / 3.6; xs = [a[0] + (b[0] - a[0]) * (z - a[2]) / (b[2] - a[2]) for a, b in zip(full, full[1:]) if (a[2] - z) * (b[2] - z) < 0]; bar(sh, p, z, (max(xs) if xs else 0.4) - 0.004, 0.012, 0.012, sh.clad, -dep * 0.5)
def lens2(sh, p, chart, L, mat, depth): q = offset(L, GAP); V, F, _ = fill(q, [], steps(q.q[:, 0].min(), q.q[:, 0].max(), 0.14), steps(q.q[:, 1].min(), q.q[:, 1].max(), 0.10)); p.add(chart.pos(V, depth), F, sh.b.normal(chart.pos(V)), V, mat)
def bar(sh, p, z, x1, w, h, mat, lift):
    """Level bar across the front from the middle to x1."""
    F = sh.b.F; x = np.linspace(0.0, x1, 9 if sh.lod == 0 else 4); q = F.x(np.stack([x, np.full(len(x), z)], 1)); q[0, 0] = F.mid; rail(p, F, q, w, h, mat, lift=lift, r=0.004, foot=0.002, taper=False)
def tail_line(sh): D = sh.D; return sh.L(sh.b.R, ("g", D["gs4"]), ("g", D["tt"][::-1]))
def taillamp(sh, p, tail=None, brake_=None, turn=None, rev=None):
    """Left rear lamp: red cover with a lit band, a brake field, an amber and a white strip."""
    R, D, n = sh.b.R, sh.D, sh.n; L = tail_line(sh); lens(sh, p, R, L, "k:red", -0.0015); ring_wall(p, R, offset(L, GAP + 0.001), -0.0015, offset(L, GAP + 0.001), 0.012, "k:red_dark", "out", keep="g"); hot = tail is not None; red, amb, wh = ("cars_glow_red", "cars_glow_amber", "cars_glow_white") if hot else ("k:red_dark", "k:amber", "k:lens_grey"); q = R.inv(D["tt"]); g4 = R.inv(D["gs4"])
    u0, u1 = float(q[:, 0].min()) + 0.03, float(g4[:, 0].min()) - 0.022; up, lo = [], []; us = np.linspace(u0, u1, 16 if sh.lod == 0 else 6); z = L.q
    for u in us: zz = [a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]) for a, b in zip(z, np.roll(z, -1, 0)) if (a[0] - u) * (b[0] - u) < 0]; up.append(max(zz)); lo.append(min(zz))
    up, lo = np.array(up), np.array(lo); f = lambda k: np.stack([us, lo + (up - lo) * k], 1); m = len(us) // 2
    for part, w, k, a, b, mat in ((tail, 0.010, 0.86, 0, None, red), (brake_, 0.030, 0.55, m, None, red), (turn, 0.014, 0.26, m - 1, None, amb), (rev, 0.014, 0.10, m + 1, None, wh)): rail(part or p, R, f(k)[a:b], w, 0.0022, mat, lift=0.0015, foot=0.001, r=0.001)
def plate(p, cell, at, rot=(0, 0, 0), frame=True):
    """12 x 6 inch plate, facing -Y before the turn."""
    with p.fr(at, rot):
        box(p, (0.312, 0.006, 0.160), (0, 0.004, 0), "k:gloss" if frame else "k:galv", 0.0025, rc=0.0025, seg=1); picture(p, cell, 0.305, 0.152, (0, 0.0004, 0))
        for x in (-0.089, 0.089): cyl(p, 0.0045, 0.0025, (x, 0.0006, 0.058), "k:steel", "y", 8, (180, 0, 0), bev=0.0008)
def handle(sh, p, y0, y1, z, mat, rise=0.022, insert="k:satin"):
    """Pull handle on a door: a bridge over a dark hollow."""
    S = sh.b.S; m = 11 if sh.lod == 0 else 6; y = np.linspace(y0, y1, m); t = np.linspace(0, 1, m); up = 0.034 * np.clip(np.sin(math.pi * np.clip(t, 0, 1)) * 2.4, 0, 1) ** 0.8; q = np.stack([y, z + rise * (y - y0)], 1); P = S.pos(q); N = sh.b.normal(P); P = P + N * (up[:, None] - 0.003)
    sweep(p, P, [(-0.013, -0.004), (-0.013, 0.003), (-0.009, 0.007), (0.009, 0.007), (0.013, 0.003), (0.013, -0.004)], mat, up=N, caps=True, scale=0.80 + 0.20 * np.sin(math.pi * t))
    if sh.lod == 0: a = np.linspace(0, 2 * math.pi, 21)[:-1]; ym = 0.5 * (y0 + y1); q = np.stack([ym + 0.40 * (y1 - y0) * np.cos(a), z + rise * (ym - y0) + 0.024 * np.sin(a)], 1); S0 = S.pos(q) + sh.b.normal(S.pos(q)) * 0.0006; cap(p, S0, (1, 0, 0), "k:gap")
def mirror(p, at, paint, body="k:plastic", size=(0.175, 0.105, 0.145), lod=0, off=0.016, look=0.0):
    """Outside mirror, open position. at: the hinge on the door; the housing reaches outwards (+x), the glass looks to the rear (+y), turned `look` degrees to the driver inside its housing."""
    w, d, h = size; n = 20 if lod == 0 else 12; a = np.linspace(0, 2 * math.pi, n + 1)[:-1]; sq = lambda c, k: np.sign(c) * np.abs(c) ** k; ring = lambda kx, kz, y, ox=0.0: np.stack([off + ox + w / 2 * (1 + kx * sq(np.cos(a), 0.72)), np.full(n, y), h / 2 * kz * sq(np.sin(a), 0.80) + 0.052], 1)
    R = [ring(0.30, 0.28, -d * 0.62, 0.0), ring(0.66, 0.64, -d * 0.54), ring(0.88, 0.88, -d * 0.34), ring(0.98, 0.985, -d * 0.04), ring(1.0, 1.0, d * 0.22), ring(0.985, 0.98, d * 0.38)]
    with p.fr(at):
        loft(p, np.array(R), paint, caps=(True, False)); e = [ring(0.985, 0.98, d * 0.38), ring(0.93, 0.90, d * 0.36), ring(0.92, 0.89, d * 0.28)]; g = ring(0.925, 0.895, d * 0.285); lean = math.tan(RAD(look)) * (g[:, 0] - g[:, 0].max()); g[:, 1] += lean; e[2][:, 1] += lean; loft(p, np.array(e), body, toward=lambda m: np.array([off + w / 2, d, 0.052]) - m); cap(p, g, (-math.tan(RAD(look)), 1, 0), "k:reflector")
        sweep(p, smooth([(-0.014, 0.0, -0.004), (0.016, -0.004, 0.0), (0.050, -0.010, 0.012), (0.085, -0.016, 0.030)], 3), _rr(0.052, 0.034, 0.012, 2), body, up=(0, 0, 1)); cyl(p, 0.019, 0.030, (-0.002, 0, -0.018), body, "z", 14)
def rail_roof(sh, p, y0, y1, x, mat="k:satin"):
    """Roof rail on three feet."""
    T = sh.b.T; m = 15 if sh.lod == 0 else 7; y = np.linspace(y0, y1, m); t = np.linspace(0, 1, m); q = np.stack([np.full(m, x) + 0.02 * (1 - (2 * t - 1) ** 2), y], 1); up = 0.042 * np.clip(np.sin(math.pi * t) * 5, 0, 1) ** 0.6; P = T.pos(q) + np.outer(up, (0, 0, 1)); sweep(p, P, [(-0.014, -0.010), (-0.014, 0.006), (-0.008, 0.012), (0.008, 0.012), (0.014, 0.006), (0.014, -0.010)], mat, up=(0, 0, 1)); i = m // 2; O = T.pos(q[i:i + 1])[0]; box(p, (0.022, 0.060, 0.044), O + [0, 0, 0.018], mat, 0.005, seg=1)
def fin(sh, p, mat, y=1.78):
    """Shark fin aerial in the middle of the roof (write it once, for one side only)."""
    O = sh.b.T.pos(np.array([[0.0, y]]))[0]; R = []
    for z, l, w, b in ((-0.006, 0.150, 0.056, 0), (0.012, 0.132, 0.040, 0.010), (0.034, 0.092, 0.020, 0.030), (0.052, 0.050, 0.010, 0.052), (0.058, 0.024, 0.005, 0.062)): a = np.linspace(0, 2 * math.pi, 13)[:-1]; R.append(np.stack([w / 2 * np.sin(a), b - 0.075 + l / 2 + l / 2 * -np.cos(a), np.full(12, z)], 1))
    with p.fr(O): loft(p, np.array(R), mat, caps=(False, True), crease=60)
def wiper(sh, p, chart, base, tip, blade, lift=0.012, r=0.006):
    """Wiper arm from base to tip (chart points) with a blade [(a), (b)] through the tip."""
    m = 6; a, b = np.array(base, float), np.array(tip, float); t = np.linspace(0, 1, m); q = a + (b - a) * t[:, None]; S = chart.pos(q); N = sh.b.normal(S); up = lift + 0.010 * np.sin(math.pi * t); P = S + N * up[:, None]; sweep(p, P, [(-0.009, -0.004), (-0.007, 0.003), (0.007, 0.003), (0.009, -0.004)], "k:plastic", up=N, scale=np.linspace(1, 0.6, m)); cyl(p, 0.013, 0.022, P[0] - N[0] * 0.014, "k:plastic", "z", 12)
    c, d = np.array(blade[0], float), np.array(blade[1], float); t = np.linspace(0, 1, 9); q = c + (d - c) * t[:, None]; S = chart.pos(q); N = sh.b.normal(S); sweep(p, S + N * 0.0105, [(-0.007, 0.002), (-0.003, 0.009), (0.003, 0.009), (0.007, 0.002), (0.0016, -0.001), (0.0010, -0.0095), (-0.0010, -0.0095), (-0.0016, -0.001)], "k:rubber", up=N)
def spoiler(sh, p, mat, x1=0.60, y0=1.955, y1=2.165, drop=0.045, lamp=None):
    """Lip over the rear window, left half, with the third brake lamp in its edge."""
    b = sh.b; X = np.linspace(0, x1, 9 if sh.lod == 0 else 5); Rr = []
    for x in X:
        k = (x / x1) ** 2; ye, zr = y1 - 0.045 * k, float(b.T.pos(np.array([[x, y0]]))[0, 2]); zm = float(b.top(x, y0 + 0.07)); zt = zr - drop - 0.012 * k; zb = zt - 0.050; yb = min(ye - 0.012, b.R.hit(np.array([x, 1.35, zb]), np.array([0.0, 1.0, 0.0]))[1] - 0.004)
        Rr.append([(x, y0, zr - 0.012), (x, y0, zr + 0.0005), (x, y0 + 0.07, max(zm, zt + 0.02) + 0.003), (x, ye - 0.03, zt + 0.008), (x, ye, zt), (x, ye + 0.001, zt - 0.010), (x, ye - 0.012, zt - 0.015), (x, yb, zb)])
    R = np.array(Rr); loft(p, R, mat, closed=False, caps=(False, True), crease=48, toward=lambda m: m - (R[:-1].mean(1) + R[1:].mean(1))[:, None] / 2 + np.array([0, 0.02, 0.02]))
    y, z = R[0][5][1], R[0][4][2]; s = [(q[4][0], q[4][1] + 0.0022, q[4][2] - 0.0055) for q in Rr if q[4][0] <= 0.2]; (lamp or p).add([(0, y + 0.0022, z - 0.0085), (0.15, y + 0.0012, z - 0.0092), (0.15, y + 0.0012, z - 0.0022), (0, y + 0.0022, z - 0.0015)], np.array([[0, 1, 2, 3]]), [(0, 1, 0)] * 4, [(0, 0), (0.15, 0), (0.15, 0.007), (0, 0.007)], "cars_glow_red" if lamp else "k:red_dark")

# ------------------------------------------------------------------ underneath
def well(sh, p, i, x0=None, mat="k:under"):
    """Lining of a wheel house: half a barrel open to the wheel."""
    x0 = x0 or (0.48, 0.60)[i]; b = sh.b; r = b.arch + 0.012; m = 18 if sh.lod == 0 else 9; a = np.linspace(-20, 200, m + 1); y, z = b.axles[i] + r * np.cos(np.radians(a)), b.hub + r * np.sin(np.radians(a)); xo = np.array([float(b.half(yy, max(zz, 0.24))) for yy, zz in zip(y, z)]) - 0.016; A = np.stack([np.full(m + 1, x0), y, z], 1); B = np.stack([xo, y, z], 1); mid = np.array([0, b.axles[i], b.hub])
    loft(p, np.array([A, B]), mat, closed=False, toward=lambda q: (mid - q) * [0, 1, 1], crease=60); cap(p, np.concatenate([A, [(x0, y[-1], 0.225), (x0, y[0], 0.225)]]), (1, 0, 0), mat)
def underside(sh, p, z=0.232):
    """Flat floor between and around the wheels, both halves in one. Exhaust with a tip at the right rear."""
    b = sh.b; r = b.arch + 0.012; ya, yb = b.axles; x0, x2 = 0.48, 0.60; h = lambda y: float(b.half(y, 0.26)) - 0.02; e0, e1 = float(b.nose_(z)) + 0.05, float(b.tail_(z)) - 0.05; dz = z - b.hub; dy = math.sqrt(max(r * r - dz * dz, 0)); pts = [(0.72, e0 + 0.12), (h(ya - dy) - 0.02, ya - dy), (x0, ya - dy), (x0, ya + dy), (h(0), ya + dy), (h(0), yb - dy), (x2, yb - dy), (x2, yb + dy), (h(yb + dy) - 0.02, yb + dy), (0.74, e1 - 0.10)]
    q = np.array([(0.0, e0)] + [(0.45, e0)] + pts + [(0.45, e1), (0.0, e1)]); F = ears([tuple(v) for v in (q if area(q) > 0 else q[::-1])]); q = q if area(q) > 0 else q[::-1]
    with p.both(): p.add(np.column_stack([q, np.full(len(q), z)]), F, [(0, 0, -1)] * len(q), q, "k:under")
def exhaust(p, y1, x=-0.52, r=0.024, z=0.255):
    tube(p, smooth([(-0.10, 0.2, z - 0.035), (-0.16, 0.9, z - 0.035), (-0.30, y1 - 0.62, z - 0.03), (x, y1 - 0.42, z), (x, y1 - 0.18, z)], 4), r, "k:iron", 10); 
    with p.fr((x - 0.02, y1 - 0.52, z - 0.02), (0, 0, 4)): box(p, (0.36, 0.26, 0.13), (0.06, 0, 0.0), "k:galv", 0.05, seg=3)
    lathe(p, [(r + 0.003, 0), (r + 0.009, 0.008), (r + 0.009, 0.16), (r + 0.006, 0.165), (r + 0.004, 0.16), (r + 0.004, 0.03)], (x, y1 - 0.17, z), "k:chrome", "y", 16)

# ------------------------------------------------------------------ the plain inside of a car in the street
ROUND = ([0.0, 0.025, 0.080, 0.20, 0.5, 0.80, 0.92, 0.975, 1.0], [(0.79, 0.50), (0.895, 0.74), (0.968, 0.91), (1.0, 1.0), (1.0, 0.97), (0.995, 1.0), (0.965, 0.93), (0.89, 0.77), (0.79, 0.52)])
def cushion_(p, w, d, h, at, rot, mat, bol=0.03, lod=1, n=None):
    """Seat cushion: rings across its length, higher at both sides. w x d x h, lying, front at -y."""
    m = n or (18 if lod == 0 else 10); t = [0.0, 0.06, 0.22, 0.5, 0.8, 0.95, 1.0]; k = [(0.80, 0.55), (0.96, 0.86), (1.0, 1.0), (1.0, 0.97), (0.99, 1.0), (0.95, 0.90), (0.80, 0.60)]; a = np.linspace(0, 2 * math.pi, m + 1)[:-1]; R = []
    if n: t, k = ROUND          # the family car, in which one sits: corners without a kink (suv_cabin_common.height goes with it)
    for s, (kw, kh) in zip(t, k): c, q = np.cos(a), np.sin(a); x = w / 2 * kw * np.sign(c) * np.abs(c) ** 0.55; z = np.where(q > 0, h * kh * np.abs(q) ** 0.45, -h * 0.35 * np.abs(q) ** 0.6) + np.where(q > 0, bol * np.clip(np.abs(x) / (w / 2) * 1.9 - 0.95, 0, 1) ** 1.3 * kh, 0); R.append(np.stack([x, np.full(m, -d / 2 + d * s), z], 1))
    with p.fr(at, rot): loft(p, np.array(R), mat, caps=(True, True), crease=70)
def seat_plain(p, x, y, z, mat, lod=1, w=0.50, back=0.62, tilt=22):
    """Front seat: cushion, back, head rest. z = floor under it."""
    cushion_(p, w, 0.50, 0.13, (x, y - 0.02, z + 0.24), (-6, 0, 0), mat, lod=lod); cushion_(p, w * 0.96, back, 0.12, (x, y + 0.31, z + 0.63), (90 - tilt, 0, 0), mat, lod=lod)
    with p.fr((x, y + 0.455, z + 1.03), (tilt * -0.6, 0, 0)): box(p, (0.25, 0.09, 0.17), (0, 0, 0), mat, 0.035, seg=2)
def cabin_plain(sh, p, seats, rear_y, floor=0.33, mat="k:grey_int", dash="k:dash", wheel_=True):
    """Tub, dash board, wheel and seats behind the glass. seats: y of the front seats; rear_y: y of the bench or None."""
    b, D = sh.b, sh.D; w = 0.76 * float(b.crease[1]) / 0.938; dy = float(D["wb"][0, 1]) + 1.035; y0, y1 = -0.95 + dy, (rear_y + 0.62 if rear_y else seats + 0.62); y1 = min(y1, float(b.tail_(0.9)) - 0.12); zb = lambda y: float(sh.sill(y)) - 0.02
    p.add([(-w, y0, floor), (w, y0, floor), (w, y1, floor), (-w, y1, floor)], np.array([[0, 1, 2, 3]]), [(0, 0, 1)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], "k:carpet")
    with p.both(): p.add([(w, y0, floor), (w, y1, floor), (w + 0.07, y1, zb(y1)), (w + 0.07, y0, zb(y0))], np.array([[0, 1, 2, 3]]), [(-1, 0, 0.1)] * 4, [(0, 0), (2, 0), (2, 0.7), (0, 0.7)], "k:trim_dark")
    z = float(D["wb"][0, 2]) - 0.075; prof = [(-0.96, z - 0.02), (-0.82, z + 0.005), (-0.62, z - 0.005), (-0.55, z - 0.05), (-0.57, z - 0.20), (-0.66, z - 0.36)]; X = np.array([-1.05, -0.65, 0, 0.65, 1.05]) * w; loft(p, np.array([[(x, yy + dy, zz) for yy, zz in prof] for x in X]), dash, closed=False, toward=(0, 0.6, 0.8))
    if wheel_:
        with p.fr((0.36, seats - 0.44, z - 0.10), (-64, 0, 0)): lathe(p, [(0.186 + 0.016 * math.cos(t), 0.016 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)], (0, 0, 0), "k:steer", "z", 20, crease=80); cyl(p, 0.075, 0.04, (0, 0, -0.03), "k:steer", "z", 12, bev=0.012); box(p, (0.36, 0.045, 0.014), (0, 0, 0), "k:steer", 0.005, seg=1)
    for x in (0.36, -0.36): seat_plain(p, x, seats, floor, mat, sh.lod)
    if rear_y:
        cushion_(p, 1.24, 0.46, 0.13, (0, rear_y - 0.02, floor + 0.26), (-6, 0, 0), mat, 0.0, sh.lod); cushion_(p, 1.22, 0.58, 0.12, (0, rear_y + 0.28, floor + 0.60), (68, 0, 0), mat, 0.0, sh.lod)
        for x in (0.36, -0.36):
            with p.fr((x, rear_y + 0.42, floor + 0.96 - (0.06 if b.back else 0)), (-14, 0, 0)): box(p, (0.24, 0.08, 0.13), (0, 0, 0), mat, 0.03, seg=1)
        z = zb(1.2) - 0.012; ya, ye = rear_y + 0.32, (b.back[0] - 0.03 if b.back else float(b.tail_(z)) - 0.09)          # shelf under the rear window, or the cover over the luggage
        if ye > ya + 0.15: p.add([(-w, ya, z), (w, ya, z), (w - 0.05, ye, z), (0.05 - w, ye, z)], np.array([[0, 1, 2, 3]]), [(0, 0, 1)] * 4, [(0, 0), (1.5, 0), (1.5, 1), (0, 1)], "k:felt"); p.add([(-w, y1, floor), (w, y1, floor), (w, y1, z), (-w, y1, z)], np.array([[0, 1, 2, 3]]), [(0, -1, 0)] * 4, [(0, 0), (1.5, 0), (1.5, 0.6), (0, 0.6)], "k:felt")
