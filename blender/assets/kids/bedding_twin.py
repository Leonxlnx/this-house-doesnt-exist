"""What lies on the twin bed, in the frame of kids/bed_twin (place it at the same spot with the same turn). kind:
duvet (pushed down to the foot this morning, one side hangs over the rail; fixed like the duvet of the other beds, one can sit on it), cave (fleece blanket from the headboard down to the mattress, a prop; two books hold it on top),
pillow (a prop, its own origin). duvet_z(x, y) = upper side of the duvet, cave_z(x, y) = underside of the blanket, for things that lie on it or in it.
Both shapes are made by hand here. cloth=True simulates them once in Blender (cache _data/twin_<kind>.npz); when that file exists it is used from then on."""
import os
from kid_common import *
import bed_common as bc
import bed_twin as B
META = {"id": "bedding_twin", "size": [1.05, 1.4, 0.5], "room": "f2_kid"}
TOP = B.TOP; X0, XE, R = -0.462, 0.460, 0.066; DROP = 0.225; LEN = (XE - X0) + R * math.pi / 2 + DROP; V0, V1 = B.MY - B.ML / 2 - 0.004, -0.235          # duvet: from the footboard to here
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")

# ---------------------------------------------------------------- duvet: a path across the bed (over the mattress, round its edge, down in front of the rail) and a thickness on it
def _across(u):
    """u (metres along the cloth from the wall side) -> x, z above TOP, normal."""
    u = np.asarray(u, float); a = np.clip((u - (XE - X0)) / R, 0, math.pi / 2); x = np.where(u < XE - X0, X0 + u, XE + R * np.sin(a)); z = np.where(u < XE - X0, 0, R * np.cos(a) - R); z = z - np.maximum(0, u - (XE - X0) - R * math.pi / 2); return x, z + 0.004, np.sin(a), np.cos(a)

RIDGES = ((-0.915, 0.060, 0.052, 1.0, 0.4), (-0.800, 0.085, 0.060, 0.8, 2.1), (-0.665, 0.070, 0.046, 1.3, 3.3), (-0.545, 0.092, 0.058, 0.9, 5.0), (-0.420, 0.062, 0.044, 1.2, 0.9), (-0.305, 0.055, 0.048, 1.0, 4.2))          # y, height, width, waviness, phase: it was kicked together from the head end
def _puff(U, V):
    """Thickness of the duvet at cloth place U, V (arrays, metres)."""
    p = np.stack([U.ravel(), V.ravel(), 0 * U.ravel()], 1); n1, n2, n3 = (noise(p * f, 1.0, s).reshape(U.shape) for f, s in ((3.1, 5), (7.5, 6), (19.0, 7))); h = 0.036 + 0.010 * n1 + 0.0045 * n2; hang = np.clip((U - (XE - X0) - 0.02) / 0.14, 0, 1)
    for y, a, w, wa, ph in RIDGES:
        c = y + 0.040 * wa * np.sin(U * 4.3 + ph) + 0.020 * np.sin(U * 9.7 + ph * 2) + 0.016 * n2; am = a * (0.62 + 0.38 * np.sin(U * 3.4 + ph * 1.7)) * (1 - 0.66 * hang); t = (V - c) / (w * (1 + 0.25 * n1)); h += am * np.exp(-np.abs(t) ** 1.75)
    d = np.minimum(np.minimum(U, LEN - U), np.minimum(V - V0, V1 - V)); q = np.clip(d / 0.050, 0, 1); return np.maximum(0.0, (h + 0.0020 * n3) * np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)) + 0.0015 * n3 * q)

