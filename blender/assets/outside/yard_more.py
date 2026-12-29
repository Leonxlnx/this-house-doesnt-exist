"""Second round of the garden (reader of the topic, 26 Dec): what else stands and lies about on the afternoon before a grill evening. No new material: everything is painted with yard_atlas, yard_cloth, yard_ink. kind:
serving     folding table of white plastic, 4 x 2 feet, top at 0.732, two U legs of grey tube, one foot has lost its cap
melon       state = half (cut face up, 4.6 kg), slice (quarter of a disc, flat), bitten, rind (eaten): fruit of 25 cm
napkins     n paper napkins, fanned out by the wind; napkin (one, crumpled)
foil        parcel of aluminium foil, potatoes for the embers; w = length
skewers     n bamboo sticks as they fell out of the bag, one thing
popsicle    the stick of one, stained at the end that was inside; n = 1 or 2
hat         Jess's straw hat, brim bent up on one side where it is always taken hold of
mitt        barbecue mitt on a hook: origin = the hook, back to +Y
chairbag    bag of a camp chair with the cord pulled out, lies along X
graham, mbag, choco   the box (open, flap up), the bag (two thirds full, twisted shut), the bar (torn = foil at one end) for the fire pit
stump       a round of the maple that came down, 30 cm high: the children use it as a table
torch       bamboo garden torch on its pole, 1.45 m, stuck into the lawn (turn it with rot). Behaviour candle: a click lights it
wicket, stake, mallet, croquet   croquet of the second-hand kind, colour = red blue yellow black green orange. wicket and stake are stuck in the soil, open = how far the legs of a wicket were pushed apart
leaf_rake, snow_shovel    lean at a wall like yard_garden (origin foot of the wall)
noodle      pool noodle 1.3 m, along X, bent
kidchair    small plastic chair, seat 27 cm high, front -Y
marks       spots on a table: marks = [[cell, w, h, x, y, degrees], ...], lift 0.2 mm
Origin: middle on the ground, front -Y, long things along X."""
from yard_kit import *
from yard_garden import leaning, shaft, dgrip, socket
META = {"id": "yard_more", "size": [1.22, 0.61, 0.74], "room": "ext_yard", "prop": True}
SERVE = 0.732                    # top of the serving table
COLOUR = {"red": "#red", "blue": "#blue", "yellow": "#yellow", "black": "#black", "green": "#green", "orange": "#orange"}
low = lambda M: min(float(p[0][:, 2].min()) for p in M.parts)

def slab(M, P, z0, z1, top, side, uv, T=None):
    """Flat piece with the outline P (counter-clockwise); side(i) = material of the edge i to i + 1, uv(P) = print of the faces."""
    P = np.asarray(P, float); n = len(P); t = S.ears(P); Vt = np.column_stack([P, np.full(n, z1)]); Vb = np.column_stack([P, np.full(n, z0)]); U = uv(P); M.add(Vt, t, U[t], top, M=T, sharp=30); M.add(Vb, t[:, ::-1], U[t[:, ::-1]], top, M=T, sharp=30); g = {}
    for i in range(n): g.setdefault(side(i), []).append(i)
    for m, ids in g.items():
        i = np.array(ids); j = (i + 1) % n; V = np.concatenate([Vb, Vt]); F = np.stack([i, j, j + n, i + n], 1)
        if m == top: W = np.concatenate([U, 0.5 + (U - 0.5) * 0.93])
        else: s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]); W = None; UV = np.stack([np.stack([s[i], 0 * s[i] + z0], 1), np.stack([s[i + 1], 0 * s[i] + z0], 1), np.stack([s[i + 1], 0 * s[i] + z1], 1), np.stack([s[i], 0 * s[i] + z1], 1)], 1)
        M.add(V, F, W[F] if W is not None else UV, m, M=T, sharp=40)

# ------------------------------------------------------------------ food
def melon(ctx, seed=0, state="slice"):
    root = ctx.root("yard_melon"); M = Y(); g = rng("melon", seed); R = 0.124; uv = lambda P: 0.5 + P / (2 * R) * 0.944; cut = "#melon!"
    if state == "half":
        D = 0.148; t = np.linspace(0, math.pi / 2, 12); pf = np.stack([R * np.sin(t), D * (1 - np.cos(t))], 1); pf[:, 1] = np.maximum(pf[:, 1], 0.0045); T = move(rx=4.0, ry=-3.0); M.lathe(pf, "#rind", 40, M=T, sharp=70, seed=seed, wobble=lambda q: 1 + 0.012 * np.cos(2 * q + 1)); a = np.arange(40) / 40 * TAU; P = np.stack([R * np.cos(a), R * np.sin(a)], 1) * (1 + 0.012 * np.cos(2 * a + 1))[:, None]; q = S.ears(P); M.add(np.column_stack([P, np.full(40, D)]), q, uv(P)[q], cut, M=T, sharp=30); z = low(M); M.done(ctx, "yard_melon", root, at=(0, 0, -z)); return prop(ctx, root, "half a watermelon", 4.6, "food_hard", (0, 0, 0.085), collider="hull", friction=0.6)
    a0, a1 = g.uniform(-48, -42), g.uniform(42, 50); th = np.radians(np.linspace(a0, a1, 15)); arc = np.stack([R * np.cos(th), R * np.sin(th)], 1); t = g.uniform(0.019, 0.026)
    if state == "slice": P = np.vstack([[[0.004, 0.001]], arc])
    else: b, w, k = (0.052, 0.020, 3.0) if state == "bitten" else (0.094, 0.011, 4.0); q = th[::-1]; r = b + w * np.abs(np.sin(k * q + g.uniform(0, 3))) + 0.004 * np.sin(2 * q); P = np.vstack([arc, np.stack([r * np.cos(q), r * np.sin(q)], 1)])
    o = 1 if state == "slice" else 0; slab(M, P, 0.0, t, cut, lambda i: "#rind" if o <= i < o + 14 else cut, uv, T=move((-0.075, 0, 0))); M.done(ctx, "yard_melon", root); return prop(ctx, root, {"slice": "slice of watermelon", "bitten": "slice of watermelon", "rind": "melon rind"}[state], {"slice": 0.27, "bitten": 0.17, "rind": 0.06}[state], "food_soft", (0, 0, t / 2), collider="hull", friction=0.7)

