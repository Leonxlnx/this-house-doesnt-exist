"""Coasters, n lie in a crooked pile. kind: cork (round), print (glazed tile, art 0..1), felt (round, dark or light). Every coaster is a prop."""
from small_home_common import *
META = {"id": "coasters", "size": [0.1, 0.1, 0.02], "room": "f1_living"}

def build(ctx, seed=0, kind="cork", n=1, art=None):
    root = ctx.root("coasters"); k = Kit(ctx, seed); z = 0; h = {"cork": 0.0048, "print": 0.0062, "felt": 0.0032}[kind]
    for i in range(n):
        if kind == "print":
            P = [k.c(hl.extrude("tile", hl.rounded_rect(0.098, 0.098, 0.006, 4), h - 0.0012, (0, 0, 0.0012), None, None, 0.0011, 2), "offwhite"), k.pic(k.c(hl.extrude("pad", hl.rounded_rect(0.090, 0.090, 0.005, 2), 0.0012, (0, 0, 0), None, None, 0), "tan"), "cork", "-z")]; a = (seed + i if art is None else art + i) % 2; k.pic(P[0], f"coaster{a}", "z", rect=(-0.049, 0.049, -0.049, 0.049), limit=0.8); mass, mat = 0.105, "ceramic"
        else:
            r = 0.050 if kind == "cork" else 0.0505; o = hl.lathe("disc", [(0, 0), (r - 0.0009, 0), (r, 0.0009), (r, h - 0.0009), (r - 0.0009, h), (0, h)], n=36); mass, mat = (0.012, "cardboard") if kind == "cork" else (0.009, "fabric")
            if kind == "cork": k.pic(o, "cork", "z", rect=(-r, r, -r, r), faces=lambda n, c: n[:, 2] > 0.5); k.pic(o, "cork", "-z", faces=lambda n, c: n[:, 2] < -0.5); k.wrap(o, "cork", 0, 0.05, faces=lambda n, c: np.abs(n[:, 2]) <= 0.5); c = coords(o); c[:, 2] += 0.0010 * (np.hypot(c[:, 0], c[:, 1]) / r) ** 2 * (c[:, 0] / r) ** 2; set_coords(o, c)          # damp cork cups a little
            else: k.scrap(o, "suede1" if (seed + i) % 2 == 0 else "suede0", 0.10)
            P = [o]
        j = 0 if i == 0 else 0.006; k.child(root, P, f"coaster_{i}", mass, mat, (k.r.uniform(-j, j), k.r.uniform(-j, j), z), (0, 0, k.r.uniform(-20, 20) if kind == "print" and i else k.r.uniform(0, 360) if kind != "print" else 0), "coaster", breakable=kind == "print"); z += h + GAP + (0.0011 if kind == "cork" else 0)
    return root
