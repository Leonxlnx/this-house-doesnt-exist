"""Upstairs hall: a long worn runner, a slim console under the window at its end, the schoolhouse clock, a mirror on a strap, pictures in unequal groups. World metres (floor z = 3.40); assets face -Y at rot 0.
Walls: N y 6.34 (free for pictures at x 5.7-6.5, 7.6-8.3, 10.3-12.6, 14.1-15.9), S y 4.86 from x 11.7. The place of the fallen photo (x 13.22, z 1.56, 0.40 x 0.48) stays empty. Small things come from the part "small" of this room (dress_rest), which runs after this file."""
import hl
from f2_guest import Spot, F2, G
N, S, E = 6.34, 4.86, 15.90

def window_end(ctx):
    M = hl.load_asset("decor/console_hall"); T = Spot(ctx, E - 0.015 - M.D / 2, 5.405, -90); T.body("decor/console_hall", "console_hall"); H = M.TOP + G; Z = M.SHELF + G; B = hl.load_asset("living/book").size          # not in the middle of the window: the basket with the washing needs its place. +x of this frame is south
    T.put("decor/lamp", 0.268, 0.006, H, 12, "lamp_hall", params={"kind": "mushroom", "group": "f2_hall_table", "watts": 5}); T.put("decor/vase", -0.290, 0.012, H, 35, "vase_hall", params={"kind": "belly", "stems": "euca", "count": 6, "length": 0.30}, seed=4)
    T.put("decor/accent", 0.030, 0.004, H, 0, "bowl_hall", params={"kind": "bowl"}); T.put("decor/accent", -0.136, -0.070, H, 38, "bird_hall", params={"kind": "bird", "n": 1})
    b = hl.load_asset("decor/basket").FLOOR["market"]; T.put("decor/basket", -0.188, 0.0, Z, 2, "basket_hall", params={"kind": "market"}); T.put("small/yarn", -0.245, 0.004, Z + b, 30, "yarn_hall_a", params={"kind": "ball", "color": 1}, seed=3); T.put("small/yarn", -0.137, -0.008, Z + b, 200, "yarn_hall_b", params={"kind": "ball", "color": 0}, seed=5)          # Carol forgot her wool at Easter
    for i, (n, y, r) in enumerate(((0, 5.292, -86), (2, 5.366, -93), (1, 5.488, -78))): ctx.place("decor/accent", at=(15.909, y, 4.245), rot=r, id=f"house_sill_{i}", params={"kind": "house", "n": n}, seed=i)          # three ceramic houses on the stool, one has been moved for the cleaning and not put back
    ctx.place("decor/vase", at=(15.907, 5.652, 4.245), rot=160, id="vase_sill_hall", params={"kind": "bud"}, seed=8); ctx.place("kids/toybits", at=(15.900, 5.421, 4.2455), rot=65, id="stone_hall", params={"kind": "stone", "n": 1}, seed=2)          # the flower was thrown away on Thursday, the vase stayed; Theo has parked a stone between two houses
    z = Z
    for i, (n, r) in enumerate(((22, 83), (12, 97), (30, 88))): T.put("living/book", 0.205 + 0.006 * i, 0.002, z, r, f"book_hall_{i}", params={"n": n, "pose": "flat"}); z += B(n)[2] + 0.0006
    T.put("decor/accent", 0.208, 0.014, z, 11, "needles_hall", params={"kind": "needles"})          # the needles that go with the wool, on the pile where Jess put them so that nobody sits on them

def layout(ctx):
    A = "decor/frame_art"; art = lambda id, wall, x, z, seed=0, **p: ctx.place(A, at=(x, N if wall == "N" else S, F2 + z), rot=0 if wall == "N" else 180, id=id, params=p, seed=seed)
    ctx.place("decor/rug", at=(11.68, 5.60, F2), rot=90, id="runner_hall", params={"kind": "runner", "flip": 0, "ripple": []}); window_end(ctx)
    # wool runner with brass rods on both flights to the loft, as in the foyer: 0.70 wide, in the middle of the treads (flights A3 and A4 in blender/shell/stairs.py)
    R2 = (6.49 - 3.40) / 17; ctx.place("fine/g_stair_runner", at=(7.5875, 4.40, 3.40), rot=180, id="stair_runner_loft_low", params={"n": 9, "run": 2.136 / 8, "rise": R2}); ctx.place("fine/g_stair_runner", at=(8.796, 2.00, 3.40 + 9 * R2), rot=0, id="stair_runner_loft_up", params={"n": 8, "run": 1.87 / 7, "rise": R2})
    ctx.place("decor/clock", at=(14.62, N, F2 + 1.66), rot=0, id="clock_hall", params={"kind": "school"}); ctx.place("decor/mirror_round", at=(15.29, N, F2 + 1.47), rot=0, id="mirror_hall")
    art("art_hall_big", "N", 11.62, 1.50, art="hollow", w=0.86, mat=0.070, kind="wide", tilt=0)
    art("art_hall_line", "N", 6.14, 1.50, 3, art="oneline", w=0.34, mat=0.070, kind="walnut", tilt=0); art("art_hall_boats", "N", 7.97, 1.50, 4, art="boats", w=0.38, mat=0.060, kind="walnut", tilt=0)
    # one grid of six equal frames instead of eleven unequal ones: 3 x 2, frames 0.44 wide, 8 cm of wall between them, middle of the grid 1.50 high (STYLE.md: eight; only five of the photos are landscape, so six with one print)
    for i, (id, pic) in enumerate((("garden", "ph4"), ("beach", "ph5"), ("roses", "ph7"), ("field", "ph2"), ("fall", "boats"), ("hike", "ph1"))): art("photo_hall_" + id, "S", 13.22 - 0.52 * (i % 3 - 1), 1.725 - 0.45 * (i // 3), 5 + i, art=pic, w=0.30, mat=0.050, kind="box", tilt=0)
    art("map_hall", "S", 15.06, 1.50, 9, art="townmap", w=0.44, mat=0.050, kind="walnut", tilt=0)
