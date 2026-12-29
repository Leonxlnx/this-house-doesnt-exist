"""Five lemons in the walnut bowl on the dining table, nothing else (STYLE.md). Poses from the physics of the app (build/t/dress_ground/lem_settle.mjs, a copy of cook/tools_b/produce_settle.mjs).
The mixed fruit of before: cook/snapshots/dress_ground."""
LEMONS = [((0.05112, 0.00129, 0.01316), (3.419, -3.73, 18.377)),
          ((-0.03299, 0.04049, 0.03055), (64.15, 3.183, 176.209)),
          ((0.00356, -0.05516, 0.02175), (38.047, -15.686, 57.032)),
          ((0.02856, 0.04337, 0.05194), (94.092, -39.336, 152.684)),
          ((-0.04562, -0.00892, 0.0629), (127.86, -8.54, -11.332))]

def place(ctx):
    for i, (at, rot) in enumerate(LEMONS): ctx.place("food/fruit", on="bowl_dining", at=at, rot=rot, id=f"lemon_dining_{i + 1}", params={"kind": "lemon"}, seed=21 + i)
