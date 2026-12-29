"""Small wireless speaker, stands. n = 0 grey cloth, 1 green cloth. Three press buttons on top (parts down, play, up), plays music when used (gadget_desk)."""
import hl
from desk_common import join, lay, move, paint, prop, tile
from desk_device import patch
META = {"id": "speaker", "size": [0.076, 0.076, 0.100], "room": "f1_kitchen"}

def build(ctx, seed=0, n=0):
    root = ctx.root("speaker"); R = 0.0372; b = hl.lathe("cloth", [(R - 0.0012, 0.0100), (R, 0.0114), (R + 0.0003, 0.0500), (R, 0.0886), (R - 0.0012, 0.0900)], n=36); paint(ctx, b, ["p_grey", "p_sage"][n % 2]); tile(ctx, b, ["mesh_grey", "mesh_green"][n % 2], "z", 6, 0.0100, 0.0400)
    foot = hl.lathe("foot", [(0, 0), (0.0310, 0), (0.0325, 0.0008), (0.0330, 0.0020), (0.0352, 0.0035), (0.0374, 0.0070), (0.0376, 0.0098), (0.0366, 0.0104)], n=36); paint(ctx, foot, "p_soft"); top = hl.lathe("top", [(0.0366, 0.0896), (0.0377, 0.0902), (0.0376, 0.0930), (0.0362, 0.0958), (0.0330, 0.0968), (0.0290, 0.0962), (0, 0.0958)], n=36); paint(ctx, top, "p_soft"); port = patch(ctx, "port", 0.0092, 0.0036, 0.0016, (0, 0.0366, 0.0060), "p_black", 0.0010, 3, "y")
    seam = patch(ctx, "seam", 0.0007, 0.0780, 0, (0, 0.0372, 0.0500), "p_black", 0.0004, 3, "y"); loop = hl.sweep("strap", hl.catmull([(0.0365, 0.0010, 0.0800), (0.0450, 0.0025, 0.0790), (0.0490, 0.0010, 0.0700), (0.0480, -0.0010, 0.0590), (0.0440, -0.0010, 0.0540), (0.0372, 0, 0.0560)], 4), hl.rounded_rect(0.0055, 0.0016, 0.0005, 1), up=(1, 0, 0)); paint(ctx, loop, ["rubber_black", "tan_leather"][n % 2]); join([b, foot, top, port, seam, loop], "speaker", root)
    for part, x, name in (("down", -0.0170, "quieter"), ("play", 0, "play"), ("up", 0.0170, "louder")):
        k = [hl.lathe("key", [(0, 0.0022), (0.0046, 0.0022), (0.0054, 0.0018), (0.0058, 0.0008), (0.0058, -0.0010)][::-1], n=20)]; paint(ctx, k[0], "rubber_black"); sg = [patch(ctx, "sign", 0.0042, 0.0008, 0, (0, 0, 0.0022), "p_offwhite", 0.00004)] if part != "play" else []
        if part == "up": sg.append(patch(ctx, "sign", 0.0008, 0.0042, 0, (0, 0, 0.0022), "p_offwhite", 0.00004))
        if part == "play": t = hl.extrude("sign", [(-0.0014, -0.0021), (0.0023, 0), (-0.0014, 0.0021)], 0.00004, (0, 0, 0.0022), None, None, 0); sg.append(paint(ctx, t, "p_offwhite"))
        o = join([*k, *sg], f"key_{part}", root, (x, 0, 0.0960)); ctx.hs(o, {"joint": "press", "axis": "-z", "depth": 0.0010, "name": name, "feel": "button", "part": part}); ctx.col(o, (0.011, 0.011, 0.003), (0, 0, 0.0007))
    c = hl.cyl("col_body", 0.0374, 0.0962, (0, 0, 0), None, root, 0, 18); ctx.hs(c, {"collider": "cylinder"}); c.hide_render = True; return prop(ctx, root, 0.42, "plastic", "speaker", behavior="gadget_desk", kind="speaker", look=n % 2)
