"""Shapes of kitchen towels drawn by hand, plain numpy (no Blender), so python cook/tools_b/cookware_check.py cloth can measure them.
Every function returns (P, U): the middle of the cloth as a grid (rows along the length, columns across) and the place of each point on the flat towel in metres.
They are the shapes the simulation starts from (cook/tools_b/cookware_sim.py) and what is shown until its cache exists."""
import math
import numpy as np
RAD = math.radians
T = 0.0018                                                          # thickness of a cotton towel
BAR_R = 0.0138                                                      # oven handle (blender/assets/kitchen/range_common.py)

def _wave(x, seed, n=5):
    """Smooth uneven line, about -1..1, one bump per unit."""
    r = np.random.default_rng(seed); a, f, p = r.uniform(0.5, 1, n), r.uniform(0.35, 1.25, n), r.uniform(0, 6.28, n); return sum(a[i] * np.sin(2 * math.pi * f[i] * x + p[i]) for i in range(n)) / a.sum() * 1.5

def _field(x, y, seed, n=7):
    """Smooth uneven field, about -1..1, one bump per unit in every direction."""
    r = np.random.default_rng(seed); s = 0
    for i in range(n): a = r.uniform(0, math.pi); f = r.uniform(0.4, 1.2); s = s + np.sin(2 * math.pi * f * (x * math.cos(a) + y * math.sin(a)) + r.uniform(0, 6.28))
    return s / math.sqrt(n) * 0.9

def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def lines(L, step, hem=0.011): m = max(2, int(round((L - 2 * hem) / step))); return np.concatenate([[0], np.linspace(hem, L - hem, m + 1), [L]])

def folded(u, f, rho):
    """A towel laid double along its length, fold at u = f. Returns the place across (0 at the first edge) and the height of the layer over the lower one."""
    b = rho * math.pi / 2; x = np.where(u < f - b, u, 2 * (f - b) - u + 2 * b); a = np.clip((u - (f - b)) / rho, 0, math.pi); turn = (u >= f - b) & (u <= f + b); x = np.where(turn, f - b + rho * np.sin(a), np.where(u > f + b, (f - b) - (u - f - b), u)); return x, np.where(u < f - b, 2 * rho, np.where(turn, rho * (1 + np.cos(a)), 0.0))

def over_bar(W=0.470, L=0.690, front=0.385, deg=3.0, r=BAR_R, seed=0, waves=1.0):
    """Towel folded double, hung over a horizontal bar along X at the origin, front to -Y. It hangs askew by `deg`: a flat strip wound around the bar at an angle, so nothing is stretched."""
    f = W / 2 + 0.005; rho = 0.0016; b = rho * math.pi / 2; lo = T / 2 + 0.0008                 # lower edge of the second half ends 10 mm before the first one
    u = np.concatenate([[0], np.linspace(0.011, f - b - 0.0005, 13), f - b + 2 * b * np.array([0.25, 0.5, 0.75]), np.linspace(f + b + 0.0005, W - 0.011, 7), [W]]); R = r + lo; q = R * math.pi / 2
    arc = np.linspace(front - q, front + q, 9); v = np.concatenate([lines(L, 0.0165)]); v = np.sort(np.concatenate([v[(v < arc[0] - 0.004) | (v > arc[-1] + 0.004)], arc])); V, UU = np.meshgrid(v, u, indexing="ij"); x, h = folded(UU, f, rho); x = x - f / 2; s = front - V; a = RAD(deg)
    X, S = x * math.cos(a) + s * math.sin(a), s * math.cos(a) - x * math.sin(a); off = r + lo + h; ang = np.clip(S / R, -math.pi / 2, math.pi / 2); down = np.abs(S) - q; down = np.where(down > 0, down, 0.0); sg = np.sign(S)
    # loose hanging: soft folds that run down and open towards the hem, the lower corners turn outwards. At the bar the towel is flat
    g = ramp(0.0, 0.22, down); t = x / f; fold = np.sin(2 * math.pi * (1.35 * t + 0.13 + 0.10 * _wave(down / 0.25, seed + 3))) + 0.35 * np.sin(2 * math.pi * (2.9 * t + 0.4)); w = np.where(S > 0, 0.0062, 0.0036) * waves * g * fold + np.where(S > 0, 0.0070, 0.0030) * g ** 2; w = w + 0.0065 * ramp(0.25, 0.5, np.abs(t)) * ramp(0.06, 0.0, np.where(S > 0, V, L - V)) * (S > 0)
    X = X * (1 - 0.030 * g * waves); y = -(np.sin(ang) * off) - sg * w; z = np.cos(ang) * off - down; return np.stack([X, y, z], 2), np.stack([UU, V], 2)

