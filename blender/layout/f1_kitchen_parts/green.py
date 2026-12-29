"""Topic green (lane C): three herb pots on the stool of the sink window. World metres.
The stool is 0.123 deep (x 0.022 to 0.145), its top is at z 1.145. Cranks of the outer units are at y 7.33 and 8.67 or nearer to the middle of the units, so the pots stand beside the faucet in front of the fixed unit.
Three equal clay pots of 12 cm in one line right of the faucet, 0.155 apart; the leaves lean on the glass (x 0.022). A 14 cm pot does not fit on this stool."""
STOOL = 1.1455         # top of the window stool plus half a millimetre

def place(ctx):
    for kind, x, y, rot, seed in (("basil", 0.0850, 7.765, 20, 1), ("mint", 0.0850, 8.235, 100, 2), ("basil", 0.0850, 8.765, -35, 3)):
        ctx.place("green/house_plant", at=(x, y, STOOL), rot=rot, id=f"herb_{seed}", params={"kind": kind, "glass": [180 - rot, round(x - 0.0225, 4)]}, seed=seed)
