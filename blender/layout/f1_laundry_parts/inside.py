"""Laundry: what f1_laundry.py leaves empty in its cabinets (part "drawers", cook/lanes/D/drawers.md): the drawers with sewing things, rags and dog things, the cupboard below the sink, the shelves on top. Check: python blender/assets/small/inside_kit.py f1_laundry
Frames of the cabinets: front -Y, so +x is west here (they stand at rot 180). Compartments in which the layout has put something stay as they are, except the shelf with the three rags."""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def drawers(ctx):
    M, S, L, C = "inside_misc.", "inside_sink.", "inside_linen.", "inside_clothes."; D = lambda i: K.base(0.75, i)
    # sewing, buttons in a mint tin, pegs that belong on the rail, the marker for the names in camp clothes
    K.fill(ctx, "ld_drawers", D(0), [I("laundry_bits.lint_roller", 0.14, 0.40, 84), I("scissors.", 0.36, 0.26, 97, n=0), I(M + "string", 0.52, 0.18, 0), I("hand_tools.tape_measure", 0.90, 0.22, 74), I(M + "mint_tin", 0.70, 0.18, -12), I("note.pad", 0.60, 0.62, 9), I("pen.permanent", 0.74, 0.42, 21, n=0), I("fire_things.matches", 0.92, 0.88, 14), I(M + "super_glue", 0.44, 0.84, 78), I("battery.aa", 0.10, 0.90, 10, n=0), I("battery.aa", 0.17, 0.93, 32, n=1),
        I(C + "sock_one", 0.80, 0.68, 104, n=1), *[I("laundry_bits.clothes_peg", 0.30 + 0.045 * q, 0.60 + 0.07 * (q * 2 % 5), None, n=q % 3) for q in range(6)], I("clips.pin", 0.56, 0.34, None), I("clips.pin", 0.59, 0.37, None), I("clips.pin", 0.64, 0.33, None), I("coins.dime", 0.48, 0.47, 0), I("kids/toybits.stone", 0.26, 0.92, 40), I("card.loyalty", 0.66, 0.90, -17, n=0)], "lda", seed=5)
    K.fill(ctx, "ld_drawers", D(1), [I("cloths.microfibre", 0.17, 0.22, 6, seed=0), I("cloths.microfibre", 0.18, 0.23, -9, seed=1), I("cloths.microfibre", 0.17, 0.22, 15, seed=2), I("cloths.sponge", 0.45, 0.13, 8, n=0), I("cloths.sponge", 0.46, 0.14, -13, n=1), I("gloves.rubber", 0.76, 0.40, 4), I(S + "rag", 0.21, 0.74, 12, n=0), I("cloths.scrub_brush", 0.86, 0.92, 176), I(S + "tabs", 0.47, 0.48, 80)], "ldb", seed=3)
    K.fill(ctx, "ld_drawers", D(2), [I(L + "hand_towel", 0.25, 0.26, 3, n=2), I(L + "hand_towel", 0.26, 0.27, -6, n=0), I(L + "towel", 0.25, 0.27, 9, n=2), I("dog_things.rope", 0.55, 0.40, 97), I("dog_things.leash", 0.82, 0.30, 12), I(M + "waste_bags", 0.70, 0.76, 30), I(M + "waste_bags", 0.77, 0.80, -50), I(M + "waste_bags", 0.74, 0.90, 8), I("balls.tennis", 0.94, 0.90, 0), I("toiletries.hairbrush", 0.26, 0.74, 81)], "ldc", seed=2)

def below(ctx):
    """Under the sink the trap ends at 0.395 and the valves sit at the wall: everything stays under 0.385. On the shelf next door the three rags of the layout keep their place in the middle."""
    S, B = "inside_sink.", "inside_bath."
    K.fill(ctx, "ld_sink", K.mid(0, 0.850, -0.255, 0.225, 0.123, 0.258, "doors, floor"), [I(S + "vinegar", 0.13, 0.62, 14), I(S + "vinegar", 0.27, 0.80, -31), I(S + "dish_soap", 0.12, 0.24, 80, level=0.35), I(S + "caddy", 0.52, 0.66, 5), I(B + "toilet_roll", 0.80, 0.30, 4), I(B + "toilet_roll", 0.93, 0.44, 93), I(B + "toilet_roll", 0.82, 0.62, 187), I("cloths.scrub_brush", 0.40, 0.14, 12), I("cloths.sponge", 0.58, 0.12, -20, n=1), I("bin_bags.box", 0.88, 0.88, 3), I("balls.tennis", 0.30, 0.33, 0)], "lds", seed=4)
    K.fill(ctx, "ld_doors", K.mid(0, 0.850, -0.250, 0.290, 0.523, 0.250, "doors, shelf"), [I("inside_linen.towel", 0.15, 0.32, 86, n=1), I("inside_linen.towel", 0.16, 0.33, 97, n=3), I("inside_linen.washcloth", 0.15, 0.75, 7, n=0), I("inside_linen.washcloth", 0.16, 0.76, -10, n=2), I(B + "soap_box", 0.76, 0.18, 10), I(B + "lotion", 0.90, 0.24, -24), I(B + "hairspray", 0.80, 0.46, 0), I("tissues.flat", 0.86, 0.78, 84)], "ldd", seed=6, share=True, solid=((-0.148, 0.148, -0.178, 0.172, 0.170),))