def over_edge(W=0.300, L=0.300, top=0.230, deg=5.0, seed=0, waves=1.0):
    """Damp dish cloth, not folded, lies on a counter (z = 0, edge at y = 0, counter on the +Y side) and hangs down over its edge. Three soft folds run over the edge."""
    c = 0.0030; lo = 0.0010 + T / 2; R = c + lo; q = R * math.pi / 2; u = lines(W, 0.0125); drop = L - top; arc = np.linspace(drop - q / 2, drop + q / 2, 6); v = lines(L, 0.0125); v = np.sort(np.concatenate([v[(v < arc[0] - 0.003) | (v > arc[-1] + 0.003)], arc])); V, UU = np.meshgrid(v, u, indexing="ij"); x = UU - W / 2; s = drop - V; a = RAD(deg)
    X, S = x * math.cos(a) + s * math.sin(a), s * math.cos(a) - x * math.sin(a); down = np.maximum(S - q / 2, 0); back = np.maximum(-S - q / 2, 0); ang = np.clip((S + q / 2) / R, 0, math.pi / 2)       # 0 = still flat on the stone, 90 degrees = hangs
    k = 2 * math.pi * (x / 0.094 + 0.16 * _wave(s / 0.16, seed + 5)); hump = 0.5 + 0.5 * np.cos(k); amp = waves * (0.0046 + 0.0060 * ramp(0.0, 0.10, back) * (0.75 + 0.25 * _wave(x / 0.08 + 3, seed + 8)) + 0.0035 * ramp(0, 0.06, down)); h = amp * hump ** 1.5 * (0.35 + 0.65 * ramp(0.0, 0.035, np.minimum(UU, W - UU))) + 0.012 * waves * ramp(0.045, 0.0, W - UU) * ramp(0.055, 0.0, L - V)
    y = c - np.sin(ang) * (R + h) + back; z = -c + np.cos(ang) * (R + h) - down; X = X * (1 - 0.045 * waves); return np.stack([X, y, z], 2), np.stack([UU, V], 2)

def _env(Z, m):
    """Smooth lower envelope along both axes: rolling minimum, then a rolling mean over the same width."""
    for ax in (0, 1):
        for fn in (np.min, np.mean): p = np.pad(Z, [(m, m) if a == ax else (0, 0) for a in (0, 1)], mode="edge"); Z = fn(np.lib.stride_tricks.sliding_window_view(p, 2 * m + 1, axis=ax), axis=-1)
    return Z

def rumpled(W=0.440, L=0.620, step=0.0155, seed=0, tight=1.16):
    """A towel that somebody pushed together on the counter. Folds as a bent strip makes them: the slope swings between -a and +a along the cloth, so its length stays right (Euler's elastica), and uneven across.
    tight = how far it is pushed together."""
    n = 221; H = 0.43; g = np.linspace(-H, H, n); d = g[1] - g[0]; Q, Pp = np.meshgrid(g, g, indexing="ij"); N = lambda s, k: _field(Pp / k, Q / k, seed + s)
    ph1 = 2 * math.pi * (Pp / 0.135 + 0.42 * N(1, 0.34)); ph2 = 2 * math.pi * (Q / 0.215 + 0.36 * N(2, 0.40)); a1 = tight * (1.12 + 0.30 * N(3, 0.30)); a2 = tight * (0.78 + 0.25 * N(4, 0.30)); t1, t2 = a1 * np.sin(ph1), a2 * np.sin(ph2)
    run = lambda F, ax: (lambda c: c - np.take(c, [n // 2], axis=ax))(np.concatenate([np.zeros_like(np.take(F, [0], axis=ax)), np.cumsum((np.take(F, range(n - 1), axis=ax) + np.take(F, range(1, n), axis=ax)) / 2 * d, axis=ax)], axis=ax)); X, Z1 = run(np.cos(t1), 1), run(np.sin(t1), 1); Y, Z2 = run(np.cos(t2), 0), run(np.sin(t2), 0); Z = (Z1 - _env(Z1, 13)) + 0.45 * (Z2 - _env(Z2, 19)); Z = np.maximum(Z - _env(Z, 11), 0)
    X = X + 0.012 * N(6, 0.25); Y = Y + 0.012 * N(7, 0.25); u, v = lines(W, step), lines(L, step); V, UU = np.meshgrid(v, u, indexing="ij"); a = RAD(23); x, y = UU - W / 2, V - L / 2; p, q = (x * math.cos(a) + y * math.sin(a) + H) / d, (-x * math.sin(a) + y * math.cos(a) + H) / d; p, q = np.clip(p, 0, n - 1.001), np.clip(q, 0, n - 1.001); i, j = p.astype(int), q.astype(int); fp, fq = p - i, q - j
    get = lambda F: F[j, i] * (1 - fp) * (1 - fq) + F[j, i + 1] * fp * (1 - fq) + F[j + 1, i] * (1 - fp) * fq + F[j + 1, i + 1] * fp * fq; e = np.minimum.reduce([UU, W - UU, V, L - V]); P = np.stack([get(X), get(Y), 0.84 * get(Z) * (0.55 + 0.45 * ramp(0, 0.06, e))], 2); P[..., :2] -= (P[..., :2].reshape(-1, 2).min(0) + P[..., :2].reshape(-1, 2).max(0)) / 2; P[..., 2] += T / 2 + 0.0011 - P[..., 2].min(); return P, np.stack([UU, V], 2)

SHAPES = {"bar": over_bar, "edge": over_edge, "heap": rumpled}

# ------------------------------------------------------------------ measuring
def normals(P): n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)

def stretch(P, U):
    """Length of every cell edge against the flat towel: (5 %, middle, 95 %)."""
    r = np.concatenate([(np.linalg.norm(np.diff(P, axis=a), axis=2) / np.linalg.norm(np.diff(U, axis=a), axis=2)).ravel() for a in (0, 1)]); return np.percentile(r, (1, 5, 50, 95, 99))
