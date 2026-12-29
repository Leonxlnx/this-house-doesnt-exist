"""What is in the sideboard of the dining room: left drawer napkins and candles, right drawer coasters, corkscrew and cards, below the good dinner plates, salad plates and three hand towels, above them four bowls, a glass jug, jar candles and napkins.
Boxes: blender/assets/fine/g_sideboard.py BOX, packing: blender/assets/small/inside_kit.py."""
import importlib.util, os, sys
import hl
_H = os.path.dirname(os.path.abspath(__file__))

def _load(name, *path):
    if name not in sys.modules:
        s = importlib.util.spec_from_file_location(name, os.path.join(_H, *path)); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return sys.modules[name]

def place(ctx):
    K = _load("inside_kit", "..", "..", "assets", "small", "inside_kit.py"); I = K.I; S = "sideboard"; M = "inside_misc."; N = "inside_linen.napkin"; B = {k: K.Box(x0, x1, y0, y1, z, z + h, f"sideboard {k}") for k, (x0, x1, y0, y1, z, h) in hl.load_asset("fine/g_sideboard").BOX.items()}
    K.fill(ctx, S, B["left"], [I(N, 0.20, 0.34, 0, n=0), I(N, 0.20, 0.34, 1, n=0), I(N, 0.20, 0.34, -1, n=0), I(N, 0.62, 0.34, 0, n=2), I(N, 0.62, 0.34, 1, n=2), I(N, 0.62, 0.34, 0, n=2), I(M + "taper", 0.30, 0.82, 90, n=0), I(M + "taper", 0.30, 0.92, 90, n=0), I("fire_things.matches", 0.90, 0.84, 88)], "sbl", seed=1)
    K.fill(ctx, S, B["right"], [I("coasters.cork", 0.18, 0.28, 0), I("inside_utensils.corkscrew", 0.45, 0.36, 2), I("inside_utensils.bottle_opener", 0.58, 0.34, -2), I("games.cards", 0.82, 0.24, 0), I("games.cards", 0.82, 0.66, 2, seed=1), I(M + "tealight", 0.12, 0.84, 0, n=0), I(M + "tealight", 0.25, 0.84, 0, n=0), I(M + "tealight", 0.38, 0.84, 0, n=0)], "sbr", seed=2)
    b = B["low"]; y = (b.y0 + b.y1) / 2; P = _load("tableware_part", "..", "f1_kitchen_parts", "tableware.py").Put(ctx)
    P.stack("plate", S, b.x0 + 0.165, y, b.z, "good_dinner", [{"kind": "dinner"} for _ in range(6)]); P.stack("plate", S, b.x1 - 0.130, y, b.z, "good_salad", [{"kind": "salad"} for _ in range(6)])
    K.fill(ctx, S, b.part(0.36, 0.64), [I("inside_linen.towel", 0.5, 0.40, 0, n=0), I("inside_linen.towel", 0.5, 0.40, 0, n=0), I("inside_linen.towel", 0.5, 0.40, 1, n=0)], "sbt", seed=3)
    b = B["high"]; P.stack("bowl", S, b.x0 + 0.350, y + 0.010, b.z, "good_bowl", [{"kind": "cereal"} for _ in range(4)]); K.fill(ctx, S, b, [I("kitchenware/pitcher.glass", 0.12, 0.5, 0), I("fire_things.jar_candle", 0.60, 0.40, 0, level=0.9), I("fire_things.jar_candle", 0.70, 0.62, 0, level=0.9), I(N, 0.90, 0.45, 0, n=1), I(N, 0.90, 0.45, 1, n=1), I(N, 0.90, 0.45, 0, n=1)], "sbh", seed=4)
