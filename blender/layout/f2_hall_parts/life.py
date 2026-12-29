"""Second layer of life in the upper hall (lane D, life_garage_porch). World metres, floor 3.40; walls N y 6.34, S y 4.86 (from x 11.7), W x 4.66, E x 15.90. Runs before small.py and keeps clear of its places.
What happened: Jess began to vacuum the stairs with the long hose, the phone rang, she put it down along the wall. The basket stands by Theo's door and waits for somebody who goes up to the loft: two films, the controller that came down on Thursday, a pair of socks. Nora threw her hoodie over the rail. The way along the runner (y 5.20 to 5.76) and all doors stay free.
The framed photo one degree off hangs in the layout already (art_hall_feather -1.1, photo_hall_fall +1.2 degrees)."""
import hl

F2 = 3.40

def place(ctx):
    def P(asset, id, x, y, rot=0.0, h=0.0, seed=0, on=None, **p):
        ctx.place(asset if "/" in asset else "small/" + asset, at=(x, y, h if on else F2 + h), rot=rot, id="lgh_" + id, on=on, params=p, seed=seed)
    # the hose in an S between the fallen photo and the paper plane, its nozzle before the photo, the brush still at the vacuum
    P("lg_vachose", "hose", 14.010, 5.047, 0.6, kind="hose"); P("lg_vachose", "crevice", 12.745, 5.010, 81, seed=1, kind="crevice"); P("lg_vachose", "brush", 12.085, 6.150, 143, seed=2, kind="brush")
    # basket for the loft, between the night light and the door of Theo: x 8.31 to 8.72
    b = hl.load_asset("decor/basket").FLOOR["market"] + 0.0005; K = "lgh_basket_up"; P("decor/basket", "basket_up", 8.525, 6.105, 9, seed=5, kind="market")
    P("inside_misc", "film_0", -0.008, 0.004, 3, h=b, on=K, kind="film", n=1); P("inside_misc", "film_1", 0.006, -0.003, -5, h=b + 0.0152, seed=1, on=K, kind="film", n=2); P("gamepad", "gamepad", 0.028, 0.006, 24, h=b + 0.0245, seed=2, on=K)
    # Nora
    P("clothes", "hoodie", 5.930, 4.650, 1.5, h=0.9562, seed=1, kind="cardigan_over", color=1, edge=0.066); P("shoes", "flipflop", 12.330, 5.985, 203, seed=3, kind="slippers", color=1, size=0.78, single=True)
    # what rolled out of the bath, what fell out of a pocket; one slipper of Jess that did not make it to the bedroom
    P("rest_bits", "roll", 7.735, 5.925, 37, seed=1, kind="tube"); P("toys", "crayons", 11.860, 4.985, 15, seed=6, kind="crayons", n=2); P("shoes", "slipper", 5.735, 6.030, 158, seed=4, kind="slippers", color=0, single=True)
    # the small driver for the lid of the smoke detector, beside the ladder of small.py; on the console what one empties out of a hand
    P("hand_tools", "driver", 10.705, 6.215, -12, seed=2, kind="screwdriver", n=3); M = hl.load_asset("decor/console_hall"); H = M.TOP + 0.0005; P("toiletries", "hair_tie", 0.158, -0.066, 20, h=H, seed=2, on="console_hall", kind="hair_tie", n=2, color=1); P("coins", "coins", 0.172, 0.052, 0, h=H, seed=3, on="console_hall", kind="few", n=1)
