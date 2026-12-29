"""Bathroom sink faucets, on the counter. kind 'widespread': arched spout with lift rod and two lever or cross handles on 8 inch centres. kind 'single': one-lever mixer, a 36 x 18 mm rounded bar grown out of a 48 mm body.
Origin: on the counter, middle of the spout base, spout towards -Y. widespread: 0.26 wide, 0.198 high, water leaves at (0, -0.135, 0.103). single: 0.163 high, water leaves at (0, -0.1167, 0.0657).
Hot is on the left for whoever stands in front. Behaviour: faucet (app/src/behaviors/faucet.js), kind bath."""
import os, sys, math, random, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import skin, sc
META = {"id": "faucet_bath", "size": [0.35, 0.19, 0.20], "room": "f2_primary_bath"}
PI = math.pi

def base(name, r, at, m, root, h=0.0):
    """Stepped foot: thin gasket line, flange, cove, column of radius r and height h above the flange."""
    return bc.turned(name, [(r * 1.55, 0.0009), (r * 1.60, 0.0012), (r * 1.63, 0.0020), (r * 1.63, 0.0042), (r * 1.60, 0.0052), (r * 1.52, 0.0060), (r * 1.34, 0.0066), (r * 1.20, 0.0078), (r * 1.10, 0.0102), (r * 1.03, 0.0145), (r, 0.0200), (r, 0.0200 + h)], at, m, root, 56)

def gasket(ctx, r, at, root):
    """The clear ring under a flange: 0.7 mm, set back a hair, so that only a thin line shows."""
    return hl.lathe("gasket", [(0, 0), (r * 1.585, 0), (r * 1.590, 0.0002), (r * 1.590, 0.0008), (r * 1.50, 0.0010)], at, ctx.mat("bath_fixtures_gasket"), root, 48)

def aerator(ctx, at, m, root, r=0.0105, down=(0, 0, 0)):
    """End of the spout: ring with a rolled lip and, 2.2 mm further in, the fine mesh. at = middle of the lowest edge, looks along its own -Z."""
    a = hl.lathe("aerator", [(r * 1.02, 0.0070), (r * 1.10, 0.0062), (r * 1.10, 0.0011), (r * 1.075, 0.0004), (r * 1.02, 0), (r * 0.94, 0), (r * 0.885, 0.0004), (r * 0.86, 0.0011), (r * 0.86, 0.0034)], at, m, root, 48, rot=down)
    s = hl.cyl("aerator", r * 0.865, 0.0008, (0, 0, 0.0026), ctx.mat("bath_fixtures_shadow"), a, 0, 32); H = []; n = 5; p = r * 0.84 / (n + 0.5)
    for i in range(-n, n + 1):
        L = 2 * math.sqrt(max(0.0, (r * 0.855) ** 2 - (i * p) ** 2))
        if L > r * 0.2: H += [hl.box("aerator", (L, 0.0005, 0.0006), (0, i * p, 0.0023), ctx.mat("bath_fixtures_mesh"), a, 0), hl.box("aerator", (0.0005, L, 0.0006), (i * p, 0, 0.0023), ctx.mat("bath_fixtures_mesh"), a, 0)]
    return hl.join([a, s] + H, "aerator")

