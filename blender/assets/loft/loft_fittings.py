"""Fixed fittings of the loft. kind:
rail (cap moulding where the knee wall meets the slope: w long, origin on the wall at the joint, front -Y),
speaker (flush loudspeaker in the wall: w x h, white frame, fine grille, two magnets' dimples; origin wall plane), ceiling (the round one, r; origin ceiling plane, looks down),
sub (subwoofer, walnut cube on rubber feet with a cloth front that comes off as in the shops; origin floor),
skylight (casing, w x h of the opening, origin = middle of the opening in the plane of the slope, front -Y before it is tilted; its shade is a part with the behaviour of the other shades and an oak pull bar),
frame (three pictures in one row are decor/frame_art; this is the oak frame with glass for the high scores: w x h of the opening, origin = middle on the wall),
register (long flat air slot)."""
import math
import hl
from loft_common import *
META = {"id": "loft_fittings", "size": [1.0, 0.03, 0.08], "room": "f3_loft"}
WELL, STEEP = 0.180, 0.8333                                      # the well behind the plane of the slope is 0.215 deep, measured straight up: its upper and lower wall stand upright, so at the depth d they lie STEEP * d further up the slope

def rail(ctx, root, w=3.0, **_):
    sec = [(0, -0.074), (0.0100, -0.074), (0.0120, -0.0715), (0.0120, -0.030), (0.0150, -0.026), (0.0205, -0.024), (0.0225, -0.0205), (0.0225, -0.0080), (0.0200, -0.0045), (0, -0.0045)]          # out of the wall, up
    P = [hl.sweep("rail", [(w / 2, 0, 0), (-w / 2, 0, 0)], [(a, b) for a, b in sec][::-1], mat=ctx.mat("paint_trim_white"))]
    lo = min(v.co.y for v in P[0].data.vertices)
    if lo > -0.001: hl.delete(P[0]); P = [hl.sweep("rail", [(-w / 2, 0, 0), (w / 2, 0, 0)], sec, mat=ctx.mat("paint_trim_white"))]
    one(P, "knee_rail", root); return "trim"

def _grille(P, pts, y, mat, dark):
    P.append(hl.extrude("cloth", pts, 0.0012, (0, y, 0), dark, None, 0, 1, plane="xz"))

def speaker(ctx, root, w=0.210, h=0.330, **_):
    white, cloth = ctx.mat("loft_white_plastic"), ctx.mat("liv_linen_white"); P = [hl.extrude("frame", hl.rounded_rect(w, h, 0.012, 4), 0.0050, (0, 0, 0), white, None, 0.0012, 1, plane="xz", holes=[hl.rounded_rect(w - 0.016, h - 0.016, 0.006, 3)]), hl.extrude("grille", hl.rounded_rect(w - 0.0166, h - 0.0166, 0.0058, 3), 0.0036, (0, 0, 0), cloth, None, 0.0008, 1, plane="xz")]
    one(P, "wall_speaker", root); return "loudspeaker"

def ceiling(ctx, root, r=0.105, **_):
    white, cloth = ctx.mat("loft_white_plastic"), ctx.mat("loft_grey_plastic"); one([hl.lathe("ring", [(r - 0.006, 0), (r, 0), (r, -0.0020), (r - 0.0015, -0.0042), (r - 0.0065, -0.0042), (r - 0.0075, -0.0030)], (0, 0, 0), white, None, 36), hl.lathe("grille", [(0, -0.0036), (r - 0.0076, -0.0030)], (0, 0, 0), white, None, 36)], "ceiling_speaker", root); return "loudspeaker"

def sub(ctx, root, s=0.360, **_):
    wood, cloth, rub = ctx.mat("walnut"), ctx.mat("liv_wool_charcoal"), ctx.mat("rubber_black"); P = []; h = s; z = 0.018
    B(P, "case", (-s / 2, -s / 2 + 0.020, z), (s / 2, s / 2, z + h), wood, 0.0035, 2, grain="x", seed=5); P.append(softbox("cloth", (s - 0.012, 0.018, h - 0.012), 0.006, 0.09, 2, None, cloth, None, (0, -s / 2 + 0.0105, z + h / 2))); P += [hl.cyl("foot", 0.018, z + 0.0004, (x * (s / 2 - 0.04), y * (s / 2 - 0.045), 0), rub, None, 0.002, 14) for x in (-1, 1) for y in (-1, 1)]
    P.append(hl.cyl("led", 0.0016, 0.0006, (0, -s / 2 + 0.0012, z + 0.022), ctx.mat("study_led"), None, 0, 8, axis="y")); one(P, "subwoofer", root); ctx.col(root, (s, s, h + z), (0, 0, (h + z) / 2)); return "subwoofer"

