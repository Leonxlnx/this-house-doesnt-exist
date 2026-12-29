"""Pots, pans, tools, jars, spices, towels and what lies around the sink (topic cookware, cook/lanes/B/cookware.md). World metres, in a cabinet the frame of that cabinet (front = -Y).
The assets carry their own half millimetre of air, so every z here is the height of the surface itself. Runs before inside.py (its stand-ins for pans and bowls then stay away) and before produce.py (rack, loaf pan and zester on the island come from there).
The day of cook/FAMILY.md: pancakes at 8 (griddle, whisk and two plates are still in the sink), a loaf at 2 (sugar jar open, its lid beside it), chowder planned (the heavy pot stands ready, empty).
Check: python cook/tools_b/cookware_fit.py"""
import json, math, os, sys
_H = os.path.dirname(os.path.abspath(__file__)); _K = os.path.abspath(os.path.join(_H, "..", "..", "assets", "kitchenware"))
if _K not in sys.path: sys.path.append(_K)
import cookware_sizes_common as S
P, TOP, GRATE = "kitchenware/", 0.92, 0.947          # stone; top of the cast iron grates

class Put:
    def __init__(self, ctx): self.ctx = ctx
    def __call__(self, asset, x, y, z, rot=0, id=None, on=None, seed=0, **p): self.ctx.place(P + asset, on=on, at=(round(x, 5), round(y, 5), round(z, 5)), rot=rot, id="cw_" + id, params=p, seed=seed); return "cw_" + id
    def other(self, asset, x, y, z, rot, id, on=None, seed=0, **p): self.ctx.place(asset, on=on, at=(round(x, 5), round(y, 5), round(z, 5)), rot=rot, id="cw_" + id, params=p, seed=seed); return "cw_" + id          # a thing of another pack, with its own rule for the height
    def trace(self, kind, x, y, z, rot, id, on=None, seed=0, **p): return None          # spilled grains, batter, rings, hand prints: not built since 26 Dec (STYLE.md: never in view). It was: self("kitchen_traces", x, y, z, rot, id, on, seed, kind=kind, **p)
    def pot(self, kind, x, y, z, rot, id, on=None, turn=0, lid=True, **p):
        """Pot and its lid. The lid sits on it as a thing of its own and knows its pot (steam)."""
        e = {k: p[k] for k in ("enamel",) if k in p}; i = self("pot", x, y, z, rot, id, on, kind=kind, **p)
        if lid: self("pot_lid", 0, 0, S.lid_z(kind) + (0.0003 if kind != "dutch" else 0.0), turn, id + "_lid", i, kind=kind, pot=i, **e)
        return i

def stove(t):
    # back left: the heavy pot for tomorrow. back right: the skillet that never leaves the stove. front right: the egg pan of this morning, handle to the side
    t.pot("dutch", 2.613, 11.476, GRATE, 9, "dutch", turn=31, enamel="red"); t("pan", 3.183, 11.474, GRATE, -24, "skillet", kind="iron"); t("pan", 3.192, 11.186, GRATE, -47, "egg_pan", kind="nonstick_s")
    # towel over the oven handle (bar centre y 10.923, z 0.685), in its middle
    t("kitchen_towel", 2.900, 10.923, 0.685, 0, "towel_oven", kind="bar")
    # the second rubber spatula still lies in the egg pan: blade on the bottom, handle over the rim (pose computed on the shapes, 0.3 mm of air at both contacts)
    t("utensil", 3.1530, 11.1635, 0.9736, (0, 13.5, 30), "egg_spatula", kind="mint_spatula")
    # pancakes at 8: batter ran over the front edge of the hob (rim z 0.922, front y 11.0325) and dripped between two burners (enamel z 0.893)
    t.trace("batter", 2.744, 11.0325, 0.922, 0, "batter_edge"); t.trace("splat", 2.727, 11.091, 0.893, 100, "batter_drops")

