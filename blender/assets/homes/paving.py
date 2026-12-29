"""homes/paving: driveway or walk of a neighbour, poured in slabs, from the origin to -Y. params: width, profile [[distance, height], ...], bay (length of a slab), across (slabs side by side), lod."""
import homes_fence
META = {"id": "paving", "size": [3, 8, 0.4], "room": "ext_street"}
def build(ctx, width=3.0, profile=((0, 0), (8, -0.3)), bay=2.4, across=1, seed=0, lod=0):
    m, cols = homes_fence.paving(width, [list(p) for p in profile], bay, across, seed, lod); root = ctx.root("paving"); m.obj(ctx, root, name="paving")
    for lo, hi in cols: ctx.col(root, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)])
    return root
