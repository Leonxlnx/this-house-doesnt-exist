"""Walk-in closet: fitted white cases with brass rods. West wall: hanging clothes (short above short, long dresses and coats) around a tower with folded knits; south wall: bag shelves, a chest
of drawers under the window; east wall: shoe shelves; north wall: hook rail, laundry basket, suitcase; arched mirror, round ottoman on a plain rug. Absolute world metres (F2 floor z = 3.40).
The cases stand at the wall plane, so the baseboard behind them has to go (BUILT_IN in blender/shell/interior.py)."""
import importlib.util, math, os
import hl
_s = importlib.util.spec_from_file_location("layout_f2_primary_spot", os.path.join(os.path.dirname(os.path.abspath(__file__)), "f2_primary.py")); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); Spot = _m.Spot
F2 = 3.40; W_WALL, E_WALL, S_WALL, N_WALL = 0.10, 4.54, 0.10, 3.14; G, K, O, E = "closet/garment", "closet/things", "closet/folded", 0.0005
def _j(*k): return hl.stable(*k) / 999 - 0.5

# what hangs on each rod, from the south end to the north end: (kind, cloth, trim)
SHIRT, CORD = "bed_button_white", "bed_button_horn"
RAILS = [
    [("trousers", "bed_wool_grey"), ("trousers", "bed_wool_grey"), ("trousers", "bed_wool_navy"), ("trousers", "bed_wool_black"), ("trousers", "bed_wool_camel"), ("skirt", "bed_wool_tweed"), ("skirt", "bed_wool_black"), ("empty", None), ("denim", "bed_denim_mid"), ("cardigan", "bed_knit_moss", "bed_rib_moss"), ("cardigan", "bed_knit_charcoal", "bed_rib_charcoal")],
    [("blazer", "bed_wool_navy"), ("blazer", "bed_wool_grey"), ("shirt", "bed_shirt_white"), ("shirt", "bed_shirt_white"), ("shirt", "bed_shirt_stripe"), ("shirt", "bed_shirt_blue"), ("shirt", "bed_shirt_chambray"), ("shirt", "bed_shirt_check"), ("blouse", "bed_silk_cream"), ("blouse", "bed_silk_rose"), ("empty", None), ("blouse", "bed_silk_ink")],
    [("coat", "bed_wool_camel"), ("coat", "bed_wool_black"), ("dress", "bed_crepe_black"), ("dress", "bed_crepe_green"), ("dress", "bed_crepe_red"), ("maxi", "bed_floral"), ("maxi", "bed_linen_sage"), ("empty", None), ("empty", None)],
    [("trousers", "bed_wool_grey"), ("trousers", "bed_wool_navy"), ("tee", "bed_jersey_white"), ("tee", "bed_jersey_navy"), ("tee", "bed_jersey_olive"), ("sweater", "bed_knit_navy", "bed_rib_navy")],
    [("shirt", "bed_shirt_white"), ("shirt", "bed_shirt_pink"), ("shirt", "bed_shirt_blue"), ("blouse", "bed_silk_cream"), ("blazer", "bed_wool_camel"), ("empty", None), ("sweater", "bed_knit_oat", "bed_rib_oat")]]

LIGHT = ("white", "cream", "oat", "pink", "rose", "stripe", "camel", "blue", "floral", "check", "tweed", "sage", "red", "chambray", "grey", "olive", "moss", "mid", "green", "navy", "charcoal", "ink", "black")          # cloths from light to dark
def in_order(items):
    """[(old number, item)]: garments of one kind hang together, light to dark; the empty hangers are gone (Jess put them into the laundry room)."""
    kinds = list(dict.fromkeys(i[0] for i in items if i[0] != "empty")); shade = lambda m: next((n for n, w in enumerate(LIGHT) if m and w in m), len(LIGHT)); full = sorted((i for i in items if i[0] != "empty"), key=lambda i: (kinds.index(i[0]), shade(i[1])))
    return list(zip([n for n, i in enumerate(items) if i[0] != "empty"], full))

