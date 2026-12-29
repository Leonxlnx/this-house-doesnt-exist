"""Small things of the kitchen on an ordinary Saturday: mail and keys at the end of the counter, camp form, phone on the cable, dog bowls, market bag.
What lies where, and why, is in small.json beside this file. That list is written by cook/lanes/D/dress_kitchen/settle.mjs: it lets cook/lanes/D/dress_kitchen/plan.mjs
come to rest with the physics of the app, so change the plan and not the list. "moves" turns or opens a few things that other parts have placed: nobody pushes a chair in by the ruler."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))

def shifted(M, at, turn):
    """The same place, dx and dy metres further and turned about its own upright axis."""
    M = M.copy(); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for j in range(3): a, b = M[0][j], M[1][j]; M[0][j] = c * a - s * b; M[1][j] = s * a + c * b
    M[0][3] += at[0]; M[1][3] += at[1]; return M

def move(ctx, m):
    """Works in the assembler (ctx.items) and in the preview scenes, which put objects down at once."""
    id = m["id"]; items = getattr(ctx, "items", None); ids = getattr(ctx, "ids", None)
    if isinstance(items, list):
        it = next((i for i in items if i.get("id") == id), None)
        if it is None: print("f1_kitchen/small: nothing to move,", id); return
        if "open" in m: old = it.get("open"); it["open"] = {**old, **m["open"]} if isinstance(old, dict) else dict(m["open"])
        if "at" in m:
            it["M"] = shifted(it["M"], m["at"], m.get("turn", 0))
            if ids is not None: ids[id] = it["M"]
        return
    if "at" not in m: return
    try: import bpy
    except ImportError: return
    o = next((o for o in bpy.data.objects if id in (o.get("iid"), o.get("inst"))), None)
    if o is None: return
    bpy.context.view_layer.update(); M = shifted(o.matrix_world, m["at"], m.get("turn", 0)); o.matrix_world = M
    if isinstance(ids, dict): ids[id] = M

def place(ctx):
    with open(os.path.join(HERE, "small.json"), encoding="utf-8") as f: plan = json.load(f)
    for m in plan["moves"]: move(ctx, m)                    # first, because a bag stands on one of these chairs
    for g in plan["groups"]:
        for t in g["items"]:
            r = t["rot"]; ctx.place(t["asset"], at=tuple(t["at"]), rot=tuple(r) if isinstance(r, list) else r, id=t["id"], on=t.get("on"), params=dict(t.get("params", {})), seed=t.get("seed"))
