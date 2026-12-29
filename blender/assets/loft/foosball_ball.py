"""Foosball, 34 mm, white, slightly rough. Origin = middle of the ball."""
import hl
from loft_common import *
META = {"id": "foosball_ball", "size": [0.0344, 0.0344, 0.0344], "room": "f3_loft"}
def build(ctx, seed=0):
    root = ctx.root("foosball_ball"); one([hl.sphere("ball_mesh", 0.0172, (0, 0, 0), ctx.mat("loft_foos_ball"), None, 28)], "ball_mesh", root); ctx.hs(root, {"prop": True, "mass": 0.024, "mat": "plastic", "collider": "sphere", "behavior": "foosball_ball", "name": "foosball"}); return root
