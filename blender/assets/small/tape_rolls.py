"""Rolls of tape, half used. kind: duct, masking, packing, electrical. upright=True: stands on its edge and can roll away. left 0..1 = how much is still on the roll."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise
META = {"id": "tape_rolls", "size": [0.12, 0.12, 0.048], "room": "garage"}
#        cell        full r  core r  core t  width  kg    label
SPEC = {"duct": ("duct", 0.060, 0.0380, 0.0026, 0.048, 0.52, "duct tape"), "masking": ("cream", 0.0575, 0.0380, 0.0022, 0.024, 0.20, "masking tape"), "packing": ("brown_tape", 0.0550, 0.0380, 0.0026, 0.048, 0.30, "packing tape"), "electrical": ("black", 0.0300, 0.0160, 0.0016, 0.0185, 0.05, "electrical tape")}

def roll(k, spec, left=0.7, upright=False, **_):
    cell, R, rc, tc, w, m, name = spec; R = rc + tc + (R - rc - tc) * (0.22 + 0.78 * left); n = 44
    prof = [(rc + tc, 0.0004), (R - 0.0006, 0.0), (R, 0.0008)] + [(R + (0.00018 if i % 2 else 0), w * i / 4) for i in range(1, 4)] + [(R, w - 0.0008), (R - 0.0006, w), (rc + tc, w - 0.0004), (rc + tc, 0.0004)]
    k.lathe(cell, prof, n=n); k.bend(lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0007 * noise(P * [1, 1, 0], 55, k.seed) * (P[:, 2] > w / 2)], 1))        # layers that slipped a little
    k.lathe("duct_core" if False else "@cardboard", [(rc, 0.0008), (rc + tc, 0.0008), (rc + tc, w - 0.0008), (rc, w - 0.0008), (rc, 0.0008)], n=30)
    a0 = math.radians(40 + 50 * k.r.random()); P = []                                                                                                      # the free end, folded over and standing off a little
    for i in range(9): t = i / 8; q = R + 0.0003 + (0.0110 if cell != "duct" else 0.0060) * t ** 2.4; a = a0 - t * 0.42; P.append((q * math.cos(a), q * math.sin(a), w / 2))
    k.sweep(cell, P, hl.rounded_rect(0.00045, w - 0.0004, 0.0001, 1)); mass = m * (0.25 + 0.75 * left)
    if upright: k.turn(Matrix.Rotation(math.radians(90), 4, "X")); return k.done(mass, "plastic", name, collider="cylinder", rolls=True)
    for i in range(8): a = math.radians(45 * i); t = R - rc; k.col((t, 2 * R * math.tan(math.pi / 8) * 0.98, w), ((rc + t / 2) * math.cos(a), (rc + t / 2) * math.sin(a), w / 2), (0, 0, 45 * i))
    k.done(mass, "plastic", name)

build = assembler({n: (lambda k, s=s, **p: roll(k, s, **p)) for n, s in SPEC.items()})
