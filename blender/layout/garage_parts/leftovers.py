"""Garage, part "leftovers" (cook/lanes/D/leftovers.md): the tennis ball that tells Jess where the SUV stands right. The labels, the wiring of the opener and the note at its button belong to the shell (blender/shell/leftover_life.py)."""

def place(ctx):
    # The SUV stands nose to the north at (20.950, 4.100), turned by 179.2 degrees. The driver sits west of its middle line. Its windshield at x 0.36, y -0.66 of the car is 1.323 m above the slab (cars_common.Body.top) and looks up and forward
    # (normal 0.096, -0.514, 0.852). The middle of the ball lies its radius, 33.3 mm, and 4 mm of air along that normal: world (20.596, 4.784), 0.9545. The ceiling is at 2.75, the lamp hangs 0.23 m further east, the open door ends at y 3.53.
    ctx.place("small/lo_ball", at=(20.596, 4.784, 2.750), rot=25, id="parking_ball", params={"up": 1.7955})