def hanging(ctx, U, C):
    pack = hl.load_asset(G).PACK; n = 0
    for r, ((x0, x1, y, z), items) in enumerate(zip(C.rods("west"), RAILS)):
        items = in_order(items); need = sum(pack[i[0]] for _, i in items); gap = min(0.022, max(0.0, (x1 - x0 - 0.05 - need) / len(items))); x = x0 + 0.022
        for i, it in items:
            w = pack[it[0]]; x += w / 2; j = _j("hang", r, i); p = {"kind": it[0]}
            if it[1]: p["mat"] = it[1]
            if len(it) > 2: p["trim"] = it[2]
            U.put(G, x + 0.004 * j, y, z, 90 + 3 * j, f"hang_{r}_{i}", params=p); x += w / 2 + gap * (1.0 + 0.2 * _j("gap", r, i)); n += 1
    return n

def stack(put, x, y, z, kind, mats, tag, size, x1=0.0):
    for i, m in enumerate(mats): put(O, x + 0.003 * _j(tag, i), y + 0.005 * _j(tag, i, 2), z + E, 1.0 * _j(tag, i, 3), f"{tag}_{i}", params={"kind": kind, "mat": m, "n": i % 3}); z += size(kind, i % 3)[2] + 0.0007
    return z

def west(ctx, C):
    U = Spot(ctx, W_WALL, S_WALL, 90); U.body("closet/closet_case", "closet_west", params={"run": "west"}); hanging(ctx, U, C); size = hl.load_asset(O).size; S = {}
    for i, x0, x1, z in C.shelves("west"): S.setdefault(i, []).append((x0, x1, z))
    x0, x1, _ = S[1][0]; a, b = x0 + 0.1395, x1 - 0.1395; y = -0.355; Z = [s[2] for s in S[1]]
    stack(U.put, a, y, Z[0], "jeans", ["bed_denim_dark", "bed_denim_mid", "bed_denim_mid", "bed_denim_black"], "fold_jeans", size); stack(U.put, b, y, Z[0], "sweat", ["bed_jersey_grey", "bed_jersey_navy", "bed_jersey_grey"], "fold_sweat", size)
    stack(U.put, a, y, Z[1], "knit", ["bed_knit_charcoal", "bed_knit_navy", "bed_knit_blue"], "fold_knit_a", size); stack(U.put, b, y, Z[1], "knit", ["bed_knit_rust", "bed_knit_oat", "bed_knit_cream"], "fold_knit_b", size)
    stack(U.put, a, y, Z[2], "tee", ["bed_jersey_white", "bed_jersey_white", "bed_jersey_grey", "bed_jersey_black", "bed_jersey_navy"], "fold_tee", size); stack(U.put, b, y, Z[2], "shirt", ["bed_shirt_blue", "bed_shirt_white", "bed_shirt_stripe"], "fold_shirt", size)
    U.put(K, (x0 + x1) / 2, -0.33, Z[3] + E, 3, "bin_tower", params={"kind": "bin", "n": 1}); U.put(K, (x0 + x1) / 2 - 0.02, -0.31, Z[4] + E, -4, "hat_box_top", params={"kind": "hat_box", "n": 0})
    # on top: shoe boxes and baskets; below the long clothes: baskets; on the floor of the case: boots and boxes
    for i, (x, n, r) in enumerate(((0.145, 0, 1.5), (0.365, 1, -2), (0.585, 0, 1))): U.put(K, S[0][-1][0] + x, -0.36, S[0][-1][2] + E, r, f"shoe_box_w{i}", params={"kind": "shoe_box", "n": n})
    U.put(K, S[2][-1][1] - 0.22, -0.33, 2.085 + E, 2, "bin_top_a", params={"kind": "bin", "n": 0}); U.put(K, S[2][0][0] + 0.17, -0.36, 2.085 + E, -1.5, "shoe_box_w3", params={"kind": "shoe_box", "n": 2}); U.put(K, S[3][0][0] + 0.215, -0.33, 2.085 + E, -2, "bin_top_b", params={"kind": "bin", "n": 1}); U.put(K, S[3][0][1] - 0.125, -0.36, 2.085 + E, 1.5, "shoe_box_w4", params={"kind": "shoe_box", "n": 3})
    U.put(K, S[2][0][0] + 0.20, -0.33, 0.340 + E, 2, "bin_low_a", params={"kind": "bin", "n": 0}); U.put(K, S[2][0][1] - 0.13, -0.36, 0.340 + E, -2.5, "shoe_box_w5", params={"kind": "shoe_box", "n": 1}); fl = S[2][0][2] + E
    pair(U, S[2][0][0] + 0.17, -0.38, fl, "chelsea", "boots_low"); pair(U, S[2][0][1] - 0.18, -0.37, fl, "slipper", "slippers_low", -4)