def foil(ctx, seed=0, w=0.15):
    root = ctx.root("yard_foil"); M = Y(); g = rng("foil", seed); ph = g.uniform(0, 6, 4)
    def bend(P): q = P.copy(); cr = 0.0032 * (np.abs(np.sin(55 * P[..., 0] + 30 * P[..., 1] + ph[0])) + np.abs(np.sin(41 * P[..., 1] - 62 * P[..., 0] + ph[1])) - 1.0); e = np.clip(P[..., 2] / 0.03, 0, 1); q[..., 2] = P[..., 2] + cr * e; q[..., 0] += cr * (1 - e) * 1.4; return q
    M.pad(w, 0.088, 0.052, "#alu", seed=seed + 70, n=16, dent=-0.12, edge=3.0, r=0.030, wrinkle=0.003, bend=bend); x = np.linspace(-w * 0.42, w * 0.42, 9); M.strap(np.stack([x, 0.004 * np.sin(40 * x + ph[2]), 0.0555 - 0.40 * x ** 2 * 3 + 0.0015 * np.sin(90 * x + ph[3])], 1), 0.016, 0.0014, "#alu", side=(0, 1, 0.3)); z = low(M); M.done(ctx, "yard_foil", root, at=(0, 0, -z)); return prop(ctx, root, "potato in foil", 0.29, "food_hard", (0, 0, 0.025), collider="hull", friction=0.5)

def skewers(ctx, seed=0, n=9):
    root = ctx.root("yard_skewers"); M = Y(); g = rng("skewers", seed)
    for i in range(n): a = g.normal(0, 0.09); x, y = g.normal(0, 0.012), (i - n / 2) * 0.0036 + g.normal(0, 0.002); z = 0.0017 + 0.0032 * (i % 3 == 1); c, s = math.cos(a), math.sin(a); M.tube([(x - 0.125 * c, y - 0.125 * s, z), (x + 0.115 * c, y + 0.115 * s, z), (x + 0.125 * c, y + 0.125 * s, z)], [0.0016, 0.0016, 0.0004], "#ashwood", 5, seed=i)
    M.done(ctx, "yard_skewers", root); S.col(ctx, root, (0.24, 0.036, 0.006), (0, 0, 0.0034)); return prop(ctx, root, "bamboo skewers", 0.012, "wood", (0, 0, 0.003))

def popsicle(ctx, seed=0, n=1):
    root = ctx.root("yard_popsicle"); M = Y(); w, L, t = 0.0098, 0.114, 0.0021; cap = [(L / 2 - w / 2 + w / 2 * math.cos(q), w / 2 * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 7)]
    for i in range(n):
        T = move((0.004 * i, 0.007 * i, t * i), rz=64 * i); P = np.array([*cap, *[(-x, -y) for x, y in cap]]); A = np.array([(0.012, -w / 2), *cap, (0.012, w / 2)]); B = np.array([(0.012, w / 2), *[(-x, -y) for x, y in cap], (0.012, -w / 2)]); M.prism(A, 0, t, "#pink" if (seed + i) % 2 == 0 else "#orange", M=T, bottom=True); M.prism(B, 0, t, "#ashwood", M=T, bottom=True, seed=seed + i)
    M.done(ctx, "yard_popsicle", root); return prop(ctx, root, "popsicle stick", 0.0014 * n, "wood", collider="hull")

def napkins(ctx, seed=0, n=24):
    root = ctx.root("yard_napkins"); M = Y(); g = rng("napkins", seed); w, h = 0.165, 0.0011 * n; k = 5
    for i in range(k): M.box((w, w, h / k - 0.0002), (g.uniform(-0.002, 0.002), g.uniform(-0.002, 0.002), h * (i + 0.5) / k), "#white", 0.0002, M=move(rz=g.uniform(-1.6, 1.6)))
    for i in range(3): e = g.uniform(0.004, 0.013) * (i + 1) / 2; s = 1 if g.random() < 0.5 else -1; M.card("#napkin!", w, w, move((0.003 * i, -0.002 * i, h + 0.0004 + 0.0004 * i), rz=(-4, 5, 11)[i]), 6, 6, fn=lambda X, Z: (X, Z, e * np.clip((X * s + Z) / w - 0.35, 0, 1) ** 2 * 4), back="#white")
    M.done(ctx, "yard_napkins", root); S.col(ctx, root, (w, w, h), (0, 0, h / 2)); return prop(ctx, root, "paper napkins", 0.0024 * n, "paper", (0, 0, h / 2), friction=0.6)

def napkin(ctx, seed=0):
    root = ctx.root("yard_napkin"); M = Y(); g = rng("napkin", seed); u, v = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 15), indexing="ij"); ph = g.uniform(0, 6, 8); wav = sum(np.abs(np.sin((2.2 + 0.9 * k) * (u * math.cos(ph[k]) + v * math.sin(ph[k])) + ph[-k])) ** 1.4 / (1 + 0.4 * k) for k in range(6)); r = np.sqrt(u ** 2 + v ** 2); tw = 1.1 * (1.4 - r); s = 0.043; X = s * (u * np.cos(tw) - v * np.sin(tw)) + 0.007 * np.sin(5 * v + ph[1]); Q = s * (v * np.cos(tw) + u * np.sin(tw)) + 0.007 * np.sin(4 * u + ph[2]); Z = 0.001 + 0.019 * np.clip(1.35 - r, 0, 1) ** 0.5 * wav
    M.skin(np.stack([X, Q, Z], 2), "#napkin!", (u + 1) / 2, (v + 1) / 2, back="#white", gap=0.0004); z = low(M); M.done(ctx, "yard_napkin", root, at=(0, 0, -z)); return prop(ctx, root, "paper napkin", 0.0025, "paper", collider="hull", friction=0.8)

