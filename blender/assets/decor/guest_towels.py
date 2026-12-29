"""Guest towels, folded and tied with a ribbon, a small wrapped soap on top, untouched since Christmas: bath towel, hand towel and a washcloth that does not match. One prop (the soap and the washcloth are their own, they lie on it). Origin: base, middle; the round folds look to -Y."""
from decor_common import *
META = {"id": "guest_towels", "size": [0.33, 0.24, 0.10], "room": "f2_guest"}

def _towel(name, w, d, p, t, mat, seed, sag=0.004):
    """A towel folded twice: four layers of pitch p, cloth t thick. At the front layer 3 goes round to 0 and 2 to 1, at the back 0 and 1 hang together, 2 and 3 are the free hems. Lies on z = 0, height 4 p."""
    b = d / 2; z = [p * (i + 0.5) for i in range(4)]; L = []; arc = lambda y, zc, r, a0, a1, n: [(y + r * math.cos(RAD(a)), zc + r * math.sin(RAD(a))) for a in np.linspace(a0, a1, n)]; line = lambda y0, y1, zz, n: [(y, zz) for y in np.linspace(y0, y1, n)]; R = 1.5 * p; f = -b + R
    L += line(b - 0.006, f, z[3], 9)[:-1] + arc(f, 2 * p, R, 90, 270, 9) + line(f, b - 0.5 * p, z[0], 9)[1:-1] + arc(b - 0.5 * p, p, 0.5 * p, -90, 90, 5) + line(b - 0.5 * p, f + 0.004, z[1], 9)[1:-1] + arc(f + 0.004, 2 * p, 0.5 * p, 270, 90, 5) + line(f + 0.004, b - 0.002, z[2], 9)[1:]; L = np.array(L); X = np.linspace(-w / 2, w / 2, 9); G = np.zeros((len(X), len(L), 3))
    for i, x in enumerate(X): G[i, :, 0] = x; G[i, :, 1] = L[:, 0]; G[i, :, 2] = L[:, 1]
    q = G.reshape(-1, 3); n = noise(q * [1, 1, 0.3] + seed, 11, seed).reshape(G.shape[:2]); top = np.clip(G[..., 2] / (4 * p), 0, 1); G[..., 1] += 0.0022 * noise(q * [1, 0.2, 0.2] + seed, 9, seed + 1).reshape(G.shape[:2]); e = np.clip(np.abs(G[..., 0]) / (w / 2), 0, 1) ** 6; G[..., 2] += top * (0.0012 * n - sag * e * 0.6) ; G[..., 0] += 0.0016 * noise(q * [0.2, 1, 6] + seed, 14, seed + 2).reshape(G.shape[:2]) * e
    return sheet(name, G, mat, t=t, angle=70)

def build(ctx, seed=0):
    k = K(ctx, seed); root = ctx.root("guest_towels"); sand, cream = k.m("decor_terry_sand"), k.m("cotton_white"); P = []; H = 0.0
    for i, (w, d, p, t, m, dy, r) in enumerate(((0.322, 0.232, 0.0118, 0.0108, sand, 0.0, 0.0), (0.262, 0.190, 0.0090, 0.0082, sand, -0.006, 1.4))): o = _towel("towel", w, d, p, t, m, seed + 5 * i + 1); spin(o, (0, 0, r), (0.004 * i, dy, H)); H += 4 * p - 0.0012; P.append(o)
    rx, w = 0.052, 0.020          # the ribbon follows the outline: front of the big one at y -0.1214, of the small one at -0.1051, its top at 0.0816
    Q = [(-0.1224, 0.0090, -1, 0), (-0.1224, 0.0330, -1, 0.1), (-0.1140, 0.0462, -0.6, 1), (-0.1072, 0.0530, -1, 0.5), (-0.1064, 0.0640, -1, 0), (-0.1034, 0.0745, -1, 0.5), (-0.0920, 0.0826, -0.3, 1), (-0.0500, 0.0832, 0, 1), (0.0200, 0.0834, 0, 1), (0.0840, 0.0826, 0.2, 1), (0.0948, 0.0735, 1, 0.5), (0.0958, 0.0580, 1, 0.1), (0.1040, 0.0486, 0.5, 1), (0.1160, 0.0430, 0.8, 0.8), (0.1224, 0.0300, 1, 0.1), (0.1224, 0.0090, 1, 0)]; path = [(rx, y, z) for y, z, _, _ in Q]; nr = [(0, a, b) for _, _, a, b in Q]
    P.append(k.chip(web("ribbon", path, nr, w, 0.0005, None, steps=2), "sage"))
    join_at(P, "towels", root); k.cols(root, ((0.31, 0.225, 0.046), (0, 0, 0.0232)), ((0.25, 0.18, H - 0.046), (0.004, -0.006, 0.046 + (H - 0.046) / 2)))
    c = _towel("washcloth", 0.118, 0.112, 0.0066, 0.0060, cream, seed + 21, 0.002); cz = H + 0.0026; e = k.child(root, c, "washcloth", 0.045, "fabric", (-0.052, -0.010, cz), (0, 0, -6), "washcloth", "hull")
    s = softbox("soap", (0.066, 0.042, 0.0190), 0.0045, 0.016, 2, None, None); lift(s, 0, 0, 0.0095); k.art(s, "soap", "z", faces=lambda n, c: np.ones(len(n), bool)); k.child(root, s, "guest_soap", 0.075, "plastic", (-0.050, -0.012, cz + 4 * 0.0066 + 0.0010), (0, 0, 11), "small soap", "hull")
    return k.prop(root, 0.86, "fabric", "guest towels", "compound")
