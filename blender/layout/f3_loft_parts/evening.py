"""The marquee of the arcade machine (lane D, evening): it had 11 W = 1100 lm, more than the lamp over the pool table. Two small tubes behind printed acrylic let out about 300 lm."""
import fit as fitting

PLAN = {"set": [{"id": "arcade", "params": {"watts": 3}, "why": "300 lm"}]}

def place(ctx):
    F = fitting.Fit(ctx, PLAN, "f3_loft, evening")
    for id in F.set: F.treat(id)                       # it stands already
    ctx.place = F.place
