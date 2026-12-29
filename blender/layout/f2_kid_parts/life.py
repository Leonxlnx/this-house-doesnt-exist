"""Theo's room, last layer of life (lane D, life_kid_loft): what he and his things were busy with when somebody called him. World metres, floor 3.40, rug 3.4075.
The room itself (f2_kid.py) has bed, desk, train village, bricks, castle, dominoes, snack; small.py has the way in, walls, sill. Only what was missing stands here, each with a reason:
  garage of carton and paper tubes: the dinosaurs have taken every bay, so the cars wait outside (the jam before the toy shelf is older than this)
  a road of masking tape from its ramp towards the door, not finished
  a meeting of the plush animals under the desk about the way to the kitchen, the brick man speaks
  half a bridge on each side of a gap, a ruler over it and four coins: the first load test, the long dinosaur watches
  clothes for tomorrow (Grandma and Grandpa come at 12:30) that did not make it to the chair
  a jar with a leaf, a twig and what hangs on it, on the sill where it gets light
Nothing stands in the way from door to bed (x 9.05 to 9.90), before the chest lid or where his feet are under the desk (x 10.2 to 10.6)."""
import math
import clutter as cl
import hl
F2, RUG = 3.40, 3.4075
SM, KID = "small/", "kids/"

# small.py comes after this file and steps aside from what it finds on the floor, if clutter.py knows how big that is
for _n, _a, _s, _k in (("lk_deck", "lk_deck", (0.440, 0.663, 0.269), 0.22), ("lk_elephant", "lk_plush", (0.184, 0.185, 0.186), 0.15), ("lk_owl", "lk_plush", (0.117, 0.088, 0.149), 0.10), ("lk_snake", "lk_plush", (0.495, 0.211, 0.048), 0.13), ("lk_pier", "lk_bits", (0.080, 0.032, 0.063), 0.042), ("lk_agenda", "lk_paper", (0.100, 0.140, 0.008), 0.0013)): cl.thing(_n, SM + _a, _s, _k, p={} if _a == "lk_deck" else {"kind": _n[3:]})

class Spot:
    """A thing with things on it: place in its own frame."""
    def __init__(self, ctx, x, y, z, rot): self.ctx, self.o, self.r = ctx, (x, y, z), rot; a = math.radians(rot); self.c, self.n = math.cos(a), math.sin(a)
    def p(self, x, y, z=0.0): return (round(self.o[0] + x * self.c - y * self.n, 5), round(self.o[1] + x * self.n + y * self.c, 5), round(self.o[2] + z, 5))
    def put(self, asset, x, y, z, rot, id, **params): return self.ctx.place(asset, at=self.p(x, y, z), rot=round(rot + self.r, 2), id="lk_" + id, params=params)

def garage(ctx):
    """South wall, beside the bin. Its ramp comes down to the west, so whoever comes in looks into it. Bays: lk_deck.at(); surfaces are exact, the figures bring their own half millimetre."""
    M = hl.load_asset(SM + "lk_deck"); G = Spot(ctx, 11.460, 7.085, F2, -87.5); G.put(SM + "lk_deck", 0, 0, 0, 0, "garage")
    def park(asset, bay, floor, rot, id, dx=0.0, dy=0.0, **p): x, y, z = M.at(bay, floor); G.put(asset, x + dx, y + dy, z, rot, id, **p)
    # below the deck 102 mm are free: the big one (82) stands in the first bay and looks out, the armoured one behind it the wrong way round
    park(KID + "figures", "5", 0, 6, "dino_low", dy=0.004, kind="trex", skin=1); park(KID + "figures", "2", 0, 164, "dino_low_2", kind="stego", skin=2)
    # on the deck: two dinosaurs, one racer that was here first, one pickup that has come up the ramp and finds everything taken
    park(KID + "figures", "rex", 1, -9, "dino_long", dy=0.010, kind="sauro", skin=2); park(KID + "figures", "4", 1, 187, "dino_deck", kind="tricer", skin=1); park(SM + "toys", "2", 1, 3, "car_parked", dy=-0.004, kind="car", model=3, color=2); G.put(SM + "toys", 0.169, 0.088, M.at("lane")[2], 177, "car_late", kind="car", model=1, color=1)
    # the king has the half deck for himself and looks at the door (the one with the long neck is too tall for a floor with a roof, and too narrow to stand up there)
    x, y, z = M.TOP2; G.put(KID + "figures", x - 0.012, y + 0.004, z, -21, "dino_roof", kind="trex", skin=0)
    # the road begins at the foot of the ramp, goes round the backpack and stops where the roll was needed for something else; a van is on its way
    fx, fy, _ = G.p(0.171, -0.351); R = [(fx, fy), (10.420, 6.945), (10.165, 7.120), (10.045, 7.420), (10.012, 8.010)]; ctx.place(SM + "lk_paper", at=(fx, fy, F2), rot=0, id="lk_road", params={"kind": "road", "pts": [[round(a - fx, 4), round(b - fy, 4)] for a, b in R]})
    ctx.place(SM + "toys", at=(10.842, 6.919, F2 + 0.0008), rot=84, id="lk_car_road", params={"kind": "car", "model": 2, "color": 3})