def north(t):
    # left of the range: too many tools in Ellie's crock, salt open with the lid beside it, a spoon on its rest
    t("utensil_crock", 2.318, 11.560, TOP, 204, "crock"); t("spice_jar", 2.146, 11.445, TOP, 20, "salt", kind="salt_cellar", lid_on=True); t("spice_jar", 2.068, 11.488, TOP, 71, "pepper", kind="pepper_mill")
    t.trace("grains", 2.183, 11.392, TOP, 15, "salt_grains", what="salt", n=90, spread=0.045, long=1.3); t("kitchen_extras", 2.050, 11.616, TOP, 152, "funnel", kind="funnel")          # stands beside the oil it filled
    # rub for the chicken tonight: Dad's own jar, the chili next to it, a little steel bowl that waits
    t("spice_jar", 1.922, 11.372, TOP, 48, "rub", kind="jar", n=13, full=0.34); t("spice_jar", 1.973, 11.318, TOP, -71, "rub_chili", kind="jar", n=6); t("mixing_bowl", 1.892, 11.236, TOP, 0, "rub_bowl", kind="steel", n=3); t.trace("grains", 1.962, 11.262, TOP, 40, "rub_spill", what="spice", spice=13, n=110, spread=0.028, long=1.6)
    r = t("utensil", 2.266, 11.196, TOP, 25, "spoon_rest", kind="spoon_rest"); t("utensil", -0.028, 0.0, 0.0073, (0, 2.0, 2.0), "spoon_used", r, kind="wooden_spoon")
    if not os.path.exists(os.path.join(_H, "packaged.py")): t.ctx.place("kitchen/cabinetry_stock", at=(2.168, 11.590, TOP + 0.0005), rot=-24, id="cw_oil", params={"kind": "oil", "opened": True})          # olive oil, until the topic packaged brings its bottle with the drip
    # right of the range: dry goods
    for i, (n, full) in enumerate((("flour", 0.72), ("sugar", 0.66), ("oats", 0.70))): t("storage_jar", 3.480 + 0.150 * i, 11.600, TOP, 0, "jar_" + n, kind="wood_l", what=n, full=full)          # three equal jars, lids on, in one line
    t("kitchen_towel", 3.527, 11.236, TOP, -31, "mitt", kind="mitt"); t("utensil", 3.868, 11.253, TOP, 12, "timer", kind="timer")
    t.trace("grains", 3.709, 11.489, TOP, 70, "sugar_spill", what="sugar", n=210, spread=0.050, long=1.5); t.other("kitchen/nook_bits", 3.462, 11.476, TOP, 118, "flour_jar_dust", kind="flour", w=0.105); t.other("small/desk_bits", 3.418, 11.452, TOP + 0.0005, 61, "tie_jar", kind="twist_tie", n=1); t.other("small/fire_things", 3.962, 11.352, TOP + 0.0005, 24, "matches", kind="matches", open=0.3)
    for j, (x, y, a) in enumerate(((3.566, 11.518, 37), (3.612, 11.502, -64))): t("kitchen_extras", x, y, TOP, a, f"penne_{j + 1}", kind="goods", what="penne")
    # what rolled off: nobody has swept since this morning
    t("kitchen_extras", 3.492, 10.932, 0.0, 118, "penne_floor", kind="goods", what="penne"); t("kitchen_extras", 4.012, 11.004, 0.0, 40, "kernel_floor", kind="goods", what="kernel"); t("kitchen_extras", 1.338, 10.958, 0.0, 71, "almond_floor", kind="goods", what="almond")
    # between the mixer and the knives, where the loaf was made at two: scale with the small glass bowl, the jug with a film of milk, the sieve on its rim
    i = t("kitchen_extras", 1.505, 11.285, TOP, -11, "scale", kind="scale"); t("mixing_bowl", 0.004, 0.017, 0.0232, 60, "glass_bowl_3", i, kind="glass", n=2); t("kitchen_extras", 1.292, 11.418, TOP, 214, "jug", kind="jug", level=0.05)
    t("kitchen_extras", 1.205, 11.196, TOP, -21, "sieve", kind="sieve", flour=True); t.other("kitchen/nook_bits", 1.232, 11.182, TOP, 160, "flour_sieve", kind="flour", w=0.190)

def _euler(R):
    """Blender's XYZ angles in degrees of a matrix given as rows."""
    return tuple(round(math.degrees(a), 3) for a in (math.atan2(R[2][1], R[2][2]), -math.asin(max(-1.0, min(1.0, R[2][0]))), math.atan2(R[1][0], R[0][0])))

