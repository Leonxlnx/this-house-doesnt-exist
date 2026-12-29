"""Glasses. kind = reading (n = 0 tortoise, rounded; 1 thin dark metal), sun (n = 0 black, 1 tortoise). state = open (temples out, front towards -Y) or folded (lies on its temples, lenses up)."""
import math
import numpy as np
import hl
from desk_common import join, move, np_mesh, paint, prop, rest, use
META = {"id": "glasses", "size": [0.142, 0.146, 0.046], "room": "f1_living"}
# half outline of a lens around its middle, metres: x outwards
def lens_line(kind, n, k=30):
    a, b, e, up = [(0.0245, 0.0205, 2.5, 0.0010), (0.0262, 0.0190, 3.2, 0.0), (0.0268, 0.0212, 3.0, 0.0022), (0.0262, 0.0230, 2.4, 0.0012)][(0 if kind == "reading" else 2) + n % 2]; out = []
    for i in range(k): t = 2 * math.pi * i / k; c, s = math.cos(t), math.sin(t); x, z = a * math.copysign(abs(c) ** (2 / e), c), b * math.copysign(abs(s) ** (2 / e), s); out.append((x, z + up * (x / a) * (1 if z > 0 else 0.3) + (0.0012 if x < 0 and z < 0 else 0) * 1.0))
    return out

