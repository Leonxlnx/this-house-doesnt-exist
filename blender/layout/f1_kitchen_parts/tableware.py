"""Plates, bowls, mugs, glasses, cutlery, knives, boards, trays (topic tableware, cook/lanes/B/tableware.md). Runs after inside.py, which leaves the cutlery drawer and the plate drawers alone as soon as this file exists: the bamboo insert and its two odd cells are placed here, with the kit of the topic drawers.
Who owns what (cook/FAMILY.md): white porcelain is the everyday set, the speckled and blue stoneware was thrown by Jess's sister Ellie. Check: python cook/tools_b/tableware_sets.py x.json --layout, then node cook/tools_b/tableware_stand.mjs"""
import importlib.util, json, math, os, sys
import numpy as np
_A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets"); _K = os.path.abspath(os.path.join(_A, "kitchenware"))
if _K not in sys.path: sys.path.append(_K)
import tableware_shapes_common as S
from tableware_geo_common import euler, matrix, rot as turn
P, GAP, TOP = "kitchenware/", S.GAP, 0.92
WALL_N = 11.6888          # face of the tile on the north wall, with the tilt of single tiles

def _inside():
    """The packing kit of the topic drawers."""
    if "inside_kit" not in sys.modules:
        f = os.path.abspath(os.path.join(_A, "small", "inside_kit.py")); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]

class Put:
    def __init__(self, ctx): self.ctx, self.rng = ctx, np.random.default_rng(418)
    def one(self, asset, on, x, y, z, rot=0, id=None, **p): return self.ctx.place(P + asset, on=on, at=(round(x, 5), round(y, 5), round(z, 5)), rot=rot, id=id and "tw_" + id, params=p)
    def stack(self, asset, on, x, y, z, id, kinds, slack=0.0003):
        """kinds from the bottom up: dicts of parameters. Every piece sits a hair off centre and is turned: by twelfths, because the engine rebuilds a round wall from twelve flat parts, and corners on flats would lift the stack by 2 mm. Returns the height for the next thing on top, or the list of ids."""
        low = None; ids = []; turn0 = self.rng.uniform(0, 30)
        for i, p in enumerate(kinds):
            k = p.get("kind", asset); z += S.nest(low, k) if low else 0; a = self.rng.uniform(0, 6.28); r = slack * self.rng.uniform(0.2, 1) if low else 0; ids.append(self.one(p.pop("asset", asset), on, x + r * math.cos(a), y + r * math.sin(a), z, p.pop("rot", round(float(turn0 + 30 * int(self.rng.integers(12)) + self.rng.uniform(-3, 3)) % 360, 1)), f"{id}_{i + 1}", **p)); low = k
        return ids
    def row(self, asset, on, z, id, things, jitter=0.004):
        """things: (x, y, rot or None, parameters)."""
        for i, (x, y, r, p) in enumerate(things): a, b = self.rng.uniform(-jitter, jitter, 2); self.one(asset, on, x + a, y + b, z, round(float(self.rng.uniform(0, 360)), 1) if r is None else r + round(float(self.rng.uniform(-6, 6)), 1), f"{id}_{i + 1}", **p)

REST = json.load(open(os.path.join(_K, "_data", "tableware_rest.json"), encoding="utf-8"))          # poses in which the physics of the app let things come to rest (cook/tools_b/tableware_rest.mjs)
def settled(t, asset, i, id, on=None, base=(0, 0, 0), **p):
    """A thing in its resting pose. base = origin of what it lies in, counted at the drawn surface (every asset of this pack lies GAP above its origin, in its own axes)."""
    at = np.array(base) + i["at"] - matrix(i["rot"]) @ (0, 0, GAP); return t.ctx.place(P + asset, on=on, at=tuple(round(float(v), 5) for v in at), rot=tuple(i["rot"]), id="tw_" + id, params={"kind": i["kind"], **p})

def fill(t, on, box, items, prefix, **kw):
    """The packing kit belongs to another topic and still changes: a mistake there may cost these few things, never the whole room."""
    try: _inside().fill(t.ctx, on, box, items, prefix, **kw)
    except Exception as e: print("tableware: compartment", prefix, "stays empty:", repr(e))
SIZES = {"spoon_serving": (0.058, 0.238, 0.019), "fork_serving": (0.036, 0.240, 0.017), "opener": (0.043, 0.138, 0.004)}

