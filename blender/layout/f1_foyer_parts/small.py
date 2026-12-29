"""The foyer on a Saturday afternoon, everybody has just left for a quarter of an hour (lane D, dress_living; story: cook/FAMILY.md f1_foyer).
World metres. Rest tested with cook/lanes/D/tools_dress (stand.py, sim.mjs). Free on purpose: the swing of the front door (x 4.9 to 6.35, y 0.08 to 1.1: nothing higher
than 14 mm), the way to the stairs (x 7.05 to 7.85) and to the living room."""

import json, os

E = 0.0005                                                          # things that do not float by themselves

def settled(ctx, file):
    """ctx.place, but a thing that has not been moved since the physics settled it (cook/lanes/D/tools_dress/keep.mjs, small_rest.json) starts in exactly that pose: nothing drops or turns when the room appears."""
    f = os.path.join(os.path.dirname(os.path.abspath(file)), "small_rest.json"); rest = json.load(open(f)) if os.path.exists(f) and not getattr(ctx, "no_rest", False) else {}
    def P(asset, at, rot, id, on=None, **k):
        r = rest.get(id); r3 = rot if isinstance(rot, (tuple, list)) else (0, 0, rot)
        if r and r["on"] == on and all(abs(a - b) < 2e-5 for a, b in zip([*at, *r3], [*r["was"][0], *r["was"][1]])): at, rot = tuple(r["at"]), tuple(r["rot"])
        return ctx.place(asset, tuple(at), rot, id=id, on=on, **{a: b for a, b in k.items() if b is not None})
    return P

def place(ctx):
    P = settled(ctx, __file__)
    # ---- console: where pockets are emptied. Frame of the table: +x = away from the door, -y = into the room, its top at 0.78. Lamp left, dish in the middle, vase right
    C, T = "console_foyer", 0.78; on = lambda a, x, y, yaw, id, z=0.0, **p: P(a, (x, y, T + z), yaw, id=id, on=C, params=p or None)
    on("small/receipt", -0.118, -0.048, 71, "fs_receipt", E, n=1, state="flat")                                        # hardware store, this morning
    on("small/wallet", -0.112, -0.093, -16, "fs_wallet_old", 0.0015, n=0)                                               # Mark's old one, on the receipt
    on("small/mail", -0.196, 0.008, 83, "fs_letter_ellie", E, kind="envelope", n=0)                                     # thank you note, still without a stamp
    on("small/inside_misc", -0.248, 0.112, 12, "fs_stamps", E, kind="stamps")                                           # pushed half under the shade, beside the foot of the lamp
    on("small/pen", -0.148, 0.108, 24, "fs_pen", E, kind="click", n=0)
    on("small/coins", 0.181, -0.040, 0, "fs_quarter", E, kind="quarter"); on("small/coins", 0.201, -0.026, 50, "fs_dime", E, kind="dime"); on("small/coins", 0.168, -0.064, 140, "fs_penny", E, kind="penny")
    on("small/family_things", 0.215, -0.052, 0, "fs_button", kind="button"); on("small/fasteners", 0.152, 0.036, 118, "fs_screw", kind="screws", n=1, r=0.004)
    on("small/family_things", 0.139, 0.069, 33, "fs_dog_tag", kind="dog_tag")
    on("small/garden_things", 0.478, -0.126, 177, "fs_trowel", kind="trowel")                                           # Jess came in for the phone at two and never went back out with it
    # ---- bench and hooks (hooks at y 3.86, 4.03, 4.21, 4.38, 4.55; the straw hat and the tote of Jess hang there already)
    P("small/clothes", (4.931, 3.921, 0.472), 163, id="fs_cap_nora", params={"kind": "cap", "color": 0})
    P("small/umbrella", (4.7465, 3.968, 0.472), 178, id="fs_umbrella_small", params={"kind": "folded", "color": 1})
    P("small/family_jacket", (4.7035, 4.55, 1.7425), 90, id="fs_jacket")
    # ---- floor. Shoes come off at the bench, one of Mark's fell over; the slippers of Jess stay under it
    P("small/shoes", (5.262, 4.306, 0), 251, id="fs_sneakers_mark", params={"kind": "sneakers", "color": 1}, seed=1)
    P("small/shoes", (4.892, 4.402, 0), 84, id="fs_slippers", params={"kind": "slippers", "color": 0})
    P("small/shoes", (6.782, 0.742, 0), 203, id="fs_boots_theo", params={"kind": "boots"}, scale=0.76)
    P("small/doormat", (5.800, 0.560, 0), 0.0, id="fs_doormat", params={"w": 0.75, "d": 0.45}, scale=(1, 1, 0.62))    # 11 mm: the door leaf passes 18 mm over the floor
    P("small/parcel", (6.822, 1.272, 0), 97, id="fs_parcel_filters", params={"size": "m", "label": "b", "mark": "arrows"}, seed=2)      # furnace filters
    P("small/parcel", (6.806, 1.236, 0.2200), 71, id="fs_mailer", params={"size": "mailer", "label": "a", "open": True}, seed=1)
    P("small/family_things", (5.624, 1.262, 0), 40, id="fs_maple_0", params={"kind": "maple"}); P("small/family_things", (6.171, 0.904, 0), 205, id="fs_maple_1", params={"kind": "maple"}, seed=1)
    # Theo's bridge went from the living room to the stairs this morning: two bricks are still on the way
    P("small/toys", (7.196, 4.602, 0), 25, id="fs_brick_way_0", params={"kind": "bricks", "n": 1, "spread": 0.0}, seed=3); P("small/toys", (6.702, 4.471, 0), 160, id="fs_brick_way_1", params={"kind": "bricks", "n": 1, "spread": 0.0}, seed=6)
    # ---- stairs: everything that has to go up lies in ONE heap on the two lowest steps, at the wall. Higher up only the wagon that Theo forgot. Tread n: top at n * 0.178947, middle at y 4.281 - (n - 1) * 0.266667
    S = lambda a, step, x, dy, yaw, id, z=0.0, seed=None, **p: P(a, (x, round(4.281 - (step - 1) * 0.266667 + dy, 5), step * 0.178947 + z), yaw, id=id, params=p or None, seed=seed)
    for i, (dx, dy, r, c) in enumerate(((0, 0, 182, "blue"), (0.009, -0.003, 177.5, "sand"), (-0.012, 0.004, 186, "blue"))): S("small/family_soft", 2, 7.942 + dx, dy - 0.004, r, f"fs_towel_{i}", 0.0355 * i, seed=i, kind="towel", fabric=c)      # the thick fold looks down the stairs
    S("small/family_things", 2, 7.868, 0.020, 118, "fs_glove", 0.1060, kind="glove"); S("study/book", 2, 7.969, -0.010, 103, "fs_book_theo", 0.1270, n=27, pose="flat")                   # his book on the towels
    S("small/family_soft", 1, 7.812, -0.052, 98, "fs_sock_stairs", seed=4, kind="sock")                                 # slipped off the heap
    S("small/light_bulbs", 1, 8.046, -0.040, 8, "fs_bulb_sleeve", kind="sleeve")
    S("small/family_things", 5, 7.996, -0.012, 24, "fs_wagon", kind="wagon")