def widespread(ctx, root, mat, handle, patina, seed=0):
    m = ctx.mat(mat); old = (lambda o: sc.aged(ctx, o)) if patina else (lambda o: o); gasket(ctx, 0.0148, (0, 0, 0), root)
    b = base("spout", 0.0148, (0, 0, 0), m, root, 0.034); col = hl.lathe("spout", [(0.0148, 0.054), (0.0162, 0.0548), (0.0166, 0.0565), (0.0160, 0.0582), (0.0138, 0.0592), (0.0116, 0.0605), (0.0106, 0.0640)], (0, 0, 0), m, root, 48)
    R = 0.0560; T = 0.1300; L = 0.135         # the arch: up, over and down to the outlet
    path = [(0, 0, 0.062), (0, 0, 0.085), (0, 0, 0.108), (0, 0, T)] + [(0, -R + R * math.cos(a), T + R * math.sin(a)) for a in [PI * 0.5 * i / 12 for i in range(1, 13)]]
    q = path[-1]; path += [(0, q[1] - (L - R) * math.sin(a) , q[2] - 0.052 * (1 - math.cos(a)) - 0.0 * a) for a in [PI * 0.5 * i / 12 for i in range(1, 13)]]; e = path[-1]; path += [(0, e[1], e[2] - 0.010), (0, e[1], e[2] - 0.0245)]
    n = len(path); rad = [0.0106 - 0.0006 * min(1, i / n * 1.4) for i in range(n)]
    t = hl.sweep("spout", path, hl.circle(1.0, 32), (0, 0, 0), m, root, scale=rad); zt = path[-1][2]
    c = hl.lathe("spout", [(0.0099, 0.0150), (0.0112, 0.0145), (0.0117, 0.0132), (0.0117, 0.0026), (0.0113, 0.0012), (0.0100, 0.0005), (0.0091, 0.0007)], (0, -L, zt - 0.0035), m, root, 40)
    s = old(hl.join([b, col, t, c], "spout")); ctx.hs(s, {"part": "spout"}); aerator(ctx, (0, -L, zt - 0.0062), m, root, 0.0084)
    ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0062}, (0, -L, zt - 0.0066), root); ctx.col(root, (0.05, 0.05, 0.06), (0, 0, 0.03)); ctx.col(root, (0.026, L, 0.03), (0, -L / 2, T + R - 0.008)); ctx.col(root, (0.026, 0.026, 0.12), (0, 0, 0.12))
    # lift rod of the pop-up drain behind the spout
    rod = hl.lathe("lift_rod", [(0.0072, 0.0001), (0.0075, 0.0006), (0.0072, 0.0018), (0.0052, 0.0026), (0.0040, 0.0030), (0.0040, 0.0036), (0.0025, 0.0038), (0.0025, 0.0560), (0.0034, 0.0572), (0.0050, 0.0590), (0.0055, 0.0612), (0.0053, 0.0640), (0.0040, 0.0658), (0.0020, 0.0665), (0, 0.0666)], (0, 0.0345, 0), m, root, 32); old(rod); ctx.hs(rod, {"part": "lift_rod"}); ctx.col(root, (0.010, 0.010, 0.066), (0, 0.0345, 0.033))
    rnd = random.Random(700 + seed)          # cross handles never stand exactly alike
    for sx, part, ax, label in ((-1, "handle_hot", "z", "hot water"), (1, "handle_cold", "-z", "cold water")):
        tw = math.radians(rnd.uniform(-11, 11) if handle != "lever" else (rnd.uniform(5.5, 9.0) if sx == (1 if seed % 2 else -1) else rnd.uniform(-1.5, 1.0)))
        x = sx * 0.1015; gasket(ctx, 0.0128, (x, 0, 0), root); f = old(hl.join([base("handle_base", 0.0128, (x, 0, 0), m, root, 0.016), hl.lathe("handle_base", [(0.0128, 0.0360), (0.0118, 0.0368), (0.0100, 0.0370), (0.0100, 0.0382)], (x, 0, 0), m, root, 40)], "handle_base")); hl.cyl("seam", 0.0104, 0.0014, (x, 0, 0.0370), ctx.mat("bath_fixtures_shadow"), root, 0, 32); ctx.col(root, (0.042, 0.042, 0.036), (x, 0, 0.018))
        h = hl.lathe(part, [(0.0100, 0.0002), (0.0126, 0.0004), (0.0130, 0.0014), (0.0130, 0.0120), (0.0126, 0.0140), (0.0112, 0.0156), (0.0080, 0.0168), (0.0045, 0.0186), (0.0052, 0.0212), (0.0056, 0.0228), (0.0046, 0.0246), (0.0024, 0.0254), (0, 0.0256)], (x, 0, 0.0382), m, root, 48); P = [h, bc.set_screw(ctx, part, (0, 0.0127, 0.0070), h, (-90, 0, 0), 0.0015)]
        if handle == "lever":
            k = 12; pts = [(sx * (0.004 + 0.064 * i / k), 0, 0.0085 + 0.0060 * (i / k) ** 1.6) for i in range(k + 1)]; rr = [0.0058 - 0.0016 * math.sin(min(1, i / k * 1.5) * PI) * 0.6 + 0.0010 * (i / k) for i in range(k + 1)]
            pts += [(pts[-1][0] + sx * d, 0, pts[-1][2] + d * 0.13) for d in (0.0018, 0.0034, 0.0044, 0.0049)]; rr += [rr[-1] * q for q in (0.95, 0.78, 0.50, 0.16)]
            P.append(hl.sweep(part, [(p[0] * math.cos(tw), p[0] * math.sin(tw), p[2]) for p in pts], hl.circle(1.0, 24), (0, 0, 0), m, h, scale=rr)); ctx.col(h, (0.078, 0.018, 0.022), (sx * 0.034 * math.cos(tw), sx * 0.034 * math.sin(tw), 0.011), rot=(0, 0, math.degrees(tw)))
        else:
            for a in range(4):
                u = PI / 2 * a + tw; d = (math.cos(u), math.sin(u)); prof = [(0.0010, 0.0046), (0.0110, 0.0044), (0.0170, 0.0038), (0.0230, 0.0041), (0.0268, 0.0060), (0.0300, 0.0072), (0.0330, 0.0066), (0.0350, 0.0040), (0.0357, 0.0014)]
                P.append(hl.sweep(part, [(d[0] * r, d[1] * r, 0.0086) for r, _ in prof], hl.circle(1.0, 18), (0, 0, 0), m, h, scale=[q for _, q in prof]))
            ctx.col(h, (0.072, 0.018, 0.020), (0, 0, 0.010)); ctx.col(h, (0.018, 0.072, 0.020), (0, 0, 0.010))
        h = old(hl.join(P, part)); ctx.hs(h, {"part": part, "joint": "rotary", "axis": ax, "min": 0, "max": 90, "name": label, "feel": "faucet_lever"})