def duvet_z(x, y):
    """Height above the floor of the bed frame of the upper side at x, y (only over the mattress)."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); t = _puff(x - X0, y); t = np.where((y < V0) | (y > V1) | (x < X0), 0, t); return float((TOP + 0.004 + t).max())

STEPS = ((V0, -0.72), (-0.72, -0.48), (-0.48, V1 + 0.01))                      # the colliders of the duvet: three steps along the bed
def step_h(a, b): return float(np.percentile(_puff(*np.meshgrid(np.linspace(0.1, 0.85, 12), np.linspace(a + 0.03, b - 0.03, 8))), 55))
def step_z(y0, y1=None):
    """Height of the collider under a thing that reaches from y0 to y1: what lies there rests on this, whatever the folds do."""
    y1 = y0 if y1 is None else y1; return TOP + 0.004 + max([step_h(a, b) for a, b in STEPS if b > y0 and a < y1] or [0.0])
def calm(y0, y1, r, x0=-0.33, x1=0.30):
    """The place (x, y, z) between y0 and y1 where the folds come closest to the collider over a circle r: there a thing neither floats nor sinks."""
    best = None
    for y in np.arange(y0 + r, y1 - r + 1e-6, 0.02):
        for x in np.arange(x0, x1, 0.02):
            z = step_z(y - r, y + r); q = np.array([duvet_z(x + r * a, y + r * b) for a, b in ((0, 0), (.9, 0), (-.9, 0), (0, .9), (0, -.9), (.6, .6), (-.6, .6), (.6, -.6), (-.6, -.6))]) - z; e = max(0, q.max() - 0.012) * 1.5 + max(0, -np.percentile(q, 70)) + 0.2 * np.std(q)
            if best is None or e < best[0]: best = (e, float(x), float(y), z)
    return best[1:]

def duvet(ctx, k, root, cloth=False, **_):
    nu, nv = 76, 62; u, v = np.meshgrid(np.linspace(0, LEN, nu + 1), np.linspace(V0, V1, nv + 1)); x, z, nx, nz = _across(u); t = _puff(u, v); wob = 0.012 * noise(np.stack([u.ravel() * 6, 0 * u.ravel(), 0 * u.ravel()], 1), 1, 9).reshape(u.shape) * np.clip((v - V1 + 0.1) / 0.1, 0, 1)
    P = np.stack([x + nx * t, v + wob, TOP + z + nz * t], 2); sim = os.path.join(DATA, "twin_duvet.npz")
    if cloth or os.path.exists(sim): P = _simulate("twin_duvet", P, 5, thick=0.030)
    parts = [sheet("top", P, ctx.mat("kid_duvet"), angle=150)]; mu, mv = 20, 6; u, v = np.meshgrid(np.linspace(0.004, LEN - 0.004, mu + 1), np.linspace(V0 + 0.004, V1 - 0.004, mv + 1)); x, z, _, _ = _across(u); parts.append(sheet("under", np.stack([x, v, TOP + z], 2)[:, ::-1], ctx.mat("bed_percale_white"), angle=150))
    o = join_at(parts, "duvet_twin", root); hl.update(); thin(o, 0.62); ctx.hs(root, {"soft": "bed", "name": "bed"}); ctx.hs(o, {"soft": "bed", "behavior": "seat", "name": "bed"})
    # three steps along the bed and a flap on the side
    for a, b in STEPS: h = step_h(a, b); ctx.col(root, (XE - X0 + 0.02, b - a, h), (0, (a + b) / 2, TOP + 0.004 + h / 2))
    ctx.col(root, (0.030, V1 - V0 - 0.04, DROP), (XE + R + 0.017, (V0 + V1) / 2, TOP - R - DROP / 2 + 0.02)); return root

# ---------------------------------------------------------------- cave: from the top of the headboard almost straight down to the mattress, its end slipped under the duvet
CX0, CX1, YC = -0.500, 0.525, -0.150; YF = B.HEAD_Y - 0.004; ZT = B.HEAD_Z + 0.0030; SPAN = YF - YC; HI = ZT - TOP - 0.004
def _slope(x, t):
    """t = 0 at the edge of the headboard .. 1 on the mattress: height above TOP of the middle of the cloth."""
    e = np.clip((np.abs(np.asarray(x, float) - 0.012) - 0.30) / 0.21, 0, 1) ** 2; z = HI * (1 - t) - (0.046 + 0.022 * e) * 4 * t * (1 - t); return 0.004 + 0.013 * np.logaddexp(0, z / 0.013) - 0.013 * math.log(2) * np.clip((t - 0.9) / 0.1, 0, 1)

def cave_z(x, y):
    """Clear height above the floor inside the cave at x, y (y from YC to the headboard)."""
    return TOP + float(_slope(x, (YF - y) / SPAN)) - 0.016

def cave(ctx, k, root, cloth=False, **_):
    nx, a, b, c = 54, 7, 52, 9; x = np.linspace(CX0, CX1, nx + 1); rows = []; ro = 0.012
    for i in range(a): y = B.Y1 - 0.040 - (B.Y1 - 0.040 - YF - ro) * i / a; rows.append((np.full(nx + 1, y), np.full(nx + 1, ZT), 0.0))
    for i in range(b + 1):
        t = i / b; y = YF - SPAN * t; z = TOP + _slope(x, t); z = np.minimum(z, ZT); rows.append((np.full(nx + 1, y), z, math.sin(math.pi * min(1, t * 1.1)) ** 0.7 if t < 0.91 else 0.05))
    for i in range(1, c + 1): y = YC - 0.150 * i / c; rows.append((np.full(nx + 1, y), np.full(nx + 1, TOP + 0.004), 0.0))
    G = np.stack([np.stack([x, y, z], 1) for y, z, _ in rows]); w = np.array([q for *_, q in rows])[:, None]; s = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(G[:, nx // 2], axis=0), axis=1)]))[:, None] * np.ones((1, nx + 1)); X = np.repeat(x[None], len(rows), 0)
    # folds run down from the two books (x = -0.29 and 0.26) and fan out
    fan = 0
    for bx, ph in ((-0.29, 0.3), (0.26, 1.9)): r = np.maximum(s - 0.10, 0.02); th = np.arctan2(X - bx, r); fan = fan + np.sin(th * 17 + ph) * np.exp(-(th / 0.55) ** 2) * np.clip(r / 0.35, 0, 1) * np.exp(-r / 1.4)
    q = np.stack([X.ravel(), s.ravel(), 0 * s.ravel()], 1); f = 0.0105 * fan + 0.010 * noise(q, (9, 1.7, 1), 4).reshape(X.shape) + 0.0032 * noise(q, (23, 7, 1), 5).reshape(X.shape); e = np.clip((np.abs(X - 0.012) - 0.40) / 0.11, 0, 1); f += 0.016 * e * np.sin(s * 9.0 + X * 3)
    gy, gz = np.gradient(G[..., 1], axis=0), np.gradient(G[..., 2], axis=0); L = np.maximum(np.hypot(gy, gz), 1e-9); G[..., 1] += -gz / L * f * w * -1; G[..., 2] += -gy / L * f * w; G[..., 0] += 0.010 * w * np.sin(s * 5 + 1) * np.sign(X) * e; flat = w[:, 0] == 0.0; G[flat, :, 2] += np.abs(0.0035 * noise(q, (7, 9, 1), 8).reshape(X.shape))[flat]; G[..., 2] = np.maximum(G[..., 2], TOP + 0.003)
    sim = os.path.join(DATA, "twin_cave.npz")
    if cloth or os.path.exists(sim): G = _simulate("twin_cave", G, 3, thick=0.004)
    o = sheet("blanket", G[:, ::-1], ctx.mat("kid_fleece"), t=0.0042, angle=150); join_at([o], "blanket_cave", root); hl.update(); thin(o, 0.7); ctx.hs(root, {"prop": True, "mass": 0.62, "mat": "fabric", "collider": "compound", "friction": 1.1, "name": "blanket"})
    for i in range(3):                                       # the slope in three thin boards, the top, the end
        t0, t1 = 0.012 + i * 0.32, 0.012 + (i + 1) * 0.32; y0, y1 = YF - SPAN * t0, YF - SPAN * t1; z0, z1 = (TOP + float(_slope(0, t)) for t in (t0, t1)); ctx.col(root, (CX1 - CX0 - 0.05, math.hypot(y0 - y1, z0 - z1), 0.008), (0.012, (y0 + y1) / 2, (z0 + z1) / 2), (math.degrees(math.atan2(z0 - z1, y0 - y1)), 0, 0))
    ctx.col(root, (CX1 - CX0, 0.130, 0.005), (0.012, YF + 0.086, ZT - 0.0008)); ctx.col(root, (CX1 - CX0, 0.130, 0.006), (0.012, YC - 0.080, TOP + 0.0036)); return root

def _simulate(name, P, version, thick):
    """Blender only: the hand made shape falls on bed and headboard for 40 frames. The upper edge of the cave is pinned where the books lie."""
    m, n = P.shape[0] - 1, P.shape[1] - 1
    def make():
        C = [bc.solid_box("c_bed", (-B.W / 2, B.FOOT_Y, 0.2), (B.W / 2, B.HEAD_Y, TOP)), bc.solid_box("c_head", (-B.W / 2, B.HEAD_Y, 0.1), (B.W / 2, B.Y1, B.HEAD_Z))]; o = bc.raw("cloth", P.reshape(-1, 3) + [0, 0, 0.004], bc.grid_faces(m, n)); pin = None
        if "cave" in name: X, Y = P[..., 0], P[..., 1]; pin = ((Y > B.HEAD_Y + 0.02) & ((np.abs(X + 0.29) < 0.11) | (np.abs(X - 0.26) < 0.11)) | (Y < YC - 0.10)).ravel().astype(float)
        Q = bc.simulate(o, C, 40, 6, 0.45, 12, bending=2.5 if "duvet" in name else 1.0, gap=0.004, self_gap=0.006, pins=pin, pressure=1.2 if "duvet" in name else 0)
        for c in C + [o]: hl.delete(c)
        return {"co": Q}
    f = os.path.join(DATA, name + ".npz"); os.makedirs(DATA, exist_ok=True)
    if os.path.exists(f):
        with np.load(f) as d:
            if int(d["version"]) == version and d["co"].size == P.size: return d["co"].astype(float).reshape(P.shape)
    r = make(); np.savez_compressed(f, version=version, co=r["co"].astype(np.float32)); return r["co"].reshape(P.shape)

# ---------------------------------------------------------------- pillow 0.48 x 0.66, lies flat, long side along x
PW, PD, PL = 0.66, 0.48, 0.135
def pillow(ctx, k, root, **_):
    from living_common import plump, welt
    V, F, UV, rim = plump(PW, PD, PL, 34, k.seed + 4, 0.56, 0.045, 0.02, 0.0, 0.9); V = np.array(V, float); lo = V[:, 2].min(); V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * 0.62, V[:, 2] * 1.0); u, v = V[:, 0] / (PW / 2), V[:, 1] / (PD / 2); V[:, 2] -= 0.030 * np.exp(-((u + 0.1) / 0.42) ** 2 - ((v + 0.05) / 0.5) ** 2) * (V[:, 2] > 0)          # the head was here
    o = hl.join([np_mesh("pillow", V, F, UV, ctx.mat("kid_duvet")), welt("seam", V[rim], 0.0020, None, ctx.mat("bed_percale_white"))], "pillow_body"); z = GAP - coords(o)[:, 2].min(); o.data.transform(Matrix.Translation((0, 0, z))); o.data.update(); o.parent = root; thin(o, 0.5)
    H = float(coords(o)[:, 2].max()); ctx.hs(root, {"prop": True, "mass": 0.7, "mat": "fabric", "collider": "compound", "friction": 1.1, "name": "pillow"}); ctx.col(root, (PW * 0.62, PD * 0.62, H * 0.90), (0, 0, H * 0.45 + GAP)); ctx.col(root, (PW * 0.90, PD * 0.88, H * 0.40), (0, 0, H * 0.42)); return root

build = assembler({f.__name__: f for f in (duvet, cave, pillow)})
