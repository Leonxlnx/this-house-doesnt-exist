"""Kitchen part "cabinetry": wall cabinets, tall run, island, shelves, mouldings, stools, pendants. World metres, numbers from cook/lanes/B_AGENTS.md."""

def place(ctx):
    K = "kitchen/"
    # north wall cabinets, bottom at z 1.42
    U = lambda x0, x1, kind, id, **p: ctx.place(K + "upper_cabinet", at=((x0 + x1) / 2, 11.70, 1.42), rot=0, id=id, params={"w": round(x1 - x0, 4), "kind": kind, **p})
    U(0.10, 0.46, "open", "upper_n0")
    U(0.46, 1.355, "doors2", "upper_n1", label="mugs", deg={"left": 98})
    U(1.355, 2.25, "doors2", "upper_n2", label="spices", right_end=True, deg={"right": 95})
    U(3.55, 4.581, "glass", "upper_n3", label="glasses", left_end=True, right_end=True, deg={"left": 95})
    ctx.place(K + "crown", at=(1.1845, 11.70, 2.52), id="crown_n1", params={"w": 2.169, "d": 0.34, "left": False, "right": True})
    ctx.place(K + "crown", at=(4.0655, 11.70, 2.52), id="crown_n2", params={"w": 1.069, "d": 0.34})
    # west run
    ctx.place(K + "trash_pullout", at=(0.41, 8.675, 0), rot=90, id="trash", params={"w": 0.45})
    ctx.place(K + "end_panel", at=(0.72, 11.08, 0), id="cab_corner", params={"kind": "corner", "west": 0.0535})
    ctx.place(K + "floating_shelf", at=(0.10, 10.40, 1.46), rot=90, id="shelf_w1", seed=1)
    ctx.place(K + "floating_shelf", at=(0.10, 10.40, 1.84), rot=90, id="shelf_w2", seed=2)
    # tall run on the south wall: rot 180, so the local left side is the east side
    S = lambda asset, x0, x1, id, **p: ctx.place(K + asset, at=((x0 + x1) / 2, 5.19, 0), rot=180, id=id, params={"w": round(x1 - x0, 4), **p})
    S("pantry_pullout", 0.10, 0.90, "larder")
    S("tower_oven", 0.90, 1.70, "oven_tower")
    S("fridge_surround", 1.70, 2.65, "fridge_surround")
    S("pantry_tall", 2.65, 3.60, "pantry")
    S("nook_cabinet", 3.60, 4.40, "nook")
    ctx.place(K + "outlet_plate", at=(4.205, 4.8728, 1.155), rot=180, id="outlet_nook", params={"kind": "duplex"})      # on the oak back, for the coffee machine and the toaster
    ctx.place(K + "end_panel", at=(4.40, 5.19, 0), rot=90, id="tall_end", params={"kind": "tall"})
    ctx.place(K + "crown", at=(2.26, 4.86, 2.52), rot=180, id="crown_s", params={"w": 4.32, "d": 0.66, "left": True, "right": False})
    # island, stools, pendants
    ctx.place(K + "island", at=(2.60, 8.45, 0), rot=-90, id="island")
    ctx.place(K + "outlet_plate", at=(2.256, 7.0389, 0.700), rot=0, id="outlet_island", params={"kind": "duplex"})      # south end, on the recessed panel
    for i, y in enumerate((7.37, 8.09, 8.81, 9.53)): ctx.place(K + "counter_stool", at=(3.28, y, 0.0005), rot=-90, id=f"stool_{i + 1}", seed=0)          # four equal ones, straight, 0.72 apart (STYLE.md)
    for i, y in enumerate((7.50, 8.45, 9.40)):
        ctx.place(K + "island_pendant", at=(2.60, y, 3.05), rot=(0, 37, -21)[i], id=f"pendant_{i + 1}", seed=i)