def bar_spout(m, root, r=0.0240, zc=0.0920, drop=7.0, tip=0.1310, w=0.0180, h=0.0090, cr=0.0062, k=0.0046):
    """Rounded bar (2w x 2h) that grows out of a round body of radius r with a soft fillet of about 4 mm and falls by `drop` degrees to its tip. Every section point runs down its own line until the smooth union with the body takes over."""
    c, s = math.cos(math.radians(drop)), math.sin(math.radians(drop)); P = sc.rrect(-w, w, -h, h, cr, 7, 8, 3); N = bc.outward(P); K = []
    pos = lambda q, n, a, t: (q[0] + n[0] * t, -a * c + (q[1] + n[1] * t) * s * -1.0, zc - a * s + (q[1] + n[1] * t) * c)          # section point q, a along the axis, pushed out by t
    dist = lambda p: math.hypot(p[0], p[1]) - r
    def along(q, n, d, t):          # where on its line the pushed-out point is d in front of the body
        lo, hi = 0.0, 0.08
        for _ in range(40):
            a = (lo + hi) / 2; lo, hi = (a, hi) if dist(pos(q, n, a, t)) < d else (lo, a)
        return pos(q, n, (lo + hi) / 2, t)
    rings = []          # sqrt(distance to the body) + sqrt(distance to the bar) = sqrt(k) is the curve of a smooth union
    for f in (0.0, 0.012, 0.05, 0.12, 0.22, 0.36, 0.56, 0.78, 1.0): t = k * (1 - math.sqrt(f)) ** 2; rings.append([along(q, n, f * k, t) for q, n in zip(P, N)])
    rings.insert(0, [(p[0] * (1 - 0.0009 / r), p[1] * (1 - 0.0009 / r), p[2]) for p in rings[0]])          # its edge lies 0.9 mm inside the body
    e = tip / c; near = max(-p[1] for p in rings[-1]) / c + 0.004; L = [near + (e - 0.0040 - near) * i / 7 for i in range(8)]
    for a in L: rings.append([pos(q, n, a, 0.0) for q, n in zip(P, N)])
    for d, i in ((0.0024, 0.0008), (0.0034, 0.0019), (0.0040, 0.0036), (0.00415, 0.0056)): rings.append([pos(q, n, e - 0.0040 + d, -i) for q, n in zip(P, N)])
    return skin("body", rings, m, root, cap1=True)