def graham(ctx, seed=0):
    root = ctx.root("yard_graham"); M = Y(); w, d, h, t = 0.140, 0.054, 0.196, 0.0007; ring = lambda e, z: np.array([(-w / 2 + e, -d / 2 + e, z), (w / 2 - e, -d / 2 + e, z), (w / 2 - e, d / 2 - e, z), (-w / 2 + e, d / 2 - e, z)]); o = 0.0004
    M.loft(np.array([ring(0, 0), ring(0, h), ring(t, h), ring(t, 0.02)]), "#kraft", closed=True, sharp=30); M.add(ring(0, 0), np.array([[3, 2, 1, 0]]), ring(0, 0)[[3, 2, 1, 0]][None][..., :2], "#kraft"); [M.card("#graham!", w, h, move((0, -s * (d / 2 + o), h / 2), rx=90, rz=0 if s > 0 else 180)) for s in (1, -1)]
    for s in (-1, 1): M.box((0.0006, d - 0.001, h - 0.001), (s * (w / 2 + 0.0005), 0, h / 2), "#navy", 0.0); a = move((s * (w / 2 - 0.0005), 0, h), ry=s * 38); M.box((0.0006, d - 0.004, 0.030), (0, 0, 0.015), "#kraft", 0.0, M=a)
    M.box((w - 0.002, 0.0006, 0.052), (0, 0, 0.026), "#kraft", 0.0, M=move((0, d / 2 - 0.0005, h), rx=-34)); M.box((w - 0.002, 0.0006, 0.050), (0, 0, 0.025), "#kraft", 0.0, M=move((0, -d / 2 + 0.0005, h), rx=104))          # flaps: the back one stands, the front one hangs down
    M.box((w - 0.016, d - 0.010, h - 0.050), (0, 0, (h - 0.050) / 2 + 0.002), "#mallow", 0.004); M.done(ctx, "yard_graham", root); S.col(ctx, root, (w, d, h), (0, 0, h / 2)); return prop(ctx, root, "graham crackers", 0.31, "paper", (0, 0, 0.075), friction=0.6)

def mbag(ctx, seed=0):
    """Lies on its back, printed side up, the twisted end to +Y."""
    root = ctx.root("yard_mbag"); M = Y(); g = rng("mbag", seed); n, m = 19, 21; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij"); ph = g.uniform(0, 6, 4); f = np.clip(1 - np.abs(u) ** 3.5, 0, 1) ** 0.5 * np.clip(1 - np.abs(v) ** 4, 0, 1) ** 0.5 * np.interp(v, [-1, 0.25, 0.7, 1], [1, 1, 0.55, 0.25]); lump = 0.0045 * np.sin(11 * u + ph[0]) * np.sin(9.5 * v + ph[1]) + 0.0020 * np.sin(23 * u + 9 * v + ph[2]); pinch = np.interp(v, [-1, 0.45, 0.86, 1], [1, 1, 0.42, 0.55]); X = u * 0.093 * pinch * (1 - 0.05 * f); Q = v * 0.122
    top = np.stack([X, Q, 0.026 + (0.030 + lump) * f], 2); bot = np.stack([X, Q, np.maximum(0.026 - 0.040 * f, 0.0)], 2); uv = ((u + 1) / 2, np.clip((v + 1) / 2 * 1.06, 0, 1)); M.skin(top, "#mbag!", *uv, sharp=70); M.skin(bot[::-1], "#mbag!", uv[0], uv[1], sharp=70); M.strap(np.array([(-0.040, 0.105, 0.030), (-0.020, 0.105, 0.0375), (0.010, 0.106, 0.0385), (0.036, 0.107, 0.031), (0.055, 0.112, 0.024)]), 0.006, 0.0012, "#white", side=(0, 1, 0)); M.done(ctx, "yard_mbag", root)
    S.col(ctx, root, (0.165, 0.150, 0.050), (0, -0.030, 0.026)); S.col(ctx, root, (0.090, 0.075, 0.022), (0, 0.080, 0.026)); return prop(ctx, root, "bag of marshmallows", 0.19, "paper", (0, -0.02, 0.026), friction=0.8)

def choco(ctx, seed=0, torn=False):
    root = ctx.root("yard_choco"); M = Y(); L, w, h = 0.155, 0.070, 0.0085; c = 0.098 if torn else L; x0 = -L / 2; uv = lambda u, v: (u * c / L, v)
    M.box((c, w, h), (x0 + c / 2, 0, h / 2), "#bark", 0.0012); M.card("#choco!", c, w, move((x0 + c / 2, 0, h + 0.0003)), uv=uv)
    if torn: M.box((0.030, w - 0.002, h - 0.001), (x0 + c + 0.012, 0, h / 2), "#alu", 0.0010, seed=seed); M.card("#alu", 0.034, w + 0.006, move((x0 + c + 0.012, 0.002, h + 0.0008), rz=5), 5, 6, fn=lambda X, Z: (X, Z, 0.004 * np.abs(np.sin(120 * X + 60 * Z)) + 0.010 * np.clip(X / 0.017, 0, 1) ** 2), back="#alu")
    M.done(ctx, "yard_choco", root); return prop(ctx, root, "chocolate bar", 0.10 if not torn else 0.07, "paper", collider="hull", friction=0.5)