def meeting(ctx):
    """Under the right half of the desk (drawer 0.45 above the floor, legs at x 11.02): letter block as the table, the brick man on it has the word, the agenda lies where everybody can read it. The snake takes the whole back row."""
    P = ctx.place; P(SM + "lk_plush", at=(10.985, 11.298, F2), rot=-79, id="lk_elephant", params={"kind": "elephant"}); P(SM + "lk_plush", at=(10.652, 11.262, F2), rot=71, id="lk_owl", params={"kind": "owl"}); P(SM + "lk_plush", at=(10.700, 11.520, F2), rot=4, id="lk_snake", params={"kind": "snake"})
    P(KID + "blocks", at=(10.782, 11.292, F2), rot=17, id="lk_table", params={"kind": "cube"}, seed=9); P(SM + "lk_bits", at=(10.7835, 11.2935, F2 + 0.0455), rot=-12, id="lk_speaker", params={"kind": "man"}); P(SM + "lk_paper", at=(10.838, 11.166, F2), rot=9, id="lk_agenda", params={"kind": "agenda"})

def bridge(ctx):
    """On the rug between puzzle and bricks. The piers stand 0.185 apart (gap in the road 73 mm), the 31 cm ruler lies over both roads and 3 to 4 cm beyond them. The colliders of the bricks have no studs, so the ruler comes to rest between them, 1.8 mm lower. Thickness of the coins in mm."""
    B = hl.load_asset(SM + "lk_bits"); S = Spot(ctx, 10.318, 9.168, RUG, 16); S.put(SM + "lk_bits", -0.0925, 0, 0, 0, "pier_a", kind="pier"); ctx.place(SM + "lk_bits", at=S.p(0.0925, 0.0015), rot=16 + 181.2, id="lk_pier_b", params={"kind": "pier"}, seed=1)
    z = B.TOP - 0.0015; S.put(SM + "stationery", 0.006, 0.001, z, -1.8, "ruler_test", kind="ruler"); z += 0.0034 + 0.0002
    for i, (kind, t, x, y, a) in enumerate((("quarter", 1.75, 1.0, 0.8, 20), ("quarter", 1.75, -1.2, 0.2, 143), ("nickel", 1.95, 0.4, -1.0, 251), ("penny", 1.52, 1.6, 0.6, 78))): S.put(SM + "coins", x / 1000, y / 1000, z, a, f"load_{i}", kind=kind); z += t / 1000 + 0.00015

def tomorrow(ctx):
    """Put down on the way to the chair: shorts, T-shirt, briefs on top, folded by Jess in his size (s = 0.74), the socks have rolled off. Her note stays on the shirt. Heights are those the physics finds (cloth gives way: string and waistband sink in)."""
    S = Spot(ctx, 10.935, 10.655, F2, 23); C = SM + "inside_clothes"; S.put(C, 0, 0, 0, 0, "tomorrow_shorts", kind="shorts", n=1, s=0.74); S.put(C, 0.013, -0.009, 0.0226, 7, "tomorrow_tee", kind="tee", n=1, s=0.74); S.put(C, 0.046, 0.052, 0.0400, -21, "tomorrow_briefs", kind="brief", n=2, s=0.74)
    S.put(SM + "lk_paper", -0.030, -0.040, 0.0398, 12, "tomorrow_note", kind="tomorrow"); S.put(C, -0.152, -0.066, 0, 64, "tomorrow_socks", kind="sock_roll", n=6, s=0.74)

def place(ctx):
    garage(ctx); meeting(ctx); bridge(ctx); tomorrow(ctx)
    # found in the milkweed by the creek yesterday; a hole in the cloth for air. Between a loose brick and the pine cone
    ctx.place(SM + "lk_bits", at=(10.330, 11.7085, F2 + 0.645), rot=-24, id="lk_jar", params={"kind": "jar"})
    # stickers from the dentist and the library: toy chest front (10 and 35 cm from its corners), side of the toy shelf
    st = lambda id, at, rot, tilt, n, w: ctx.place(SM + "lk_paper", at=at, rot=(0, tilt, rot), id="lk_sticker_" + id, params={"kind": "sticker", "n": n, "w": w})
    st("dino", (11.653, 7.980 - 0.352, F2 + 0.186), -90, -11, "dino", 0.044); st("rocket", (11.653, 7.980 + 0.338, F2 + 0.389), -90, 17, "rocket", 0.044); st("river", (11.900, 9.300 - 0.700, F2 + 0.548), 0, 6, "river", 0.040)
