"""Tennis ball on a mason line from the garage ceiling: where the windshield touches it, the car stands right. Origin = the screw eye in the ceiling, everything hangs below it.
up = metres from the ceiling to the middle of the ball. hs "tether": the ball stays on its line (behaviors/tumble.js); only the ball has a collider, a line of 2 mm would only catch people."""
from small_home_common import *
from mathutils import Quaternion
import balls
META = {"id": "lo_ball", "size": [0.067, 0.067, 1.83], "room": "garage"}

def build(ctx, up=1.796, seed=0, **_):
    k = Kit(ctx, 9 + seed); root = ctx.root("lo_ball"); R = 0.0333; r = k.r
    felt = k.scrap(balls.cube_sphere("felt", R, 7), "tennis", 0.0335); seam = k.c(hl.sweep("seam", [tuple(p) for p in balls.seam_curve(R - 0.00015)], hl.rounded_rect(0.0026, 0.0010, 0.0003, 1), closed=True, up=(0, 0, 1)), "white")
    ball = hl.join([felt, balls._flat_seam(seam, R)], "ball"); ball.data.transform(Matrix.Translation((0, 0, -up)) @ Quaternion((0.62, 0.31, -0.55, 0.46)).normalized().to_matrix().to_4x4()); ball.data.update(); ctx.col_hull(ball, root, 40)
    # the line went through the ball with a nail, knot on top; the end was never cut off
    z0, z1 = -0.0132, -up + R - 0.0010; line = [(0, 0, z0)] + [(r.uniform(-0.0006, 0.0006), r.uniform(-0.0006, 0.0006), z0 + (z1 - z0) * i / 9) for i in range(1, 9)] + [(0, 0, z1)]; P = [k.c(hl.sweep("line", line, hl.circle(0.0009, 5), up=(0, 1, 0), caps=False), "white")]
    for z, q in ((z1 + 0.0030, 0.0032), (z0 - 0.0040, 0.0027)): o = balls.cube_sphere("knot", q, 2); o.data.transform(Matrix.Translation((0, 0, z))); P.append(k.c(o, "white"))
    P.append(k.c(hl.sweep("end", [(0, 0, z0 - 0.0040), (0.0060, 0.0020, z0 - 0.0090), (0.0085, 0.0045, z0 - 0.0230), (0.0070, 0.0060, z0 - 0.0480)], hl.circle(0.0008, 4), up=(0, 1, 0)), "white"))
    eye = [(0.0060 * math.sin(a), 0, -0.0082 + 0.0060 * math.cos(a)) for a in (2 * math.pi * i / 14 for i in range(14))]; P += [k.c(hl.sweep("eye", eye, hl.circle(0.0011, 6), closed=True, up=(0, 1, 0)), "silver"), k.c(hl.sweep("shank", [(0, 0, 0.0010), (0, 0, -0.0024)], hl.circle(0.0012, 6), up=(0, 1, 0)), "silver")]
    join_at([ball, *P], "parking_ball", root)
    ctx.hs(root, {"prop": True, "mass": 0.061, "mat": "rubber", "name": "parking ball", "friction": 0.6, "restitution": 0.72, "hang": [0, 0, 0], "tether": True, "com": [0, 0, round(-up, 4)]}); return root
