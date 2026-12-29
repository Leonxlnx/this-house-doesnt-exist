"""Topic bath_accessories in the powder room (status cook/lanes/B/bath_accessories.md). World metres. Runs before life.py and small.py (alphabet)."""

def place(ctx):
    # paper within reach of the seat: south wall, clear of the floor register (from x 10.32) and the window casing (from x 10.11)
    ctx.place("bath/acc_paper", at=(10.02, 0.10, 0.660), rot=180, id="paper_powder", params={"kind": "arm", "left": 0.42, "free": 0.070}, seed=1)
