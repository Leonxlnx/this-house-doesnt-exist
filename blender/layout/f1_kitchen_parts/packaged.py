"""Groceries (topic packaged, cook/lanes/B/packaged.md): what fills pantry, larder, the cabinet right of the range and the refrigerator, and the few packages that stand out on this Saturday.
Places in cabinets and fridge come from packaged.json in the frame of that cabinet (front = -Y). It is written by cook/tools_b/packaged_fit.py, which uses the real outlines and keeps 2.5 mm of air: change the lists there, not the file.
Stand-ins of cabinetry_stock.py and fridge_stock.py stay away as soon as this file exists."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = 0.92 + 0.0003          # stone and a third of a millimetre of air: nothing may look as if it hovers

# world metres: id, module, kind, x, y, z, turn, further parameters. FAMILY.md: pancakes at 8, loaf at 2, tea and coffee all day
OUT = [
    ("oil_counter", "pack_bottle", "olio", 2.168, 11.590, TOP, -24, {"level": 0.45}),                 # left of the range between salt and tools, where cookware.py had its stand-in
    ("flour_island", "pack_sack", "flour", 2.105, 8.645, TOP, -79, {"opened": True}),                 # the loaf at 2: baker stood on the sink side, top rolled down, never carried back
    ("maple_island", "pack_bottle", "maple", 2.925, 8.612, TOP, 118, {"level": 0.55}),                # breakfast at the stools
    ("coffee_shelf", "pack_bag", "coffee", 4.288, 5.002, 1.4897 + 0.0003, 171, {}),                    # oak shelf over the machine, beside mug and filters
    ("can_island", "pack_soda", "rill_lime", 2.668, 7.642, TOP, 64, {"opened": True, "level": 0.35}),  # opened and forgotten next to the note pad
]

def place(ctx):
    with open(os.path.join(HERE, "packaged.json"), encoding="utf-8") as f: things = json.load(f)
    for t in things: ctx.place(t["asset"], on=t["on"], at=tuple(t["at"]), rot=tuple(t["rot"]) if isinstance(t["rot"], list) else t["rot"], id=t["id"], params=dict(t["params"]), seed=t["seed"])
    for id, module, kind, x, y, z, rot, more in OUT: ctx.place("food/" + module, at=(x, y, z), rot=rot, id="pk_" + id, params={"kind": kind, **more}, seed=0)
    # a dusting of flour where the bag was tipped (assets of the topic appliances)
    ctx.place("kitchen/nook_bits", at=(2.092, 8.782, 0.92), rot=33, id="pk_flour_spill", params={"kind": "flour", "w": 0.11})