def sink(t):
    # The griddle leans on the front wall of the basin (x 0.7145), its cooking side to the room; the handle is heavy, so it hangs down until its end stands on the floor too.
    # Lean, turn and place were solved against the real floor of kitchen/sink_apron (it falls to the drain) and against the plates and the bowl of tableware: 0.3 mm of air, clear of the salad plate.
    tau, beta = math.radians(34), math.radians(29.85); ct, st, cb, sb = math.cos(tau), math.sin(tau), math.cos(beta), math.sin(beta)
    n, X = (-ct, 0.0, st), (-sb * st, cb, -sb * ct); Y = (n[1] * X[2] - n[2] * X[1], n[2] * X[0] - n[0] * X[2], n[0] * X[1] - n[1] * X[0]); R = [[X[i], Y[i], n[i]] for i in range(3)]
    t("pan", 0.6429, 7.980, 0.7598, _euler(R), "griddle", kind="griddle"); t("utensil", 0.298, 8.195, 0.6565, 93, "whisk_sink", kind="whisk")
    # on the deck: soap and lotion in stoneware left of the faucet (STYLE.md, kitchen 4), the brush in its pot on the other side
    t.ctx.place("fine/g_soap_set", at=(0.182, 7.560, TOP + 0.0002), rot=90, id="cw_soap_set"); t("dish_things", 0.180, 8.378, TOP, 64, "brush_pot", kind="brush_pot", glaze="k_stoneware_blue"); t("dish_things", 0.226, 8.512, TOP, 21, "scraper", kind="scraper")
    t("paper_towel", 0.200, 8.632, TOP, 101, "paper_towel", kind="holder", left=0.6); t("kitchen_towel", 0.740, 8.688, TOP, 90, "dish_cloth", kind="edge")
    # the old sponge for the dirty jobs, the tube of the last roll
    t.other("small/cloths", 0.196, 8.800, TOP + 0.0005, 19, "sponge_old", kind="sponge", n=1, worn=0.9); t.other("small/rest_bits", 0.342, 8.668, TOP + 0.0005, 63, "towel_tube", kind="tube")
    t.other("small/gloves", 0.236, 7.330, TOP + 0.0005, 172, "gloves", kind="rubber"); t("kitchen_extras", 0.228, 7.010, TOP, 81, "bottle_brush", kind="bottle_brush"); t.other("small/kd_bits", 0.610, 7.468, TOP, 30, "mat_drops", kind="drops", n=6, r=0.040)
    # left of the sink: what was washed by hand
    m = "drying_mat"; t("dish_things", 0.532, 7.203, TOP, 92, m, kind=m); z = TOP + 0.0060
    t("mixing_bowl", 0.508, 7.122, z + 0.0940, (180, 0, 15), "bowl_drying", kind="steel", n=2); t("utensil", 0.622, 7.262, z + 0.0492, (180, 0, 97), "cup_drying", kind="measuring_cup", n=0); t("utensil", 0.476, 7.300, z, 163, "peeler_drying", kind="peeler"); t("kitchen_extras", 0.660, 7.066, z, 97, "cutter_dino", kind="cookie_cutter", n=3)          # dinosaur pancakes
    # a towel that somebody dropped after drying his hands
    t("kitchen_towel", 0.456, 9.196, TOP, 9, "towel_heap", kind="heap")

def island(t):
    t("kitchen_towel", 2.106, 8.108, TOP, 13, "pot_holder", kind="holder"); t("utensil", 2.092, 7.902, TOP, 152, "spoons", kind="measuring_spoons")
    # the loaf at two: Jess leaned on the island with a hand full of flour, beside the open sack of the topic packaged; brush for the pan, thermometer that went into the loaf, sugar of the crust, the cork mat of the griddle plate from breakfast
    t.trace("handprint", 2.064, 8.940, TOP, -81, "flour_hand"); t.other("kitchen/nook_bits", 2.268, 8.962, TOP, 250, "flour_island", kind="flour", w=0.085); t.trace("grains", 2.232, 8.318, TOP, 100, "sugar_crust", seed=2, what="sugar", n=90, spread=0.030)
    t("utensil", 2.352, 7.936, TOP, -13, "pastry_brush", kind="pastry_brush"); t("utensil", 2.330, 8.490, TOP, 183, "thermometer", kind="thermometer"); t("utensil", 2.152, 7.528, TOP, 20, "trivet", kind="trivet")

