"""Stone top of the laundry run with the cut-out for the undermount sink, a low splash on the wall, the end splash, and the cover of the floor register in the toe kick.
Origin: wall plane at the middle of the sink, on the floor, front -Y (in the room rot 180, so local +x is west). x0, x1: ends of the top. Top z 0.92, front edge y -0.66.
sink = (width, depth, middle y) of the cut-out; register: x of the register cover or null; wall_end: which end stands against a wall (1 = +x)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc
META = {"id": "counter", "size": [2.61, 0.66, 1.02], "room": "f1_laundry"}
D, T = 0.660, 0.040

def build(ctx, seed=0, x0=-0.470, x1=2.140, sink=(0.700, 0.420, -0.345), register=0.0, kick_y=-0.549, wall_end=1, register_w=0.300):
    root = ctx.root("counter"); sw, sd, sy = sink; m = ctx.mat("k_quartz")
    hole = [(x, y + sy) for x, y in hl.rounded_rect(sw, sd, 0.022, 5)]; z0 = kc.BASE_H + 0.0002
    hl.extrude("top", [(x0, -D), (x1, -D), (x1, -0.0004), (x0, -0.0004)], T - 0.0002, (0, 0, z0), m, root, 0.0022, 3, plane="xy", holes=[hole], grain="x", seed=4)
    h = 0.100; t = 0.020; hl.box("splash", (x1 - x0, t, h), ((x0 + x1) / 2, -t / 2 - 0.0004, kc.COUNTER_Z + h / 2 + 0.0003), m, root, 0.0016, grain="x", seed=5)
    if wall_end: hl.box("end_splash", (t, D - t - 0.012, h), ((x1 if wall_end > 0 else x0) - wall_end * (t / 2 + 0.0004), -(D - 0.012 + t) / 2 - 0.0004, kc.COUNTER_Z + h / 2 + 0.0003), m, root, 0.0016, grain="y", seed=6)
    hl.box("caulk", (x1 - x0 - 0.002, 0.003, 0.003), ((x0 + x1) / 2, -t - 0.0010, kc.COUNTER_Z + 0.0008), ctx.mat("laundry_mud_front"), root, 0.0010, grain="x")
    if register is not None: lm.toe_grille(ctx, "register", register_w, 0.080, (register, kick_y, 0.0500), root)
    y1, y0 = sy + sd / 2, sy - sd / 2; zc = z0 + T / 2
    for a, b, c, d in ((x0, -sw / 2, -D, 0), (sw / 2, x1, -D, 0), (-sw / 2, sw / 2, -D, y0), (-sw / 2, sw / 2, y1, 0)): ctx.col(root, (b - a, d - c, T), ((a + b) / 2, (c + d) / 2, zc))
    ctx.col(root, (x1 - x0, t, h), ((x0 + x1) / 2, -t / 2, kc.COUNTER_Z + h / 2))
    if wall_end: ctx.col(root, (t, D, h), ((x1 if wall_end > 0 else x0) - wall_end * t / 2, -D / 2, kc.COUNTER_Z + h / 2))
    ctx.hs(root, {"name": "counter", "body": "static", "mat": "stone"}); return root
