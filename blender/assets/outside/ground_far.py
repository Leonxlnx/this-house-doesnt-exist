"""Land at the horizon: a ring below everything, dark like woods in the distance. build(ctx, r0, r1, z)."""
import numpy as np
import site_common as S
META = {"id": "ground_far", "size": [900, 900, 0.1], "room": "ext_street"}
def build(ctx, r0=60.0, r1=480.0, z=-1.10, seed=0):
    root = ctx.root("ground_far"); M = S.Mesh(); r = np.array([r0, 130.0, 230.0, r1]); M.lathe([(q, z - 0.004 * max(q - 200, 0)) for q in r[::-1]], "site_woods", 48); S.obj(ctx, M, "ground_far", root, planar=True, shadow=False); return root