def drawers(t):
    """Pots and pans in cab_n2 (drawer floors 0.4545 and 0.1445, 0.754 wide), bowls in the island, baking things behind the doors of cab_n1."""
    c, a, b = "cab_n2", 0.4545, 0.1445
    t("pan", -0.200, -0.066, a, 4, "pan_big", c, kind="nonstick"); t("pan", -0.200, -0.066, a + 0.0089, -14, "pan_steel", c, kind="steel")
    t.pot("saucepan_l", 0.263, -0.152, a, 77, "saucepan_l", c, turn=-20); t.pot("saucepan", 0.034, 0.104, a, 183, "saucepan", c, turn=64)
    t.pot("stock", -0.211, -0.028, b, 96, "stock", c, lid=False); t("pot_lid", -0.211, -0.028, b + 0.1902, (180, 0, 25), "stock_lid", c, kind="stock", pot="cw_stock")          # upside down, else the drawer does not close
    t.pot("saute", 0.098, -0.122, b, 49, "saute", c, turn=80); t("kitchen_extras", 0.278, 0.094, b, 35, "lid_old", c, kind="lid_old", d=0.176)          # the lid of a pot that is long gone
    c, a, b = "island", 0.4545, 0.1445; x, y = -0.660, -0.352; sh = [S.BOWLS["steel"][i]["shell"] for i in (0, 1)]; z1 = S.nest(sh[1], sh[0])
    for i, (n, z, r) in enumerate(((0, 0, 0), (1, z1, 40))): t("mixing_bowl", x, y, a + z, r, f"bowl_{i + 1}", c, kind="steel", n=n)
    t("mixing_bowl", -0.373, -0.468, a, 158, "batter_bowl", c, kind="batter"); t("utensil", -0.118, -0.520, a, 196, "cup_third", c, kind="measuring_cup", n=2); t("utensil", -0.098, -0.437, a, 171, "cup_quarter", c, kind="measuring_cup", n=3)
    # the colander is Theo's helmet today (f1_living), its place in the drawer is empty: rolling pin behind it, cutters without their box
    t("utensil", -0.290, -0.158, a, 1.5, "rolling_pin", c, kind="rolling_pin")
    for x, y, r, n in ((-0.226, -0.258, 21, 0), (-0.148, -0.286, 190, 1), (-0.216, -0.348, 0, 2)): t("kitchen_extras", x, y, a, r, f"cutter_{n + 1}", c, kind="cookie_cutter", n=n)
    for i, (x, y, r) in enumerate(((-0.777, -0.207, 2), (-0.627, -0.190, 4))): t("paper_towel", x, y, b + 0.0668, (90, 0, r), f"towels_spare_{i + 1}", c, kind="spare")          # two new rolls, lying
    for i, (x, y, lid) in enumerate(((-0.474, -0.512, True), (-0.381, -0.498, True), (-0.436, -0.418, False))): t("storage_jar", x, y, b, 30 * i, f"jar_empty_{i + 1}", c, kind="mason", what="rice", full=0.0, lid_on=lid)
    t("storage_jar", -0.342, -0.414, b, 15, "jar_empty_lid", c, kind="lid", of=M); t("kitchen_extras", -0.112, -0.478, b, 140, "gasket", c, kind="gasket")
    t("sheet_pan", -0.182, -0.262, b, 0, "cake_tin_1", c, kind="cake"); t("sheet_pan", -0.182, -0.262, b + S.nest(S.CAKE["shell"], S.CAKE["shell"]), 50, "cake_tin_2", c, kind="cake"); t("sheet_pan", -0.420, -0.206, b, 6, "loaf_pan_old", c, kind="loaf")
    c, a, b = "cab_n1", 0.123, 0.423
    t("sheet_pan", -0.158, 0.052, a, 2, "muffin_tin", c, kind="muffin"); t("sheet_pan", -0.140, 0.047, a + 0.0318, -3, "sheet_small", c, kind="quarter"); t("sheet_pan", 0.238, 0.032, a, 91, "baker", c, kind="baker")
    g = [d["shell"] for d in S.BOWLS["glass"]]; z1 = S.nest(g[1], g[0])
    for i, z in enumerate((0, z1)): t("mixing_bowl", -0.232, 0.110, b + z, 20 * i, f"glass_bowl_{i + 1}", c, kind="glass", n=i)          # the third stands on the scale
    t("sheet_pan", -0.012, -0.102, b, 17, "pie_dish", c, kind="pie"); t("utensil", 0.246, -0.110, b, 8, "grater", c, kind="grater"); t("storage_jar", 0.214, 0.094, b, 0, "jar_popcorn", c, kind="wood_s", what="popcorn", full=0.8, label="popcorn")

