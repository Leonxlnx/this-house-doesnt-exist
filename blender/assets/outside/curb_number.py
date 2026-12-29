"""House number sprayed on the face of the curb, white block and black stencil, so that ambulance and pizza find the house at night. Children of the school paint them for five dollars, not everybody has one.
build(ctx, no="418" | "414" | "415" | "419", s=station of its middle, side=1 (north) | -1 (south)). World metres: place it at (0, 0, 0). It follows the profile of site_curb.FULL, 0.8 mm in front of the concrete."""
import numpy as np
import site_common as S
import site_curb as C
META = {"id": "curb_number", "size": [0.28, 0.03, 0.12], "room": "ext_street"}
CELL = {"418": 0, "414": 1, "415": 2, "419": 3}

def build(ctx, no="418", s=0.0, side=1, seed=0):
    root = ctx.root("curb_number"); M = S.Mesh(); z = np.array([-0.881, -0.870, -0.849, -0.828, -0.806, -0.785, -0.770]); f = C.FULL[3:8]; d = np.interp(z, f[:, 1], f[:, 0]) - 0.0008; x = np.linspace(-0.14, 0.14, 3)
    M.patch(np.stack([np.repeat(s + side * x[:, None], len(z), 1), np.repeat((S.MID + side * d)[None], 3, 0), np.repeat(z[None], 3, 0)], 2), CELL[str(no)], "site_curb_no", grid=(2, 2)); S.obj(ctx, M, "curb_number", root, shadow=False); return root