def drawers(t):
    K = _inside(); b = K.base(0.75, 0); n = {}; I, U, C = K.I, "inside_utensils.", "kitchenware/cutlery."
    for k, v in SIZES.items(): K.SIZE.setdefault(C + k, v)
    c = K.insert(t.ctx, "cab_w3", b, "cutlery", "cut")
    if c:          # cells 0 to 3 and 5 take the cutlery below; 4 and 6 are where everything ends up that is none
        fill(t, "cab_w3", c[4], [I(U + "corkscrew", 0.4, 0.22, 12, seed=0), I(U + "chopsticks", 0.8, 0.5, -3, seed=0), I("clips.clip", 0.45, 0.62, None, n=0), I("inside_wraps.straws", 0.22, 0.6, 4, seed=0)], "cut4", seed=4, share=True)
        fill(t, "cab_w3", c[6], [I(U + "peeler", 0.2, 0.5, 96, seed=0), I("inside_wraps.sauce", 0.5, 0.3, 40, n=1), I("inside_wraps.sauce", 0.55, 0.7, 15, n=0), I("inside_wraps.sauce", 0.78, 0.45, -62, n=2)], "cut6", seed=5, share=True)
    for i in REST["cutlery"]: k = i["kind"]; n[k] = n.get(k, 0) + 1; settled(t, "cutlery", i, f"{k}_{n[k]}", "cab_w3", (0, (b.y0 + b.y1) / 2, b.z + GAP))
    # plates between pegs, a few with the grey marks of the forks
    y0, z = -0.039, 0.4542; t.one("plate_pegs", "cab_n4", 0, y0, z, 0, "pegs"); z += S.PEG_T; (dx, dy, *_), (sx, sy, *_) = S.PEG_STACKS          # the stacks stand where the pegs are
    t.stack("plate", "cab_n4", dx, y0 + dy, z, "dinner", [{"kind": "dinner", **({"used": True} if i in (3, 5) else {}), **({"chip": True} if i == 2 else {})} for i in range(7)])
    t.stack("plate", "cab_n4", sx, y0 + sy, z, "salad", [{"kind": "salad", **({"used": True} if i == 6 else {})} for i in range(7)])
    z = 0.1442          # below: bowls, and the plates one needs once a week
    t.stack("bowl", "cab_n4", -0.252, 0.085, z, "cereal_a", [{"kind": "cereal"} for _ in range(4)]); t.stack("bowl", "cab_n4", -0.246, -0.128, z, "cereal_b", [{"kind": "cereal"} for _ in range(2)])
    t.stack("plate", "cab_n4", -0.030, 0.040, z, "pasta", [{"kind": "pasta"} for _ in range(4)]); t.stack("plate", "cab_n4", 0.205, 0.085, z, "bread", [{"kind": "bread"} for _ in range(6)])
    t.stack("bowl", "cab_n4", 0.115, -0.170, z, "small_a", [{"kind": "small", "glaze": "green"} for _ in range(3)]); t.stack("bowl", "cab_n4", 0.260, -0.115, z, "small_b", [{"kind": "small"} for _ in range(2)])
    # the drawer above them: what goes on the table with the plates
    fill(t, "cab_n4", K.base(0.78, 0), [I("inside_linen.napkin", 0.14, 0.26, -5, n=1, seed=2), I(C + "spoon_serving", 0.40, 0.45, 4), I(C + "spoon_serving", 0.50, 0.55, 176), I(C + "fork_serving", 0.60, 0.42, -7), I(C + "opener", 0.93, 0.75, 12), I("coasters.cork", 0.85, 0.28, 12, n=2)], "n4a", seed=11)

