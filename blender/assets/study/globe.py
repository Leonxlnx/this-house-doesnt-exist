"""Table globe, ball 0.26 m, 0.335 m high: ball in twelve printed gores on a tilted axis (23.4 degrees), flat brass meridian from pole to pole, turned walnut foot.
Origin: middle of the foot; the axis leans to +X. Part "ball" (origin in its middle, local z = axis) is turned by app/src/behaviors/globe.js."""
import math
import numpy as np
from mathutils import Matrix
import hl
from study_common import join_at, np_mesh, ringed
import lean
META = {"id": "globe", "size": [0.29, 0.26, 0.335], "room": "f1_study"}
R, RR, T = 0.130, 0.1385, math.radians(23.4)
C = (0.0, 0.0, 0.0520 + RR + 0.0030)

@lean.on
def build(ctx, seed=0, turn=-105.0):
    root = ctx.root("globe"); wood, br = ctx.mat("study_walnut"), ctx.mat("study_brass"); s, c = math.sin(T), math.cos(T); P = []
    foot = hl.catmull([(0.0740, 0.0060), (0.0760, 0.0110), (0.0735, 0.0160), (0.0640, 0.0185), (0.0520, 0.0205), (0.0320, 0.0250), (0.0200, 0.0330), (0.0165, 0.0400), (0.0185, 0.0445), (0.0190, 0.0480)], 3)
    P.append(hl.lathe("foot", [(0, 0.0020), (0.0700, 0.0020), (0.0732, 0.0034)] + foot + [(0.0175, 0.0505), (0, 0.0510)], mat=wood, n=48)); P.append(hl.cyl("felt", 0.0690, 0.0022, (0, 0, 0), ctx.mat("study_felt_green"), None, 0.0004, 48)); P.append(ringed(hl.lathe("ferrule", [(0.0172, 0), (0.0180, 0.0008), (0.0176, 0.0030), (0.0110, 0.0046), (0.0085, 0.0070), (0, 0.0072)], (0, 0, 0.0498), br, None, 32)))
    # meridian: from the south pole below the ball to the north pole, engraved edge lines are left to the material
    path = []
    for i in range(49): a = math.pi * (i / 48 * 1.03 - 0.015); u, w = -math.cos(a) * RR, math.sin(a) * RR; path.append((C[0] + s * u + c * w, 0, C[2] + c * u - s * w))
    P.append(hl.sweep("meridian", path, hl.rounded_rect(0.0030, 0.0115, 0.0007, 2), mat=br, up=(0, 1, 0)))
    M = Matrix.Translation(C) @ Matrix.Rotation(T, 4, "Y")
    for k in (-1, 1): o = hl.cyl("pin", 0.0022, 0.0120, (0, 0, R - 0.0005 if k > 0 else -R - 0.0115), br, None, 0.0003, 12); o.data.transform(M @ Matrix.Translation(o.location)); o.location = (0, 0, 0); o.data.update(); P.append(o)
    o = ringed(hl.lathe("finial", [(0.0058, 0), (0.0062, 0.0014), (0.0042, 0.0030), (0.0056, 0.0062), (0.0050, 0.0092), (0.0024, 0.0110), (0, 0.0113)], (0, 0, 0), br, None, 20)); o.data.transform(M @ Matrix.Translation((0, 0, RR + 0.0012))); o.data.update(); P.append(o); join_at(P, "globe_stand", root)
    # ball: longitude round, latitude along; the picture is drawn for u = 0 at 180 degrees west
    nu, nv = 72, 36; V, F, U = [], [], []
    for j in range(nv + 1):
        la = math.pi * (j / nv - 0.5)
        for i in range(nu): lo = 2 * math.pi * i / nu; V.append((R * math.cos(la) * math.cos(lo), R * math.cos(la) * math.sin(lo), R * math.sin(la)))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu; q = [(a, i / nu, j / nv), (b, (i + 1) / nu, j / nv), (b + nu, (i + 1) / nu, (j + 1) / nv), (a + nu, i / nu, (j + 1) / nv)]
            if j == 0: q = [q[0], q[2], q[3]]
            elif j == nv - 1: q = [q[0], q[1], q[2]]
            F.append(tuple(x[0] for x in q)); U += [(x[1], x[2]) for x in q]
    ball = np_mesh("ball", np.array(V), F, U, ctx.mat("study_globe"), None, angle=80); caps = [hl.cyl("cap", 0.0075, 0.0016, (0, 0, R - 0.0008), br, None, 0.0005, 24), hl.cyl("cap", 0.0075, 0.0016, (0, 0, -R - 0.0008), br, None, 0.0005, 24)]
    b = join_at([ball] + caps, "globe_ball", root, C); b.rotation_euler = (Matrix.Rotation(T, 4, "Y") @ Matrix.Rotation(math.radians(turn), 4, "Z")).to_euler(); ctx.hs(b, {"part": "ball", "r": R})
    ctx.col(root, (0.108, 0.108, 0.050), (0, 0, 0.025)); ctx.col(root, (0.205, 0.205, 0.205), C); ctx.col(root, (0.255, 0.110, 0.110), C); ctx.col(root, (0.110, 0.255, 0.110), C); ctx.col(root, (0.110, 0.110, 0.255), C)
    ctx.hs(root, {"prop": True, "mass": 1.6, "mat": "wood", "collider": "compound", "name": "globe", "behavior": "globe"}); return root
