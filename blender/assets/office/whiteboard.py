"""Whiteboard, 110 x 80 cm, thin aluminium frame, tray for markers. Origin: on the wall behind the middle of the board, front -Y. The punch list of the bridge and a horse are printed on it (office/board.png);
it can be written on with every marker (hs write) and wiped (behaviour whiteboard). TRAY = (y, z) of the tray floor for markers and eraser, which are things of their own. kind = "eraser": the felt eraser, lying, long side along X."""
import hl
from office_common import Kit
META = {"id": "whiteboard", "size": [1.10, 0.060, 0.80], "room": "f2_office"}
W, H = 1.100, 0.800; TRAY = (-0.0450, -0.4115)      # the eraser is 48 mm deep and stands in front of the frame (19 mm)

def eraser(ctx, seed):
    root = ctx.root("eraser"); k = Kit(ctx, seed); k.box((-0.062, -0.022, 0), (0.062, 0.022, 0.0120), "web", 0.002); k.box((-0.064, -0.024, 0.0115), (0.064, 0.024, 0.0300), "p_blue", 0.004, 3); k.box((-0.059, -0.019, 0.0002), (0.022, 0.017, 0.0009), "p_dark", 0.0003, 1); k.done("eraser", root); ctx.col(root, (0.128, 0.048, 0.030), (0, 0, 0.0150))
    return ctx.hs(root, {"prop": True, "mass": 0.045, "mat": "fabric", "collider": "compound", "name": "board eraser", "behavior": "use_eraser"})

def build(ctx, seed=0, kind="board"):
    if kind == "eraser": return eraser(ctx, seed)
    root = ctx.root("whiteboard"); k = Kit(ctx, seed); a = "aluminium"
    k.box((-W / 2 + 0.004, -0.0140, -H / 2 + 0.004), (W / 2 - 0.004, -0.0020, H / 2 - 0.004), "p_light", 0.0005, 1)
    for s in (-1, 1): k.box((-W / 2, -0.0190, s * (H / 2 - 0.0070) - 0.0070), (W / 2, -0.0010, s * (H / 2 - 0.0070) + 0.0070), a, 0.0020, grain="x"); k.box((s * (W / 2 - 0.0070) - 0.0070, -0.0188, -H / 2 + 0.013), (s * (W / 2 - 0.0070) + 0.0070, -0.0010, H / 2 - 0.013), a, 0.0020, grain="z")
    for sx in (-1, 1):
        for sz in (-1, 1): k.box((sx * (W / 2 - 0.014) - 0.0150, -0.0205, sz * (H / 2 - 0.014) - 0.0150), (sx * (W / 2 - 0.014) + 0.0150, -0.0005, sz * (H / 2 - 0.014) + 0.0150), "p_mid", 0.0040)
    # tray: bottom, lip, two tabs that hook it to the frame; 42 cm long, not in the middle
    y, z = TRAY; k.box((-0.300, -0.0720, z - 0.0020), (0.120, -0.0010, z), a, 0.0006, 1); k.box((-0.300, -0.0740, z - 0.0020), (0.120, -0.0715, z + 0.0070), a, 0.0008, 1); [k.box((x, -0.0204, z - 0.0010), (x + 0.025, -0.0186, z + 0.0200), a, 0.0006, 1) for x in (-0.2850, -0.0450)]; k.done("frame", root)
    b = hl.box("surface", (W - 0.028, 0.0010, H - 0.028), (0, -0.0145, 0), ctx.mat("office_board"), root, 0); hl.uv_unit(b, "y"); b.name = "surface"
    ctx.col(root, (W, 0.0150, H), (0, -0.0075, 0)); ctx.col(root, (0.420, 0.0720, 0.0040), (-0.090, -0.0370, z - 0.0020)); ctx.col(root, (0.420, 0.0030, 0.0090), (-0.090, -0.0728, z + 0.0025)); return ctx.hs(root, {"name": "whiteboard", "write": True, "behavior": ["whiteboard", "use_target"]})
