"""Behind the doors of the powder room vanity (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f1_powder"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    V, B = "vanity_powder", "inside_bath."
    K.fill(ctx, V, K.powder(-1), [I("bottles.all_purpose", 0.34, 0.45, 16, level=0.3), I("inside_bath.lotion", 0.74, 0.35, -20, n=0), I("fire_things.jar_candle", 0.76, 0.78, 0, level=0.6)], "pwl", seed=1)
    K.fill(ctx, V, K.powder(1), [I(B + "toilet_roll", 0.28, 0.34, 0), I(B + "toilet_roll", 0.78, 0.36, 0)], "pwr", seed=2, share=True)
    K.fill(ctx, V, K.powder(), [I(B + "toilet_roll", 0.90, 0.78, 0), I(B + "toilet_roll", 0.72, 0.84, 0), I("cloths.sponge", 0.46, 0.18, 12, n=1), I(B + "soap_box", 0.44, 0.46, 8), I(B + "soap_box", 0.55, 0.62, -26, seed=1), I("inside_linen.washcloth", 0.14, 0.80, 1, n=1), I("inside_linen.washcloth", 0.15, 0.81, -1.5, n=1, seed=1), I("fire_things.matches", 0.50, 0.88, 30)], "pwm", seed=3, share=True, solid=((-0.392, -0.120, -0.500, -0.296, 0.32), (0.120, 0.392, -0.500, -0.296, 0.32)))
    # open slats below: spare paper and two small towels
    K.fill(ctx, V, K.Box(-0.400, 0.400, -0.500, -0.060, 0.158, 0.158 + 0.150, "slats"), [I("inside_linen.hand_towel", 0.24, 0.48, 3, n=1), I("inside_linen.hand_towel", 0.25, 0.49, -4, n=0), I("inside_linen.hand_towel", 0.24, 0.48, 5, n=1, seed=1), I(B + "toilet_roll", 0.62, 0.40, 0), I(B + "toilet_roll", 0.79, 0.52, 0), I(B + "toilet_roll", 0.66, 0.74, 0)], "pws", seed=4)
