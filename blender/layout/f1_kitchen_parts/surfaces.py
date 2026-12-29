"""Topic surfaces: stone, tile, hood, sink and what stands on its deck, wall plates. World metres, see cook/lanes/B/surfaces.md."""
TILE = 0.0096          # the plates lie on the highest tiles, their back edge a hair behind the mean tile face

def place(ctx):
    w = dict(at=(0.10, 8.00, 0), rot=90); n = dict(at=(2.90, 11.70, 0), rot=0)
    ctx.place("kitchen/counter_west", id="counter_west", **w)
    ctx.place("kitchen/counter_north", id="counter_north", **n)
    ctx.place("kitchen/counter_nook", at=(4.00, 4.86, 0), rot=180, id="counter_nook")
    ctx.place("kitchen/island_top", at=(2.60, 8.45, 0), rot=-90, id="island_top")
    ctx.place("kitchen/backsplash", id="backsplash_west", params={"wall": "west"}, **w)
    ctx.place("kitchen/backsplash", id="backsplash_north", params={"wall": "north"}, **n)
    ctx.place("kitchen/hood_plaster", at=(2.90, 11.70, 1.72), rot=0, id="hood")
    # sink wall
    ctx.place("kitchen/sink_apron", id="kitchen_sink", **w)
    ctx.place("kitchen/faucet_pulldown", at=(0.175, 8.00, 0.92), rot=90, id="kitchen_faucet")
    ctx.place("kitchen/soap_dispenser", at=(0.175, 8.20, 0.92), rot=82, id="kitchen_soap")
    ctx.place("kitchen/air_switch", at=(0.175, 7.82, 0.92), rot=90, id="disposal_switch")
    ctx.place("kitchen/sink_basket", at=(0.500, 8.3958, 0.790), rot=0, id="sink_basket")
    ctx.place("kitchen/sink_sponge", at=(0.503, 8.3453, 0.7946), rot=2, id="sink_sponge")          # on edge in the caddy
    # plates on the tile: upright beside the window and on the north wall, lying below the window
    for i, (x, kind) in enumerate(((1.20, "gfci"), (2.12, "duplex"), (3.95, "gfci"))): ctx.place("kitchen/outlet_plate", at=(x, 11.70 - TILE, 1.13), rot=0, id=f"outlet_n{i + 1}", params={"kind": kind})
    for i, (y, kind) in enumerate(((9.42, "gfci"), (10.95, "duplex"))): ctx.place("kitchen/outlet_plate", at=(0.10 + TILE, y, 1.13), rot=90, id=f"outlet_w{i + 1}", params={"kind": kind})
    for i, y in enumerate((7.18, 8.80)): ctx.place("kitchen/outlet_plate", at=(0.10 + TILE, y, 0.983), rot=(0, 90, 90), id=f"outlet_s{i + 1}", params={"kind": "gfci" if i else "duplex"})
    ctx.place("kitchen/switch_plate", at=(0.10 + TILE, 6.60, 1.13), rot=90, id="switch_kitchen_w")