def uppers(t):
    A, B, C = 0.0180, 0.3780, 0.7380          # the shelves themselves: every asset brings its half millimetre of air
    # left of the hood, below: Ellie's plates, not all of the same firing
    t.stack("plate", "upper_n1", -0.262, -0.156, A, "stone", [{"kind": "dinner", "glaze": g} for g in ("speckled", "speckled", "blue", "speckled", "speckled")])
    t.stack("plate", "upper_n1", 0.006, -0.168, A, "stone_s", [{"kind": "salad", "glaze": g} for g in ("speckled", "speckled", "speckled", "blue")]); t.stack("bowl", "upper_n1", 0.206, -0.200, A, "nut", [{"kind": "small", "glaze": "speckled"} for _ in range(3)]); t.stack("bowl", "upper_n1", 0.335, -0.118, A, "nut_b", [{"kind": "small", "glaze": "blue"} for _ in range(2)])
    # mugs: collected, not bought. Two gaps, one mug is on the island, two are at the coffee machine
    t.row("mug", "upper_n1", B, "mug", [(-0.335, -0.082, 34, {"kind": "classic"}), (-0.196, -0.086, -52, {"kind": "studio", "glaze": "speckled"}), (-0.050, -0.080, 40, {"kind": "diner", "print": "mug_school"}), (0.108, -0.088, -36, {"kind": "classic"}), (0.330, -0.084, 128, {"kind": "studio", "glaze": "blue"}),
        (-0.300, -0.226, -28, {"kind": "studio", "glaze": "green"}), (-0.142, -0.222, 22, {"kind": "kid", "print": "mug_beetle"}), (0.030, -0.230, -44, {"kind": "diner"}), (0.268, -0.224, -30, {"kind": "classic", "glaze": "speckled"})])
    t.one("pitcher", "upper_n1", -0.300, -0.140, C, 28, "pitcher_glass", kind="glass"); t.stack("plate", "upper_n1", -0.060, -0.150, C, "guest", [{"kind": "pasta", "glaze": "blue"} for _ in range(3)]); t.one("mug", "upper_n1", 0.170, -0.120, C, 70, "cup_old", kind="kid", glaze="green"); t.stack("bowl", "upper_n1", 0.318, -0.150, C, "dip_old", [{"kind": "cereal", "glaze": "green"} for _ in range(2)])
    # right of the hood: glasses, in loose rows, one is missing (it stands beside the sink)
    T, H, J = {"kind": "tumbler"}, {"kind": "highball"}, {"kind": "juice"}
    t.row("glass", "upper_n3", A, "glass", [(x, y, None, T) for x, y in ((-0.424, -0.246), (-0.328, -0.241), (-0.230, -0.247), (-0.428, -0.146), (-0.330, -0.143), (-0.234, -0.149), (-0.420, -0.052))] + [(x, y, None, H) for x, y in ((-0.080, -0.240), (0.012, -0.246), (-0.084, -0.146), (0.010, -0.150), (-0.040, -0.054))] + [(x, y, None, J) for x, y in ((0.170, -0.244), (0.252, -0.240), (0.334, -0.247), (0.172, -0.158), (0.258, -0.162), (0.420, -0.200))])
    W, V = {"kind": "wine_red"}, {"kind": "wine_white"}; t.row("glass", "upper_n3", B, "wine", [(x, y, None, W) for x, y in ((-0.412, -0.236), (-0.296, -0.238), (-0.180, -0.234), (-0.408, -0.094), (-0.292, -0.098))] + [(x, y, None, V) for x, y in ((0.080, -0.236), (0.176, -0.240), (0.276, -0.234), (0.084, -0.110), (0.190, -0.106))])
    t.stack("plate", "upper_n3", -0.310, -0.156, C, "spare", [{"kind": "dinner", "glaze": "green"} for _ in range(3)]); t.one("pitcher", "upper_n3", 0.030, -0.140, C, -24, "pitcher_green", kind="ceramic", glaze="green"); t.row("glass", "upper_n3", C, "party", [(0.250, -0.200, None, H), (0.345, -0.190, None, H), (0.300, -0.095, None, H)])
    # narrow one by the corner: espresso, used at Christmas
    t.stack("saucer", "upper_n0", -0.072, -0.236, 0.0400, "saucer", [{} for _ in range(4)]); z = 0.0400 + 3 * S.nest("saucer") + S.nest("saucer", "espresso"); t.one("mug", "upper_n0", -0.072, -0.236, z, 52, "espresso_1", kind="espresso")
    t.row("mug", "upper_n0", 0.0400, "espresso_b", [(0.070, -0.250, 118, {"kind": "espresso"}), (0.078, -0.140, 60, {"kind": "espresso"}), (-0.060, -0.090, -20, {"kind": "espresso"})], 0.003)
    t.stack("plate", "upper_n0", 0.004, -0.180, 0.4200, "dessert", [{"kind": "bread", "glaze": g} for g in ("speckled", "speckled", "blue", "speckled", "speckled")])