def above(ctx):
    M, L, B, C = "inside_misc.", "inside_linen.", "inside_bath.", "inside_clothes."; U = K.upper
    K.fill(ctx, "ld_up1", U(0.69, 2), [I(L + "hand_towel", 0.26, 0.45, 3, n=1), I(L + "hand_towel", 0.27, 0.46, -5, n=2), I(L + "towel", 0.26, 0.45, 8, n=0), I("clothes.cap", 0.76, 0.52, 92, color=2)], "le1", seed=1)
    # up 2: paper and tissues, above it Carol's wool (she knits here at Christmas) and the magazines with her patterns
    K.fill(ctx, "ld_up2", U(0.69, 1), [I(B + "toilet_roll", 0.12, 0.30, 96), I(B + "toilet_roll", 0.32, 0.38, 2), I(B + "toilet_roll", 0.15, 0.80, 184), I("tissues.cube", 0.54, 0.30, 12), I("tissues.cube", 0.78, 0.40, -21, seed=1)], "le2", seed=2)
    K.fill(ctx, "ld_up2", U(0.69, 2), [I("magazine.", 0.25, 0.44, 86, n=1), I("magazine.", 0.26, 0.45, 97, n=3), I("yarn.skein", 0.62, 0.30, 74, color=1), I("yarn.skein", 0.66, 0.62, 98, color=0), I("yarn.ball", 0.88, 0.32, 0, color=2), I("fire_things.jar_candle", 0.90, 0.76, 0, level=0.3)], "le3", seed=3)
    # up 3: for the night the power goes, above it a power strip and what the party lights hung on last year
    K.fill(ctx, "ld_up3", U(0.666, 1), [I("flashlight.lantern", 0.18, 0.34, 24), I("light_bulbs.sleeve", 0.40, 0.24, 8), I("light_bulbs.sleeve", 0.52, 0.42, -26), I("battery.pack", 0.70, 0.20, 84), I("fire_things.lighter", 0.92, 0.34, 12), I("fire_things.matches", 0.72, 0.52, 33), I("fire_things.jar_candle", 0.24, 0.78, 0, level=0.6), I("flashlight.metal", 0.56, 0.86, 8)], "le4", seed=4)
    K.fill(ctx, "ld_up3", U(0.666, 2), [I("power_strip.", 0.32, 0.45, 4, loose=True), I("tape_rolls.duct", 0.76, 0.36, 0), I(M + "string", 0.62, 0.78, 0), I(M + "adapter", 0.90, 0.70, 30)], "le5", seed=5)
    # up 4: Biscuit's shelf, above it shoe care and garden gloves
    K.fill(ctx, "ld_up4", U(0.666, 1), [I("inside_wraps.treats", 0.16, 0.34, 9, seed=1), I("inside_wraps.treats", 0.30, 0.56, -18, seed=0), I(B + "lotion", 0.44, 0.26, 30), I(L + "hand_towel", 0.76, 0.42, 4, n=3), I(L + "towel", 0.77, 0.43, -6, n=3), I("balls.tennis", 0.38, 0.88, 0)], "le6", seed=6)
    K.fill(ctx, "ld_up4", U(0.666, 2), [I(M + "shoe_polish", 0.14, 0.28, 0, n=0), I(M + "shoe_polish", 0.27, 0.40, 0, n=1), I("inside_sink.brush_long", 0.20, 0.78, 78), I("gloves.work", 0.68, 0.50, 87)], "le7", seed=7)

def place(ctx):
    for part in (drawers, below, above): part(ctx)
