"""Laundry: a quartz clock beside the door, for the machine that never says when it is done, and the lemons: one larger print, straight, middle 1.50, between ironing board and broom (STYLE.md, art). World metres; origin of a picture = wall plane, middle. Free places taken from the list of what hangs there already and from traces.py."""
A = "decor/frame_art"

def place(ctx):
    ctx.place("decor/clock", at=(12.12, 2.54, 1.93), rot=0, id="clock_laundry", params={"kind": "round"}, seed=1)
    ctx.place(A, at=(14.78, 2.54, 1.50), rot=0, id="art_laundry", params={"art": "lemon", "w": 0.34, "mat": 0.055, "kind": "box", "tilt": 0}, seed=14)
