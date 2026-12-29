"""homes/fence_cedar: 6 ft cedar privacy fence along +X from the origin. Good side +Y, posts and rails on the -Y side. params: length, height, profile [[x, z], ...], nails (heads on the good side), end0 / end1 (post at the ends), lod."""
import homes_fence
META = {"id": "fence_cedar", "size": [10, 0.15, 1.83], "room": "ext_yard"}
def build(ctx, length=10.0, height=1.829, profile=None, seed=0, lod=0, nails=False, end0=True, end1=True):
    m, cols = homes_fence.cedar(length, height, profile, seed, lod, nails, end0=end0, end1=end1); root = ctx.root("fence_cedar"); m.obj(ctx, root, name="fence_cedar")
    for lo, hi in cols: ctx.col(root, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)])
    return root
