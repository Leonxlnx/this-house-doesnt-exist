"""Old schoolroom chair at Nora's desk: cream painted frame, bare seat in oak, two bent back slats.
0.43 x 0.47 x 0.84 m, seat at 0.445 (dining height, also right for grown up guests; Nora is 10 and tucks one foot under). Origin: floor, middle of the seat; the back is at +Y. One prop, 3.8 kg."""
from decor_common import *
META = {"id": "desk_chair", "size": [0.43, 0.47, 0.84], "room": "f2_guest"}
SEAT = 0.445; T = 0.020; FX, FY, BX = 0.172, -0.168, 0.158             # half distance of the front legs, their y, half distance of the back posts
POST = [(0.196, 0.0040), (0.178, 0.20), (0.170, 0.42), (0.186, 0.62), (0.226, 0.840)]          # (y, z) of the back posts: they stand out behind and lean back above the seat
def post_y(z): a = np.array(POST); return float(np.interp(z, a[:, 1], a[:, 0]))

def build(ctx, seed=0):
    k = K(ctx, seed); root = ctx.root("desk_chair"); paint, oak, felt = k.m("decor_paint_cream"), k.m("oak_furniture"), k.m("liv_felt"); zu = SEAT - T; P = []
    def dish(q):
        u, v = q[:, 0] / 0.210, q[:, 1] / 0.205; q[:, 0] *= 1 - 0.055 * v; r = 1 - 0.030 * (np.abs(u) * np.abs(v)) ** 5; q[:, 0] *= r; q[:, 1] *= r          # narrower at the back, round corners
        q[:, 2] -= np.where(q[:, 2] > 0, 0.0050, 0) * np.clip(1 - (u / 0.86) ** 2, 0, 1) * np.clip(1 - ((v - 0.12) / 0.80) ** 2, 0, 1); return q
    P.append(softbox("seat", (0.420, 0.410, T), 0.0055, 0.034, 2, dish, oak, seed=seed + 2, grain="y")); P[-1].location = (0, 0, SEAT - T / 2)
    for i, s in enumerate((-1, 1)):
        q = lambda h, x, y, z: [(x - h, y - h, z), (x + h, y - h, z), (x + h, y + h, z), (x - h, y + h, z)]
        P.append(block("front_leg", q(0.0125, s * (FX + 0.010), FY - 0.012, 0.0040), q(0.0175, s * FX, FY, zu + 0.001), paint, None, bev=0.0024, seed=seed + i)); P.append(wood_sweep("post", [(s * (BX + 0.008 * (1 - min(z / 0.42, 1))), y, z) for y, z in POST], 0.026, 0.033, paint, None, 0.0055, up=(0, 1, 0), seed=seed + 5 + i, steps=5))
        P.append(turned("side_rung", 0, [(0, 0.0075), (0.09, 0.0100), (0.18, 0.0105), (0.27, 0.0100), (0.340, 0.0075)], paint, None, (s * (FX + 0.0055), FY - 0.006, 0.165), 14, seed + 9 + i, (-90, 0, 0))); P.append(hl.box("side_rail", (0.016, 0.318, 0.048), (s * (FX + BX) / 2, 0.001, zu - 0.0235), paint, None, 0.0014, 1, rot=(0, 0, s * 2.4), grain="y", seed=i))
        for x, y in ((s * (FX + 0.010), FY - 0.012), (s * (BX + 0.008), POST[0][0])): P.append(hl.cyl("glide", 0.0085, 0.0045, (x, y, 0), felt, None, 0.0008, 12))
    P.append(hl.box("front_rail", (2 * FX - 0.034, 0.016, 0.048), (0, FY - 0.002, zu - 0.0235), paint, None, 0.0014, 1, grain="x")); P.append(hl.box("back_rail", (2 * BX - 0.024, 0.016, 0.048), (0, 0.170, zu - 0.0235), paint, None, 0.0014, 1, grain="x"))
    P.append(turned("cross_rung", 0, [(0, 0.0075), (0.12, 0.0105), (0.23, 0.0105), (2 * (FX + 0.0055), 0.0075)], paint, None, (-(FX + 0.0055), -0.006, 0.165), 14, seed + 20, (0, 90, 0)))
    for z, h in ((0.640, 0.062), (0.782, 0.084)): y = post_y(z); P.append(wood_sweep("slat", [(-BX, y, z), (-BX * 0.55, y + 0.013, z), (0, y + 0.018, z), (BX * 0.55, y + 0.013, z), (BX, y, z)], 0.0115, h, paint, None, 0.0045, seed=seed + int(z * 100), steps=4, twist=[9] * 17))
    join_at([bake(p) for p in P], "chair_body", root); k.cols(root, ((0.41, 0.40, T), (0, 0, SEAT - T / 2)), ((0.34, 0.020, 0.115), (0, post_y(0.775) + 0.010, 0.772), (-10, 0, 0)), ((0.34, 0.020, 0.070), (0, post_y(0.64) + 0.008, 0.640), (-8, 0, 0)), *[((0.028, 0.028, zu), (s * (FX + 0.005), FY - 0.006, zu / 2)) for s in (-1, 1)], *[((0.026, 0.034, 0.42), (s * (BX + 0.004), 0.183, 0.21)) for s in (-1, 1)], *[((0.026, 0.034, 0.42), (s * BX, 0.198, 0.63), (-7.6, 0, 0)) for s in (-1, 1)])
    ctx.fx("seat", {"seat": True, "eye": 0.76, "name": "chair"}, (0, -0.010, SEAT + 0.002), root); return k.prop(root, 3.8, "wood", "chair", "compound")
