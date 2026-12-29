"""Tool chest and bench drawer of the garage. The chest is found by its asset, whatever its name is; it has to be placed before this part runs (garage.py or a part whose name sorts before inside) (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py garage"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def find(ctx, asset): return next((i["id"] for i in getattr(ctx, "items", ()) if i["asset"] == asset), None)

def place(ctx):
    M, H, F = "inside_misc.", "hand_tools.", "fasteners."
    c = find(ctx, "garage/tool_chest"); b = find(ctx, "garage/workbench")
    if c:
        K.fill(ctx, c, K.chest(0), [I(H + "screwdriver", 0.24, 0.12, 2, n=0), I(H + "screwdriver", 0.26, 0.30, -3, n=1), I(H + "screwdriver", 0.24, 0.48, 175, n=3), I(H + "screwdriver", 0.56, 0.14, 8, n=2), I(H + "utility_knife", 0.60, 0.40, -6), I(H + "hex_keys", 0.86, 0.30, 12), I("pen.pencil", 0.55, 0.62, 5, n=1), I("stationery.ruler", 0.36, 0.86, 1), I("pen.permanent", 0.82, 0.88, -9, n=0)], "tc0", seed=1)
        K.fill(ctx, c, K.chest(1), [I(H + "pliers", 0.18, 0.22, 4, n=0), I(H + "pliers", 0.20, 0.64, -7, n=1), I(H + "wrench", 0.62, 0.16, 3), I(H + "wrench", 0.60, 0.40, 184, seed=1), I("tape_rolls.electrical", 0.90, 0.22, 0), I("tape_rolls.electrical", 0.92, 0.56, 0, seed=1), I(F + "cable_ties", 0.60, 0.78, 5), I(M + "padlock", 0.92, 0.88, 60)], "tc1", seed=2)
        K.fill(ctx, c, K.chest(2), [I(F + "screw_box", 0.10, 0.24, 3), I(F + "screw_box", 0.28, 0.22, -5, seed=1), I(F + "screw_box", 0.12, 0.62, 8, seed=2), I("tape_rolls.duct", 0.54, 0.32, 0), I("tape_rolls.masking", 0.84, 0.30, 0), I(F + "wall_plugs", 0.34, 0.66, 20), I("battery.pack", 0.58, 0.80, 86), I(F + "picture_hooks", 0.84, 0.80, 80), I(M + "super_glue", 0.36, 0.92, 80)], "tc2", seed=3)
        K.fill(ctx, c, K.chest(3), [I(H + "hammer", 0.32, 0.20, 3, n=0), I(H + "hammer", 0.34, 0.56, -5, n=1), I("paint_things.brush", 0.76, 0.42, 88), I("flashlight.metal", 0.22, 0.88, 5), I(M + "string", 0.52, 0.86, 0), I(M + "felt_pads", 0.74, 0.86, 12), I("battery.nine", 0.94, 0.88, 20)], "tc3", seed=4)
        K.fill(ctx, c, K.chest(4), [I("extension_cord.coil", 0.30, 0.10, 2, turns=5), I(M + "manual", 0.88, 0.26, 2), I(M + "manual", 0.88, 0.27, -2, seed=1), I("glasses.reading", 0.78, 0.62, 5, n=1, state="folded"), I("bin_bags.roll", 0.26, 0.96, 90)], "tc4", seed=5)
        K.fill(ctx, c, K.chest(5), [I("bottles.oil_spray", 0.08, 0.16, 0), I("bottles.oil_spray", 0.21, 0.26, 0, level=0.4), I("bottles.wood_polish", 0.10, 0.44, 0), I("gloves.work", 0.80, 0.42, 4), I("light_bulbs.box", 0.12, 0.80, 7), I("tape_rolls.packing", 0.42, 0.46, 0), I("inside_medicine.vitamins", 0.42, 0.80, 0)], "tc5", seed=6)
        K.fill(ctx, c, K.chest(6), [I(H + "screwdriver", 0.20, 0.20, 12, n=1, seed=1), I(H + "pliers", 0.52, 0.36, 24, n=0, seed=1), I("clips.binder", 0.80, 0.20, 40), I("coins.quarter", 0.70, 0.74, 0), I("tape_rolls.electrical", 0.88, 0.62, 0, seed=2), I(H + "utility_knife", 0.26, 0.76, 170), I("battery.aaa", 0.62, 0.86, 10, n=1), I("key.", 0.08, 0.80, 100, n=0)], "tc6", seed=7)
    if b: K.fill(ctx, b, K.bench(), [I("pen.pencil", 0.22, 0.10, 4, n=0), I("pen.pencil", 0.26, 0.18, -8, n=2), I(H + "utility_knife", 0.66, 0.12, 6), I("fasteners.picture_hooks", 0.14, 0.58, 8), I("inside_utensils.bottle_opener", 0.40, 0.50, 20), I("note.jotter", 0.70, 0.62, -5), I("battery.coin", 0.40, 0.80, 0), I("battery.coin", 0.46, 0.86, 0), I("clips.band", 0.36, 0.30, None), I(M + "carabiner", 0.92, 0.40, 14, n=1), I("coins.penny", 0.94, 0.14, 0)], "wbd", seed=8)
