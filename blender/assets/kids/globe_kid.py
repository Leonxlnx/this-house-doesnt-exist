"""The globe on Theo's desk: a school globe, ball 0.25 m, tin foot in orange, a plastic arc from pole to pole, 0.335 m high. Built like study/globe (same measures of the ball, same behaviour globe.js), other foot, brighter print. Turned so that the ocean looks at the chair (turn).
Origin under the middle of the foot; the axis leans to +X. Part "ball" turns."""
from kid_common import *
META = {"id": "globe_kid", "size": [0.29, 0.25, 0.335], "room": "f2_kid"}
R, RR, T = 0.125, 0.1335, RAD(23.4); C = Vector((0, 0, 0.0560 + RR + 0.0030))

def build(ctx, seed=0, turn=70.0):
    k = K(ctx, seed); root = ctx.root("globe_kid"); s, c = math.sin(T), math.cos(T); P = [k.c(hl.lathe("foot", [(0, 0.0006), (0.0760, 0.0006), (0.0785, 0.0022), (0.0780, 0.0050), (0.0660, 0.0105), (0.0420, 0.0170), (0.0230, 0.0270), (0.0140, 0.0400), (0.0125, 0.0500), (0.0140, 0.0535), (0, 0.0545)], (0, 0, 0), None, None, 56, steps=2, smooth_profile=False), "korange")]; path = []
    for i in range(41): a = math.pi * (i / 40 * 1.03 - 0.015); u, w = -math.cos(a) * RR, math.sin(a) * RR; path.append((C[0] + s * u + c * w, 0, C[2] + c * u - s * w))
    P.append(k.c(hl.sweep("arc", path, hl.rounded_rect(0.0034, 0.0130, 0.0010, 2), up=(0, 1, 0)), "kwhite")); M = Matrix.Translation(C) @ Matrix.Rotation(T, 4, "Y")
    for q in (-1, 1): o = bake(hl.cyl("pin", 0.0030, 0.0110, (0, 0, R - 0.0005 if q > 0 else -R - 0.0105), None, None, 0.0004, 12)); o.data.transform(M); o.data.update(); P.append(k.c(o, "kwhite"))
    o = bake(hl.cyl("nut", 0.0070, 0.0070, (0, 0, RR + 0.0010), None, None, 0.0014, 16)); o.data.transform(M); o.data.update(); P.append(k.c(o, "kwhite")); join_at([bake(p) for p in P], "globe_stand", root); nu, nv = 60, 30; V, F, U = [], [], []
    for j in range(nv + 1):
        la = math.pi * (j / nv - 0.5)
        for i in range(nu): lo = 2 * math.pi * i / nu; V.append((R * math.cos(la) * math.cos(lo), R * math.cos(la) * math.sin(lo), R * math.sin(la)))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu; q = [(a, i / nu, j / nv), (b, (i + 1) / nu, j / nv), (b + nu, (i + 1) / nu, (j + 1) / nv), (a + nu, i / nu, (j + 1) / nv)]
            if j == 0: q = [q[0], q[2], q[3]]
            elif j == nv - 1: q = [q[0], q[1], q[2]]
            F.append(tuple(x[0] for x in q)); U += [(x[1], x[2]) for x in q]
    ball = np_mesh("ball", np.array(V), F, U, ctx.mat("kid_globe"), None, angle=80); caps = [k.c(bake(hl.cyl("cap", 0.0085, 0.0016, (0, 0, q * (R - 0.0001) - 0.0008), None, None, 0.0005, 20)), "kwhite") for q in (-1, 1)]
    b = join_at([ball] + caps, "globe_ball", root, tuple(C)); b.rotation_euler = (Matrix.Rotation(T, 4, "Y") @ Matrix.Rotation(RAD(turn), 4, "Z")).to_euler(); ctx.hs(b, {"part": "ball", "r": R}); C_ = tuple(C)
    ctx.col(root, (0.112, 0.112, 0.022), (0, 0, 0.0115)); ctx.col(root, (0.028, 0.028, 0.040), (0, 0, 0.036)); ctx.col(root, (0.200, 0.200, 0.200), C_); ctx.col(root, (0.246, 0.106, 0.106), C_); ctx.col(root, (0.106, 0.246, 0.106), C_); ctx.col(root, (0.106, 0.106, 0.246), C_); ctx.hs(root, {"prop": True, "mass": 0.85, "mat": "plastic", "collider": "compound", "name": "globe", "behavior": "globe"}); return root
