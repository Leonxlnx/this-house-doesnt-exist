"""Second layer of life in the garage (lane D, life_garage_porch). World metres, slab at -0.40; walls N y 8.30, E x 22.90.
blender/layout/garage.py already has what FAMILY part 12 lists (bike upside down, oil spot, shelves, paint, jars, recycling, dog food, cooler) and small.py has the floor round bench and freezer. Missing were the balls that the kids really use, in their net beside the back door, and the box for the block party on the 18th, which stands before the car because it goes out next.
The two folding tables and the table cover are on the porch (ext_house_parts/life.py): between car, mower, rakes and shelves there is no free metre of wall for them.
Free on purpose: the west bay (the pickup comes back in a quarter of an hour), the way along the east side of the car (x 21.98 to 22.52), the place before freezer and bench, the swing of the back door."""
import hl

G, X1 = -0.40, 22.90
LF = "garage/garage_life"

def place(ctx):
    def P(asset, id, x, y, z, rot=0.0, seed=0, on=None, **p): ctx.place(asset if "/" in asset else "small/" + asset, at=(x, y, z), rot=rot, id="lgg_" + id, on=on, params=p, seed=seed)
    # east wall between snow shovel (up to y 7.56) and back door: two screw hooks in one mesh, rot -90 turns local +x to -y. The cord of the net stands 28 mm out, the rope 26
    y, z, u, dz = 7.935, 1.750, 0.315, -0.130; up = hl.load_asset(LF).NAIL; P(LF, "sport_hooks", X1, y, z, -90, kind="nail", spots=[(0.0, 0.0, 0.036, True), (u, dz, 0.036, True)])
    P("lg_net", "ball_net", X1, y, z + up, (0, 1.0, -90), seed=2, kind="net"); P("lg_net", "jump_rope", X1, y - u, z + dz + up, (0, -1.5, -90), seed=1, kind="rope")
    # the box: car front at y 6.40, glove and hand fork of small.py end at x 21.50. With its open flaps it takes 0.39 x 0.675 (y 6.49 to 7.17), the flaps of the short sides point to the car and to the back door
    P("parcel", "party_box", 21.720, 6.830, G + 0.0005, 84, seed=5, kind=None, size="m", open=True, paper=False, label="b", mark=None, dent=0.6); K = "lgg_party_box"
    P("lg_table", "plates", -0.062, 0.006, 0.0085, 0, seed=2, on=K, kind="plates"); P("lg_table", "cups", 0.119, -0.046, 0.0085, 25, seed=1, on=K, kind="cups")
    P("out_toys", "frisbee", 22.712, 3.985, G, 40, seed=2, kind="frisbee")
