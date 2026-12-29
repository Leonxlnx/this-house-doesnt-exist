"""homes/trampoline: 14 ft family trampoline with pad, net and ladder (it stands behind the house next door). Origin: middle on the ground, the door of the net looks to -Y. params: lod 0 | 1."""
import homes_extras
META = {"id": "trampoline", "size": [4.55, 5.1, 2.7], "room": "ext_street"}
def build(ctx, lod=0, seed=0):
    m, cols = homes_extras.trampoline(lod, seed); root = ctx.root("trampoline"); m.obj(ctx, root, name="trampoline"); ctx.hs(root, {"soft": "trampoline"})
    for lo, hi in cols: ctx.col(root, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)])
    return root
