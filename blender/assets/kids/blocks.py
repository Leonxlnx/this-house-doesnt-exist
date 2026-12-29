"""Wooden blocks. kind: cube (letter block of 45 mm, printed on six sides, seed picks the letters; first="S" puts a letter to the front), plank (140 x 35 x 17), brick (70 x 35 x 35), pillar (round, 35 x 70), arch (105 x 35 x 52, opening 52), roof (wedge 70 x 35 x 35), half (half round 70 x 35 x 35).
paint: None = bare beech, or pred, pblue, pyellow, pgreen, porange. Every block is a prop on its flattest side; side=True lays a pillar down (it rolls)."""
from kid_common import *
META = {"id": "blocks", "size": [0.045, 0.045, 0.045], "room": "f2_kid"}
S = 0.045; FACES = [n for n in MINE if n.startswith("f_")]; RHO = 640                       # basswood and beech, kg/m3

def cube(ctx, k, root, first=None, **_):
    o = k.c(hl.box("cube", (S, S, S), (0, 0, S / 2), None, None, 0.0022, 3), "kbeech"); L = k.r.sample(FACES, 6); L = [f"f_{first}"] + [f for f in L if f != f"f_{first}"] if first else L
    for look, f in zip(("-y", "x", "y", "-x", "z", "-z"), L): k.pic(o, f, look, limit=0.80, turn=0 if look[-1] != "z" else k.r.randrange(4))
    return k.one(root, [o], "letter_block", RHO * S ** 3, "wood", "letter block", cols=[((S, S, S), (0, 0, S / 2 + GAP))])

def _block(k, root, o, name, vol, paint, collider="hull", cols=(), **more):
    if paint: k.c(o, paint)
    else: k.beech(o, k.seed)
    return k.one(root, [o], name, RHO * vol, "wood", "wooden block", collider, cols, **more)
def plank(ctx, k, root, paint=None, **_): return _block(k, root, hl.box("plank", (0.140, 0.035, 0.017), (0, 0, 0.0085), None, None, 0.0018, 2), "plank", 0.140 * 0.035 * 0.017, paint, cols=[((0.140, 0.035, 0.017), (0, 0, 0.0085 + GAP))])
def brick_(ctx, k, root, paint=None, **_): return _block(k, root, hl.box("brick", (0.070, 0.035, 0.035), (0, 0, 0.0175), None, None, 0.0020, 2), "wood_brick", 0.070 * 0.035 * 0.035, paint, cols=[((0.070, 0.035, 0.035), (0, 0, 0.0175 + GAP))])
def pillar(ctx, k, root, paint=None, side=False, **_):
    o = hl.cyl("pillar", 0.0175, 0.070, (0, 0, 0), None, None, 0.0018, 32)
    if side: bake(o); o.data.transform(Matrix.Translation((0, 0.035, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")); o.data.update()
    return _block(k, root, o, "pillar", 0.070 * math.pi * 0.0175 ** 2, paint, "cylinder" if not side else "hull", rolls=True)
def arch(ctx, k, root, paint=None, **_):
    r = 0.026; w, h = 0.105, 0.052; pts = [(-w / 2, 0), (-r, 0)] + [(-r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.pi, 15)[1:-1]] + [(r, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]; o = hl.extrude("arch", [(float(a), float(b)) for a, b in pts], 0.035, (0, 0.0175, 0), None, None, 0.0016, 2, plane="xz")
    s = (w / 2 - r); return _block(k, root, o, "arch", (w * h - math.pi * r * r / 2) * 0.035, paint, cols=[((s, 0.035, h), (q * (r + s / 2), 0, h / 2 + GAP)) for q in (-1, 1)] + [((2 * r, 0.035, h - r), (0, 0, r + (h - r) / 2 + GAP))])
def roof(ctx, k, root, paint=None, **_): return _block(k, root, hl.extrude("roof", [(-0.035, 0), (0.035, 0), (0, 0.035)], 0.035, (0, 0.0175, 0), None, None, 0.0016, 2, plane="xz"), "roof_block", 0.035 ** 3, paint)
def half(ctx, k, root, paint=None, **_): return _block(k, root, hl.extrude("half", [(float(0.035 * math.cos(a)), float(0.035 * math.sin(a))) for a in np.linspace(0, math.pi, 19)], 0.035, (0, 0.0175, 0), None, None, 0.0016, 2, plane="xz"), "half_block", math.pi * 0.035 ** 2 / 2 * 0.035, paint, rolls=True)

build = assembler({"cube": cube, "plank": plank, "brick": brick_, "pillar": pillar, "arch": arch, "roof": roof, "half": half}, "block_")
