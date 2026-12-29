"""Double vanity 1.83 wide: two sink bays with doors, a stack of four drawers between them, stone top with two cut-outs and a low backsplash.
Origin: finished wall on the floor, middle, front -Y. Counter 0.892 high, 0.562 deep, 1.855 wide. Basins at x -0.576 and +0.576 (SINKS), y -0.322; faucets at y -0.098.
color: any cabinet material; wood=True builds the fronts as framed solid wood, every board its own piece of the veneer (bath_fixtures_oak, bath_fixtures_walnut). Basins and faucets are placed by the layout (sink_undermount, faucet_bath)."""
import os, sys, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
META = {"id": "vanity_double", "size": [1.855, 0.562, 0.992], "room": "f2_primary_bath"}
W, END = 1.830, 0.019; BAYS = (0.640, 0.512, 0.640); SINKS = (-0.576, 0.576)

def build(ctx, seed=0, color="bath_fixtures_oak", stone="surfaces_quartz", pull="k_brass", wood=True, kind="rect", id=None):
    root = ctx.root("vanity_double"); z0, H, yf = 0.105, bc.CAB_H, bc.YF; x = -sum(BAYS) / 2; C = [x + BAYS[0] / 2, 0.0, -x - BAYS[2] / 2]
    with bc.style(pull, wood) as cc:
        G = cc.G; TF = 0.150                                             # height of the top row of fronts
        for c, w, n in ((C[0], BAYS[0], "left"), (C[2], BAYS[2], "right")):
            bc.bay(ctx, root, c, w, z0, H); f = cc.front(ctx, "false_" + n, w - G, TF - G, color, (c, yf, H - TF / 2 - 0.0005), root, key=("van", n, seed)); ctx.col(root, (w, 0.02, TF), (c, yf - 0.01, H - TF / 2))
            cc.doors2(ctx, root, "door_" + n, w, z0, H - TF, yf, color, "top", f"{n} sink", x=c)
        bc.bay(ctx, root, 0, BAYS[1], z0, H, top=False); z = H
        for i, h in enumerate((TF, 0.196, 0.196, H - z0 - TF - 0.392)):
            cc.drawer(ctx, f"drawer{i}", BAYS[1] - G, h - G, color, (0, yf, z - h / 2 - 0.0005), root, depth=0.455, travel=0.41, label=f"vanity drawer {i + 1}", box_h=0.085 if i == 0 else 0.135); z -= h
    for s in (-1, 1):          # finished ends reach the floor and the wall
        bc.board(ctx, "end", (END, 0.5440, H - 0.0005), (s * (W / 2 - END / 2), -0.2730, H / 2), color, root, "z", ("van_end", s, seed), 1 if s < 0 else 3, 0.0012); ctx.col(root, (END, 0.544, H), (s * (W / 2 - END / 2), -0.273, H / 2))
    bc.board(ctx, "kick", (W - 2 * END, 0.016, z0 - 0.002), (0, yf + 0.062, (z0 - 0.002) / 2), color, root, "x", ("van_kick", seed), bev=0.0010); ctx.col(root, (W - 2 * END, 0.40, z0), (0, -0.25, z0 / 2)); bc.counter(ctx, root, W + 0.025, stone, SINKS, kind, seed=5 + seed); bc.hang(root, 7 + seed, 0.24)
    return root
