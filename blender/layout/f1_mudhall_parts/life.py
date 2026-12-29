"""Second layer of life in the mud hall (lane D, life_garage_porch). World metres, floor 0; walls S y 2.66, N y 4.74, E x 15.90. Runs before small.py and keeps clear of its places, of the bench on the south wall (f1_mudhall.py: x 13.72 to 15.14, front at y 3.06), of the way (y 3.42 to 3.92) and of the swing of the garage door.
Who came in: everybody has a pair in the bench and another one in front of it (small.py: Mark, Theo). Nora has her sneakers here, one flip-flop here and one upstairs (f2_hall_parts/life.py), Theo dropped his lunch bag as soon as he was inside, the note of his mother in it.
Biscuit has four red boots against salt and hot asphalt. Three are at the door, the fourth he carried to his rope. Coats, straw hat and keys belong to f1_mudhall.py, the growth marks to traces.py."""
import hl

def place(ctx):
    def P(asset, id, x, y, rot=0.0, h=0.0, seed=0, on=None, **p): ctx.place(asset if "/" in asset else "small/" + asset, at=(x, y, h if on else 0.0 + h), rot=rot, id="lgm_" + id, on=on, params=p, seed=seed)
    # four boots of the dog: door swing at x 15.46 begins at y 3.39
    P("lg_mud", "boot_1", 15.462, 3.128, 163, kind="boot", pose=0); P("lg_mud", "boot_2", 15.561, 3.171, 38, seed=1, kind="boot", pose=1, right=True); P("lg_mud", "boot_3", 15.395, 3.226, 214, seed=2, kind="boot", pose=2); P("lg_mud", "boot_4", 11.436, 3.118, 291, seed=3, kind="boot", pose=1)
    # Nora: her everyday sneakers under the coats, one on its side; her shoes for good stand in the bench
    P("shoes", "sneakers_nora", 15.205, 3.190, 21, seed=2, kind="sneakers", size=0.80, color=0)
    # Nora's flip-flop, kicked off beside the way; a sock that fell out of a boot
    P("shoes", "flipflop", 13.985, 3.312, 118, seed=5, kind="slippers", color=1, size=0.78, single=True)
    # the camp bag of Theo leans in the corner under the coats: small.py has no place for it since the bench stands there
    P("bags", "camp_bag", 15.675, 2.878, 170, seed=1, kind="backpack", color=0)
    # what one needs before one goes out: on the bench as soon as there is one, else beside the backpack
    b = next((i["id"] for i in getattr(ctx, "items", ()) if i["asset"] == "mud/bench"), None); z = 0.4605 + 0.0510          # on the cushion
    if b: P("lg_mud", "sunscreen", 0.105, -0.118, 24, h=z, on=b, kind="sunscreen"); P("garage/garage_life", "bug_spray", 0.172, -0.092, -35, h=z, seed=2, on=b, kind="bug_spray")
    else: P("lg_mud", "sunscreen", 13.838, 3.118, 24, kind="sunscreen"); P("garage/garage_life", "bug_spray", 13.905, 3.086, -35, seed=2, kind="bug_spray")
    # Theo: lunch bag from the last day of camp week, note in it; stick and stone out of his pockets; the turner of the kitchen, he dug with it
    n = hl.load_asset("small/lg_mud").NOTE; P("lg_mud", "lunch", 13.840, 4.486, -11, seed=2, kind="lunchbox"); P("note", "lunch_note", n[0], n[1], 14, h=n[2], seed=3, on="lgm_lunch", kind="sticky", n=4)
    P("kids/toybits", "stick", 13.330, 2.812, 67, seed=2, kind="stick"); P("kids/toybits", "stone", 13.462, 3.128, 40, seed=4, kind="stone", n=1); P("inside_utensils", "turner", 11.938, 2.802, 71, seed=1, kind="turner")
    # Biscuit's walk: the roll of bags fell from the leash; Jess's travel mug by the wall, she needed both hands; a hair tie of Nora, as in every room
    P("inside_misc", "waste_bags", 11.505, 2.925, 26, h=0.0005, seed=1, kind="waste_bags"); P("drink_bottles", "mug", 13.128, 4.622, 37, h=0.0005, seed=4, kind="travel_mug", color=2); P("toiletries", "hair_tie", 13.092, 4.236, 0, seed=5, kind="hair_tie", n=1, color=2)
    # sand and grit where shoes stand, FAMILY part 12 number 15: two uneven patches, nothing in the middle of the way
    P("out_bits", "grit_1", 14.700, 3.230, 4, seed=1, kind="grit", w=0.62, d=0.20, n=16, big=0.0060); P("out_bits", "grit_2", 15.340, 2.895, -12, seed=2, kind="grit", w=0.28, d=0.18, n=9, big=0.0050); P("out_bits", "grit_3", 11.930, 2.880, 71, seed=3, kind="grit", w=0.16, d=0.10, n=8, big=0.0070)
