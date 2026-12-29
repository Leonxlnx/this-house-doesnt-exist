"""The porch: two equal rocking chairs with their pads, a small table between them with a book and a glass of water, two equal ferns. World metres, deck -0.02, rot about +Z, front -Y (the street). Swing on its chains and the two planters with the box balls belong to blender/shell/porch.py.
Free on purpose: the steps and the mat (x 5.3 to 6.35), the way along the house (y -1.45 to -0.95), the swing (x 13.38 to 14.78). STYLE.md, 26 Dec: the building site of the step, the tools, the folding tables and the chalk are gone (cook/snapshots/dress_up/ext_house_parts)."""
import math
import hl

DECK = -0.02

def tilt(a, yaw):
    """Turned by yaw on a plane that is tilted by a degrees about X (small angles)."""
    b = math.radians(yaw); return (a * math.cos(b), -a * math.sin(b), yaw)

def place(ctx):
    def P(asset, id, x, y, rot=0.0, h=0.0, seed=0, on=None, **p):
        ctx.place(asset if "/" in asset else "small/" + asset, at=(x, y, h if on else DECK + h), rot=rot, id="lgp_" + id, on="lgp_" + on if on else None, params=p, seed=seed)
    # ---- where one sits: both chairs and the table between them in the middle bay (x 8.60 to 12.02), under the fern. STYLE.md had them at 11.30 and 12.90: there the column stands before the table
    P("outside/yard_table", "table", 10.310, -1.850, 0, h=0.003, kind="side"); t = 0.4395          # teak, not the faded teal one: it was the only loud colour of the front (27 Dec)
    P("study/book", "book", -0.066, 0.040, 12, h=t + 0.0022, seed=2, on="table", n=6, pose="flat"); P("coasters", "coaster", 0.104, -0.092, 9, h=t + 0.0008, on="table", kind="cork", n=1); P("kitchenware/glass", "glass", 0.104, -0.092, 140, h=t + 0.0062, seed=1, on="table", kind="tumbler", content="water", level=0.18)
    k = hl.load_asset("small/lg_rocker"); (sx, sy, sz), a = k.SEAT
    for i, (x, r) in enumerate(((9.530, 5), (11.090, -5))): P("lg_rocker", "rocker_" + "ab"[i], x, -1.985, r, kind="rocker", tone=0); P("lg_rocker", ("pad", "pad_b")[i], sx, sy, tilt(a, 0.0), h=sz, seed=1, on="rocker_" + "ab"[i], kind="pad", colour="@ext_canvas")
    # ---- two equal ferns, each in the middle of its bay
    zc = 2.90 - DECK; H = hl.load_asset("small/lg_plant").HOOK
    for i, x in enumerate((10.310, 14.075)): P("lg_plant", ("fern_hook", "fern_hook_b")[i], x, -1.900, 20, h=zc, kind="hook"); P("lg_plant", ("fern", "fern_b")[i], x, -1.900, 47, h=zc - H, kind="fern")
