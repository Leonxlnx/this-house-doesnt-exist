"""What stands in the pantry, the larder, the wall cabinets and on the oak shelves, until other topics bring their own: a kind stays away as soon as the
layout part of its topic exists (packaged: food, tableware: crockery and glasses, cookware: jars and spices).
The places come from cabinetry_stock.json, written and checked for collisions by cook/tools_b/cabinetry_stock.mjs. Frames are those of the cabinets (front = -Y)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
OWNER = {"packaged": ("can", "cereal", "granola", "cracker", "spaghetti", "tea", "broth", "flour", "sugar", "sauce", "nut", "oil", "vinegar", "basket"),
         "tableware": ("plates", "sides", "bowls", "mug", "tumbler", "wine", "pitcher"), "cookware": ("jar", "jar_s", "canister", "spice")}

def place(ctx):
    gone = {k for topic, kinds in OWNER.items() if os.path.exists(os.path.join(HERE, topic + ".py")) for k in kinds}
    with open(os.path.join(HERE, "cabinetry_stock.json"), encoding="utf-8") as f: things = json.load(f)
    for t in things:
        if t["kind"] in gone: continue
        p = {"kind": t["kind"]}
        if t["n"]: p["n"] = t["n"]
        if t.get("opened"): p["opened"] = True
        ctx.place("kitchen/cabinetry_stock", on=t["on"], at=tuple(t["at"]), rot=t["rot"], id=t["id"], params=p)
    # cookbooks between the mugs and the big jars: spines to the front, not quite in line
    try:
        import hl; size = hl.load_asset("living/book").size
    except Exception as e: print("no cookbooks:", repr(e)); return
    x = 0.030
    for n, back in ((9, 0.000), (3, 0.006), (12, 0.002), (21, 0.000), (6, 0.009)):
        w, h, t = size(n)
        if w > 0.222 or h > 0.300 or x + t > 0.440: continue
        ctx.place("living/book", on="shelf_w1", at=(round(x + t / 2, 4), -0.238 + back, 0.0005), id=f"cookbook_{n}", params={"n": n}); x += t + 0.0012
