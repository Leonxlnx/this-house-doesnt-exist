"""homes/gate: garden gate with its two posts. Origin: middle of the opening on the ground, opens to -Y (the yard). params: style cedar | white, width of the opening, height, hand 1 (hinges at -X) | -1, open (degrees at the start), cord (a bungee cord hangs on the handle: the latch does not always hold)."""
import homes_fence
META = {"id": "gate", "size": [1.3, 0.12, 1.9], "room": "ext_yard"}
def build(ctx, style="cedar", width=1.07, height=1.829, seed=0, hand=1, lod=0, open=0, cord=False):
    P, c0, L, c1, pin = homes_fence.gate(style, width, height, seed, hand, lod, cord); root = ctx.root("gate_" + style); P.obj(ctx, root, name="gate_posts"); leaf = L.obj(ctx, root, name="gate_leaf"); leaf.location = pin
    for lo, hi in c0: ctx.col(root, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)])
    for lo, hi in c1: ctx.col(leaf, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)])
    s = -1 if hand > 0 else 1; ctx.hs(leaf, {"joint": "hinge", "axis": "z", "min": min(0, 105 * s), "max": max(0, 105 * s), "name": "garden gate", "feel": "generic", **({"start": s * open} if open else {})}); return root