def skylight(ctx, root, w=0.80, h=1.432, drawn=0.22, **_):
    trim, cloth, white, oak = ctx.mat("paint_trim_white"), ctx.mat("ext_shade"), ctx.mat("plastic_white"), ctx.mat("oak_furniture"); P = []; e = 0.004; a, b = w / 2 - e, h / 2 - e; cw = 0.068
    # casing: four mitred boards, a small step inside, eased outside. Path counter-clockwise seen from the room
    sec = [(0, 0), (0, 0.0120), (0.0030, 0.0150), (0.0580, 0.0180), (0.0650, 0.0175), (cw, 0.0145), (cw, 0)]; ring_ = [(-a, -b), (a, -b), (a, b), (-a, b)]; V, F, U = [], [], []; n = len(sec)
    for x, z in ring_: V += [(x + (1 if x > 0 else -1) * o, -t, z + (1 if z > 0 else -1) * o) for o, t in sec]
    for i in range(4):
        j = (i + 1) % 4; L = 2 * (a if i % 2 == 0 else b)
        for k in range(n - 1): F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1)); U += [(sec[k][0], 0), (sec[k][0], L), (sec[k + 1][0], L), (sec[k + 1][0], 0)]
    o = np_mesh("casing", V, F, U, trim, None, angle=35); s = sum(p.normal.y * p.area for p in o.data.polygons)
    if s > 0: o.data.flip_normals(); hl.split_normals(o.data)
    P.append(o)
    # inside the well: cassette tucked under its upper wall, two side channels down to the lower one, the shade between them
    yw = 0.060; up = h / 2 + STEEP * (yw - 0.026) - 0.003; low = -h / 2 + STEEP * (yw + 0.010) + 0.002; P.append(hl.box("cassette", (w - 0.006, 0.052, 0.056), (0, yw, up - 0.028), white, None, 0.006, 2))
    for s in (-1, 1): P.append(hl.box("channel", (0.016, 0.020, up - 0.058 - low), (s * (w / 2 - 0.0112), yw, (up - 0.058 + low) / 2), white, None, 0.0012, 1))
    one(P, "skylight_trim", root); zc = up - 0.052; full = zc - 0.0240 - low; D = drawn * full; hw = w / 2 - 0.0130
    g = np_mesh("shade_cloth", [(-hw, 0.0004, 0), (hw, 0.0004, 0), (hw, 0.0004, D), (-hw, 0.0004, D), (-hw, -0.0004, 0), (hw, -0.0004, 0), (hw, -0.0004, D), (-hw, -0.0004, D)], [(1, 0, 3, 2), (4, 5, 6, 7)], [(hw, 0), (-hw, 0), (-hw, D), (hw, D), (-hw, 0), (hw, 0), (hw, D), (-hw, D)], cloth, None, angle=30)
    bar = hl.box("hem", (2 * hw, 0.0130, 0.0240), (0, 0, -0.0120), oak, None, 0.0030, 2, grain="x", seed=4); lip = hl.box("lip", (0.110, 0.0120, 0.0070), (0, -0.0110, -0.0160), oak, None, 0.0024, 2, grain="x", seed=5)
    o = join_at([bar, lip, g], "skylight_shade", root, (0, yw, zc - D)); ctx.hs(o, {"joint": "slide", "axis": "-z", "min": -round(D - 0.030, 4), "max": round(full - D, 4), "name": "skylight shade", "feel": "generic", "mass": 0.6, "friction": 3.5, "damping": 9, "hand": 30, "latch": False, "behavior": "roller_shade", "drop": round(D, 4)}); ctx.col(o, (2 * hw, 0.020, 0.030), (0, 0, -0.013)); return "skylight frame"

def frame(ctx, root, w=0.105, h=0.140, mat=0.035, **_):
    oak = ctx.mat("oak_furniture"); a, b = w / 2 + mat, h / 2 + mat; sec = [(-0.0030, 0.0040), (-0.0030, 0.0150), (0, 0.0170), (0.0120, 0.0190), (0.0140, 0.0175), (0.0140, 0.0010), (0, 0.0010)]; P = []; V, F, U = [], [], []; n = len(sec)
    for x, z in ((-a, -b), (a, -b), (a, b), (-a, b)): V += [(x + (1 if x > 0 else -1) * o, -t, z + (1 if z > 0 else -1) * o) for o, t in sec]
    for i in range(4):
        j = (i + 1) % 4; L = 2 * (a if i % 2 == 0 else b)
        for k in range(n - 1): F.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1)); U += [(sec[k][0] + i * 0.3, 0), (sec[k][0] + i * 0.3, L), (sec[k + 1][0] + i * 0.3, L), (sec[k + 1][0] + i * 0.3, 0)]
    o = np_mesh("frame", V, F, U, oak, None, angle=35)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0: o.data.flip_normals(); hl.split_normals(o.data)
    P.append(o); P.append(hl.box("board", (2 * a, 0.0020, 2 * b), (0, -0.0022, 0), ctx.mat("liv_mat_board"), None, 0, 1)); one(P, "frame", root); return "frame"

def soundbar(ctx, root, w=0.920, **_):
    """On the media bench, in front of the outlet; the cable leaves behind it."""
    black, cloth, rub = ctx.mat("liv_metal_black"), ctx.mat("liv_wool_charcoal"), ctx.mat("rubber_black"); d, h, z = 0.080, 0.064, 0.003; P = [hl.extrude("cloth", hl.rounded_rect(w - 0.030, d - 0.002, 0.014, 4), h - 0.004, (0, 0, z + 0.002), cloth, None, 0.0040, 2)]
    P += [hl.extrude("end", hl.rounded_rect(0.030, d, 0.012, 4), h, (s * (w / 2 - 0.015), 0, z), black, None, 0.0024, 2) for s in (-1, 1)] + [hl.cyl("foot", 0.009, z + 0.001, (s * (w / 2 - 0.10), 0, 0), rub, None, 0, 12) for s in (-1, 1)] + [hl.cyl("key", 0.0050, 0.0012, (0.018 * i, 0.010, z + h - 0.0022), black, None, 0.0003, 12) for i in (-1, 0, 1)]
    one(P, "soundbar", root); ctx.col(root, (w, d, h + z), (0, 0, (h + z) / 2)); return "soundbar"

KINDS = {"soundbar": soundbar, "rail": rail, "speaker": speaker, "ceiling": ceiling, "sub": sub, "skylight": skylight, "frame": frame}
def build(ctx, seed=0, kind="rail", **p):
    root = ctx.root("loft_" + kind); name = KINDS[kind](ctx, root, **p); ctx.hs(root, {"name": name, "mat": "wood" if kind in ("rail", "sub", "skylight", "frame") else "plastic"}); return root
