"""The three bikes. kind: theo (20 inch, orange, front tyre flat), nora (24 inch, dark teal), jess (28 inch step-through, grey green, basket and rack). Numbers and poses: bike_geo.py.
Origin: on the floor in the middle between the axles, forward -Y, its left side is +X. Loose thing. app/src/behaviors/bike.js rolls the wheels, lets the brakes hold and rings the bell.
Parts: fork (rotary, steering; carries bar, brake_l, brake_r, bell and wheel_f), wheel_f, wheel_r, crank (with pedal_l, pedal_r), kickstand (hinge, 95 = down).
Colliders that carry the bike stand on the root: two wheel discs, a ball at the foot of the stand, saddle, bar and frame. Children of joints do not touch the house."""
import bike_geo as bg
from garage_common import *
META = {"id": "bike", "size": [0.6, 1.6, 1.0], "room": ROOM}
LOOK = {"theo": ("#orange", "black", True), "nora": ("#teal", "black", True), "jess": ("#spruce", "#tan", False)}          # frame, grips and saddle, name on the frame

def V(p, s=0.0): return Vector((s, -p[0], p[1]))

def wheel(k, p, rear=False, flat=False):
    """Round its own axle (X). The spokes cross as in a real wheel; the valve stands at the rim."""
    R, t, n = p["R"], p["t"], p["spokes"]; rr = R - 2 * t + 0.004; Q = [2 * math.pi * i / 10 for i in range(10)]
    if flat:                                              # no air: the casing lies in folds on the rim
        S = []
        for i in range(48): a = 2 * math.pi * i / 48; w = 1 + 0.10 * math.sin(5 * a) + 0.05 * math.sin(11 * a + 1); d = 0.004 * math.sin(7 * a + 2); S.append([(math.cos(q) * t * 1.16 * w + d, (R - t * 1.35 + math.sin(q) * t * 0.62) * math.cos(a), (R - t * 1.35 + math.sin(q) * t * 0.62) * math.sin(a)) for q in Q])
        k.loft("#tyre", S, closed=True, angle=80)
    else:
        k.lathe("#tyre", [(R - t + t * 1.0 * math.sin(q), t * math.cos(q)) for q in Q + [Q[0] + 2 * math.pi]][:-1] + [(R - t + 0.0, t)], axis="x", n=48)
        for s in (-1, 0, 1):                              # two grooves and small blocks: enough for the eye
            for i in range(0, 72, 2 if s else 3): a = 2 * math.pi * (i + (0.5 if s > 0 else 0)) / 72; q = 0.62 * s; r = R - t + t * math.cos(q) + 0.0004; b = hl.box("b", (t * 0.42, 0.013 if s else 0.020, 0.0022), (t * math.sin(q), 0, r), None, None, 0, 1, (0, math.degrees(q), 0)); b.data.transform(hl.world(b)); b.matrix_basis = Matrix.Rotation(a, 4, "X"); k.keep(b, "#tyre")
    k.lathe("#alu", [(rr - 0.010, -0.0085), (rr + 0.006, -0.0110), (rr + 0.007, -0.0090), (rr + 0.001, -0.0060), (rr + 0.001, 0.0060), (rr + 0.007, 0.0090), (rr + 0.006, 0.0110), (rr - 0.010, 0.0085), (rr - 0.013, 0.0), (rr - 0.010, -0.0085)], axis="x", n=48)
    w = 0.046 if rear else 0.036; k.lathe("#alu", [(0, -w), (0.0075, -w), (0.0085, -0.030), (0.0200, -0.029), (0.0200, -0.026), (0.0110, -0.020), (0.0110, 0.020), (0.0200, 0.026), (0.0200, 0.029), (0.0085, 0.030), (0.0075, w), (0, w)], axis="x", n=16)
    for i in range(n):
        s = 1 if i % 2 else -1; a = 2 * math.pi * i / n; b = a + (0.95 if (i // 2) % 2 else -0.95); k.rod("steel", (s * 0.0275, 0.0175 * math.cos(b), 0.0175 * math.sin(b)), (s * 0.003, (rr - 0.008) * math.cos(a), (rr - 0.008) * math.sin(a)), 0.0011, 4)
    a = 0.4; k.rod("black", (0, (rr - 0.012) * math.cos(a), (rr - 0.012) * math.sin(a)), (0, (rr - 0.050) * math.cos(a), (rr - 0.050) * math.sin(a)), 0.0035, 7)
    for a in ((2.0,) if flat else (1.2, 4.2)): k.box("orange", (0.0080, 0.060, 0.020), (0, 0, 0), bev=0.004); k.turn(Matrix.Rotation(a, 4, "X") @ Matrix.Translation((0, 0, rr * 0.62)), len(k.parts) - 1)
    if rear: k.lathe("steel_dark", [(0.012, 0), (0.0345, 0), (0.0345, 0.0025), (0.012, 0.0025), (0.012, 0)], (-0.0400, 0, 0), axis="x", n=18)

def grips(k, p, cell, half):
    """Bar in the frame of the fork: stem, riser bar that sweeps back 35 mm, two grips. The grip centre is at (+-half - 0.055, fw, up) = geo grip_fork."""
    fw, up = p["grip_fork"]; q = lambda s, f, z: (s, -f, z); sf, sz = p["stem"][1], p["head"] + p["stem"][0]
    k.rod("black", q(0, 0, p["head"] - 0.002), q(0, 0, sz + 0.010), 0.0135, 16); k.rod("#alu", q(0, 0, sz), q(0, sf, sz), 0.0125, 14); k.cyl("#alu", 0.0215, 0.040, q(0, sf, sz), axis="x", n=20, origin="center", bev=0.002)
    P = [q(-half, fw - 0.004, up)] + [q(s * a, f, z) for s, a, f, z in ((-1, half - 0.13, fw + 0.004, up), (-1, half - 0.20, sf, sz + p["rise"] * 0.25), (-1, 0.05, sf, sz), (1, 0.05, sf, sz), (1, half - 0.20, sf, sz + p["rise"] * 0.25), (1, half - 0.13, fw + 0.004, up))] + [q(half, fw - 0.004, up)]; k.bars("#alu" if cell != "black" else "black", P, 0.0111, 12, 0.030)
    for s in (-1, 1): k.lathe(cell, [(0, 0), (bg.GRIP_R * 0.98, 0), (bg.GRIP_R + 0.0008, 0.002), (bg.GRIP_R + 0.0008, 0.005), (bg.GRIP_R * 0.94, 0.007)] + [(bg.GRIP_R * (0.94 + 0.06 * (i % 2)), 0.010 + 0.0068 * i) for i in range(14)] + [(bg.GRIP_R, 0.108), (bg.GRIP_R * 0.8, 0.112), (0, 0.112)], (s * (half - 0.110), -fw + 0.001, up), (0, 0, 0 if s > 0 else 180), axis="x", n=16)

def lever(k, p, side, half):
    """Two finger brake lever under the grip, in front of it; the child turns towards the bar."""
    fw, up = p["grip_fork"]; s = 1 if side == "l" else -1; x = s * (half - 0.128); k.box("black", (0.022, 0.034, 0.026), (x, -fw - 0.010, up - 0.004), bev=0.005)
    c = k.child(f"brake_{side}", (x - s * 0.004, -fw - 0.030, up - 0.006)); c.sweep("#alu", [(0, 0, 0), (s * 0.030, -0.010, 0), (s * 0.070, -0.010, -0.001), (s * 0.108, -0.016, -0.002)], hl.rounded_rect(0.009, 0.014, 0.003, 2), smooth=4, scale=[1.0] * 9 + [0.95, 0.9, 0.85, 0.75]); c.sphere("#alu", 0.0062, (s * 0.110, -0.016, -0.002), 10)
    c.col((0.110, 0.016, 0.016), (s * 0.055, -0.010, 0)); c.joint(joint="rotary", axis="z" if s > 0 else "-z", min=0, max=20, name="brake lever", feel="lever_handle", part=f"brake_{side}")

def bike(k, kind="nora", steer=None, stand="down", crank=None, **_):
    p = bg.geo(kind); frame, soft, named = LOOK[kind]; r = k.r; low, high, bb, post = p["low"], p["high"], p["bbp"], p["post"]; steer = {"theo": 0.0, "nora": 11.0, "jess": -8.0}[kind] if steer is None else steer; turn0 = {"theo": 40.0, "nora": 155.0, "jess": 72.0}[kind] if crank is None else crank
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); T = 0.0165 if kind != "jess" else 0.0150; top = lerp(bb, post, 0.86)
    # frame ---------------------------------------------------------------
    k.rod(frame, V(lerp(low, high, 0.02)), V(lerp(low, high, 0.98)), 0.0190, 20); h0, h1 = lerp(low, high, 0.24), lerp(low, high, 0.80)
    if kind == "jess": k.bars(frame, [V(h1), V(lerp(h1, bb, 0.55)), V((bb[0] + p["st"][0] * 0.17, bb[1] + p["st"][1] * 0.17))], T, 14, 0.12); k.bars(frame, [V(h0), V((lerp(h0, bb, 0.70)[0], lerp(h0, bb, 0.70)[1] - 0.035)), V(bb)], T, 14, 0.14)          # two bent tubes, low to step through
    else: k.rod(frame, V(h1), V(lerp(bb, post, 0.80)), T, 14); k.rod(frame, V(h0), V(bb), T * 1.12, 14)
    hull = list(k.parts); k.rod(frame, V(bb), V(lerp(bb, post, 0.90)), 0.0155, 14); hull.append(k.parts[-1]); k.cyl(frame, 0.0205, 0.070, V(bb), axis="x", n=18, origin="center"); k.cyl("black", 0.0195, 0.022, V(lerp(bb, post, 0.895)), (90 - p["sa"], 0, 0), n=16, origin="center"); k.rod("#alu", V(lerp(bb, post, 0.85)), V(post), 0.0130, 14)
    ax = 0.056
    for s in (-1, 1):
        k.bars(frame, [V(bb, s * 0.022), V(lerp(bb, p["rear"], 0.30), s * 0.040), V(p["rear"], s * ax)], 0.0092, 10, 0.05); k.bars(frame, [V(top, s * 0.016), V(lerp(top, p["rear"], 0.25), s * 0.040), V(p["rear"], s * ax)], 0.0078, 10, 0.05); k.box("steel", (0.005, 0.030, 0.034), V(p["rear"], s * (ax - 0.002)), bev=0.003); k.bolt(tuple(V(p["rear"], s * (ax + 0.0005))), 0.0085, axis="x", cell="steel", rot=(0, 0, 0 if s > 0 else 180))
        e = (Vector(top) - Vector(p["rear"])).normalized(); g = Vector((e.y, -e.x)) * 0.016; q = lambda d: tuple(Vector(p["rear"]) + e * d + g); th = DEG(math.atan2(e.x, e.y)); rp = p["R"] - 2 * p["t"] + 0.001          # brake: pad on the rim, arm in front of the stay
        k.box("black", (0.010, 0.014, 0.080), V(q(rp + 0.018), s * 0.036), (th, 0, 0), bev=0.003); k.box("rubber", (0.010, 0.048, 0.010), V(q(rp), s * 0.0175), (th, 0, 0), bev=0.002); k.rod("steel", V(q(rp), s * 0.020), V(q(rp), s * 0.034), 0.0035, 7)
    if named:
        a, b = V(h0), V(bb); m = (a + b) / 2; d = (b - a).normalized(); k.strip("%pellow", m, d, (1, 0, 0), T * 1.12, 0.112, 0.0327); k.strip("%pellow", m, -d, (-1, 0, 0), T * 1.12, 0.112, 0.0327)
    # saddle
    S = []; sx, sz = p["saddle"]; L, W = (0.225, 0.145) if kind != "jess" else (0.255, 0.200)
    for i in range(13):
        t = i / 12; f = sx - L * 0.52 + L * t; w = W * (0.55 + 0.45 * math.sin(min(1, t / 0.30) * math.pi / 2)) if t < 0.30 else W * (1 - 0.74 * min(1, (t - 0.30) / 0.42) ** 0.8); w *= 0.55 if t in (0, 1) else 1; h = 0.034 * (0.6 if t in (0, 1) else 1); z = sz - h / 2 - 0.007 * (t - 0.5) ** 2 * 4 - 0.006 * (t in (0, 1)); S.append([(w / 2 * math.cos(a), -f, z + (h / 2) * (math.sin(a) if math.sin(a) > 0 else 1.15 * math.sin(a)) * (1 - 0.25 * abs(math.cos(a)))) for a in [2 * math.pi * j / 18 for j in range(18)]])
    k.loft(soft, S, angle=75); saddle = k.parts[-1]; k.rod("steel", V((sx - 0.060, sz - 0.052), 0.018), V((sx + 0.080, sz - 0.044), 0.018), 0.0035, 7); k.rod("steel", V((sx - 0.060, sz - 0.052), -0.018), V((sx + 0.080, sz - 0.044), -0.018), 0.0035, 7); k.box("steel_dark", (0.044, 0.034, 0.030), V((post[0], post[1] + 0.012)), bev=0.004)
    k.box("red", (0.040, 0.012, 0.024), V((lerp(bb, post, 0.95)[0] - 0.030, lerp(bb, post, 0.95)[1]), 0), (-18, 0, 0), bev=0.004)          # reflector
    # chain: an oval round chain ring and sprocket, guard over it
    c0, c1, rc, rs = bb, p["rear"], (0.060 if kind == "theo" else 0.075), 0.034; d = Vector((c1[0] - c0[0], c1[1] - c0[1])); D = d.length; d /= D; n = Vector((-d.y, d.x)); P = []
    for i in range(9): a = math.pi * (0.5 + i / 8); q = Vector(c0) + (d * math.cos(a) + n * math.sin(a)) * rc; P.append(tuple(V(q, -0.0395)))
    for i in range(7): a = math.pi * (1.5 + i / 6); q = Vector(c1) + (d * math.cos(a) + n * math.sin(a)) * rs; P.append(tuple(V(q, -0.0395)))
    k.sweep("steel_dark", P, hl.rounded_rect(0.0070, 0.0075, 0.0015, 1), closed=True, up=(1, 0, 0))
    if kind == "jess": k.extrude(frame, [(-y, z) for y, z in [(c0[0] + rc * 1.22 * math.cos(a), c0[1] + rc * 1.22 * math.sin(a)) for a in [RAD(x) for x in range(-60, 121, 20)]] + [(c1[0] + 0.05, c1[1] + rs + 0.018), (c1[0] - 0.02, c1[1] + 0.010), (c1[0] + 0.05, c1[1] - rs * 0.2)]], 0.0022, (-0.0500, 0, 0), plane="yz", bev=0.0006, segs=1)
    # cables that run along the frame
    q = lambda f, z, s: (s, -f, z); hx = p["high"][0] + 0.06; k.tube("black", [q(hx + 0.02, high[1] + 0.055, 0.030), q(hx + 0.045, high[1] + 0.000, 0.036), q(hx - 0.01, h1[1] - 0.02, 0.028), tuple(V(lerp(h1, lerp(bb, post, 0.80), 0.25), 0.0195) - Vector((0, 0, 0.012))), tuple(V(lerp(h1, lerp(bb, post, 0.80), 0.80), 0.0195) - Vector((0, 0, 0.012))) if kind != "jess" else tuple(V(lerp(h0, bb, 0.3), 0.020)), tuple(V((lerp(top, p["rear"], 0.40)[0], lerp(top, p["rear"], 0.40)[1] + 0.05), 0.012))], 0.0024, 6, smooth=5)
    if kind == "jess":                                    # rack over the rear wheel and fenders
        zr = p["R"] * 2 + 0.040; [k.bars("black", [V((-p["wb"] / 2 + 0.19, zr), s * 0.050), V((-p["wb"] / 2 - 0.16, zr), s * 0.050), V((-p["wb"] / 2 - 0.19, zr - 0.02), s * 0.030)], 0.0050, 8, 0.03) for s in (-1, 1)]
        for f in (0.15, 0.02, -0.11): k.rod("black", V((-p["wb"] / 2 + f, zr), -0.050), V((-p["wb"] / 2 + f, zr), 0.050), 0.0045, 7)
        for s in (-1, 1): k.rod("black", V((-p["wb"] / 2 + 0.02, zr), s * 0.050), V((-p["wb"] / 2, p["R"]), s * 0.064), 0.0045, 7)
        k.rod("black", V((-p["wb"] / 2 + 0.19, zr), 0.0), V(lerp(bb, post, 0.80)), 0.0045, 7); fender(k, frame, p["rear"], p["R"] + 0.006, -10, 150)
    # colliders that carry
    k.disc(V(p["rear"]), p["R"], 0.010); k.disc(V(p["front"]), p["R"] - (0.010 if kind == "theo" else 0), 0.010); k.col_of(*hull); k.col_of(saddle); y = V(p["grip"]); hb = p["bar"]; k.col((2 * hb, 2 * bg.GRIP_R, 2 * bg.GRIP_R), y); k.col((0.030, 0.10, 0.030), V((p["high"][0], p["high"][1] + 0.05)))
    # rear wheel, crank, pedals
    w = k.child("wheel_r", V(p["rear"])); wheel(w, p, True); w.root.rotation_euler = (RAD(r.uniform(0, 360)), 0, 0); w.col((0.02, p["R"] * 1.5, p["R"] * 1.5)); w.joint(joint="rotary", axis="x", min=-180, max=180, endless=True, name="rear wheel", feel="generic", mass=0.9, friction=0.006, damping=0.012, part="wheel_r")
    c = k.child("crank", V(bb)); c.root.rotation_euler = (RAD(turn0), 0, 0); cl = p["crank"]; c.lathe("steel_dark" if kind != "jess" else "#alu", [(rc * 0.55, -0.0012), (rc - 0.002, -0.0012), (rc + 0.002, 0), (rc - 0.002, 0.0012), (rc * 0.55, 0.0012), (rc * 0.55, -0.0012)], (-0.0395, 0, 0), axis="x", n=36)
    for i in range(5): a = 2 * math.pi * i / 5; c.box("#alu", (0.004, 0.012, rc * 0.66), (-0.0425, 0, 0), bev=0.001); c.turn(Matrix.Rotation(a, 4, "X") @ Matrix.Translation((0, 0, rc * 0.33)), len(c.parts) - 1)
    for s in (-1, 1): c.loft("#alu", [[(s * (0.058 + 0.012 * t) + x, y * w_, s * (cl * t) + z * w_) for x, y, z in ((0.0055, 0.011, 0), (0.0055, -0.011, 0), (-0.0055, -0.011, 0), (-0.0055, 0.011, 0))] for t, w_ in ((-0.09, 0.9), (0.0, 1.15), (0.5, 0.85), (1.0, 1.0), (1.07, 0.8))], angle=40); c.cyl("steel", 0.0060, 0.016, (s * 0.058, 0, 0), axis="x", n=10, origin="center")
    c.rod("steel", (-0.060, 0, 0), (0.060, 0, 0), 0.0075, 10); c.col((0.014, 0.024, cl), (0.064, 0, cl / 2)); c.col((0.014, 0.024, cl), (-0.064, 0, -cl / 2))
    for s, nm in ((1, "pedal_l"), (-1, "pedal_r")):
        q = c.child(nm, (s * 0.076, 0, s * cl), (-turn0 + r.uniform(-9, 9), 0, 0)); q.rod("steel", (0, 0, 0), (s * 0.088, 0, 0), 0.0045, 8)
        for y in (-0.036, 0.036): q.box("black", (0.076, 0.012, 0.020), (s * 0.052, y, 0), bev=0.004)
        for x in (0.018, 0.052, 0.086): q.box("black", (0.010, 0.070, 0.016), (s * x, 0, 0), bev=0.003)
        for y in (-0.0425, 0.0425): q.box("orange", (0.040, 0.0016, 0.012), (s * 0.052, y, 0), bev=0.0004, segs=1)
        q.col((0.078, 0.084, 0.020), (s * 0.052, 0, 0)); q.joint(joint="rotary", axis="x", min=-180, max=180, endless=True, name="pedal", feel="generic", mass=0.12, friction=0.002, damping=0.004, part=nm)
    c.joint(joint="rotary", axis="x", min=-180, max=180, endless=True, name="crank", feel="generic", mass=0.7, friction=0.12, damping=0.10, part="crank")
    # kickstand: drawn hanging down, folded = turned back by 95 degrees
    fx, fz = bg.foot(kind); P0 = V((bb[0] - 0.070, bb[1] - 0.004), 0.046); F1 = V((bb[0] - 0.045, fz), fx); j = k.child("kickstand", P0); e = F1 - P0; j.bars("steel", [(0, 0, 0), (e.x * 0.12, 0, e.z * 0.10), tuple(e * 0.96)], 0.0065, 10, 0.03); j.sphere("black", bg.FOOT_R, tuple(e), 12, scale=(1.0, 1.5, 1.0)); j.cyl("steel_dark", 0.0130, 0.024, (0, 0, 0), axis="x", n=14, origin="center")
    if stand != "down": j.turn(Matrix.Rotation(RAD(95), 4, "X"))
    j.col((0.016, 0.016, abs(e.z)), (e.x / 2, 0, e.z / 2) if stand == "down" else (e.x / 2, -e.z / 2, 0), (0, 0, 0) if stand == "down" else (90, 0, 0)); j.joint(joint="hinge", axis="-x", min=0, max=95, rest=95 if stand == "down" else 0, name="kickstand", feel="generic", mass=0.3, friction=1.2, part="kickstand"); k.box("steel_dark", (0.050, 0.050, 0.010), V((bb[0] - 0.072, bb[1] + 0.012), 0.020), bev=0.002)
    b = hl.sphere("col_foot", bg.FOOT_R, V((bb[0] - 0.045, fz), fx), None, k.root, 10); b.hide_render = True; b.data.materials.clear(); k.ctx.hs(b, {"collider": "sphere"}); k.cols.append(b)          # bike.js switches it off while the stand is folded
    fork(k, p, kind, frame, soft, steer); com = V((0.02 - p["wb"] * 0.02, p["bb"] + 0.18)); k.done({"theo": 9.6, "nora": 12.4, "jess": 16.5}[kind], "metal", {"theo": "Theo's bike", "nora": "Nora's bike", "jess": "Jess's bike"}[kind], rest=None, com=tuple(com), behavior="bike", friction=0.6, stand=stand, wheel=p["R"])

def fender(k, cell, axle, R, a0, a1, s=None):
    """Mudguard: a shallow gutter round the wheel, angles from the front over the top to the back."""
    P = [V((axle[0] + R * math.cos(RAD(a)), axle[1] + R * math.sin(RAD(a)))) for a in np.linspace(a0 + 50, a1 + 20, 16)]; P = [tuple(q) if s is None else s(q) for q in P]; k.sweep(cell, P, [(0.024, -0.006), (0.0165, 0.0035), (0, 0.0070), (-0.0165, 0.0035), (-0.024, -0.006), (-0.0165, 0.0022), (0, 0.0056), (0.0165, 0.0022)])

def fork(k, p, kind, frame, soft, steer):
    """Everything that turns with the bar. Local frame: Z along the steering axis, -Y forward, origin at the lower head bearing."""
    f = k.child("fork", V(p["low"]), (-(90 - p["ha"]), 0, 0)); L, rk = p["drop"], p["rake"]; q = lambda s, a, z: (s, -a, z); ax = 0.046
    f.cyl("steel", 0.0200, 0.012, (0, 0, -0.012), n=20); f.cyl("steel", 0.0200, 0.014, (0, 0, p["head"]), n=20); f.box(frame, (0.090, 0.034, 0.024), (0, 0, -0.024), bev=0.009, segs=3)
    for s in (-1, 1):
        f.bars(frame if kind != "nora" else "black", [q(s * 0.036, 0, -0.020), q(s * ax, 0, -L * 0.45), q(s * ax, rk * 0.35, -L * 0.80), q(s * ax, rk, -L)], 0.0125, 12, 0.10, scale=None); f.box("steel", (0.006, 0.024, 0.030), q(s * ax, rk, -L + 0.002), bev=0.002); f.bolt(q(s * (ax + 0.003), rk, -L), 0.0085, axis="x", cell="steel", rot=(0, 0, 0 if s > 0 else 180))
        z = -L + p["R"] - 2 * p["t"] + 0.001; f.box("black", (0.010, 0.014, 0.080), q(s * 0.036, 0.026, z + 0.018), bev=0.003); f.box("rubber", (0.010, 0.048, 0.010), q(s * 0.0175, 0.026, z), bev=0.002); f.rod("steel", q(s * 0.020, 0.026, z), q(s * 0.034, 0.026, z), 0.0035, 7)
    half = p["bar"]; grips(f, p, soft, half); lever(f, p, "l", half); lever(f, p, "r", half); fw, up = p["grip_fork"]
    f.tube("black", [q(-(half - 0.118), fw + 0.010, up - 0.004), q(-0.08, fw + 0.075, up - 0.010), q(0.03, 0.075, p["head"] + 0.02), q(0.032, 0.045, 0.01), q(0.038, 0.036, -L + p["R"] + 0.03)], 0.0024, 6, smooth=5); f.tube("black", [q(half - 0.118, fw + 0.010, up - 0.004), q(0.09, fw + 0.070, up - 0.016), q(0.030, 0.050, p["head"] + 0.045)], 0.0024, 6, smooth=5)
    f.box("aged_white", (0.052, 0.010, 0.030), q(0, p["stem"][1] + 0.030, p["head"] + p["stem"][0] - 0.016), bev=0.004)          # white reflector
    b = f.child("bell", q(half - 0.165, fw + 0.004, up + 0.0100)) if kind != "theo" else f.child("bell", q(half - 0.165, fw + 0.012, up - 0.0100), (88, 0, 0));
    b.lathe("chrome" if kind != "theo" else "yellow", [(0, 0.0190), (0.012, 0.0180), (0.0205, 0.0120), (0.0230, 0.0040), (0.0236, 0.0), (0.0224, 0.0), (0.0195, 0.0105), (0, 0.0165)], (0, 0, 0.0085), n=26); b.cyl("black", 0.0080, 0.009, n=12); b.box("black", (0.030, 0.007, 0.004), (0.026, 0.010, 0.004), (0, 0, 20), bev=0.0015); b.col((0.046, 0.046, 0.028), (0, 0, 0.014)); b.joint(joint="press", axis="-z", depth=0.0016, name="bell", feel="button", part="bell")
    if kind == "jess":                                    # wire basket, a little bent on one side
        bx, bz, w, d, h = p["stem"][1] + 0.150, p["head"] + 0.010, 0.350, 0.230, 0.220; ring = lambda z, g: [(x * g, y * g - bx, z) for x, y in hl.rounded_rect(w, d, 0.045, 4)]
        for z, g, rr in ((bz + h, 1.0, 0.0036), (bz + h * 0.66, 0.955, 0.0018), (bz + h * 0.33, 0.91, 0.0018), (bz, 0.86, 0.0026)): f.tube("black", ring(z, g), rr, 6, closed=True)
        U = hl.rounded_rect(w, d, 0.045, 4); n = 34; per = U + U[:1]; Ls = [0.0]
        for i in range(1, len(per)): Ls.append(Ls[-1] + math.dist(per[i], per[i - 1]))
        for i in range(n):
            t = Ls[-1] * i / n; m = max(j_ for j_ in range(len(Ls)) if Ls[j_] <= t + 1e-9); m = min(m, len(per) - 2); e = (t - Ls[m]) / max(Ls[m + 1] - Ls[m], 1e-9); x, y = per[m][0] + (per[m + 1][0] - per[m][0]) * e, per[m][1] + (per[m + 1][1] - per[m][1]) * e; f.rod("black", (x, y - bx, bz + h), (x * 0.86, y * 0.86 - bx, bz), 0.0013, 5)
        for i in range(9): x = (i - 4) * 0.034; f.rod("black", (x, -bx - d * 0.43, bz), (x, -bx + d * 0.43, bz), 0.0013, 5)
        for s in (-1, 1): f.rod("black", (s * 0.075, -bx + d * 0.46, bz + h * 0.82), (s * 0.075, -p["stem"][1], p["head"] + p["stem"][0]), 0.0040, 7)
        f.box("steel_dark", (0.052, 0.080, 0.004), (0, -bx + d * 0.40, bz - 0.004), bev=0.001); f.rod("black", (0, -bx + d * 0.10, bz - 0.004), (0, -0.018, 0.006), 0.0050, 7); f.col((w * 0.88, d * 0.88, 0.006), (0, -bx, bz)); [f.col((0.006, d, h), (s * w * 0.47, -bx, bz + h / 2)) for s in (-1, 1)]; [f.col((w, 0.006, h), (0, -bx + s * d * 0.47, bz + h / 2)) for s in (-1, 1)]
        fender(f, frame, (0, 0), p["R"] + 0.006, -20, 140, lambda q: (0, q.y - rk, q.z - L))
    f.col((2 * half, 0.030, 0.030), q(0, fw, up)); f.col((0.030, 0.030, L), q(0.046, rk * 0.4, -L / 2)); f.col((0.030, 0.030, L), q(-0.046, rk * 0.4, -L / 2))
    w = f.child("wheel_f", q(0, rk, -L), (k.r.uniform(0, 360), 0, 0)); wheel(w, p, False, kind == "theo"); w.col((0.02, p["R"] * 1.5, p["R"] * 1.5)); w.joint(joint="rotary", axis="x", min=-180, max=180, endless=True, name="front wheel", feel="generic", mass=0.9, friction=0.03 if kind == "theo" else 0.006, damping=0.012, part="wheel_f")
    f.joint(joint="rotary", axis="z", min=-75, max=75, start=steer, name="handlebar", feel="generic", mass=0.9, friction=0.5, damping=0.35, part="fork")

KINDS = {"theo": bike, "nora": bike, "jess": bike}
def build(ctx, kind="nora", seed=0, **p): root = ctx.root("bike_" + kind); bike(G(ctx, root, seed), kind, **p); return root
