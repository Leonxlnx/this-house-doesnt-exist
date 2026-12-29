"""What was spilled, trodden and burnt: one flat mesh per surface. kind:
marks   marks = [[cell, w, h, x, y, degrees, layer], ...] in metres round the origin, o = [x, y, z] world place of the origin, surface = patio | drive | turf (follows the visible ground). Cells of ink.json: bare straw drips scorch waterline dust footprints wet rustrun feet.
crumbs  soil and gravel kicked out under a swing: n crumbs in r metres, o and surface as above
layer 0..3 lifts a mark by 0.8 mm over the one below; the stains of site_* reach 3.2 mm, the chalk lies at 3.8 mm and higher."""
from yard_kit import *
META = {"id": "yard_marks", "size": [1.0, 1.0, 0.01], "room": "ext_yard"}
LIFT = {"patio": 0.0033, "drive": 0.0033, "turf": 0.0060}
def ground(surface, o):
    f = {"patio": lambda x, y: np.full(np.shape(x), S.PATIO_Z), "drive": S.drive_z, "turf": lambda x, y: S.ground(x, y) + S.uneven(x, y)}[surface]; return lambda x, y: f(np.asarray(x, float) + o[0], np.asarray(y, float) + o[1]) - o[2]

def marks(ctx, seed=0, marks=(("wet", 0.6, 0.5, 0, 0, 0, 0),), o=(0, 0, S.PATIO_Z), surface="patio"):
    root = ctx.root("yard_marks"); M = Y(); f = ground(surface, o); step = 0.22 if surface == "turf" else 9.0
    for c, w, h, x, y, rz, layer in marks: M.mark(c, w, h, (x, y, 0), rz, LIFT[surface] + 0.0008 * layer, f, max(1, int(w / step + 0.99)), max(1, int(h / step + 0.99)))
    M.done(ctx, "yard_marks", root); return root

def crumbs(ctx, seed=0, n=40, r=0.5, o=(0, 0, 0), surface="turf", mat="site_soil"):
    root = ctx.root("yard_crumbs"); M = Y(); g = rng("crumbs", seed); f = ground(surface, o)
    for i in range(n):
        a, d, s = g.uniform(0, TAU), r * math.sqrt(g.uniform(0.05, 1)), g.uniform(0.006, 0.020) * (1 if g.random() < 0.85 else 1.6); x, y = d * math.cos(a), d * math.sin(a); q = S.Mesh(); q.box((s, s * g.uniform(0.7, 1), s * 0.7), (0, 0, 0), "x", s * 0.22); V, Fs, Us, _, _ = q.parts[0]; M.add(V * g.uniform(0.86, 1.1, V.shape), Fs, Us, mat, M=move((x, y, float(f(x, y)) + s * 0.24), rz=g.uniform(0, 360), rx=g.uniform(-25, 25)), sharp=70)
    M.done(ctx, "yard_crumbs", root); return root

build = assembler({"marks": marks, "crumbs": crumbs})
