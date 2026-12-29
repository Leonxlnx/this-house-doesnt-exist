"""Two more throw pillows. kind: lumbar (long, plum velvet, 0.55 x 0.30, knife edge) | round (plum or ochre velvet, 0.38 across, pleats to a covered button). Prop, lies flat, the MIDDLE is the origin (as living/pillow), half height = LOFT[kind] / 2; the layout leans it.
lumbar is a real cloth simulation (two cloths sewn and blown up, fallen on the floor) with a cache in _data; until somebody runs DECOR_SIM=1 the hand-shaped one is used."""
from decor_common import *
META = {"id": "pillow", "size": [0.55, 0.30, 0.13], "room": "f2_guest"}
SIZE = {"lumbar": (0.55, 0.30), "round": (0.38, 0.38)}; LOFT = {"lumbar": 0.130, "round": 0.115}

def _sim(w, d):
    o = softbox("pillow_sim", (w, d, 0.030), 0.012, 0.018, 2); fl = hl.grid("ground", 1.0, 0.8, 40, 32, None, (0, 0, -0.10), None, None, 0.02); hl.cloth(o, (fl,), None, frames=54, quality=9, mass=0.35, stiffness=16, bending=0.6, self_col=False, pressure=3.2, shrink=0.02, thickness=0.003); hl.delete(fl); c = coords(o); return set_coords(o, c - [0, 0, (c[:, 2].max() + c[:, 2].min()) / 2])

def _round(k, seed, m, n=48, rings=11):
    R, H = 0.190, LOFT["round"]; V, F, UV = [], [], []; per = 16
    for s in (1, -1):
        b = len(V)
        for j in range(rings + 1):
            q = j / rings; rr = R * q ** 0.8
            for i in range(n):
                a = 2 * math.pi * i / n; z = H / 2 * (1 - q ** 5.0) ** 0.55 * (1 - 0.62 * math.exp(-(rr / 0.034) ** 2)); pl = 0.0042 * math.cos(per * a + 0.8 * math.sin(3 * a + seed)) * math.sin(math.pi * min(q * 1.02, 1)) ** 0.7 * (1 - 0.6 * q); V.append((rr * math.cos(a) * (1 + 0.012 * math.sin(3 * a + seed)), rr * math.sin(a), s * (max(z, 0.0015) + pl)))
        for j in range(rings):
            for i in range(n): c = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)][::s]; F.append([b + x * n + y % n for x, y in c]); UV += [(R * (x / rings) ** 0.8 * math.cos(2 * math.pi * y / n), R * (x / rings) ** 0.8 * math.sin(2 * math.pi * y / n)) for x, y in c]
    P = [np_mesh("round", np.array(V), F, UV, m, None), hl.tube("piping", [(R * 1.002 * math.cos(2 * math.pi * i / 60) * (1 + 0.012 * math.sin(6 * math.pi * i / 60 + seed)), R * 1.002 * math.sin(2 * math.pi * i / 60), 0) for i in range(60)], 0.0036, mat=m, n=6, closed=True)]
    return P + [hl.sphere("button", 0.0125, (0, 0, s * (H / 2 * 0.38 + 0.0020)), m, None, 14, (1, 1, 0.45)) for s in (1, -1)]

def build(ctx, seed=0, kind="lumbar", color="plum"):
    k = K(ctx, seed); root = ctx.root("pillow_" + kind); m = k.m({"plum": "decor_velvet_plum", "ochre": "liv_velvet_ochre"}[color]); w, d = SIZE[kind]
    if kind == "round": join_at([bake(p) for p in _round(k, seed, m)], "pillow_body", root)
    else:
        def hand(): V, F, UV, rim = plump(w, d, LOFT[kind], 30, seed + 3, full=0.50, pull=0.042, slump=0.12); o = np_mesh("lumbar", V, F, UV, m, None); return o
        o = simulated("lumbar", lambda: _sim(w, d), m, root, stand_in=hand); o.name = "pillow_body"
    h = LOFT[kind] * 0.80; k.cols(root, ((w * 0.90, d * 0.80, h * 0.55), (0, 0, 0)), ((w * 0.62, d * 0.55, h), (0, 0, 0))); ctx.hs(root, {"prop": True, "mass": 0.55, "mat": "fabric", "collider": "compound", "name": "pillow"}); return root