# the glasses that take the places of the stand-ins (cabinetry_stock.json keeps the places, they were settled there). Few different ones, so the meshes are shared
C, W, M, L = "canister", "wood_s", "mason", "clip"
JAR = {"pantry_canister_5": (C, "flour", 0.60, "flour"), "pantry_canister_6": (W, "lentils", 0.70, None), "pantry_canister_41": (C, "rice", 0.72, "rice"), "pantry_canister_42": (C, "beans", 0.38, None), "pantry_jar_s_43": (M, "popcorn", 0.85, None), "pantry_jar_44": (L, "penne", 0.63, None),
       "pantry_jar_s_45": (M, "almonds", 0.35, None), "pantry_canister_46": (W, "brown", 0.45, None), "larder_jar_s_19": (M, "lentils", 0.75, None), "larder_jar_s_20": (M, "almonds", 0.35, None), "larder_jar_s_29": (M, "rice", 0.0, None), "larder_jar_s_53": (M, "popcorn", 0.85, None),
       "larder_jar_s_54": (M, "beans", 0.55, None), "larder_jar_s_57": (M, "lentils", 0.75, None), "larder_jar_s_58": (M, "rice", 0.0, None), "upper_n2_canister_7": "box", "upper_n2_jar_s_13": (M, "chips", 0.50, "chips"), "upper_n2_jar_s_14": (M, "beans", 0.55, None), "upper_n2_jar_s_17": (M, "brown", 0.30, None),
       "shelf_w1_canister_5": (L, "coffee", 0.78, "coffee"), "shelf_w1_canister_6": ("ceramic", "flour", 0.0, None), "shelf_w2_jar_s_2": (M, "almonds", 0.80, None), "upper_n0_jar_s_3": (M, "rice", 0.0, None), "upper_n0_jar_s_4": (M, "chips", 0.50, "chips")}

def stock(t):
    with open(os.path.join(_H, "cabinetry_stock.json"), encoding="utf-8") as f: things = json.load(f)
    for e in things:
        if e["kind"] not in ("jar", "jar_s", "canister", "spice") or e["id"] in ("shelf_w1_canister_6", "shelf_w2_jar_s_2"): continue          # the open shelves carry one jar only (coffee), STYLE.md
        x, y, z = e["at"]; z -= 0.0005; r = e["rot"]; i = e["id"].replace("_jar_s_", "_jar_").replace("_canister_", "_jar_")
        if e["kind"] == "spice" and e["on"] == "upper_n2": continue          # they stand on the riser
        if e["kind"] == "spice": t("spice_jar", x, y, z, r, i, e["on"], kind="jar", n=e["n"] if e["on"] == "upper_n2" else (e["n"] + 8) % 16 if e["n"] < 6 else e["n"]); continue
        d = JAR.get(e["id"], (M, "rice", 0.0, None))
        if d == "box": t("spice_jar", x, y, z, r, i, e["on"], kind="box"); continue
        t("storage_jar", x, y, z, r, i, e["on"], kind=d[0], what=d[1], full=d[2], label=d[3])
    # the spice cabinet: a riser with three treads, sixteen jars in the order of the alphabet, their names to the front; the tin of baking powder and the salt beside it. The loose jars of before: cook/snapshots/detail_kitchen
    TREADS, ROWS = (0.0120, 0.0700, 0.1280), (-0.0540, 0.0, 0.0540); RX, RY = -0.2155, -0.1900          # as in kitchen/organizer.py
    t.other("kitchen/organizer", RX, RY, 0.0183, 0, "spice_riser", "upper_n2", kind="riser", w=0.420)
    for q, n in enumerate((5, 14, 11, 6, 3, 15, 1, 13, 7, 10, 2, 0, 9, 12, 8, 4)):
        k, j = (0, q) if q < 6 else (1, q - 6) if q < 11 else (2, q - 11); x = RX + (j - 2.5) * 0.0665; t("spice_jar", x, RY + ROWS[k] - 0.002, 0.0183 + TREADS[k], (2, -3, 1, 4, -1, -2, 3)[q % 7], f"spice_rack_{q + 1}", "upper_n2", kind="jar", n=n, face=True)
    t("spice_jar", 0.075, -0.070, 0.018, -12, "baking_powder", "upper_n2", kind="tin")
    for j, (x, y, r) in enumerate(((-0.318, -0.150, 10), (-0.214, -0.192, 60))): t("storage_jar", x, y, 0.738, r, f"jar_spare_{j + 1}", "upper_n2", kind=M, what="rice", full=0.0, lid_on=j == 0)

def place(ctx):
    t = Put(ctx)
    for part in (stove, north, sink, island, drawers, stock): part(t)
