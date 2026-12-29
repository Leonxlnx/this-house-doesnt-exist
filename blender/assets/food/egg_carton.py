"""Pulp carton for twelve eggs, SET: the carton (lid with a hinge at the back) and its eggs as loose things. eggs = string of twelve, front row first, left to right: b brown, w white, c cream, . empty. Label to -Y."""
import produce_build as pb
from produce_common import child
META = {"id": "egg_carton", "size": [0.300, 0.106, 0.070], "room": "f1_kitchen"}
def build(ctx, seed=0, eggs="bw.bcb..bwb."):
    root = ctx.root("egg_carton"); child(ctx, root, "carton", pb.make("egg_carton", seed)); kind = {"b": "brown", "w": "white", "c": "cream"}
    for i, k in enumerate(eggs[:12]):
        if k in kind: x, y = pb.cup(i); child(ctx, root, f"egg_{i + 1}", pb.make("egg", seed * 12 + i, kind=kind[k], standing=True), (x, y, pb.SEAT))
    return root
