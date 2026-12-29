"""Nora's string of photos: cotton cord between two nails, small prints of a pocket printer on tiny wooden pegs. Origin: wall plane, middle between the nails at their height, front -Y.
span: distance of the nails, n: prints, sag. Each print hangs on its peg like a flap: touched, it swings; one peg is empty and one print has turned a little."""
from decor_common import *
META = {"id": "photo_string", "size": [1.16, 0.03, 0.34], "room": "f2_guest"}
W, H = 0.056, 0.085                                                 # 2.2 x 3.35 in, a pocket print with its white rim

def build(ctx, seed=0, span=1.12, sag=0.085, n=8, off=0.011):
    k = K(ctx, seed); root = ctx.root("photo_string"); r = k.r; f = lambda x: -sag * (1 - (2 * x / span) ** 2); steel = k.m("nickel_brushed")
    # the cord: a flat parabola (sag of 8 cm on 1.12 m: a catenary differs by less than a millimetre), wound round the nails, short ends hang down
    pts = [(-span / 2 + span * i / 28, -off, f(-span / 2 + span * i / 28)) for i in range(29)]; P = [hl.tube("cord", [(-span / 2 - 0.006, -off + 0.001, -0.052), (-span / 2 - 0.0035, -off, -0.018), *pts, (span / 2 + 0.0035, -off, -0.022), (span / 2 + 0.010, -off + 0.002, -0.075)], 0.0009, mat=k.m("liv_cord"), n=6)]
    for s in (-1, 1):
        x = s * span / 2; P.append(hl.cyl("nail", 0.0010, 0.0185, (x, 0.0005, 0.0012), steel, None, 0, 10, axis="y")); P.append(hl.cyl("head", 0.0026, 0.0011, (x, -0.0180, 0.0012), steel, None, 0.0003, 12, axis="y")); P.append(hl.tube("knot", [(x + 0.0022 * math.cos(a), -off - 0.0008 * math.sin(a), 0.0012 + 0.0022 * math.sin(a)) for a in [6.283 * i / 10 for i in range(10)]], 0.0009, mat=k.m("liv_cord"), n=5, closed=True))
    join_at([bake(p) for p in P], "string", root)
    xs, x = [], -span / 2 + 0.075                                       # unequal steps, never less than a print and a finger
    gaps = [r.uniform(0.85, 1.25) for _ in range(n)]; k_ = (span - 0.16 - 0.02) / sum(gaps)
    for g in gaps: xs.append(x); x += g * k_
    empty = n // 2 + 1; order = [0, 1, 5, 7, 4, 3, 8, 6, 2]
    for i, x in enumerate(xs):
        z = f(x); slope = math.degrees(math.atan(8 * sag * x / span ** 2)); pin = [hl.box("peg", (0.0036, 0.0021, 0.0250), (0, y, -0.0065), k.m("oak_furniture"), None, 0.0005, 1, seed=i) for y in (-0.0018, 0.0018)] + [hl.tube("spring", [(0, -0.0032, -0.0040), (0.0024, 0, -0.0034), (0, 0.0032, -0.0040), (-0.0024, 0, -0.0046)], 0.00055, mat=steel, n=4, closed=True)]
        e = hl.empty(f"print_{i}", (x, -off, z), root, (0, -slope * 0.7 + r.uniform(-2.2, 2.2), 0)); q = [bake(o) for o in pin]
        if i != empty:
            bow = r.uniform(0.002, 0.0055); nx, nz = 3, 5; u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(0, 1, nz + 1)); top = -0.0095; dx = r.uniform(-0.007, 0.007); tw = r.uniform(-0.004, 0.004)
            G = np.stack([u * W + dx, -(bow * (4 * v * (1 - v)) + tw * u * 2 * (1 - v)), top - H * (1 - v)], -1); a = sheet("front", G); k.art(a, f"m{order[i % len(order)]}", rect=(dx - W / 2, dx + W / 2, top - H, top), faces=lambda m, c: np.ones(len(m), bool)); b = sheet("back", G[:, ::-1] + [0, 0.0003, 0]); k.c(b, "offwhite"); q += [a, b]
            ctx.col(e, (W, 0.0030, H - 0.012), (dx, -0.0030, top - H / 2 - 0.004)); ctx.hs(e, {"joint": "hinge", "axis": "-x", "min": 0, "max": 62, "feel": "lid", "mass": 0.004, "friction": 0.001, "damping": 0.004, "name": "photo"})
        else: ctx.hs(e, {"id": f"peg_{i}"})
        join_at([bake(o) for o in q], "print", e)
    return root
