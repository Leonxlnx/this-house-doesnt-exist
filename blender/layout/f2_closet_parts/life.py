"""The walk-in closet, lived in (lane D, part life_bedrooms; cook/lanes/D/life_bedrooms.md). World metres; what lies on the chest in the frame of its top (middle, +y to the wall, +x is west). Furniture, clothes, hamper and suitcase: f2_closet.py, drawers: inside.py, traces: traces.py.
Today: the blue shirt is gone from the rod (Mark had it on for the bridge at eleven, now it lies in the basket), Jess has kicked off her wine red pumps beside the ottoman, on the ottoman waits what has to be ironed since Thursday, and behind the store bag stands Nora's birthday present."""
import importlib.util, math, os, sys
import hl
def _kit():
    if "lb_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "lb_kit.py"); s = importlib.util.spec_from_file_location("lb_kit", f); m = importlib.util.module_from_spec(s); sys.modules["lb_kit"] = m; s.loader.exec_module(m)
    return sys.modules["lb_kit"]
K = _kit(); F2, A, RUG = 3.40, 0.0005, 0.0078; CLOTH = "small/lb_cloth"

def rods(s):
    """The gap: where the good shirt hung there is a wire hanger of the cleaners, a second one among the coats, and a third fell down when he pulled at the shirt."""
    s.swap("hang_1_5", "closet/hall_coat", {"kind": "wire"}); s.swap("hang_2_8", "closet/hall_coat", {"kind": "wire"}); s.swap("hang_4_5", "closet/hall_coat", {"kind": "plastic"})
    s.raw("closet/hall_coat", (0.955, 0.790, F2 + 0.0027 + A), (90, 0, 62), {"kind": "wire"}, id="hanger_floor")          # lies flat: 5.5 mm thick, its middle 2.7 above the floor
    s.move("fold_knit_b_2", 0.055)                                                     # top sweater pulled forward 55 mm and left that way; it cannot turn, the tower is just as wide as two stacks
    s.pose("boots_low_l", (0.4742, 1.9085, F2 + 0.089 + 0.0536), (0, 97.5, 96))          # one boot has fallen on its side, the shaft points north, away from its brother; the pose is the one in which it came to rest in the physics (its sole is wider than its shaft)

def top_boards(s):
    """On the case, 2.34 above the floor: the small hard case of last July, on its back with the wheels to the wall, the tag of the airport still on it; beside it a box from her school days."""
    s.raw("closet/hall_case", (0.10 + 0.014, 0.10 + 1.290, F2 + 2.340 + 0.1105 + A), (-90, 0, 180 + 90 + 3), {"kind": "shell", "size": "s", "look": "teal", "tag": "air"}, id="case_july")
    s.raw("small/parcel", (0.10 + 0.270, 0.10 + 2.020, F2 + 2.340), 90 - 5, {"kind": "box", "size": "m", "label": "c", "mark": "misc", "dent": 0.8}, id="box_jess", seed=4)

def chest(s):
    """Top of the chest under the window, 1.207 x 0.50. The middle of the front stays free: here she stands and looks for things."""
    W = 1.207; X = lambda x: x - W / 2; Y = lambda y: y + 0.25; T = s.top("chest", (2.905 - W / 2, 0.35), 180, W, 0.50, F2 + 0.925, back=True)          # X, Y: from the frame of f2_closet.py to the middle of the top
    T.solid("jewel_box", X(0.20), Y(-0.25), 0.23, 0.16, 0.08, 8); T.solid("watch", X(0.415), Y(-0.30), 0.055, 0.120, 0.05, -20); T.round("belt", X(0.498), Y(-0.40), 0.050, 0.04); T.solid("tray", X(0.80), Y(-0.24), 0.478, 0.304, 0.15, -2); T.solid("tissues", X(1.11), Y(-0.17), 0.142, 0.128, 0.20, 6)
    T.solid("lint_roller", -0.440, -0.166, 0.236, 0.066, 0.05, 8); T.raw("small/laundry_bits", -0.440, -0.166, -0.0022, (-35.2, -2.6, 8), "lint_roller", params={"kind": "lint_roller"}); T.at("receipt", -0.420, 0.172, 86, look=2, id="receipt", r=0.03); T.at("necklace", -0.172, 0.082, id="necklace", r=0.03); T.at("claw_clip", -0.158, 0.186, 28, look=1, id="clip", r=0.03); T.at("nail_polish", -0.082, 0.140, look=0, id="polish", r=0.02); T.at("studs", -0.245, 0.030, id="studs", r=0.03)
    T.at("hairbrush", 0.528, -0.116, -9, look=1, id="brush", r=0.02); T.at("hair_tie", 0.460, -0.190, look=3, id="tie", r=0.03); T.at("flashlight", 0.270, -0.202, 184, id="flashlight", r=0.02)          # out of place: from the power cut on Tuesday
    T.at("button", 0.128, -0.196, id="button", r=0.03); T.at("thread", 0.082, -0.188, look=1, id="thread", r=0.03); T.at("quarter", 0.020, -0.196, id="quarter", r=0.03); T.at("penny", -0.012, -0.222, id="penny", r=0.03); T.at("lipstick", 0.492, 0.200, look=1, id="lipstick", r=0.04)