GAP = {"sneaker": 0.118, "runner": 0.123, "loafer": 0.112, "chelsea": 0.117, "pump": 0.088, "slipper": 0.114}
def pair(U, x, y, z, kind, tag, turn=0.0, tilt=0.0, mats=None):
    gap = GAP[kind]
    for s in (1, -1): j = _j(tag, s); p = {"kind": kind, "side": s}; p.update({"mats": mats} if mats else {}); U.put("closet/shoe", x + s * gap / 2, y + 0.006 * j, z, (tilt, 0, turn + s * 2.5 + 3 * j) if tilt else turn + s * 2.5 + 3 * j, f"{tag}_{'l' if s > 0 else 'r'}", params=p)

def shoes(ctx, C):
    U = Spot(ctx, E_WALL, 1.44, -90); U.body("closet/closet_case", "closet_shoes", params={"run": "shoes"}); D = C.RUNS["shoes"][0]; a = math.radians(C.SLANT); w = 0.64; T = C.T; L = [T, 2 * T + w]
    P = {(0, 5): [("sneaker", None), ("runner", None)], (1, 5): [("loafer", None), ("sneaker", DARK)], (0, 4): [("loafer", BLACK), ("loafer", None)], (1, 4): [("chelsea", None), ("chelsea", INK)], (0, 3): [("pump", None), ("pump", WINE)], (1, 3): [("runner", None), ("sneaker", None)]}
    for (sec, row), kinds in P.items():
        z = C.RUNS["shoes"][2][sec][2]["shelves"][row]
        for i, (kind, mats) in enumerate(kinds): v = -0.0095; pair(U, L[sec] + w * (0.27 + 0.46 * i), -D / 2 - v * math.cos(a), z - v * math.sin(a) + E, kind, f"shoe_{sec}{row}{i}", 0, C.SLANT, mats=mats)
    f = [s for s in C.shelves("shoes")]; hi = [(x0, x1, z) for _, x0, x1, z in f if z > 1.5]
    for i, (x0, x1, z) in enumerate(hi):
        for q, n in enumerate(((0, 2), (1,), (3, 0), (2,))[i]): U.put(K, x0 + 0.125 + 0.225 * q, -D / 2 - 0.0085, z + E, 1.5 * (1 - 2 * q), f"shoe_box_e{i}{q}", params={"kind": "shoe_box", "n": n})
    x0, x1, z = hi[1]; U.put(K, x1 - 0.17, -D / 2 - 0.006, z + E, 3, "straw_hat", params={"kind": "hat", "n": 1})
DARK, BLACK, INK, WINE = ["bed_shoe_dark", "bed_shoe_sole", "bed_shoe_dark", "bed_shoe_lining"], ["leather_black", "bed_shoe_heel", "leather_black", "bed_shoe_tan"], ["leather_black", "bed_shoe_heel", "bed_shoe_elastic", "bed_shoe_tan"], ["bed_leather_wine", "bed_leather_wine", "bed_leather_wine", "bed_shoe_nude"]

