"""65 inch flat TV on a slim wall mount, 1.449 x 0.830 m, 35 mm deep. Origin: wall plane, centre of the TV; front faces -Y.
Behaviour `tv` on the root draws on the child "screen" (material liv_tv_screen, unique 0-1 UVs). LED: child "standby"."""
import hl
from living_common import join_at
import lean
META = {"id": "tv", "size": [1.449, 0.063, 0.830], "room": "f1_living"}

@lean.on
def build(ctx, seed=0):
    root = ctx.root("tv"); m = ctx.mat; blk, metal = m("liv_plastic_black"), m("liv_metal_black"); W, H, y = 1.449, 0.830, -0.060; P = []
    P.append(hl.extrude("frame", hl.rounded_rect(W, H, 0.006, 3), 0.026, (0, y + 0.026, 0), metal, None, 0.0012, 2, plane="xz", holes=[hl.rounded_rect(W - 0.0050, H - 0.0070, 0.003, 2)]))
    P.append(hl.box("panel_back", (W - 0.008, 0.012, H - 0.010), (0, y + 0.018, 0), blk, None, 0.001)); P.append(hl.box("electronics", (1.02, 0.030, 0.36), (0, y + 0.036, -0.13), blk, None, 0.006))
    for i in range(26): P.append(hl.box("vent", (0.022, 0.001, 0.0035), (-0.40 + i * 0.032, y + 0.0512, 0.02), metal, None, 0))
    P.append(hl.box("mount", (0.44, 0.012, 0.42), (0, -0.0062, -0.02), metal, None, 0.002)); P += [hl.box("rail", (0.030, 0.022, 0.42), (s * 0.20, -0.020, -0.02), metal, None, 0.0015) for s in (-1, 1)]
    P.append(hl.box("channel", (0.056, 0.0150, 0.130), (0.031, -0.0074, -0.4200), m("liv_painted_white"), None, 0.0022, 2)); P.append(hl.box("channel_lid", (0.044, 0.0020, 0.128), (0.031, -0.0156, -0.4200), m("liv_painted_white"), None, 0.0008, 1))          # the cables of the television and of the soundbar go down in here
    P.append(hl.box("chin", (0.070, 0.0030, 0.0040), (0, y - 0.0002, -H / 2 + 0.0028), blk, None, 0.0008))
    join_at(P, "tv_body", root)
    s = hl.box("screen", (W - 0.0062, 0.003, H - 0.0088), (0, y + 0.0045, 0.0010), m("liv_tv_screen"), root, 0.0004); hl.uv_unit(s, "y"); ctx.hs(s, {"part": "screen"})
    d = hl.cyl("standby", 0.0014, 0.0006, (0.026, y - 0.0016, -H / 2 + 0.0028), m("liv_led_red"), root, 0, 12, axis="y"); ctx.hs(d, {"part": "standby"})
    ctx.hs(root, {"behavior": "tv", "group": "f1_living_tv", "name": "TV"})
    ctx.fx("tv_light", {"light": {"group": "f1_living_tv", "type": "rect", "size": [1.3, 0.72], "watts": 7, "kelvin": 6800, "range": 5}}, (0, y - 0.03, 0), root, (-90, 0, 0))
    ctx.col(root, (W, 0.052, H), (0, -0.036, 0))
    return root
