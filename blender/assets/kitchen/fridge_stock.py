"""What stands in the refrigerator: one list for the layout (blender/layout/f1_kitchen_parts/fridge.py) and for the preview (cook/tools_b/fridge_sheet.py).
(id, kind, x, y, z of the support, turn in degrees, moving part it lies in or None, parameters). Coordinates of fridge_french with everything closed.
Supports: shelves 1.215 / 1.355 / 1.495, glass over the crispers 1.050, crispers 0.8721, deli 0.7476, door bins 0.7778 / 1.0488 / 1.3028 (right), 0.7778 / 1.5078 (left), freezer bin 0.1793, upper basket 0.4456.
"""
import os
L, R, CL, CR, DE, FZ, FB = "door_l", "door_r", "crisper_l", "crisper_r", "deli", "freezer", "freezer_basket"
STOCK = [
    # left shelf: tall things, leftovers from last night
    ("milk", "milk", -0.0710, 0.004, 1.215, 7, None, {}), ("juice", "juice", -0.1460, 0.1920, 1.215, 24, None, {"fill": 0.55}), ("left_a", "leftovers", -0.2770, 0.062, 1.215, -3, None, {}),
    # right shelves from below
    ("eggs", "eggs", 0.205, 0.092, 1.215, 3, None, {}), ("yog_a", "yogurt_a", 0.078, -0.052, 1.215, -14, None, {}), ("yog_b", "yogurt_b", 0.163, -0.046, 1.215, 19, None, {}), ("yog_c", "yogurt_a", 0.258, -0.058, 1.215, 33, None, {"seed": 1}),
    ("salad", "salad", 0.128, 0.018, 1.355, -7, None, {}), ("hummus", "hummus", 0.300, 0.010, 1.355, 12, None, {}),
    ("pickle", "pickle", 0.075, 0.010, 1.495, -11, None, {"fill": 0.86}), ("cream", "cream", 0.176, -0.012, 1.495, 16, None, {}), ("jam", "jam", 0.258, 0.030, 1.495, -21, None, {"fill": 0.45}),
    # on the glass over the crispers
    ("left_b", "pasta", -0.262, 0.036, 1.050, 6, None, {"seed": 2}), ("butter", "butter", -0.095, 0.010, 1.050, -9, None, {}),
    *[(f"can_{i}", "can", x, y, 1.050, t, None, {}) for i, (x, y, t) in enumerate(((0.070, 0.004, 12), (0.140, -0.006, -37), (0.211, 0.008, 5), (0.072, 0.078, 160), (0.143, 0.072, 88)))],
    # crispers and deli drawer
    ("apple_a", "apple", 0.076, -0.024, 0.8721, 40, CR, {"seed": 1}), ("apple_b", "apple", 0.166, -0.030, 0.8721, 150, CR, {"seed": 2}), ("apple_c", "apple", 0.120, 0.062, 0.8721, 260, CR, {"seed": 3}), ("lemon_a", "lemon", 0.262, -0.036, 0.8721, 70, CR, {"seed": 4}), ("lemon_b", "lemon", 0.246, 0.058, 0.8721, 165, CR, {"seed": 5}), ("lime_a", "lime", 0.2930, 0.150, 0.8721, 20, CR, {"seed": 6}),
    ("carrots", "carrots", -0.2340, 0.008, 0.8721, 82, CL, {}), ("avo_a", "avocado", -0.0700, -0.026, 0.8721, 8, CL, {"seed": 7}), ("avo_b", "avocado", -0.0790, 0.1140, 0.8721, 153, CL, {"seed": 8}),
    ("ham", "ham", -0.170, 0.000, 0.7476, 5, DE, {}), ("cheese", "cheese", 0.080, -0.010, 0.7476, -4, DE, {}),
    # doors: what is used every day
    ("ketchup", "ketchup", 0.122, -0.214, 0.7778, 9, R, {}), ("mustard", "mustard", 0.204, -0.216, 0.7778, -13, R, {}), ("dressing", "dressing", 0.274, -0.222, 0.7778, 21, R, {"fill": 0.6}),
    ("mayo", "mayo", 0.268, -0.2235, 1.0488, -8, R, {"fill": 0.7}), ("soy", "soy", 0.114, -0.222, 1.3028, 14, R, {"fill": 0.75}), ("hot", "hot", 0.176, -0.228, 1.3028, -19, R, {"fill": 0.6}),
    ("juice_b", "juice", -0.150, -0.2008, 0.7778, 188, L, {"fill": 0.92, "seed": 3}), ("dress_b", "dressing", -0.240, -0.220, 0.7778, 170, L, {"fill": 0.25, "seed": 1}), ("hot_b", "hot", -0.0915, -0.2235, 1.5078, 176, L, {"fill": 0.85, "seed": 1}),
    # freezer
    ("pizza", "pizza", -0.2220, -0.046, 0.4456, 0.6, FB, {}), ("peas", "peas", 0.066, -0.060, 0.4456, 12, FB, {}), ("waffles", "waffles", 0.226, 0.1010, 0.4456, 1.5, FB, {}),
    ("icecream", "icecream", 0.158, -0.130, 0.1793, 24, FZ, {}), ("peas_b", "peas", -0.130, -0.040, 0.1793, 68, FZ, {"seed": 2}), ("waffles_b", "waffles", 0.215, 0.020, 0.1793, -7, FZ, {}),
]

# fresh food that the topic produce brings in full detail (blender/layout/f1_kitchen_parts/produce.py, function fridge)
PRODUCE = {"eggs", "butter", "apple_a", "apple_b", "apple_c", "lemon_a", "lemon_b", "lime_a", "carrots", "avo_a", "avo_b", "cheese"}

# packages that the topic packaged brings (packaged.json beside packaged.py, function fridge in cook/tools_b/packaged_fit.py)
PACKAGED = {"milk", "juice", "yog_a", "yog_b", "yog_c", "pickle", "cream", "jam", "can_0", "can_1", "can_2", "can_3", "can_4", "ketchup", "mustard", "dressing", "mayo", "juice_b", "dress_b"}

def layout(ctx, on="fridge"):
    """Loose things, set down 0.5 mm above their support."""
    ours = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../layout/f1_kitchen_parts/produce.py"); skip = PRODUCE if on == "fridge" and os.path.exists(ours) else set(); skip = skip | (PACKAGED if on == "fridge" and os.path.exists(os.path.join(os.path.dirname(ours), "packaged.py")) else set())
    for id, kind, x, y, z, rot, part, p in STOCK:
        if id not in skip: ctx.place("kitchen/fridge_item", on=on, at=(x, y, round(z + 0.0005, 4)), rot=rot, id=f"fridge_{id}", params={"kind": kind, **p})