def south(ctx, C):
    U = Spot(ctx, 1.605, S_WALL, 180); U.body("closet/closet_case", "closet_bags", params={"run": "bags"}); S = [s for s in C.shelves("bags")]; m = (S[0][1] + S[0][2]) / 2; z = [s[3] + E for s in S]; y = -0.21
    U.put(K, m, y - 0.02, z[0], 3, "bin_bags", params={"kind": "bin", "n": 0}); U.put(K, m - 0.19, y, z[1], 6, "tote_a", params={"kind": "tote", "n": 0}); U.put(K, m + 0.24, y - 0.01, z[1], -8, "handbag_c", params={"kind": "handbag", "n": 2}) if z[2] - z[1] > 0.30 else None
    U.put(K, m - 0.23, y, z[2], -5, "handbag_a", params={"kind": "handbag", "n": 0}); U.put(K, m + 0.16, y, z[2], 9, "handbag_b", params={"kind": "handbag", "n": 1}); U.put(K, m + 0.02, y - 0.02, z[3], 20, "hat_felt", params={"kind": "hat", "n": 0}); size = hl.load_asset(O).size
    U.put(K, m - 0.03, y + 0.004, z[4], 0, "hat_box_bags", params={"kind": "hat_box", "n": 1}); stack(U.put, m - 0.2, y - 0.01, z[5] - E, "knit", ["bed_knit_grey", "bed_knit_cream"], "fold_top_a", size); stack(U.put, m + 0.17, y - 0.01, z[5] - E, "sweat", ["bed_jersey_olive", "bed_jersey_black"], "fold_top_b", size)
    # chest under the window
    V = Spot(ctx, 2.905, S_WALL, 180); V.body("closet/closet_case", "closet_drawers", params={"run": "drawers"}); h = C.RUNS["drawers"][1] + E; B = "bedroom/small"; W = C.width("drawers")
    V.put(B, 0.20, -0.25, h, 8, "jewel_box_closet", params={"kind": "jewel_box"}); V.put(B, 0.415, -0.30, h, -20, "watch_closet", params={"kind": "watch"}); V.put(K, 0.498, -0.40, h, 30, "belt_top", params={"kind": "belt", "n": 2})
    V.put("living/small", 0.80, -0.24, h, -2, "tray_closet", params={"kind": "tray"}); V.put(B, 0.70, -0.20, h + 0.0089, 10, "perfume_closet_0", params={"kind": "perfume", "n": 2}); V.put(B, 0.765, -0.27, h + 0.0089, -25, "perfume_closet_1", params={"kind": "perfume", "n": 0}); V.put(B, 0.88, -0.24, h + 0.0089, 0, "ring_dish_closet", params={"kind": "dish"}); V.put(B, 1.11, -0.17, h, 6, "tissues_closet", params={"kind": "tissues"})
    for i, j, cx, z, w, d in C.drawer_floors("drawers"):
        if j == 3 and i == 0:
            for q, n in enumerate((0, 1, 2)): V.put(K, cx - 0.15 + 0.15 * q, -0.27 + 0.02 * (q % 2), z + E, 40 * q, f"belt_drawer_{q}", params={"kind": "belt", "n": n})
        elif j in (1, 2, 3): kind, mats = {(0, 1): ("sweat", ["bed_jersey_grey"]), (0, 2): ("tee", ["bed_jersey_white", "bed_jersey_black"]), (1, 1): ("knit", ["bed_knit_oat"]), (1, 2): ("tee", ["bed_jersey_navy", "bed_jersey_olive"]), (1, 3): ("tee", ["bed_jersey_white"])}[(i, j)]; stack(V.put, cx - 0.11, -0.28, z, kind, mats, f"chest_{i}{j}", hl.load_asset(O).size)

def rest(ctx):
    R = Spot(ctx, 2.42, N_WALL, 0, F2 + 1.66); R.body(K, "hook_rail_closet", params={"kind": "hook_rail"}); hook = lambda i: -0.475 + 0.19 * i
    R.put(K, hook(1), -0.0620, -0.0055, 0, "scarf_a", params={"kind": "scarf", "n": 0}); R.put(K, hook(3), -0.0620, -0.0055, 0, "scarf_b", params={"kind": "scarf", "n": 1})
    ctx.place(K, at=(1.06, 2.86, F2 + E), rot=25, id="hamper", params={"kind": "hamper"}); ctx.place(K, at=(1.57, 2.95, F2 + E), rot=-6, id="suitcase", params={"kind": "suitcase"})
    ctx.place("living/rug", at=(2.45, 1.66, F2), rot=90, id="rug_closet", params={"kind": "dining", "size": [1.30, 1.90]}); ctx.place(K, at=(2.30, 1.62, F2 + 0.0075), rot=15, id="ottoman_closet", params={"kind": "ottoman"})
    ctx.place(O, at=(2.27, 1.60, F2 + 0.0075 + 0.4325), rot=38, id="fold_ottoman", params={"kind": "knit", "mat": "bed_knit_rust", "n": 0}); ctx.place("small/clothes", at=(1.52, 2.44, F2 + E), rot=25, id="tee_dropped", params={"kind": "tee", "color": 0})
    ctx.place("bedroom/mirror", at=(3.55, S_WALL + 0.016, F2), rot=180, id="mirror_closet", params={"kind": "arch"})

def layout(ctx): C = hl.load_asset("closet/closet_case"); west(ctx, C); shoes(ctx, C); south(ctx, C); rest(ctx)
