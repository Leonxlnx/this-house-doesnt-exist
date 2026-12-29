"""Alarm panel beside the front door: white frame, glass front, small green lamp, a cover for the keys that folds down. Origin: wall plane, middle; front -Y."""
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at
import lean
META = {"id": "g_alarm_panel", "size": [0.150, 0.022, 0.112], "room": "f1_foyer"}

@lean.on
def build(ctx, seed=0):
    root = ctx.root("alarm_panel"); m = ctx.mat; white, blk, grey = m("liv_plastic_white"), m("liv_plastic_black"), m("liv_plastic_grey"); W, H, D = 0.150, 0.112, 0.0185
    P = [hl.extrude("body", hl.rounded_rect(W, H, 0.009, 5), D, (0, 0, 0), white, None, 0.0030, 2, plane="xz"), hl.extrude("screen", hl.rounded_rect(0.126, 0.050, 0.003, 3), 0.0008, (0, -D + 0.0002, 0.022), blk, None, 0.0003, 1, plane="xz")]
    for i, (w, z) in enumerate(((0.050, 0.034), (0.030, 0.024), (0.040, 0.014))): P.append(hl.box("line", (w, 0.0002, 0.0024 if i else 0.0052), (-0.058 + w / 2, -D - 0.0007, z), grey, None, 0))
    P += [hl.extrude("key", hl.rounded_rect(0.0160, 0.0064, 0.0020, 2), 0.0012, (-0.046 + 0.0230 * i, -D + 0.0002, -0.0195 - 0.0092 * j), grey, None, 0.0003, 1, plane="xz") for i in range(5) for j in range(3)]
    P += [hl.box("rib", (0.0220, 0.0004, 0.0012), (0.0, -D * 0.5 + 0.004 * i, H / 2 + 0.0001), grey, None, 0) for i in (-1, 0, 1)]; join_at(P, "alarm_panel", root)
    led = hl.cyl("led", 0.0016, 0.0006, (0.056, -D - 0.0004, 0.036), m("study_led"), root, 0, 10, axis="y"); led.visible_shadow = False
    f = join_at([hl.extrude("flap", hl.rounded_rect(0.128, 0.0360, 0.003, 3), 0.0024, (0, 0, 0.0180), white, None, 0.0007, 1, plane="xz"), hl.box("lip", (0.030, 0.0022, 0.0030), (0, -0.0032, 0.0335), white, None, 0.0007, 1)], "alarm_flap", root, (0, -D - 0.0014, -0.0475))
    ctx.hs(f, {"joint": "hinge", "axis": "x", "min": 0, "max": 100, "name": "alarm panel cover", "feel": "lid", "mass": 0.05, "gravity": False}); ctx.col(f, (0.128, 0.004, 0.036), (0, -0.0014, 0.018)); ctx.col(root, (W, D, H), (0, -D / 2, 0)); return root
