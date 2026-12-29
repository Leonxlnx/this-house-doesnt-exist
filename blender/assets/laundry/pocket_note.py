"""Lunch note that went through the wash in a pocket: 60 x 60 mm, was folded in four, does not lie flat any more. Lies on its back, words up (top of the note towards +Y). Origin: middle, on the ground."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc
META = {"id": "pocket_note", "size": [0.060, 0.060, 0.012], "room": "f1_laundry"}

def build(ctx, seed=0):
    w, h = lm.ATLAS["heart_note"]["size"]; n = 14
    def z(x, y):                 # two creases that keep their angle, a corner that curls, soft waves from the water
        a = 0.105 * abs(x) + 0.060 * abs(y); c = max(0.0, (x + y) / 0.060 - 0.55); return a + 0.030 * c * c + 0.0007 * math.sin(150 * x + 40 * y + seed) * math.sin(110 * y - 60 * x + 1.0)
    low = min(z((i / 40 - 0.5) * w, (j / 40 - 0.5) * h) for i in range(41) for j in range(41)); up = lambda x, q: (x * 0.994, (q - h / 2) * 0.996, z(x, q - h / 2) - low + 0.0004)
    o = lm.bent(ctx, "pocket_note", "heart_note", w, h, up, None, nx=n, ny=n); b = lm.flip(lm.bent(ctx, "pocket_note", "heart_note", w, h, lambda x, q: tuple(v - 0.0002 * (k == 2) for k, v in enumerate(up(x, q))), None, nx=n, ny=n, mat="paper_white")); o = hl.join([o, b], "pocket_note")
    ctx.col(o, (w * 0.96, h * 0.96, 0.0060), (0, 0, 0.0031)); kc.prop(ctx, o, 0.001, "paper", "lunch note", "compound", part="note"); return o