def build(ctx, seed=0, kind="reading", n=0, state="open"):
    root = ctx.root("glasses"); n %= 2; metal = kind == "reading" and n == 1; sw = "tortoise" if (kind, n) in (("reading", 0), ("sun", 1)) else ("m_steel_dark" if metal else "p_blackgloss"); cx = 0.0330 if kind == "reading" else 0.0345; curve = lambda x: 1.35 * x * x; F, G = [], []
    line = lens_line(kind, n); rim = hl.circle(0.0009, 6) if metal else hl.rounded_rect(0.0034, 0.0036, 0.0010, 2)
    for s in (-1, 1):
        p = [(s * (cx + x), curve(cx + x), z) for x, z in (line if s > 0 else line[::-1])]; o = hl.sweep("rim", p, rim, closed=True, up=(0, 1, 0)); F.append(paint(ctx, o, sw))
        V = [(s * cx, curve(cx) - 0.0009, 0.0003)] + [(s * (cx + x * 0.55), curve(cx + x * 0.55) - 0.0005, z * 0.55) for x, z in line] + [(s * (cx + x), curve(cx + x), z) for x, z in line]; k = len(line); T = [[0, 1 + i, 1 + (i + 1) % k] for i in range(k)] + [[1 + i, 1 + k + i, 1 + k + (i + 1) % k, 1 + (i + 1) % k] for i in range(k)]; T = T if s < 0 else [f[::-1] for f in T]
        g = np_mesh("lens", V, T, np.zeros((sum(len(f) for f in T), 2)), None, None, 60); use(ctx, g, "glass_thin" if kind == "reading" else "dsk_lens_dark"); hl.uv_box(g); G.append(g)
        pad = hl.sphere("pad", 1, n=10); pad.data.transform(hl.Matrix.Translation((s * 0.0080, 0.0052, -0.0055)) @ hl.Matrix.Rotation(math.radians(s * 28), 4, "Z") @ hl.Matrix.Diagonal((0.0014, 0.0030, 0.0058, 1))); F.append(paint(ctx, pad, "p_offwhite" if metal else sw))
    xi = cx - max(x for x, _ in line); b = hl.sweep("bridge", hl.catmull([(-xi - 0.0010, curve(xi), 0.0050), (-xi * 0.45, 0.0002, 0.0086), (xi * 0.45, 0.0002, 0.0086), (xi + 0.0010, curve(xi), 0.0050)], 4), rim if metal else hl.rounded_rect(0.0034, 0.0046, 0.0012, 2), up=(0, 0, 1)); F.append(paint(ctx, b, sw))
    xo = cx + max(x for x, _ in line); hx = xo + 0.0030; hy = curve(xo) + 0.0020; hz = 0.0105; L = 0.140; W = (0.0022, 0.0030) if metal else (0.0030, 0.0056)
    def temple(s, fold=0):
        """One temple, from its hinge backwards along +y, the tip bends down over the ear."""
        q = hl.catmull([(0, 0.0015, 0), (s * 0.0012, 0.030, 0.0006), (s * 0.0008, 0.070, 0.0002), (s * -0.0010, 0.098, -0.0020), (s * -0.0024, 0.118, -0.0135), (s * -0.0040, 0.1330, -0.0290)], 5); m = len(q); w = [1.0 - 0.18 * (i / m) + (0.34 if metal and i > m * 0.62 else 0) for i in range(m)]; o = hl.sweep("temple", q, hl.rounded_rect(W[0], W[1], min(W) * 0.40, 2), up=(0, 0, 1), scale=w); return paint(ctx, o, sw)
    for s in (-1, 1): e = hl.box("end", (0.0062, 0.0046, 0.0060 if not metal else 0.0026), (s * (xo + 0.0012), curve(xo) - 0.0002, hz), None, None, 0.0012, 2); F.append(paint(ctx, e, sw)); h = hl.box("hinge", (0.0026, 0.0052, 0.0034), (s * (hx - 0.0012), hy + 0.0010, hz), None, None, 0.0004, 1); F.append(paint(ctx, h, "m_steel"))
    if state == "open":
        for s in (-1, 1): t = temple(s); move(t, (s * hx, hy, hz), (0, 0, s * -2)); F.append(t)
        P = F; al = math.atan2((hz - 0.0305) + 0.0212, 0.146); lift = al
    else:
        for i, s in enumerate((-1, 1)): t = temple(s); move(t, (s * (hx - 0.002), hy + 0.0030 + 0.0052 * i, hz - 0.0010 * i), (0, 0, s * [88, 86][i])); F.append(t)
        P = F
    o = join(P, "frame"); g = join(G, "lenses"); hl.update(); A = np.array([v.co[:] for v in o.data.vertices])
    if state == "open":                                                       # rests on the lower rims and both tips
        fr, bk = A[A[:, 1] < 0.03], A[A[:, 1] > 0.10]; a = 0.0
        for _ in range(6): c, s = math.cos(a), math.sin(a); z0 = (fr[:, 1] * s + fr[:, 2] * c); z1 = (bk[:, 1] * s + bk[:, 2] * c); i, j = z0.argmin(), z1.argmin(); a -= (z1[j] - z0[i]) / max(bk[j, 1] - fr[i, 1], 0.05)
        M = hl.Matrix.Translation((0, -0.066, 0)) @ hl.Matrix.Rotation(a, 4, "X")
    else: M = hl.Matrix.Rotation(math.radians(-90), 4, "X")                    # front looks up, the temples lie on the table
    for q in (o, g): q.data.transform(M); q.data.update()
    lo = -min(v.co.z for v in o.data.vertices)
    for q in (o, g): q.data.transform(hl.Matrix.Translation((0, 0, lo))); q.data.update(); q.parent = root
    M = hl.Matrix.Translation((0, 0, lo)) @ M; e = M.to_euler(); deg = tuple(math.degrees(v) for v in e)
    for s in (-1, 1):
        zl = [z for _, z in line]; ctx.col(root, (0.052, 0.0060, max(zl) - min(zl) + 0.0028), tuple(M @ hl.Vector((s * cx, curve(cx) + 0.0005, (max(zl) + min(zl)) / 2))), deg)
        if state == "open": ctx.col(root, (0.0045, 0.100, 0.0060), tuple(M @ hl.Vector((s * hx, hy + 0.052, hz))), deg); ctx.col(root, (0.0045, 0.040, 0.0060), tuple(M @ hl.Vector((s * (hx - 0.003), hy + 0.118, hz - 0.0150))), (deg[0] - 42, 0, 0))
    if state != "open": far = max(v[1] for v in A); ctx.col(root, (0.130, 0.0100, 0.0110), tuple(M @ hl.Vector((0, far - 0.0050, hz - 0.004))), deg)
    ctx.col(root, (0.020, 0.0050, 0.0060), tuple(M @ hl.Vector((0, 0.0005, 0.0080))), deg); return prop(ctx, root, 0.021 if metal else 0.027 if kind == "reading" else 0.034, "plastic", "sunglasses" if kind == "sun" else "reading glasses")