# ------------------------------------------------------------------ furniture and cloth
def serving(ctx, seed=0):
    root = ctx.root("yard_serving"); M = Y(); L, W, H = 1.220, 0.610, SERVE; ring = lambda e, z, r=0.060: np.column_stack([S.rounded(L - 2 * e, W - 2 * e, r - e * 0.5, 5), np.full(24, z)]); top = "#white"
    M.loft(np.array([ring(0.030, H - 0.036), ring(0.010, H - 0.042), ring(0.002, H - 0.038), ring(0, H - 0.010), ring(0.004, H - 0.002), ring(0.010, H)]), top, closed=True, sharp=50, seed=seed); P = ring(0.010, H); t = S.ears(P[:, :2]); M.add(P, t, P[t][..., :2], top); P = ring(0.030, H - 0.036); M.add(P, t[:, ::-1], P[t[:, ::-1]][..., :2], top); M.box((0.0016, W - 0.05, 0.0012), (0.0, 0, H + 0.0001), "#grey", 0.0)          # the fold
    for s in (-1, 1):
        x = s * 0.455; M.pipe([(x - s * 0.02, -0.225, H - 0.050), (x + s * 0.012, -0.262, 0.016), (x + s * 0.012, 0.262, 0.016), (x - s * 0.02, 0.225, H - 0.050)], 0.0125, "#grey", 10, 0.060); M.rod((x - s * 0.012, -0.240, 0.42), (x - s * 0.012, 0.240, 0.42), 0.0085, "#grey", 8); M.rod((x - s * 0.02, -0.26, H - 0.050), (x - s * 0.02, 0.26, H - 0.050), 0.0110, "#grey", 8); [M.beam((x - s * 0.014, y, 0.44), (s * 0.16, y, H - 0.046), 0.016, 0.003, "#steel", up=(0, 1, 0), bev=0.0006) for y in (-0.10, 0.10)]
        for y in (-0.17, 0.17):
            if (s, y) != (1, -0.17): M.box((0.034, 0.046, 0.016), (x + s * 0.012, y, 0.0085), "#black", 0.003)
    M.box((0.004, 0.46, 0.022), (0, 0, H - 0.050), "#grey", 0.001); z = low(M); M.done(ctx, "yard_serving", root, at=(0, 0, -z)); S.col(ctx, root, (L, W, 0.040), (0, 0, H - 0.020 - z)); S.col(ctx, root, (L * 0.8, W * 0.86, 0.016), (0, 0, H - 0.048 - z))
    for s in (-1, 1): S.col(ctx, root, (0.026, 0.52, 0.030), (s * 0.467, 0, 0.015)); [rail_col(ctx, root, (s * 0.466, y * 1.13, 0.02), (s * 0.438, y, H - 0.05), 0.024) for y in (-0.228, 0.228)]
    return prop(ctx, root, "folding table", 7.6, "plastic", (0, 0, 0.58), friction=0.6)

def kidchair(ctx, seed=0, cell="#red"):
    root = ctx.root("yard_kidchair"); M = Y(); SH = 0.270; ring = lambda e, z: np.column_stack([S.rounded(0.300 - 2 * e, 0.270 - 2 * e, 0.040, 4), np.full(20, z)]); u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 9), indexing="ij"); Pr = S.rounded(0.300, 0.270, 0.040, 4); t = S.ears(Pr)
    M.loft(np.array([ring(0.006, SH - 0.034), ring(0, SH - 0.032), ring(0, SH - 0.006), ring(0.004, SH - 0.001), ring(0.022, SH), ring(0.040, SH - 0.006)]), cell, closed=True, sharp=50); q = ring(0.040, SH - 0.006); M.add(q, t, q[t][..., :2], cell); q = ring(0.006, SH - 0.034); M.add(q, t[:, ::-1], q[t[:, ::-1]][..., :2], cell)
    legs = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    for sx, sy in legs:
        a, b = np.array([sx * 0.122, sy * 0.108, SH - 0.030]), np.array([sx * 0.152, sy * 0.146, 0.0]); M.loft(np.array([[(p[0] + r * x, p[1] + r * y, p[2]) for x, y in S.rounded(2, 1.6, 0.4, 2)] for p, r in ((b, 0.0125), (b + [0, 0, 0.004], 0.0135), ((a + b) / 2, 0.0165), (a, 0.022))]), cell, closed=True, caps=True, sharp=50); rail_col(ctx, root, tuple(b + [0, 0, 0.004]), tuple(a), 0.028)
    # back: bent sheet between two posts, a slot to carry it
    f = lambda x, z: 0.128 + 0.20 * (z - SH) + 0.030 * (1 - (x / 0.14) ** 2) * 0.8
    def sheet(x0, x1, z0, z1, nx=8): X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, 3), indexing="ij"); M.skin(np.stack([X, f(X, Z), Z], 2), cell, X, Z, back=cell, gap=0.0070, sharp=40)
    sheet(-0.138, 0.138, SH + 0.075, SH + 0.150); sheet(-0.138, -0.052, SH + 0.150, SH + 0.182, 4); sheet(0.052, 0.138, SH + 0.150, SH + 0.182, 4); sheet(-0.138, 0.138, SH + 0.182, SH + 0.225)
    for s in (-1, 1): M.pipe([(s * 0.136, 0.118, SH - 0.02), (s * 0.140, f(0.138, SH + 0.10) + 0.003, SH + 0.10), (s * 0.136, f(0.138, SH + 0.215) + 0.003, SH + 0.215)], 0.0120, cell, 8, 0.05)
    M.pipe([(-0.136, f(0.136, SH + 0.22) + 0.003, SH + 0.215), (-0.060, f(0.06, SH + 0.232) + 0.003, SH + 0.232), (0.060, f(0.06, SH + 0.232) + 0.003, SH + 0.232), (0.136, f(0.136, SH + 0.22) + 0.003, SH + 0.215)], 0.0110, cell, 8, 0.04); M.mark("feet", 0.17, 0.15, (0.02, -0.01, SH - 0.006), 200, 0.0005)
    M.done(ctx, "yard_kidchair", root); S.col(ctx, root, (0.300, 0.270, 0.030), (0, 0, SH - 0.017)); S.col(ctx, root, (0.290, 0.030, 0.245), (0, 0.160, SH + 0.112), (-11, 0, 0)); return prop(ctx, root, "small chair", 1.4, "plastic", (0, 0.02, 0.24), friction=0.6)

