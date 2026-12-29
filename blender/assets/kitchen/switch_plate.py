"""Decorator switch plate, one paddle per light group. lights: list of light groups. Origin: middle of the plate on the wall or tile face, front -Y.
Every paddle has two positions, 3.6 degrees to either side: one end pushed in, the other 2 mm proud."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_plate as sp, surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "switch_plate", "size": [0.121, 0.010, 0.119], "room": "f1_kitchen"}
NAMES = {"f1_kitchen_main": "kitchen light", "f1_kitchen_accent": "counter light", "hood_l": "hood light"}

@lean.on
def build(ctx, seed=0, lights=("f1_kitchen_main", "f1_kitchen_accent")):
    root = ctx.root("switch_plate"); xs = sp.plate(ctx, root, len(lights)); w, h = 0.0296, 0.0626; m = ctx.mat(sp.WHITE)
    for x, g in zip(xs, lights):
        F = []          # the frame of the switch, 0.4 mm inside the plate, 0.5 mm around the paddle
        for s in (-1, 1): F.append(hl.box("frame", (0.0012, 0.0054, 0.0664), (x + s * 0.0159, -sp.T + 0.0026, 0), m, root, 0.0004, 1)); F.append(hl.box("frame", (0.0330, 0.0054, 0.0012), (x, -sp.T + 0.0026, s * 0.0326), m, root, 0.0004, 1))
        hl.join(F, "frame"); R = []; n = 14
        for i in range(n + 1):          # side view of the paddle: two gently hollow halves that meet in a shallow break
            z = -h / 2 + h * i / n; t = abs(z) / (h / 2); y = 0.0022 - 0.0007 * math.sin(math.pi * t) - 0.0004 * (1 - t) ** 3 + 0.0004 * t; e = min(1.0, (1 - t) * h / 2 / 0.0012); y -= 0.0007 * (1 - math.sqrt(max(0.0, 1 - (1 - e) ** 2)))
            R.append([(sx * (w / 2 - o), -(y - dy), z) for sx, o, dy in ((-1, 0, 0.0058), (-1, 0, 0.0009), (-1, 0.0003, 0.0003), (-1, 0.0009, 0), (1, 0.0009, 0), (1, 0.0003, 0.0003), (1, 0, 0.0009), (1, 0, 0.0058))])
        r = sc.skin("rocker", R, m, root, cap0=True, cap1=True, angle=math.radians(50)); r.location = (x, -sp.T + 0.0010, 0)
        ctx.hs(r, {"part": "rocker", "joint": "toggle", "axis": "x", "min": -3.6, "max": 3.6, "name": NAMES.get(g, "light switch"), "feel": "switch", "light": g}); ctx.col(r, (w, 0.008, h), (0, 0, 0))
    return root
