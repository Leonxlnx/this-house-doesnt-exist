"""Alarm clocks. kind: digital (red figures behind dark plastic, behaviour `led_clock` shows the real time), bell (two bells, behaviour `alarm_clock`: hands run, the knob on top rings). color 0..2 for the bell clock."""
from small_home_common import *
META = {"id": "alarm_clock", "size": [0.14, 0.07, 0.07], "room": "f2_primary_bedroom"}
SEG = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg"}

def digital(ctx, k, root, **_):
    W, D, H = 0.142, 0.062, 0.064; tilt = 9
    def form(p): q = p.copy(); t = p[:, 2] / H + 0.5; q[:, 1] += (p[:, 1] < 0) * t * 0.010; q[:, 0] *= 1 - 0.020 * t; q[:, 2] -= (t > 0.5) * np.clip(p[:, 1] / D + 0.5, 0, 1) * 0.004; return q
    o = softbox("case", (W, D, H), 0.0075, 0.02, 3, form, None, seed=k.seed); k.c(o, "charcoal"); P = [bake(o)]; a = math.atan2(0.010, H); y = lambda z: -D / 2 + (z / H + 0.5) * 0.010 - 0.0004; face = sheet("window", [[(x, y(z), z) for x in np.linspace(-0.061, 0.061, 3)] for z in (-0.021, 0.022)]); P.append(k.c(face, "blackgloss"))
    P.append(k.c(softbox("snooze", (0.060, 0.022, 0.0050), 0.0022, 0.02, 2, None, None, None, (0, 0.004, H / 2 - 0.0002)), "grey"))
    for i, x in enumerate((-0.052, -0.042, 0.042, 0.052)): P.append(k.c(softbox("key", (0.0075, 0.014, 0.0040), 0.0014, 0.02, 1, None, None, None, (x, 0.006, H / 2 - 0.0006)), "grey"))
    P.append(k.c(softbox("door", (0.052, 0.0016, 0.028), 0.0006, 0.03, 1, None, None, None, (0, D / 2 + 0.0002, -0.004)), "blackmatte")); b = bake(hl.join(P, "clock")); dz = GAP - coords(b)[:, 2].min(); pose(b); join_at([b], "clock", root)
    # segments: UV cell (digit * 8 + segment + 0.5) / 40, the behaviour hides the ones that are off; the picture in the file shows 10:24
    V, F, UV = [], [], []; h, w, t = 0.0118, 0.0135, 0.0027; now = (1, 0, 2, 4)
    def bar(cx, cz, L, up, cell, on):
        g = 0.0007; pts = [(-L / 2 + g, 0), (-L / 2 + t / 2 + g, t / 2), (L / 2 - t / 2 - g, t / 2), (L / 2 - g, 0), (L / 2 - t / 2 - g, -t / 2), (-L / 2 + t / 2 + g, -t / 2)]; n = len(V)
        for a_, b_ in pts: x, z = (a_, b_) if not up else (b_, a_); z += cz; V.append((cx + x + z * 0.07, y(z) - 0.0004 + (0 if on else 0.004), z))
        f = list(range(n, n + 6)); f = f[::-1] if not up else f; F.append(f); UV.extend([((cell + 0.5) / 40, 0.5)] * 6)
    for i, x in enumerate((-0.0415, -0.0185, 0.0150, 0.0380)):
        for s, (px, pz, up) in {"a": (0, h, 0), "b": (w / 2, h / 2, 1), "c": (w / 2, -h / 2, 1), "d": (0, -h, 0), "e": (-w / 2, -h / 2, 1), "f": (-w / 2, h / 2, 1), "g": (0, 0, 0)}.items(): bar(x, pz, w if not up else h, up, i * 8 + "abcdefg".index(s), s in SEG[now[i]])
    for z in (-0.0052, 0.0052): n = len(V); q = 0.0015; V.extend([(-0.0015 + a_ + z * 0.07, y(z) - 0.0004, z + b_) for a_, b_ in ((-q, -q), (q, -q), (q, q), (-q, q))]); F.append([n, n + 1, n + 2, n + 3]); UV.extend([(32.5 / 40, 0.5)] * 4)
    V = np.array(V); V[:, 2] += dz; d = np_mesh("figures", V, F, UV, k.m("shm_led"), None, angle=30)
    for p in d.data.polygons:
        if p.normal.y > 0: p.flip()
    d.data.update(); hl.split_normals(d.data); ctx.hs(join_at([d], "figures", root), {"part": "figures"}); k.cols(root, ((W, D, H), (0, 0, H / 2 + GAP))); return k.prop(root, 0.24, "plastic", "alarm clock", "compound", behavior="led_clock")