def hat(ctx, seed=0):
    root = ctx.root("yard_hat"); M = Y(); g = rng("hat", seed); ph = g.uniform(0, 6, 3); n = 40; a = np.arange(n) / n * TAU
    def ring(r, z, e=0.0): k = np.clip((r - 0.085) / 0.105, 0, 1); w = z + k ** 1.5 * (0.016 * np.sin(2 * a + ph[0]) + 0.007 * np.sin(5 * a + ph[1]) + 0.050 * np.exp(-((((a - 0.5 + math.pi) % TAU) - math.pi) / 0.55) ** 2)); return np.stack([r * 1.08 * np.cos(a), r * 0.93 * np.sin(a), w + e], 1)
    dent = lambda R: R - np.outer(np.exp(-((R[:, 0] / 0.030) ** 2) - ((R[:, 1] / 0.075) ** 2)) * 0.018, [0, 0, 1]); out = [ring(0.190, 0.004), ring(0.165, 0.009), ring(0.130, 0.011), ring(0.098, 0.012), ring(0.090, 0.020), ring(0.088, 0.060), ring(0.083, 0.096), ring(0.066, 0.113), ring(0.036, 0.118), ring(0.002, 0.119)]; out = [dent(r) if i > 5 else r for i, r in enumerate(out)]; inn = [r - [0, 0, 0.0016] if i < 4 else r * [0.982, 0.982, 1] - [0, 0, 0.0016] for i, r in enumerate(out)]
    M.loft(np.array(out), "#straw", closed=True, sharp=80); M.loft(np.array(inn), "#straw", closed=True, flip=True, sharp=80); M.loft(np.array([out[0], inn[0]]), "#straw", closed=True, flip=True, sharp=30); b = lambda r, z: ring(r, z); M.loft(np.array([b(0.0925, 0.0165), b(0.0915, 0.0200), b(0.0905, 0.042), b(0.0890, 0.0435)]), "#navy", closed=True, sharp=60); z = low(M); M.done(ctx, "yard_hat", root, at=(0, 0, -z))
    S.col(ctx, root, (0.36, 0.31, 0.014), (0, 0, 0.010 - z)); S.col(ctx, root, (0.165, 0.140, 0.100), (0, 0, 0.066 - z)); return prop(ctx, root, "straw hat", 0.105, "fabric", (0, 0, 0.03 - z), friction=0.8)

def mitt(ctx, seed=0):
    root = ctx.root("yard_mitt"); M = Y(); g = rng("mitt", seed); n = 18; a = np.arange(n) / n * TAU; sq = lambda v, e: np.sign(v) * np.abs(v) ** e; L = 0.330; c = "$mitt"
    R = lambda cx, z, w, d, y=0.0, tilt=0.0: np.stack([cx + w / 2 * sq(np.cos(a), 0.8), y + d / 2 * sq(np.sin(a), 0.9), np.full(n, z) + tilt * np.cos(a)], 1); y0 = -0.024
    M.loft(np.array([R(0, -0.030, 0.150, 0.044, y0), R(0, -0.055, 0.156, 0.046, y0), R(0, -0.120, 0.148, 0.040, y0 - 0.002), R(0.004, -0.190, 0.152, 0.036, y0 - 0.002), R(0.008, -0.255, 0.146, 0.032, y0), R(0.012, -0.310, 0.118, 0.026, y0 + 0.002), R(0.014, -0.338, 0.070, 0.016, y0 + 0.003), R(0.014, -0.346, 0.020, 0.006, y0 + 0.003)][::-1]), c, closed=True, sharp=70, seed=seed); M.loft(np.array([R(0, -0.030, 0.142, 0.036, y0), R(0, -0.075, 0.130, 0.024, y0)][::-1]), "$canvas", closed=True, flip=True, sharp=60); M.loft(np.array([R(0, -0.030, 0.142, 0.036, y0), R(0, -0.030, 0.150, 0.044, y0)]), "$canvas", closed=True, flip=True)
    M.loft(np.array([R(-0.060, -0.135, 0.030, 0.030, y0), R(-0.086, -0.165, 0.052, 0.034, y0 - 0.002, 0.012), R(-0.106, -0.205, 0.050, 0.030, y0 - 0.003, 0.014), R(-0.117, -0.238, 0.038, 0.022, y0 - 0.002, 0.012), R(-0.121, -0.252, 0.012, 0.007, y0 - 0.001, 0.004)][::-1]), c, closed=True, sharp=70, seed=seed + 1); M.tube([(-0.004, -0.004, -0.034), (-0.008, -0.002, -0.014), (0, 0.000, 0.001), (0.008, -0.002, -0.014), (0.004, -0.004, -0.034)], 0.0028, "$canvas", 6); M.tube(R(0, -0.056, 0.159, 0.049, y0), 0.0028, "$canvas", 5, closed=True)
    M.done(ctx, "yard_mitt", root); S.col(ctx, root, (0.146, 0.036, 0.300), (0.004, y0, -0.185)); S.col(ctx, root, (0.050, 0.030, 0.100), (-0.098, y0, -0.195), (0, 12, 0)); return prop(ctx, root, "barbecue mitt", 0.17, "fabric", (0, y0, -0.18), hang=[0, 0, 0], friction=0.9)

