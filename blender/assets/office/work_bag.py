"""Mark's bag for the bridge: canvas tool bag, 47 x 25 x 30 cm, open, the high-visibility vest stuffed in with one side hanging over the front edge, county badge sticker on the pocket. Stands on z = 0, front -Y. One prop.
Boots stand beside it (small/shoes, kind boots), see the layout."""
import numpy as np
import hl
from office_common import Kit, math, noise, prop, sheet_mesh, softbox
META = {"id": "work_bag", "size": [0.480, 0.300, 0.345], "room": "f2_office"}

def ring(w, d, r, z, n=44):
    """Rounded rectangle, first point = last point, starts in the middle of the back so that the seam of the cloth is there."""
    P = np.array(hl.rounded_rect(w, d, r, 8)); a = np.concatenate([P, P[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); t = np.linspace(0, s[-1], n + 1); q = np.stack([np.interp(t, s, a[:, 0]), np.interp(t, s, a[:, 1])], 1); i = int(np.argmin(np.abs(q[:-1, 0]) + (q[:-1, 1] < 0) * 9)); q = np.concatenate([q[i:-1], q[:i + 1]]); return np.column_stack([q, np.full(n + 1, z)])

def build(ctx, seed=0):
    root = ctx.root("work_bag"); k = Kit(ctx, seed); rows = []
    prof = [(0.430, 0.215, 0.0030, 0), (0.452, 0.236, 0.0060, 0), (0.464, 0.246, 0.040, 0), (0.470, 0.254, 0.095, 0), (0.468, 0.252, 0.150, 0), (0.458, 0.240, 0.205, 0.3), (0.448, 0.226, 0.250, 0.7), (0.440, 0.214, 0.284, 1), (0.436, 0.210, 0.289, 1), (0.432, 0.206, 0.284, 1), (0.440, 0.218, 0.230, 0.6), (0.448, 0.230, 0.150, 0)]
    for w, d, z, s in prof:
        q = ring(w, d, 0.050, z); x, y = q[:, 0].copy(), q[:, 1].copy(); m = np.exp(-(x / 0.13) ** 2); q[:, 1] *= 1 - 0.16 * s * m * (y > 0) + 0.10 * s * m * (y < 0); q[:, 2] -= s * (0.022 * m * (y > 0) + 0.014 * m * (y < 0) + 0.008 * np.sin(x * 17)); t = min(1, z / 0.05)
        nz = noise(np.stack([x, y, 0 * x + min(z, 0.29)], 1), (9, 9, 14), seed + 3); f = 1 + 0.030 * t * nz; q[:, 0] *= f; q[:, 1] *= f; rows.append(q)
    o = sheet_mesh("bag", np.array(rows), 1.0, None); k.add(o, "shm_twill_olive"); k.ext(hl.rounded_rect(0.446, 0.230, 0.048, 6), 0.0040, (0, 0, 0.0004), "p_soft", "xy", 0.0010, 1)
    k.sweep([tuple(p) for p in ring(0.4745, 0.2585, 0.052, 0.0420, 40)[:-1]], hl.rounded_rect(0.0024, 0.0700, 0.0010, 1), "leather_tan", (0, 0, 1), True)                       # leather strip around the foot
    k.add(softbox("pocket", (0.250, 0.034, 0.150), 0.014, 0.03, 2, lambda P: P + np.stack([0 * P[:, 0], -0.012 * (1 - (P[:, 0] / 0.125) ** 2) * (P[:, 1] < 0) * np.cos(P[:, 2] * 8), 0 * P[:, 0]], 1), at=(0.030, -0.136, 0.120), seed=seed), "shm_twill_olive"); k.box((-0.100, -0.1700, 0.160), (0.160, -0.1290, 0.200), "leather_tan", 0.006, 2, rot=(6, 0, 0)); k.cyl(0.0065, 0.0040, (0.030, -0.1690, 0.172), "brass", "y", 0.0012, 16)
    # handles: web, one stands, one fell to the back
    w = hl.rounded_rect(0.0280, 0.0032, 0.0010, 1)
    k.sweep(hl.catmull([(-0.110, -0.1270, 0.120), (-0.108, -0.1240, 0.255), (-0.096, -0.1160, 0.320), (-0.050, -0.150, 0.352), (0.012, -0.1720, 0.338), (0.066, -0.1560, 0.346), (0.100, -0.1200, 0.312), (0.112, -0.1240, 0.250), (0.112, -0.1270, 0.120)], 4), w, "p_dark", (0, -1, 0.15))
    k.sweep(hl.catmull([(-0.110, 0.1270, 0.120), (-0.110, 0.1200, 0.262), (-0.104, 0.1360, 0.290), (-0.070, 0.1500, 0.215), (0.004, 0.1520, 0.168), (0.074, 0.1500, 0.214), (0.108, 0.1360, 0.290), (0.112, 0.1200, 0.262), (0.112, 0.1270, 0.120)], 4), w, "p_dark", (0, 1, 0.15)); k.done("bag", root)
    # vest: stuffed in, one front panel hangs out over the edge
    path = np.array([(0.086, 0.215), (0.078, 0.262), (0.045, 0.306), (0.000, 0.322), (-0.045, 0.312), (-0.090, 0.304), (-0.121, 0.302), (-0.137, 0.286), (-0.141, 0.255), (-0.139, 0.205), (-0.143, 0.150)]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    def surf(U, S):
        """U -1..1 across, S metres along the way over the edge."""
        y = np.interp(S, s, path[:, 0]); z = np.interp(S, s, path[:, 1]); q = np.clip((S - 0.16) / 0.10, 0, 1); half = 0.185 - 0.075 * q; x = U * half - 0.055 * q; n1 = noise(np.stack([x.ravel(), S.ravel(), 0 * S.ravel()], 1), (17, 13, 1), seed + 8).reshape(x.shape); n2 = noise(np.stack([x.ravel(), S.ravel(), 0 * S.ravel() + 5], 1), (40, 19, 1), seed + 2).reshape(x.shape)
        up = (0.024 * n1 + 0.008 * n2) * (1 - q * 0.75); return np.stack([x, y - np.maximum(up, -0.002) * q * 0.7 - 0.010 * q * (np.abs(U) > 0.8), z + up * (1 - q) - 0.040 * np.abs(U) ** 3 * (1 - q)], -1)
    U, S = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, s[-1], 26)); k.add(sheet_mesh("vest", surf(U, S)[:, ::-1], 1.0, None), "hivis")
    for a, b in ((-0.62, -0.34), (0.36, 0.64)):                 # reflecting stripes sewn on: same surface, 1.5 mm outside
        U, S = np.meshgrid(np.linspace(a, b, 4), np.linspace(0.02, s[-1] - 0.002, 26)); P = surf(U, S); du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); n *= np.where(n[..., 2:3] * 1.0 - n[..., 1:2] > 0, 1, -1); k.add(sheet_mesh("stripe", (P + n * 0.0016)[:, ::-1], 1.0, None), "reflect")
    v = k.done("vest", root); hl.solidify(v, 0.0010, 0); hl.smooth(v, 80)
    ctx.col(root, (0.440, 0.225, 0.284), (0, 0, 0.142)); ctx.col(root, (0.250, 0.040, 0.150), (0.030, -0.134, 0.120)); ctx.col(root, (0.300, 0.140, 0.026), (0, -0.010, 0.296)); return prop(ctx, root, 3.4, "fabric", "work bag", com=[0, 0, 0.10])