def shelves(t):
    """Open oak shelves on the west wall, untidiness 2 (STYLE.md, kitchen 8): white porcelain in one stack each, six equal glasses, one pitcher, and air between them. Before: snapshots/dress_ground."""
    a = "shelf_w1"; z = 0.0
    t.stack("plate", a, -0.600, -0.126, z, "show", [{"kind": "salad"} for _ in range(6)]); t.stack("bowl", a, -0.300, -0.128, z, "ellie_bowl", [{"kind": "cereal"} for _ in range(4)])
    b = "shelf_w2"; t.one("pitcher", b, -0.600, -0.128, z, -152, "pitcher_ellie", kind="ceramic", glaze="white")
    for i in range(6): t.one("glass", b, 0.290 + 0.105 * (i % 3), -0.165 if i < 3 else -0.075, z, 0, f"shelf_glass_{i + 1}", kind="tumbler")
    t.stack("plate", b, -0.180, -0.1255, z, "show_deep", [{"kind": "pasta"} for _ in range(4)])
    # oak shelf over the coffee machine (front to +Y): three equal white mugs, handles to the same side
    for i, x in enumerate((3.720, 3.850, 3.980)): t.one("mug", None, x, 5.010, 1.4897, 140, f"nook_{i + 1}", kind="classic")

def cupboard(t):
    """Island, behind the doors of the serving side: big things, used on Sundays and at parties."""
    i = "island"; t.one("cutting_board", i, 0.236, -0.312, 0.1225, 91.5, "board_block", kind="endgrain"); t.one("bowl", i, 0.240, -0.305, 0.1225 + 0.0382, 40, "serve_speckled", kind="serving", glaze="speckled"); t.one("bowl", i, 0.700, -0.330, 0.1225, 15, "salad_wood", kind="salad")
    t.one("tray", i, 0.276, -0.306, 0.4175, 1.5, "tray_oak", kind="oak"); t.one("tray", i, 0.692, -0.318, 0.4175, 0, "tray_black", kind="black"); t.one("bowl", i, 0.692, -0.318, 0.4175 + 0.0012, 200, "serve_white", kind="serving")
    t.one("pitcher", "pantry", 0.2688, -0.1165, 1.8490, 40, "pitcher_party", kind="glass")

def counters(t):
    # knife block with its knives; the slot of the bread knife is empty, the knife lies on the island
    t.one("knife_block", None, 1.745, 11.535, TOP, 4, "block")
    for i in REST["block"]: settled(t, "knife", i, "knife_" + i["kind"], "tw_block", (0, 0, GAP))
    # two boards lean on the tile: walnut upright behind, the white one on its long side in front of it
    def lean(kind, x, back, deg, spin, id):
        w, d, h = S.BOARD[kind]; half = (w if spin else d) / 2; R = turn("x", 90 - deg) @ turn("z", spin); low = np.array([-half if spin else 0, 0 if spin else -half, 0]); foot, top = R @ (low + (0, 0, GAP)), R @ (-low + (0, 0, GAP)); y = back - 0.0008 - max(foot[1], top[1]); t.one("cutting_board", None, x, y, TOP + 0.0006 - foot[2], tuple(round(a, 3) for a in euler(R)), id, kind=kind); return y + foot[1] - (h + 0.0005) / math.cos(math.radians(deg))
    front = lean("walnut", 1.430, WALL_N, 9.0, 90, "board_walnut"); lean("plastic", 1.478, front + 2 * 0.125 * math.sin(math.radians(9.0)), 9.0, 0, "board_plastic")
    # island: bread knife across the board, crumbs of the loaf; Mark's mug a third full, long cold; Theo's cup
    t.one("cutting_board", None, 2.520, 9.320, TOP, 94, "board_bread", kind="maple", crumb=70); settled(t, "knife", REST["board"][0], "knife_bread", "tw_board_bread", (0, 0, 0.022 + GAP))
    t.one("mug", None, 3.015, 8.292, TOP, 63, "mug_mark", kind="classic", print="mug_county", content="coffee", level=0.33, used=True); t.one("glass", None, 3.040, 9.010, TOP, 205, "cup_theo", kind="straw", content="orange", level=0.12)
    # water glass beside the sink, two mugs that do not match in front of the coffee machine
    t.one("glass", None, 0.375, 7.532, TOP, 0, "glass_sink", kind="tumbler", content="water", level=0.36); t.one("mug", None, 3.985, 5.428, TOP, 152, "mug_nook_a", kind="diner", print="mug_school", used=True); t.one("mug", None, 4.128, 5.424, TOP, 64, "mug_nook_b", kind="studio", glaze="blue")
    # in the sink since lunch (poses from the physics, tableware_rest.mjs)
    for i in REST["sink"]: settled(t, i["asset"], i, "sink_" + i["kind"], base=(0, 0, 0.0005), **({"used": True} if i["asset"] == "plate" else {}))

def place(ctx):
    t = Put(ctx)
    for part in (drawers, uppers, shelves, cupboard, counters): part(t)
