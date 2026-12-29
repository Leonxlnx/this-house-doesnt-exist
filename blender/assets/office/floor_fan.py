"""Floor fan Torvik, 45 cm: round cage on a bent foot, three speeds, turns by hand upwards. Origin: floor under the middle, blows to -Y. One prop, behaviour floor_fan.
Parts: head (tilts), rotor (turns, by the behaviour), knob (0, 1, 2, 3 = 40 degrees each). cord = way of the cable on the floor to the wall: list of points in the frame of the fan, None = no cable."""
import numpy as np
import hl
from office_common import Kit, math, np_mesh
META = {"id": "floor_fan", "size": [0.470, 0.250, 0.500], "room": "f2_office"}
C, R = 0.265, 0.215                                        # height of the hub, radius of the cage

def build(ctx, seed=0, cord=None, tilt=8):
    root = ctx.root("floor_fan"); k = Kit(ctx, seed); m = "p_dark"
    # foot: one bent tube, two long runs on the floor, up at both sides to the pivots
    r = 0.0110; P = [(-0.236, 0.0, C), (-0.236, 0.0, 0.070), (-0.236, 0.030, r + 0.0025), (-0.225, 0.125, r + 0.0025), (0.225, 0.125, r + 0.0025), (0.236, 0.030, r + 0.0025), (0.236, 0.0, 0.070), (0.236, 0.0, C)]; k.tube(P, r, m, 12, 0.045)
    Q = [(-0.236, 0.0, 0.120), (-0.236, -0.030, r + 0.0025), (-0.232, -0.118, r + 0.0025)]
    for s in (-1, 1): k.tube([(s * -x, y, z) for x, y, z in Q], r * 0.92, m, 10, 0.050); k.ball(r * 0.96, (s * 0.232, -0.119, r + 0.0025), "p_soft", 10); k.cyl(0.0165, 0.0140, (s * 0.236 + (0.0 if s > 0 else -0.0140), 0, C), "p_soft", "x", 0.002, 18); k.box((s * 0.226 - 0.012, 0.112, 0), (s * 0.226 + 0.012, 0.138, 0.0060), "p_soft", 0.002)
    if cord: k.tube(hl.catmull([(0.020, 0.116, C - 0.070), (0.050, 0.135, 0.110), (0.060, 0.150, 0.0032)] + [tuple(p) for p in cord], 6), 0.0030, "p_black", 7)
    k.done("foot", root); ctx.col(root, (0.500, 0.026, 0.026), (0, 0.125, 0.0130)); [ctx.col(root, (0.024, 0.250, 0.026), (s * 0.236, 0.002, 0.0130)) for s in (-1, 1)]; [ctx.col(root, (0.022, 0.022, C - 0.02), (s * 0.236, 0, C / 2 + 0.012)) for s in (-1, 1)]
    head = hl.empty("head", (0, 0, C), root, (-tilt, 0, 0))     # looks up a little: the air goes to the face of the person who runs. Below: frame of the head, the hub is the origin
    ring = lambda rr, y, n=40: [(rr * math.cos(2 * math.pi * i / n), y, rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
    k.tube(ring(R, -0.012, 44), 0.0048, m, 8, closed=True); k.tube(ring(R, 0.052, 44), 0.0048, m, 8, closed=True)
    for q, y0, y1 in ((-1, -0.012, -0.060), (1, 0.052, 0.086)):          # front and back grille: wires from the rim over the edge to the hub, two rings behind them
        for i in range(30 if q < 0 else 20):
            a = 2 * math.pi * (i + 0.5 * (q > 0)) / (30 if q < 0 else 20); c, s = math.cos(a), math.sin(a); k.tube([(c * u, y, s * u) for u, y in ((R, y0), (R * 0.965, y0 + (y1 - y0) * 0.55), (R * 0.80, y0 + (y1 - y0) * 0.93), (0.044, y1))], 0.0014, m, 4)
        for u, f in ((0.62, 1.0), (0.36, 1.0)): k.tube(ring(R * u, y1 - q * 0.0018, 28), 0.0014, m, 4, closed=True)
    k.cyl(0.0460, 0.0060, (0, -0.0590, 0), "p_black", "y", 0.0020, 26); k.print("fan", 0.052, 0.052, (0, -0.0651, 0), "-y", 0.0002, 0.0255); k.cyl(0.0540, 0.0700, (0, 0.1240, 0), "p_black", "y", 0.0100, 26)
    for s in (-1, 1): k.box((s * R, -0.012, -0.012), (s * (R + 0.0100), 0.052, 0.012), m, 0.002)
    for i in range(6): k.box((-0.020, 0.1236, -0.020 + i * 0.008), (0.020, 0.1246, -0.017 + i * 0.008), "p_soft", 0, 1)
    k.done("cage", head); ctx.col(head, (0.380, 0.140, 0.380), (0, 0.020, 0)); ctx.col(head, (0.150, 0.130, 0.424), (0, 0.020, 0)); ctx.col(head, (0.424, 0.130, 0.150), (0, 0.020, 0))
    ctx.hs(head, {"joint": "rotary", "axis": "-x", "min": -20, "max": 70, "rest": 0, "feel": "knob", "friction": 9, "mass": 2.0, "part": "head", "name": "fan"})
    # rotor: three wide blades, pitch 32 degrees at the root and 20 at the tip
    for b in range(3):
        a0 = 2 * math.pi * b / 3; V, F = [], []; J, I = 7, 6
        for j in range(J):
            u = j / (J - 1); rr = 0.030 + 0.158 * u; w = math.radians(52 + 26 * math.sin(u * math.pi * 0.8)) * (0.9 if j else 0.7); p = math.radians(32 - 12 * u)
            for i in range(I): e = i / (I - 1) - 0.5; a = a0 + e * w + 0.28 * u; V.append((rr * math.cos(a), 0.018 + math.tan(p) * rr * e * w * 0.55 + 0.004 * (1 - (2 * e) ** 2), rr * math.sin(a)))
        for j in range(J - 1):
            for i in range(I - 1): F.append([j * I + i, (j + 1) * I + i, (j + 1) * I + i + 1, j * I + i + 1])
        o = np_mesh("blade", V, F, [(0, 0)] * (4 * len(F)), None, None, 80); hl.solidify(o, 0.0018, 0); hl.smooth(o, 60); k.add(o, "p_mid")
    k.cyl(0.0340, 0.0400, (0, 0.0380, 0), "p_dark", "y", 0.006, 24); k.cyl(0.0060, 0.0200, (0, 0.0560, 0), "steel", "y", 0, 10);        # hub, shaft into the motor
    rot = k.done("rotor", head); ctx.hs(rot, {"part": "rotor"})
    k.cyl(0.0150, 0.0160, (0, 0.0160, 0), "p_mid", "y", 0.002, 18); k.box((-0.0014, -0.0012, 0.002), (0.0014, -0.0002, 0.013), "p_white", 0, 1); kb = k.done("knob", head, (0.0, 0.1400, 0.0)); kb.rotation_euler = (0, 0, math.pi)
    ctx.hs(kb, {"joint": "rotary", "axis": "y", "min": 0, "max": 120, "detents": [0, 40, 80, 120], "feel": "knob_click", "part": "knob", "name": "fan switch"}); ctx.col(kb, (0.030, 0.018, 0.030), (0, 0.008, 0))
    return ctx.hs(root, {"prop": True, "mass": 3.4, "mat": "metal", "collider": "compound", "behavior": "floor_fan", "name": "floor fan", "com": [0, 0.03, 0.16]})