def single(ctx, root, mat):
    """Round body 48 mm, bar spout, paddle lever as its lid with a 1 mm seam under it."""
    m = ctx.mat(mat); gasket(ctx, 0.0163, (0, 0, 0), root); H = 0.1140; r = 0.0240
    b = bc.turned("body", [(0.0254, 0.0009), (0.0264, 0.0013), (0.0268, 0.0022), (0.0268, 0.0044), (0.0264, 0.0053), (0.0252, 0.0058), (0.0246, 0.0063), (0.0242, 0.0074), (r, 0.0092), (r, 0.0400), (r, 0.0760), (r, H - 0.0010), (r - 0.0003, H - 0.0003), (r - 0.0011, H), (0.0195, H), (0.0195, H + 0.0040)], mat=m, parent=root, n=80)
    j = hl.join([b, bar_spout(m, root)], "body"); ctx.hs(j, {"part": "body"}); d = math.radians(7.0); yo = 0.1180; zu = 0.0920 - yo * math.tan(d); u = (0, math.sin(d), -math.cos(d)); lip = 0.0024 + 0.0090; o = (0, -yo + u[1] * lip, zu + u[2] * lip)
    aerator(ctx, o, m, root, 0.0105, (7.0, 0, 0)); ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0070}, (0, o[1], o[2] - 0.0002), root)
    ctx.col(root, (0.048, 0.048, 0.114), (0, 0, 0.057)); ctx.col(root, (0.036, 0.110, 0.018), (0, -0.076, 0.0826), rot=(7, 0, 0))
    t = hl.lathe("lever_temp", [(0.0190, -0.0010), (0.0216, -0.0010), (0.0216, 0.0022), (0.0200, 0.0030)], (0, 0, H + 0.0008), ctx.mat("bath_fixtures_shadow"), root, 56); ctx.hs(t, {"part": "lever_temp", "joint": "rotary", "axis": "-z", "min": -48, "max": 48, "name": "water temperature", "feel": "faucet_lever"}); ctx.col(t, (0.040, 0.040, 0.004), (0, 0, 0.002))
    # the lid: round over the body, drawn out to a thin paddle that rises to the front
    N = 84; out = []
    def plan(d):
        P = []
        for i in range(N):
            a = 2 * PI * i / N; x, y = r * math.cos(a), r * math.sin(a); f = max(0.0, -math.sin(a)) ** 2.2
            P.append((x * (1 - 0.10 * f) - d * math.cos(a), y - 0.062 * f - d * math.sin(a) * 1.0))
        return P
    rise = lambda y: 0.0115 * max(0.0, (-y - 0.010) / 0.080) ** 1.25
    def lay(d, z, thin=0.0):
        Q = []
        for x, y in plan(d): q = max(0.0, min(1.0, (-y - 0.020) / 0.022)); q = q * q * (3 - 2 * q); Q.append((x, y, z + thin * q + rise(y)))
        return Q
    lid = 0.0150; R = [lay(0.0080, 0.0006, lid), lay(0.0030, 0.0002, lid), lay(0.0010, 0.0006, lid), lay(0.0, 0.0016, lid), lay(0.0, 0.0100, lid * 0.45), lay(0.0, 0.0185, 0.0008), lay(0.0005, 0.0200), lay(0.0018, 0.0213), lay(0.0040, 0.0220), lay(0.0090, 0.0223), lay(0.0150, 0.0224)]
    l = skin("lever", R, m, t, cap0=True, cap1=True, at=(0, 0, 0.0006)); hl.join([l, bc.set_screw(ctx, "lever", (0, r + 0.0001, 0.0070), l, (-90, 0, 0), 0.0016)], "lever"); ctx.hs(l, {"part": "lever", "joint": "rotary", "axis": "-x", "min": 0, "max": 22, "name": "faucet", "feel": "faucet_lever"}); ctx.col(l, (0.044, 0.044, 0.022), (0, 0, 0.012)); ctx.col(l, (0.036, 0.062, 0.010), (0, -0.056, 0.025), rot=(-9, 0, 0))
    for s, k in ((-1, "red"), (1, "blue")): hl.lathe("mark", [(0.0013, 0), (0.0013, 0.0003), (0, 0.0004)], (s * 0.0034, -math.sqrt((r + 0.0) ** 2 - 0.0034 ** 2) + 0.0002, H - 0.0150), ctx.mat("bath_fixtures_mark_" + k), root, 14, axis="y")

def build(ctx, seed=0, kind="widespread", mat="k_brass", handle="lever", patina=None, id=None, name="faucet"):
    root = ctx.root("faucet_bath"); ctx.hs(root, {"behavior": "faucet", "kind": "bath", "name": name, **({"id": id} if id else {})})
    if kind == "single": single(ctx, root, mat)
    else: widespread(ctx, root, mat, handle, mat == "k_brass" if patina is None else patina, seed)
    return root
