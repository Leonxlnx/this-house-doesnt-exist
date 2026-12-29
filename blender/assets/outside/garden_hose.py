"""Garden hose: from the brass coupling at the tap down the wall, a careless flat coil, then over the grass along `path` to its end. Vinyl with a yellow line that turns slowly round it, ferrules crimped at both ends.
build(ctx, start, path, origin, seed): see build(). Coordinates are relative to the origin."""
import math
import numpy as np
import site_common as S
META = {"id": "garden_hose", "size": [1.0, 1.0, 0.1], "room": "ext_yard"}
R = 0.0105

def coil(c, r, turns, G, a0, a1):
    """Loops thrown down by hand: every ring another size and centre, lying on the ones below. Height is found by counting rings that cross."""
    n = int(turns * 30); t = np.linspace(0, 1, n); a = a0 + (a1 - a0 + S.TAU * turns) * t; k = np.floor((a - a0) / S.TAU); ph = G.uniform(0, 6.28, (12, 3)); w = (a - a0) / S.TAU
    rr = r * (1 + 0.10 * np.sin(a * 0.93 + 1) + 0.06 * np.sin(a * 0.41)) + 0.018 * np.sin(w * 2.2); cx, cy = c[0] + 0.05 * np.sin(w * 1.9 + ph[0, 0]), c[1] + 0.05 * np.cos(w * 1.5 + ph[0, 1]); return np.stack([cx + rr * np.cos(a), cy + rr * np.sin(a)], 1)

def settle(P2, z, gap=2 * R):
    """Lays the line down: where it crosses an older part of itself it climbs over it. z: ground under every point."""
    h = np.full(len(P2), R); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P2, axis=0), axis=1))])
    for i in range(1, len(P2)):
        d = np.linalg.norm(P2[:i] - P2[i], axis=1); m = (d < gap * 1.02) & (L[i] - L[:i] > 0.12)
        if m.any(): h[i] = max(R, float((h[:i][m] + np.sqrt(np.maximum(gap ** 2 - d[m] ** 2, 0))).max()))
    q = h.copy()                             # stiff vinyl rises before and falls after a crossing
    for i in range(len(h)): s = np.abs(L - L[i]); m = s < 0.16; q[i] = R + float(((h[m] - R) * (1 - S.smooth(s[m] / 0.16))).max())
    w = np.max(z[None] - 0.85 * np.maximum(np.abs(L[None] - L[:, None]) - 0.03, 0), axis=1); k = np.exp(-((L[None] - L[:, None]) / 0.07) ** 2); return np.maximum((k * w[None]).sum(1) / k.sum(1), z) + q        # it bridges the edge of the patio

def ferrule(M, p, d, brass="site_brass"):
    """Crimped sleeve and the knurled swivel nut, looking along d."""
    d = S.unit(np.asarray(d, float)); u = S.unit(np.cross(d, S.UP if abs(d[2]) < 0.9 else (1, 0, 0))); T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = u, np.cross(d, u), d, p
    M.lathe([(0.0108, -0.034), (0.0126, -0.033), (0.0126, -0.026), (0.0118, -0.024), (0.0126, -0.021), (0.0118, -0.018), (0.0126, -0.015), (0.0126, -0.004), (0.0100, -0.002)], brass, 24, M=T, sharp=40); M.lathe([(0.0125, -0.004), (0.0160, -0.0035), (0.0165, -0.002), (0.0165, 0.014), (0.0158, 0.0155), (0.0128, 0.0155), (0.0128, 0.004), (0.0, 0.004)], brass, 48, M=T, sharp=40, wobble=lambda t: 1 + 0.018 * np.sign(np.cos(t * 12)))

def build(ctx, start=None, path=((0, 0), (0.6, 0.1), (1.2, -0.1), (1.8, 0.1)), origin=(5.42, 12.0, 0.0), seed=0, step=0.045, lift=0.0211):
    """start: fixed 3D points from the tap down to the ground. path: [[x, y], ...] over the ground, or ["coil", x, y, r, turns, a0, a1]. origin: where the layout puts it, the heights under the hose are looked up there."""
    root = ctx.root("garden_hose"); M = S.Mesh(); G = S.rng("hose", seed); o = np.array(origin, float); P = []
    for p in path: P += coil((p[1], p[2]), p[3], p[4], G, p[5], p[6]).tolist() if p[0] == "coil" else [list(p)]
    P = S.even(S.catmull(np.array(P, float), 6), step); X, Y = P[:, 0] + o[0], P[:, 1] + o[1]; z = surface(X, Y) - o[2]; Q = np.column_stack([P, settle(P, z)]); b = np.concatenate([np.cumsum(np.linalg.norm(np.diff(P[::-1], axis=0), axis=1))[::-1], [0]]); Q[:, 2] += lift * (1 - S.smooth(b / 0.30))          # the last 30 cm rise to the inlet of the sprinkler
    if start is not None: A = np.array(start, float); Q = np.concatenate([S.even(S.catmull(np.concatenate([A, Q[:3]]), 8), 0.018)[:-1], Q[3:]])
    n = 12; k = len(Q); d = S.unit(np.gradient(Q, axis=0)); a = np.array([1.0, 0, 0]) if abs(d[0][2]) > 0.8 else S.UP; U = np.zeros_like(Q); U[0] = S.unit(a - d[0] * a.dot(d[0]))
    for i in range(1, k): U[i] = S.unit(U[i - 1] - d[i] * U[i - 1].dot(d[i]))
    W = np.cross(d, U); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); t = np.arange(n + 1) / n * S.TAU + (0.35 * np.sin(L * 0.9) + L * 0.25)[:, None]; V = Q[:, None] + R * (U[:, None] * np.cos(t)[..., None] + W[:, None] * np.sin(t)[..., None]); N = U[:, None] * np.cos(t)[..., None] + W[:, None] * np.sin(t)[..., None]; uv = np.stack(np.broadcast_arrays(np.arange(n + 1)[None] / n * S.TAU * R, L[:, None]), 2)
    M.loft(V[:, :n], "site_hose", uv=uv[:, :n], N=N[:, :n]); M.loft(V[:, n - 1:], "site_hose_line", uv=uv[:, n - 1:], N=N[:, n - 1:]); ferrule(M, Q[0], -d[0]); ferrule(M, Q[-1], d[-1]); S.obj(ctx, M, "hose", root); return root

def surface(X, Y):
    """Height the hose lies on: patio, mulch of the beds beside it, or the lawn (it sinks into the grass a little)."""
    x0, x1, y0, y1 = S.PATIO; on = (X > x0) & (X < x1) & (Y > y0) & (Y < y1); bed = (X < x0) & (X > -0.4) & (Y < 13.6) & (Y > 11.9); return np.where(on, S.PATIO_Z, np.where(bed, S.ground(X, Y) + 0.052, S.ground(X, Y) + S.uneven(X, Y) + 0.004))
