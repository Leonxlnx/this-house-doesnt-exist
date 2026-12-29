"""homes/fence_white: white vinyl fence along +X from the origin, the same from both sides. params: length, height, style privacy | picket, profile [[x, z], ...], end0 / end1, lod."""
import homes_fence
META = {"id": "fence_white", "size": [10, 0.15, 1.95], "room": "ext_yard"}
def build(ctx, length=10.0, height=1.83, style="privacy", profile=None, seed=0, lod=0, end0=True, end1=True):
    m, cols = homes_fence.white(length, height, profile, seed, lod, style, end0=end0, end1=end1); root = ctx.root("fence_white"); m.obj(ctx, root, name="fence_white")
    for lo, hi in cols: ctx.col(root, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)])
    return root