def chairbag(ctx, seed=0, cell="$bag_blue"):
    root = ctx.root("yard_chairbag"); M = Y(); g = rng("chairbag", seed); L, n = 0.86, 26; a = np.arange(n) / n * TAU; ph = g.uniform(0, 6, 6); R = []; e = 0.8 + 0.4 * g.random()
    for x, r in ((-L / 2, 0.020), (-L / 2 + 0.004, 0.058), (-0.405, 0.068), (-0.35, 0.070), (-0.29, 0.066), (-0.23, 0.074), (-0.16, 0.069), (-0.09, 0.075), (-0.03, 0.068), (0.04, 0.076), (0.11, 0.071), (0.17, 0.077), (0.24, 0.068), (0.30, 0.070), (0.345, 0.062), (0.375, 0.054), (0.405, 0.034), (0.425, 0.040), (0.440, 0.046)): q = r * (1 + e * 0.085 * np.sin(3 * a + 4 * x + ph[0]) + e * 0.045 * np.abs(np.sin(4 * a - 13 * x + ph[1])) + 0.030 * np.sin(7 * a + 31 * x + ph[4]) + (0.12 * np.sin(8 * a + ph[2]) if x > 0.36 else 0)); y, z = q * np.cos(a), q * np.sin(a) * 0.90; R.append(np.stack([0 * a + x + (0.006 * np.sin(4 * a + ph[3]) if x > 0.43 else 0), y, np.maximum(z, -0.052)], 1))
    M.loft(np.array(R), cell, closed=True, sharp=80, seed=seed); M.add(R[0], np.array([[0, k + 1, k] for k in range(1, n - 1)]), R[0][np.array([[0, k + 1, k] for k in range(1, n - 1)])][..., 1:], cell); M.loft(np.array([R[-1], R[-3] * [1, 0.9, 0.9], R[-4] * [1, 0.5, 0.5]]), "$strap", closed=True, sharp=80)
    for y in (-0.018, 0.022, 0.0): M.rod((0.30, y, 0.012 + abs(y)), (0.462 - 0.4 * abs(y), y * 1.2, 0.012 + abs(y)), 0.0085, "#steel" if y else "#black", 8)          # the ends of the chair look out
    M.pipe([(0.402, 0.030, 0.012), (0.44, 0.085, -0.020), (0.52, 0.110, -0.048), (0.57, 0.060, -0.049), (0.50, 0.020, -0.049), (0.44, 0.070, -0.048)], 0.0021, "#black", 5, 0.04); M.strap(S.catmull(np.array([(-0.33, -0.074, 0.010), (-0.24, -0.120, -0.040), (-0.05, -0.155, -0.0505), (0.16, -0.135, -0.0505), (0.29, -0.074, 0.006)]), 5), 0.030, 0.0022, "$strap", side=(0, 0.95, 0.3)); z = low(M); M.done(ctx, "yard_chairbag", root, at=(0, 0, -z)); S.col(ctx, root, (0.80, 0.130, 0.105), (-0.01, 0, 0.056)); return prop(ctx, root, "camp chair in its bag", 3.4, "fabric", (0, 0, 0.055), friction=0.9)

# ------------------------------------------------------------------ fire pit
def stump(ctx, seed=0, r=0.155, h=0.300):
    root = ctx.root("yard_stump"); M = Y(); n = 26; a = np.arange(n) / n * TAU; g = rng("stump", seed); ph = g.uniform(0, 6, 4); w = 1 + 0.045 * np.sin(2 * a + ph[0]) + 0.030 * np.sin(3 * a + ph[1]) + 0.016 * np.sin(7 * a + ph[2]); R = [np.stack([r * w * k * np.cos(a), r * w * k * np.sin(a), np.full(n, z)], 1) for k, z in ((1.02, 0.0), (1.03, 0.05), (1.0, 0.15), (0.985, 0.25), (0.98, h - 0.004), (0.965, h))]
    M.loft(np.array(R), "liv_log", closed=True, sharp=50, seed=seed); P = R[-1]; q = S.ears(P[:, :2]); M.add(P, q, (0.5 + P[:, :2] / (2.1 * r))[q], "liv_log_cut", sharp=30); M.done(ctx, "yard_stump", root); [S.col(ctx, root, (r * 1.84, r * 0.80, h), (0, 0, h / 2), (0, 0, k * 60)) for k in range(3)]; return prop(ctx, root, "maple round", 14.5, "wood", (0, 0, h / 2), friction=0.8)

def torch(ctx, seed=0):
    root = ctx.root("yard_torch"); M = Y(); H = 1.450; g = rng("torch", seed); pf = [(0.0, -0.12), (0.0085, -0.10), (0.0115, 0.0)]; z = 0.0
    while z < H - 0.30: d = g.uniform(0.19, 0.27); pf += [(0.0118, z + d - 0.008), (0.0142, z + d - 0.002), (0.0128, z + d + 0.003), (0.0120, z + d + 0.010)]; z += d
    M.lathe([*pf, (0.0125, H - 0.10), (0.0, H - 0.10)], "#bamboo", 12, sharp=40, seed=seed); k = np.linspace(0, 1, 6); M.lathe([(0.0135 + 0.042 * q ** 0.8, H - 0.215 + 0.150 * q) for q in k] + [(0.0565, H - 0.045), (0.0530, H - 0.012), (0.0510, H - 0.012), (0.0510, H - 0.060)], "#straw", 20, sharp=50, seed=seed); [M.tube([(r * math.cos(q), r * math.sin(q), zz) for q in np.arange(20) / 20 * TAU], 0.0032, "#bamboo", 5, closed=True) for r, zz in ((0.0570, H - 0.055), (0.0535, H - 0.012), (0.0160, H - 0.205))]
    M.lathe([(0.0, H - 0.080), (0.040, H - 0.078), (0.041, H + 0.004), (0.038, H + 0.010), (0.013, H + 0.018), (0.012, H + 0.030), (0.0085, H + 0.031), (0.0, H + 0.031)], "#steel_hot", 20, sharp=40); M.lathe([(0.0062, H + 0.030), (0.0066, H + 0.044), (0.0045, H + 0.050), (0, H + 0.051)], "#char", 8); M.done(ctx, "yard_torch", root); ctx.fx("flame", {"fx": "flame"}, (0, 0, H + 0.050), root)
    S.col(ctx, root, (0.028, 0.028, H - 0.20), (0, 0, (H - 0.20) / 2)); S.col(ctx, root, (0.095, 0.095, 0.200), (0, 0, H - 0.090)); ctx.hs(root, {"behavior": "candle", "name": "garden torch"}); return root

