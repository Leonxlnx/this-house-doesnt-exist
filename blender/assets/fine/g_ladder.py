"""Rolling library ladder of the study: oak, nine treads, hung with two brass hooks on a brass rail that runs along the front of the bookcase, brass castors with rubber tyres. Origin: wall plane at the floor, middle of the
bookcase (study/bookcase_wall); front -Y. The ladder stands at x = at and rolls from there to the left by `run` metres. Params: at, run, y, z (axis of the rail), span (half length of the rail), posts (x of the brackets)."""
import math
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at
import lean
META = {"id": "g_ladder", "size": [4.40, 0.90, 2.50], "room": "f1_study"}
A = 10.0; W = 0.420; R = 0.0110                                        # lean in degrees, width, radius of the rail

@lean.on
def build(ctx, seed=0, at=1.320, run=1.90, y=-0.346, z=2.400, span=2.175, posts=(-2.168, -1.320, -0.440, 0.440, 1.320, 2.168), face=-0.300):
    root = ctx.root("library_ladder"); oak, br = ctx.mat("liv_oak"), ctx.mat("study_brass_satin"); P = [hl.cyl("rail", R, 2 * span, (-span, y, z), br, None, 0.001, 18, axis="x")]
    P += [hl.sphere("stop", 0.0155, (s * (span + 0.004), y, z), br, None, 14) for s in (-1, 1)]
    for x in posts: P.append(hl.lathe("rose", [(0, 0), (0.0185, 0), (0.0190, 0.0010), (0.0185, 0.0034), (0.0085, 0.0050), (0.0066, 0.0080), (0.0066, face - y - R + 0.002), (0, face - y - R + 0.002)], (x, face, z), br, None, 18, axis="y")); P += [hl.screw(ctx, "screw", 0.0022, (x, face - 0.0036, z + s * 0.0125), br) for s in (-1, 1)]
    join_at(P, "ladder_rail", root); ctx.col(root, (2 * span, 0.022, 0.022), (0, y, z))
    # ladder: its own frame, u = along the sides from the floor, everything leans by A to the wall
    a = math.radians(A); sa, ca = math.sin(a), math.cos(a); depth, t = 0.072, 0.024; yt = y - R - 0.0065 - depth / 2 / ca; y0 = yt - z * sa / ca; pt = lambda u, n=0.0: (y0 + u * sa - n * ca, u * ca + n * sa)          # n = out to the room
    L = (z + 0.085) / ca; Q = []; foot = 0.034; hx = W / 2 - t / 2
    for s in (-1, 1):
        c = pt((L + foot) / 2); Q.append(hl.box("side", (t, depth, L - foot), (s * hx, *c), oak, None, 0.0040, 2, (-A, 0, 0), grain="z", seed=seed + 3 + s))
        # hook: brass plate on the back of the side, over the rail and down in front of it
        h = [(y - R - 0.0045, z - 0.075), (y - R - 0.0045, z + 0.004)] + [(y - (R + 0.0045) * math.cos(q), z + 0.004 + (R + 0.0030) * math.sin(q)) for q in (0.6, 1.2, 1.8, 2.4, 3.0)] + [(y + R + 0.0045, z - 0.004)]
        Q.append(hl.sweep("hook", [(s * hx, q, w) for q, w in h], [(-0.0105, -0.0014), (0.0105, -0.0014), (0.0105, 0.0014), (-0.0105, 0.0014)], mat=br, up=(0, 1, 0.01), smooth_angle=50)); Q += [hl.screw(ctx, "screw", 0.0026, (s * hx, y - R - 0.0062, z - q), br) for q in (0.030, 0.058)]
        # castor: fork and wheel
        w = pt(0.0); Q.append(hl.cyl("tyre", 0.0300, 0.0120, (s * hx - 0.006, w[0], 0.0302), ctx.mat("liv_rubber"), None, 0.0030, 26, axis="x")); Q.append(hl.cyl("hub", 0.0165, 0.0150, (s * hx - 0.0075, w[0], 0.0302), br, None, 0.0010, 18, axis="x")); Q.append(hl.cyl("axle", 0.0045, 0.0270, (s * hx - 0.0135, w[0], 0.0302), br, None, 0.0006, 8, axis="x"))
        Q += [hl.box("fork", (0.0026, 0.026, 0.062), (s * hx + e * 0.0108, w[0] + 0.004, 0.0530), br, None, 0.0006, 1, (-A, 0, 0)) for e in (-1, 1)]; q = pt(foot + 0.004); Q.append(hl.box("shoe", (t + 0.0026, depth * 0.62, 0.014), (s * hx, *q), br, None, 0.0012, 1, (-A, 0, 0)))
    for i in range(8):
        zz = 0.255 + i * 0.272; u = zz / ca; c = pt(u); d = 0.098 - 0.002 * i; Q.append(hl.box("tread", (W - 2 * t + 0.010, d, 0.022), (0, c[0] - 0.008, zz), oak, None, 0.0038, 2, grain="x", seed=seed + 11 + i)); Q += [hl.cyl("plug", 0.0042, 0.0010, (s * (W / 2 + (0 if s > 0 else 0.0010)), c[0] - 0.004, zz), ctx.mat("liv_walnut"), None, 0, 10, axis="x") for s in (-1, 1)]
    c = pt(L - 0.030); Q.append(hl.box("head", (W - 2 * t + 0.010, 0.022, 0.060), (0, *c), oak, None, 0.0036, 2, (-A, 0, 0), grain="x", seed=seed + 31))
    o = join_at(Q, "ladder", root, (at, 0, 0)); ctx.hs(o, {"joint": "slide", "axis": "-x", "min": 0, "max": run, "name": "library ladder", "feel": "generic", "mass": 9})
    for s in (-1, 1): c = pt(L / 2); ctx.col(o, (t + 0.006, depth, L - 0.01), (s * hx, *c), (-A, 0, 0))
    for i in range(8): zz = 0.255 + i * 0.272; c = pt(zz / ca); ctx.col(o, (W - 2 * t, 0.09, 0.022), (0, c[0] - 0.006, zz))
    return root
