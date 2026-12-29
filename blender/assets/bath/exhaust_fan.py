"""Ceiling exhaust fan cover, white, 0.33 x 0.33: rounded frame and a flat panel on four posts; the air goes in through a dark 12 mm slot all round, a little dust hangs on its edges. Origin: ceiling plane, middle; hangs down (-Z) 25 mm.
Hides the 0.29 register of the shell. Behaviour name for beh_house: exhaust_fan (runs with the room light, soft hum, takes the steam)."""
import os, sys, math, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import at, sc
META = {"id": "exhaust_fan", "size": [0.33, 0.33, 0.025], "room": "f2_primary_bath"}

def build(ctx, seed=0, w=0.330, id=None):
    root = ctx.root("exhaust_fan"); ctx.hs(root, {"behavior": "exhaust_fan", "name": "exhaust fan", **({"id": id} if id else {})}); m = ctx.mat("bath_fixtures_seat"); q = lambda h, r, z: at(z, sc.rrect(-h, h, -h, h, r, 7, 6, 6)); h = w / 2; dust = ctx.mat("bath_fixtures_dust")
    # frame: rounded outside, 19 mm face, a clean inner edge up to the dark housing
    R = [q(h, 0.026, -0.0002), q(h, 0.026, -0.0060), q(h - 0.0008, 0.0255, -0.0090), q(h - 0.0030, 0.024, -0.0118), q(h - 0.0070, 0.022, -0.0134), q(h - 0.0120, 0.020, -0.0140), q(h - 0.0188, 0.017, -0.0140), q(h - 0.0204, 0.016, -0.0135), q(h - 0.0212, 0.0155, -0.0122), q(h - 0.0214, 0.015, -0.0066)]
    bc.skin("frame", R, m, root, flip=True); hl.box("throat", (w - 0.042, w - 0.042, 0.0010), (0, 0, -0.0066), ctx.mat("bath_fixtures_shadow"), root, 0)
    p = h - 0.0334; P = [q(p - 0.0120, 0.012, -0.0130), q(p - 0.0030, 0.017, -0.0132), q(p - 0.0006, 0.0185, -0.0142), q(p, 0.019, -0.0158), q(p, 0.019, -0.0202), q(p - 0.0008, 0.0185, -0.0224), q(p - 0.0030, 0.017, -0.0240), q(p - 0.0070, 0.015, -0.0248), q(p - 0.0300, 0.012, -0.0250)]
    g = bc.skin("panel", P, m, root, cap0=True, cap1=True, flip=True, fn=bc.wave(0.00025, 0.16, 5 + seed)); ctx.hs(g, {"part": "grille"})
    for sx in (-1, 1):
        for sy in (-1, 1): hl.cyl("post", 0.0050, 0.0070, (sx * 0.086, sy * 0.086, -0.0134), m, root, 0, 14)
    # dust where the air turns: inner edge of the frame, edge of the panel
    k = 0.00012; bc.skin("dust", [q(h - 0.0160, 0.0184, -0.0140 - k), q(h - 0.0188, 0.017, -0.0140 - k), q(h - 0.0204 - k, 0.016, -0.0135 - k), q(h - 0.0212 - k, 0.0155, -0.0122)], dust, root, flip=True); bc.skin("dust", [q(p - 0.0006, 0.0185, -0.0142 + k), q(p + 0.0004, 0.019, -0.0158), q(p + 0.0004, 0.019, -0.0202), q(p - 0.0006, 0.0186, -0.0226)], dust, root, flip=True)
    ctx.col(root, (w, w, 0.025), (0, 0, -0.0125)); return root