# ------------------------------------------------------------------ croquet
def wicket(ctx, seed=0, open=0.0):
    root = ctx.root("yard_wicket"); M = Y(); w, h, r = 0.075, 0.245, 0.0033; P = [(-w - open, 0, -0.05), (-w, 0, h), (w, 0.004, h), (w + open * 0.4, 0, -0.05)]; M.pipe(P, r, "#white", 7, 0.055, k=5); M.done(ctx, "yard_wicket", root); rail_col(ctx, root, P[0], (-w, 0, h - 0.02), 0.009); rail_col(ctx, root, P[3], (w, 0, h - 0.02), 0.009); rail_col(ctx, root, (-w + 0.02, 0, h - 0.004), (w - 0.02, 0, h - 0.004), 0.009, up=(0, 1, 0)); ctx.hs(root, {"name": "wicket", "mat": "metal"}); return root
def stake(ctx, seed=0):
    root = ctx.root("yard_stake"); M = Y(); r, h = 0.0130, 0.430; M.lathe([(0.0, -0.12), (0.0125, -0.05), (r, 0.0), (r, 0.150)], "#ashwood", 14, seed=seed)
    for i, c in enumerate(("blue", "red", "black", "yellow", "green", "orange")): z = 0.150 + i * 0.043; M.lathe([(r + 0.0002, z), (r + 0.0002, z + 0.034)], COLOUR[c], 14); M.lathe([(r, z + 0.034), (r, z + 0.043)], "#ashwood", 14)
    M.lathe([(r, h - 0.022), (r * 1.12, h - 0.016), (r * 0.8, h - 0.003), (0, h)], "#ashwood", 14); M.done(ctx, "yard_stake", root); S.col(ctx, root, (0.026, 0.026, h), (0, 0, h / 2)); ctx.hs(root, {"name": "croquet stake", "mat": "wood"}); return root
def mallet(ctx, seed=0, colour="red"):
    root = ctx.root("yard_mallet"); M = Y(); R, W = 0.0255, 0.185; c = COLOUR[colour]; T = move((0.350, 0, R), rx=90); a = [(0, -W / 2), (R - 0.004, -W / 2), (R, -W / 2 + 0.005), (R, W / 2 - 0.005), (R - 0.004, W / 2), (0, W / 2)]; M.lathe(a, "#ashwood", 20, M=T, sharp=40, seed=seed)
    for s in (-1, 1): z = s * (W / 2 - 0.036); M.lathe([(R + 0.0003, z - 0.010), (R + 0.0003, z + 0.010)], c, 20, M=T)
    e = np.array([-0.410, 0, 0.0110]); b = np.array([0.345, 0, R]); d = b - e; M.tube([e + d * k for k in np.linspace(0, 1, 6)], [0.0098, 0.0092, 0.0088, 0.0090, 0.0092, 0.0098], "#ashwood", 10, seed=seed + 3); M.tube([e - unit(d) * 0.004, e + d * 0.10, e + d * 0.20, e + d * 0.23], [0.0108, 0.0112, 0.0110, 0.0100], "#black", 10); q = e + d * 0.93; M.rod(q - unit(d) * 0.008, q + unit(d) * 0.008, 0.0098, c, 12)
    z = low(M); M.done(ctx, "yard_mallet", root, at=(0, 0, -z)); S.col(ctx, root, (0.046, W, 0.046), (0.350, 0, R)); rail_col(ctx, root, tuple(e), (0.33, 0, R), 0.020); return prop(ctx, root, "croquet mallet", 0.62, "wood", (0.19, 0, 0.020), friction=0.6)
def croquet(ctx, seed=0, colour="red"):
    root = ctx.root("yard_croquet_ball"); M = Y(); R = 0.0370; t = np.linspace(0, math.pi, 15); T = move((0, 0, R), rx=40 + 50 * seed, rz=77 * seed); M.lathe([(R * math.sin(q), -R * math.cos(q)) for q in t], COLOUR[colour], 24, M=T, sharp=80, seed=seed); M.done(ctx, "yard_croquet_ball", root); return prop(ctx, root, "croquet ball", 0.23, "wood", collider="sphere", friction=0.5, restitution=0.35, rolls=0.05)

