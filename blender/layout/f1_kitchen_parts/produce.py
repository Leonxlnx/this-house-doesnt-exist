"""Fresh food in the kitchen (topic produce, cook/lanes/B/produce.md). World metres, in the fridge and on the rack the frame of that thing. Runs after fridge.py, before surfaces.py: what stands on stone counts from the floor.
Saturday, 4 pm (cook/FAMILY.md, part 12): lemon blueberry loaf on the rack, the pan beside it, bread cut at noon, corn chowder planned for tomorrow, so potatoes and an onion are out.
Used places: island x 2.03 to 2.90, y 8.00 to 8.92 (baking) and x 2.04 to 2.32, y 9.01 to 9.43 (bread), bitten apple at x 3.12, y 7.52; island x 1.98 to 3.12, y 9.41 to 9.86 (potatoes, onions, bananas, fruit bowl) and x 2.70 to 2.92, y 8.93 to 9.11 (vine tomatoes); window stool at y 7.80 and 8.64. The north counter belongs to cookware.py (scale, jug, rub bowl).
Check: python cook/tools_b/produce_sets.py build/t/produce/layout.json --layout, then node cook/tools_b/produce_settle.mjs stand build/t/produce/layout.json"""
import json, os
_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "food", "_data", "piles.json")
AIR = 0.0005; TOP = 0.92 + AIR; STOOL = 1.145 + AIR          # stone, stool of the sink window, each with half a millimetre of air
F, K = "food/", "kitchenware/"

def pile(ctx, name, on):
    """Fruit in the poses in which the physics of the app let it come to rest (cook/tools_b/produce_settle.mjs)."""
    for i, p in enumerate(json.load(open(_D, encoding="utf-8"))[name]): ctx.place(F + p["asset"], on=on, at=tuple(p["at"]), rot=tuple(p["rot"]), id=f"pr_{name}_{i + 1}", params=p["params"], seed=p["seed"])

def baking(ctx):
    """Cooling rack: top of its wires 21.5 mm over the stone. One end of the loaf is cut off and lies beside it."""
    ctx.place(K + "sheet_pan", at=(2.420, 8.720, 0.92), rot=8, id="pr_rack", params={"kind": "rack"}); z = 0.0215 + AIR
    ctx.place(F + "bread", on="pr_rack", at=(-0.036, 0.022, z), rot=5, id="pr_cake", params={"kind": "cake_cut"}); ctx.place(F + "bread", on="pr_rack", at=(0.136, -0.018, z), rot=101, id="pr_cake_end", params={"kind": "cake_end"}, seed=1)
    ctx.place(F + "scraps", at=(2.605, 8.690, TOP), rot=74, id="pr_crumbs_cake", params={"kind": "crumbs", "n": 30, "spread": 0.085})
    ctx.place(K + "sheet_pan", at=(2.352, 8.118, 0.92), rot=-21, id="pr_loaf_pan", params={"kind": "loaf", "crumbs": True})
    ctx.place(K + "utensil", at=(2.405, 8.385, 0.92), rot=14, id="pr_zester", params={"kind": "microplane"}); ctx.place(F + "cut", at=(2.628, 8.436, TOP), rot=33, id="pr_lemon_half", params={"shape": "half", "of": "lemon", "way": "across", "face": "up"})
    ctx.place(F + "berry_box", at=(2.762, 8.272, TOP), rot=17, id="pr_berries", params={"n": 9}); ctx.place(F + "fruit", at=(2.659, 8.231, TOP), rot=50, id="pr_berry_a", params={"kind": "blueberry"}, seed=31); ctx.place(F + "fruit", at=(2.878, 8.351, TOP), rot=200, id="pr_berry_b", params={"kind": "blueberry"}, seed=32)
    ctx.place(F + "butter", at=(2.112, 8.402, TOP), rot=-64, id="pr_butter", params={"kind": "open"})          # soft since the morning

def bread(ctx):
    """Between rack and board. Two slices lie on each other, the lower one 11.5 mm thick; nobody took them."""
    ctx.place(F + "bread", at=(2.141, 9.334, TOP), rot=-14, id="pr_loaf", params={"kind": "cut"}); t = 0.0115
    ctx.place(F + "bread", at=(2.222, 9.104, TOP), rot=22, id="pr_slice_a", params={"kind": "slice", "t": t}); ctx.place(F + "bread", at=(2.227, 9.102, TOP + t + 0.0006), rot=33, id="pr_slice_b", params={"kind": "slice", "t": 0.0135, "x": 0.052}, seed=1)
    ctx.place(F + "scraps", at=(2.284, 9.246, TOP), rot=-20, id="pr_crumbs_bread", params={"kind": "crumbs", "n": 26, "spread": 0.060}, seed=3)