def bell(ctx, k, root, color=None, **_):
    col = ["mint", "blackmatte", "red"][(k.seed if color is None else color) % 3]; R, D, cz = 0.0415, 0.040, 0.0565; ch = k.m("chrome"); P = []; ax = lambda name, prof, **kw: bake(hl.lathe(name, prof, rot=(90, 0, 0), **kw))          # lathe z -> -Y
    P.append(k.c(ax("case", [(0, -D / 2), (R - 0.006, -D / 2), (R - 0.001, -D / 2 + 0.004), (R, -D / 2 + 0.008), (R, D / 2 - 0.001)], n=44), col)); P.append(ax("bezel", [(R - 0.0002, D / 2 - 0.0060), (R + 0.0012, D / 2 - 0.0050), (R + 0.0014, D / 2 - 0.0005), (R, D / 2 + 0.0015), (R - 0.0022, D / 2 + 0.0010), (R - 0.0036, D / 2 - 0.0035)], n=44, mat=ch)); dial = ax("dial", [(R - 0.0030, D / 2 - 0.0036), (0, D / 2 - 0.0036)], n=32); aim(dial, (0, -1, 0)); k.c(dial, "offwhite"); k.pic(dial, "dial", "-y", rect=(-(R - 0.0032), R - 0.0032, -(R - 0.0032), R - 0.0032), limit=0.2); P.append(dial)
    for s in (-1, 1):
        t = Matrix.Rotation(RAD(s * 33), 4, "Y"); b = hl.lathe("bell", [(0.0190, 0), (0.0196, 0.0006), (0.0188, 0.0070), (0.0150, 0.0125), (0.0080, 0.0160), (0.0022, 0.0168), (0.0020, 0.0186), (0, 0.0190), ], mat=ch, n=26); inn = hl.lathe("bell_in", [(0, 0.0152), (0.0140, 0.0115), (0.0190, 0)], mat=ch, n=26); aim(inn, (0, 0, -1)); stem = hl.cyl("stem", 0.0018, 0.012, (0, 0, -0.008), ch, None, 0, 8)
        for q in (b, inn, stem): bake(q); q.data.transform(Matrix.Translation((0, 0, 0)) @ t @ Matrix.Translation((0, 0.002, R + 0.0060))); P.append(q)
        a = RAD(s * 38); f = hl.tube("foot", [(math.sin(a) * (R - 0.004), 0.002, -math.cos(a) * (R - 0.004)), (math.sin(a) * (R + 0.0170), -0.001, -math.cos(a) * (R + 0.0170))], 0.0026, mat=ch, n=8, scale=[0.8, 1.15]); P.append(f); P.append(k.c(blob("ball", 0.0036, (math.sin(a) * (R + 0.0175), -0.001, -math.cos(a) * (R + 0.0175)), 9), "black"))
    P.append(k.c(blob("back_foot", 0.0036, (0, 0.022, -math.cos(RAD(38)) * (R + 0.0175)), 8), "black")); P.append(hl.tube("back_leg", [(0, D / 2 - 0.004, -R * 0.72), (0, 0.022, -math.cos(RAD(38)) * (R + 0.0175))], 0.0022, mat=ch, n=7)); P.append(hl.tube("hammer", [(0, 0.002, R - 0.002), (0.0016, 0.002, R + 0.0135)], 0.0011, mat=ch, n=6)); P.append(hl.cyl("head", 0.0032, 0.0090, (-0.003, 0.002, R + 0.0145), ch, None, 0.0008, 10, axis="x"))
    P.append(hl.tube("handle", hl.catmull([(-0.0235, 0.002, R + 0.0165), (-0.0220, 0.002, R + 0.0290), (-0.0110, 0.002, R + 0.0375), (0.0110, 0.002, R + 0.0375), (0.0220, 0.002, R + 0.0290), (0.0235, 0.002, R + 0.0165)], 4), 0.0019, mat=ch, n=8))
    for x, z in ((-0.014, 0.014), (0.014, 0.014)): P.append(ax("key", [(0.0045, 0), (0.0045, 0.0035), (0, 0.0040)], n=12)); q = P[-1]; k.c(q, "silver"); q.data.transform(Matrix.Translation((x, D / 2, z)) @ Matrix.Rotation(RAD(180), 4, "Z"))
    b = bake(hl.join(P, "clock")); dz = GAP - coords(b)[:, 2].min(); pose(b); join_at([b], "clock", root); yf = -(D / 2 - 0.0036); second = {"hour": (0.0190, 0.0030, 312, 0.0008, "black"), "minute": (0.0285, 0.0022, 144, 0.0013, "black"), "second": (0.0310, 0.0008, 40, 0.0018, "red")}
    for n, (L, w, a, dy, c) in second.items():
        e = hl.empty(n + "_hand", (0, yf - dy, dz), root, (0, a, 0)); m = np_mesh(n, np.array([(-w * 0.5, 0, -L * 0.18), (w * 0.5, 0, -L * 0.18), (w * 0.62, 0, L * 0.45), (0.0003, 0, L), (-0.0003, 0, L), (-w * 0.62, 0, L * 0.45)]), [[0, 1, 2, 3, 4, 5]], None, None, None, angle=30); k.c(m, c); join_at([m], n, e); ctx.hs(e, {"part": n})
    kn = hl.lathe("knob", [(0.0030, 0), (0.0062, 0.0005), (0.0068, 0.0025), (0.0060, 0.0052), (0, 0.0060)], n=16); k.c(kn, "silver"); e = hl.empty("snooze", (0, 0.002, dz + R + 0.0378), root); join_at([kn], "snooze_knob", e); ctx.hs(e, {"part": "snooze", "joint": "press", "axis": "-z", "depth": 0.002, "name": "alarm", "feel": "button"})
    k.cols(root, ((R * 1.45, D, R * 1.45), (0, 0, dz)), ((R * 1.86, D, R * 0.75), (0, 0, dz)), ((R * 0.75, D, R * 1.9), (0, 0, dz)), ((0.074, 0.034, 0.022), (0, 0.002, dz + R + 0.012)), ((0.062, 0.034, 0.012), (0, 0.004, 0.0068))); return k.prop(root, 0.31, "metal_thin", "alarm clock", "compound", behavior="alarm_clock")

def build(ctx, seed=0, kind="digital", **p): return {"digital": digital, "bell": bell}[kind](ctx, Kit(ctx, seed), ctx.root("alarm_" + kind), **p)
