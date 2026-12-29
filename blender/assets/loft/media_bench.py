"""Low walnut bench for under the screen, 1.80 x 0.40 x 0.42 m: mitred box on a black steel frame, a flap door on each side, open bay in the middle with a shelf, on it a disc player with a small display.
Front -Y, origin on the floor, back at y = +0.20. TOP = 0.420, BAY = x range of the bay, SHELF, FLOOR = heights there. Joints "left flap", "right flap" (fall forward), part "disc" (screen of the player)."""
import math
import hl
from loft_common import *
META = {"id": "media_bench", "size": [1.800, 0.420, 0.420], "room": "f3_loft"}
W, D, TOP, T = 1.800, 0.400, 0.420, 0.022; LEG = 0.110; FLOOR, SHELF, BAY = LEG + T, 0.2600, (-0.330, 0.330)

def build(ctx, seed=0):
    m = ctx.mat; root = ctx.root("media_bench"); wood, steel, dark, black = m("walnut"), m("loft_powder"), m("loft_dark"), m("loft_plastic_black"); P = []; hw, y0, y1 = W / 2, -D / 2, D / 2
    B(P, "top", (-hw, y0, TOP - T), (hw, y1, TOP), wood, 0.0016, 2, grain="x", seed=41); B(P, "floor", (-hw + T, y0 + 0.0006, LEG), (hw - T, y1, LEG + T), wood, 0.0012, 2, grain="x", seed=42)
    for s in (-1, 1): a, b = sorted((s * hw, s * (hw - T))); B(P, "side", (a, y0, LEG), (b, y1, TOP - T - 0.0002), wood, 0.0014, 2, grain="z", seed=43 + s); a, b = sorted((s * BAY[1], s * (BAY[1] + T))); B(P, "part", (a, y0 + 0.004, LEG + T), (b, y1 - 0.008, TOP - T), wood, 0.0010, 2, grain="z", seed=45 + s)
    B(P, "back", (-hw + T, y1 - 0.008, LEG + T), (hw - T, y1 - 0.001, TOP - T), wood, 0.0004, grain="x", seed=48); P.append(hl.cyl("cable_hole", 0.0260, 0.0010, (0.210, y1 - 0.0082, SHELF + 0.075), dark, None, 0, 28, rot=(90, 0, 0))); B(P, "shelf", (BAY[0], y0 + 0.020, SHELF - 0.016), (BAY[1], y1 - 0.009, SHELF), wood, 0.0010, 2, grain="x", seed=49)
    # frame of square tube
    q = 0.022
    for s in (-1, 1): x = s * (hw - 0.170); [B(P, "leg", (x - q / 2, y - q / 2, 0.003), (x + q / 2, y + q / 2, LEG - 0.0004), steel, 0.0016, 2) for y in (y0 + 0.050, y1 - 0.050)]; B(P, "tie", (x - q / 2, y0 + 0.050 + q / 2, LEG - q), (x + q / 2, y1 - 0.050 - q / 2, LEG - 0.0004), steel, 0.0014, 2); [P.append(hl.cyl("glide", 0.0095, 0.0032, (x, y, 0.0002), dark, None, 0.0006, 16)) for y in (y0 + 0.050, y1 - 0.050)]
    for y in (y0 + 0.050, y1 - 0.050): B(P, "beam", (-hw + 0.170 + q / 2, y - q / 2, LEG - q), (hw - 0.170 - q / 2, y + q / 2, LEG - 0.0004), steel, 0.0014, 2)
    # disc player on the shelf
    px, pz = -0.055, SHELF + 0.0065; w, d, h = 0.360, 0.225, 0.048; yp = y0 + 0.060; B(P, "player", (px - w / 2, yp, pz), (px + w / 2, yp + d, pz + h), black, 0.0030, 3); B(P, "player_face", (px - w / 2 + 0.002, yp - 0.0030, pz + 0.002), (px + w / 2 - 0.002, yp + 0.002, pz + h - 0.002), m("loft_arc_black"), 0.0020, 2)
    B(P, "tray", (px - 0.150, yp - 0.0036, pz + 0.0260), (px + 0.010, yp - 0.0026, pz + 0.0390), black, 0.0006); B(P, "tray_gap", (px - 0.151, yp - 0.0032, pz + 0.0250), (px + 0.011, yp - 0.0024, pz + 0.0400), dark, 0); [P.append(hl.cyl("key", 0.0048, 0.0014, (px + 0.120 + 0.018 * i, yp - 0.0030, pz + 0.0320), black, None, 0.0004, 18, rot=(90, 0, 0))) for i in range(3)]; [P.append(hl.cyl("foot", 0.0110, 0.0062, (px + a * 0.150, yp + 0.112 + b * 0.085, SHELF + 0.0003), dark, None, 0.0006, 18)) for a in (-1, 1) for b in (-1, 1)]
    P.append(hl.tube("wire", hl.catmull([(px + 0.10, yp + d - 0.002, pz + 0.024), (px + 0.13, yp + d + 0.020, pz + 0.024), (0.190, y1 - 0.030, pz + 0.050), (0.208, y1 - 0.012, SHELF + 0.074), (0.210, y1 - 0.004, SHELF + 0.075)], 5), 0.0030, mat=dark, n=8))
    s = np_mesh("disc", [(-0.034, 0, -0.0062), (0.034, 0, -0.0062), (0.034, 0, 0.0062), (-0.034, 0, 0.0062)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], m("loft_led"), root, (px + 0.062, yp - 0.0034, pz + 0.0320), angle=30); ctx.hs(s, {"part": "disc"})
    one(P, "bench_body", root); c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)))
    c((-hw, y0, TOP - T), (hw, y1, TOP)); c((-hw, y0, LEG), (hw, y1, LEG + T)); [c((x - T / 2, y0, LEG), (x + T / 2, y1, TOP - T)) for x in (-hw + T / 2, hw - T / 2, BAY[0] - T / 2, BAY[1] + T / 2)]; c((-hw, y1 - 0.010, LEG), (hw, y1, TOP)); c((BAY[0], y0 + 0.02, SHELF - 0.016), (BAY[1], y1, SHELF)); c((px - w / 2, yp, SHELF), (px + w / 2, yp + d, pz + h)); [c((x - 0.012, y0 + 0.04, 0), (x + 0.012, y1 - 0.04, LEG)) for x in (-hw + 0.17, hw - 0.17)]
    # flaps: hinged at the lower edge, a finger hole at the top
    for s, name in ((-1, "left flap"), (1, "right flap")):
        x0, x1 = sorted((s * (BAY[1] + T + 0.0015), s * (hw - T - 0.0015))); z0, z1 = LEG + T + 0.0015, TOP - T - 0.0020; cx = (x0 + x1) / 2; hole = [(cx + 0.0125 * math.cos(2 * math.pi * i / 24), z1 - 0.0300 + 0.0125 * math.sin(2 * math.pi * i / 24)) for i in range(24)]
        K = [hl.extrude("flap", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.018, (0, y0 + 0.0200, 0), wood, None, 0.0012, 2, plane="xz", holes=[hole], grain="x", seed=51 + s)]; o = join_at(K, "flap_l" if s < 0 else "flap_r", root, (cx, y0 + 0.0110, z0), pivot=(cx, y0 + 0.0110, z0)); ctx.hs(o, {"joint": "hinge", "axis": "x", "min": 0, "max": 92, "feel": "cabinet_soft", "name": name}); ctx.col(o, (x1 - x0, 0.018, z1 - z0), (0, 0, (z1 - z0) / 2))
    ctx.hs(root, {"name": "media bench", "mat": "wood"}); return root