def groceries(ctx):
    """North end of the island, where the shopping was put down: fruit bowl, the bananas do not fit in; onions and potatoes for tomorrow's chowder (tonight is the grill). The vine tomatoes lie by the bread board since the sandwiches at noon."""
    ctx.place(F + "vegetable", at=(2.812, 9.018, TOP), rot=106, id="pr_tomatoes", params={"kind": "tomato_vine"})
    ctx.place(K + "bowl", at=(2.262, 9.762, 0.92), rot=-20, id="pr_bowl_onions", params={"kind": "cereal", "glaze": "green"}); pile(ctx, "onions", "pr_bowl_onions")
    for i, (x, y, r, k) in enumerate(((2.118, 9.772, 90, "potato_gold"), (2.042, 9.716, 305, "potato_gold"), (2.128, 9.668, -15, "potato"))): ctx.place(F + "vegetable", at=(x, y, TOP), rot=r, id=f"pr_potato_{i + 1}", params={"kind": k}, seed=i + 1)
    ctx.place(F + "scraps", at=(2.246, 9.628, TOP), rot=190, id="pr_onion_skin", params={"kind": "onion_skin"}); ctx.place(F + "scraps", at=(2.330, 9.655, TOP), rot=15, id="pr_garlic_skin", params={"kind": "garlic_skin"}, seed=2)

# poses from the physics of the app (build/t/dress_ground/lem_settle.mjs)
LEMONS = [((0.04582, 0.00396, 0.0268), (39.907, -1.947, 69.747)),
          ((-0.05178, 0.01185, 0.01402), (24.13, -8.216, 137.558)),
          ((0.02819, -0.02592, 0.04601), (85.632, -39.602, -11.543)),
          ((0.02417, 0.05444, 0.01853), (19.029, -8.964, -56.259)),
          ((-0.04255, -0.11093, 0.06224), (72.522, -15.127, 167.794)),
          ((0.00565, -0.0343, 0.09961), (138.239, -42.774, -151.521)),
          ((-0.10399, -0.02958, 0.04882), (44.215, -6.502, 95.415))]

def centre(ctx):
    """The one group of the island at untidiness 2 (STYLE.md, kitchen 2): a white bowl with lemons and nothing but lemons, one big olive branch. Between the first and the second pendant, the rest of the stone is free."""
    ctx.place("fine/g_branch_large", at=(2.600, 7.975, 0.92), rot=165, id="vase_island", seed=1); ctx.place(K + "bowl", at=(2.640, 8.330, 0.92), rot=105, id="pr_bowl_fruit", params={"kind": "serving", "glaze": "white"})
    for i, (at, rot) in enumerate(LEMONS): ctx.place(F + "fruit", on="pr_bowl_fruit", at=at, rot=rot, id=f"pr_fruit_{i + 1}", params={"kind": "lemon"}, seed=31 + i)

def fridge(ctx):
    """In place of the simple foods of fridge_stock.py (its layout() leaves them out when this file exists). Crispers 0.8721, deli 0.7476, shelf 1.215, glass 1.050."""
    f = lambda a, x, y, z, r, id, seed=0, **p: ctx.place(F + a, on="fridge", at=(x, y, round(z + AIR, 4)), rot=r, id="pr_fr_" + id, params=p, seed=seed); C = 0.8721
    for i, (x, y, r, s, tag) in enumerate(((0.074, -0.030, 40, 11, True), (0.168, -0.036, 150, 12, False), (0.121, 0.063, 262, 13, False))): f("fruit", x, y, C, r, f"apple_{i + 1}", s, kind="apple", **({"tag": True} if tag else {}))
    f("fruit", 0.268, -0.036, C, 70, "lemon_1", 14, kind="lemon"); f("fruit", 0.246, 0.060, C, 165, "lemon_2", 15, kind="lemon"); f("fruit", 0.294, 0.150, C, 20, "lime", 16, kind="lime"); f("vegetable", 0.112, 0.176, C, 71, "pepper", 1, kind="pepper_red")
    f("vegetable", -0.3035, 0.0041, 0.8702, (28.37, -2.33, 85.5), "carrot_1", 1, kind="carrot"); f("vegetable", -0.259, 0.011, C, -95, "carrot_2", 2, kind="carrot"); f("vegetable", -0.213, 0.004, C, 88, "carrot_3", 3, kind="carrot")          # the first one lies as it rolled
    f("fruit", -0.076, -0.044, C, 8, "avo_1", 17, kind="avocado", tag=True); f("fruit", -0.068, 0.052, C, 101, "avo_2", 18, kind="avocado"); f("vegetable", -0.200, 0.176, C, 184, "lettuce", 1, kind="lettuce")
    f("egg_carton", 0.205, 0.092, 1.215, 3, "eggs"); f("butter", -0.095, 0.010, 1.050, -9, "butter", kind="stick"); f("cheese", 0.080, -0.010, 0.7476, -4, "cheddar", kind="cheddar"); f("cheese", 0.212, 0.034, 0.7476, 27, "parmesan", kind="parmesan")

def place(ctx):
    for part in (baking, bread, groceries, centre, fridge): part(ctx)
