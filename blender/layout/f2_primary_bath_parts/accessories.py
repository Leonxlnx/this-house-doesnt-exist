"""Topic bath_accessories in the bath of the parents (status cook/lanes/B/bath_accessories.md). World metres. Runs before life.py and small.py (alphabet)."""
F = 3.40

def place(ctx):
    # no wall beside this toilet: a stand between it and the end of the tub (rim to y 5.66), the paper looks to the seat
    ctx.place("bath/acc_paper", at=(1.150, 5.800, F), rot=86, id="paper_primary", params={"kind": "stand", "left": 0.66, "free": 0.050}, seed=3)