def floor(s):
    M = hl.load_asset(CLOTH); O = s.top("ottoman", (2.300, 1.620), 15, 0.50, 0.50, F2 + 0.0075 + 0.4325, round_=True); x, y, z = M.AT["iron"]; O.raw(CLOTH, x, y, z - 0.4325 + A, 0, "iron_heap", params={"kind": "iron"})          # dropped on this ottoman and its sweater by cloth.mjs: same frame, same turn
    s.raw(CLOTH, (1.100, 1.720, F2 + A), 30, {"kind": "tie"}, id="tie")                # the tie he did not take after all
    s.pose("shoe_031_l", (2.690, 1.900, F2 + RUG + A), (0, 0, 152)); s.pose("shoe_031_r", (2.880, 1.620, F2 + RUG + 0.0383), (0, 97, -60))          # hers, from the shelf: one stands, one fell over (pose of its mirror twin at rest in the physics)
    s.at("gift_bag", 1.930, 2.985, -9, id="gift", r=0.03); s.at("shopper", 2.280, 2.930, 7, look=1, id="store_bag", r=0.05)          # from the door one sees the store bag; the mitt for July 19 stands behind it
    s.at("sock", 0.960, 2.440, 115, look=0, id="sock", r=0.10); s.at("sock_ball", 1.340, 2.610, look=2, id="socks", r=0.06); s.at("lint", 3.080, 2.180, id="lint", r=0.15); s.at("hair_tie", 3.420, 0.860, look=1, id="tie_floor", r=0.10); s.at("receipt_ball", 2.550, 0.780, look=0, id="ball", r=0.10)

def place(ctx):
    s = K.Life(ctx, "f2_closet", seed=43, area=(0.10, 4.54, 0.10, 3.14, F2), known=("closet/closet_case", "closet/garment", "closet/things", "closet/folded", "closet/shoe", "bedroom/mirror", "bedroom/small", "living/rug", "living/small", "small/clothes"))
    s.solid("case_w", 0.400, 1.620, 0.60, 3.04, 2.34); s.solid("case_bags", 1.133, 0.300, 0.944, 0.42, 2.34); s.solid("chest", 2.302, 0.350, 1.210, 0.51, 0.92); s.solid("mirror", 3.550, 0.160, 0.70, 0.12, 1.8); s.solid("case_e", 4.370, 0.780, 0.36, 1.36, 2.34)
    s.round("hamper", 1.060, 2.860, 0.235, 0.52); s.solid("suitcase", 1.570, 2.950, 0.39, 0.25, 0.62, -6); s.round("ottoman", 2.300, 1.620, 0.30, 0.55); s.solid("tee", 1.520, 2.440, 0.40, 0.44, 0.06, 25); s.solid("tie", 1.100, 1.720, 0.62, 0.37, 0.03, 30); s.solid("hanger", 0.955, 0.790, 0.43, 0.18, 0.01, 62)
    s.solid("pump_l", 2.690, 1.900, 0.08, 0.27, 0.13, 152); s.solid("pump_r", 2.913, 1.563, 0.14, 0.27, 0.08, -60); s.rug(2.450, 1.660, 1.90, 1.30, RUG); s.way((3.70, 0.70), (4.20, 3.10))
    rods(s); top_boards(s); chest(s); floor(s); s.done()