# ------------------------------------------------------------------ at the wall of the garage
def leaf_rake(ctx, seed=0, lean=9.0, roll=-4.0):
    """Spring rake, 22 tines, two of them bent out; the winter is long gone."""
    root = ctx.root("yard_leaf_rake"); M = Y(); g = rng("rake", seed); n = 22; h = 0.42
    for i in range(n):
        k = i / (n - 1) * 2 - 1; off = {4: 0.030, 17: -0.022}.get(i, 0.0) + g.normal(0, 0.002); x1 = k * 0.265 + off; y1 = {4: -0.030}.get(i, 0.0); M.tube([(k * 0.030, 0, h), (k * 0.120, 0, h - 0.140), (x1 * 0.93, y1 * 0.5, 0.075), (x1, y1, 0.024 + 0.020 * k * k), (x1 * 1.01, y1 - 0.028, 0.004 + 0.020 * k * k)], 0.0021, "#green", 4, caps=False)
    M.strap(np.array([(k * 0.150, 0.003, h - 0.175 + 0.012 * k * k) for k in np.linspace(-1, 1, 9)]), 0.016, 0.0022, "#blade", side=(0, 0, 1)); M.box((0.070, 0.014, 0.060), (0, 0, h - 0.004), "#blade", 0.003); [M.rod((s * 0.105, 0.002, h - 0.172), (s * 0.010, 0.002, h + 0.030), 0.0028, "#blade", 6) for s in (-1, 1)]; socket(M, h, h + 0.12, "#blade"); shaft(M, h + 0.10, 1.560, 0.0140); M.lathe([(0.0150, 1.40), (0.0160, 1.405), (0.0160, 1.560), (0.010, 1.570), (0, 1.570)], "#black", 12)
    T = leaning(ctx, root, M, [((0, -0.008, 0.01), (0, 0, 0.16), 0.52, 0.026), ((0, 0, 0.16), (0, 0, h), 0.24, 0.016), ((0, 0, h), (0, 0, 1.56), 0.030, 0.030)], lean, roll, "leaf_rake"); return prop(ctx, root, "leaf rake", 0.95, "wood", tuple(float(q) for q in (T @ np.array([0, 0, 0.60, 1]))[:3]), friction=0.75)
def snow_shovel(ctx, seed=0, lean=10.0, roll=5.0):
    """Nobody took it in in March. Blue polypropylene, bleached, the wear strip is rust."""
    root = ctx.root("yard_snow_shovel"); M = Y(); u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 9), indexing="ij"); X = u * (0.228 - 0.012 * v); Z = v * 0.345; Q = 0.050 * (1 - (2 * v - 0.9) ** 2) * 0.9 + 0.012 * (1 - u ** 2) * v; M.skin(np.stack([X, Q, Z], 2), "#blue", X + 0.2, Z, back="#blue", gap=0.0032, sharp=60)
    for x in (-0.13, -0.045, 0.045, 0.13): q = np.linspace(0.05, 0.94, 8); M.strap(np.stack([0 * q + x, 0.050 * (1 - (2 * q - 0.9) ** 2) * 0.9 + 0.012 * (1 - (x / 0.228) ** 2) * q + 0.0065, q * 0.345], 1), 0.010, 0.008, "#blue", side=(1, 0, 0))
    M.box((0.450, 0.0040, 0.030), (0, 0.006, 0.016), "#soilrust", 0.0008); M.box((0.050, 0.030, 0.130), (0, 0.034, 0.290), "#blue", 0.006); shaft(M, 0.240, 1.120, 0.0150, "#ashwood"); M.parts[-1] = (M.parts[-1][0] + np.stack([0 * M.parts[-1][0][:, 0], np.interp(M.parts[-1][0][:, 2], [0.24, 0.50, 1.12], [0.030, 0.010, 0.0]), 0 * M.parts[-1][0][:, 0]], 1), *M.parts[-1][1:]); dgrip(M, 1.115, "#blue", "#blue")
    T = leaning(ctx, root, M, [((0, 0.024, 0.0), (0, 0.030, 0.345), 0.450, 0.050), ((0, 0.024, 0.345), (0, 0, 1.12), 0.032, 0.032), ((0, 0, 1.12), (0, 0, 1.225), 0.110, 0.028)], lean, roll, "snow_shovel"); return prop(ctx, root, "snow shovel", 1.5, "plastic", tuple(float(q) for q in (T @ np.array([0, 0.01, 0.45, 1]))[:3]), friction=0.7)

# ------------------------------------------------------------------ water
def noodle(ctx, seed=0, cell="#lime"):
    root = ctx.root("yard_noodle"); M = Y(); g = rng("noodle", seed); L, r = 1.30, 0.0325; x = np.linspace(-L / 2, L / 2, 15); b = 0.13 * (1 if seed % 2 else -1); y = b * (1 - (2 * x / L) ** 2) - b * 0.6 + 0.012 * np.sin(6 * x + g.uniform(0, 6)); P = np.stack([x, y, 0 * x + r * 0.97], 1); n = 16; M.tube(P, r, cell, n, caps=False, seed=seed)
    for i, s in ((0, -1), (-1, 1)): d = unit(P[0] - P[1]) if i == 0 else unit(P[-1] - P[-2]); T = frame(P[i], d); M.lathe([(r, 0.0), (r * 0.96, 0.0015), (0.0115, 0.0015), (0.0110, -0.004)], cell, n, M=T, sharp=50); M.lathe([(0.0112, -0.0035), (0, -0.0035)], "#black", n, M=T)
    z = low(M); M.done(ctx, "yard_noodle", root, at=(0, 0, -z))
    for i in range(0, 14, 2): rail_col(ctx, root, tuple(P[i]), tuple(P[i + 2]), 2 * r * 0.88)
    return prop(ctx, root, "pool noodle", 0.085, "foam", (0, float(y.mean()), r), friction=0.8, restitution=0.3)

def marks(ctx, seed=0, marks=(("rings", 0.21, 0.21, 0, 0, 0),)):
    root = ctx.root("yard_spots"); M = Y(); [M.mark(c, w, h, (x, y, 0), rz, 0.0002) for c, w, h, x, y, rz in marks]; M.done(ctx, "yard_spots", root); return root

build = assembler({f.__name__: f for f in (serving, melon, foil, skewers, popsicle, napkins, napkin, graham, mbag, choco, kidchair, hat, mitt, chairbag, stump, torch, wicket, stake, mallet, croquet, leaf_rake, snow_shovel, noodle, marks)})
