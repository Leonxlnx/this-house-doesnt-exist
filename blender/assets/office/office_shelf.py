"""Open shelf: oak boards in black steel ladders. kind: tall (90 x 32 x 188 cm, six boards), low (90 x 32 x 80 cm, three boards). Origin: floor, middle, front -Y; its back stands 5 mm from a wall at y = 0.165.
LEVELS[kind] = upper faces of the boards from below; between the ladders 85 cm are free (x from -0.425 to 0.425), y from -0.155 to 0.155."""
import hl
from office_common import Kit
META = {"id": "office_shelf", "size": [0.90, 0.32, 1.88], "room": "f2_office"}
LEVELS = {"tall": (0.095, 0.460, 0.825, 1.190, 1.535, 1.880), "low": (0.095, 0.445, 0.800)}
W, D, T, Q = 0.900, 0.320, 0.022, 0.0125                    # boards 22 mm, square tube 25 mm (Q = half)

def build(ctx, seed=0, kind="tall"):
    root = ctx.root("office_shelf"); k = Kit(ctx, seed); L = LEVELS[kind]; H = L[-1]; x, y = W / 2 - Q, D / 2 - Q; m = "metal_black"
    for sx in (-1, 1):
        for sy in (-1, 1): k.box((sx * x - Q, sy * y - Q, 0.004), (sx * x + Q, sy * y + Q, H - T - 0.0002), m, 0.002, grain="z"); k.cyl(0.0110, 0.0050, (sx * x, sy * y, 0), "p_soft", n=12)
        for z in L[:-1]: k.box((sx * x - Q + 0.001, -y + Q, z - T - 0.0202), (sx * x + Q - 0.001, y - Q, z - T - 0.0002), m, 0.0015)
    for i, z in enumerate(L):                                 # the uppermost board covers the ladders, the others hang between them
        e = W / 2 + 0.0 if i == len(L) - 1 else W / 2 - 2 * Q - 0.0006; k.box((-e, -D / 2 + 0.002, z - T), (e, D / 2 - 0.002, z), "oak_furniture", 0.0018, 2, "x")
    for i, z in enumerate(L[:-1]): k.box((-W / 2 + 2 * Q, -0.010, z - T - 0.0140), (W / 2 - 2 * Q, 0.010, z - T - 0.0002), m, 0.001)
    if kind == "tall": a, b = L[1], L[3]; k.bar((-x, y + Q - 0.0004, a), (x, y + Q - 0.0004, b), 0.018, 0.0026, m, (0, 1, 0), 0.0008); k.bar((-x, y + Q + 0.0022, b), (x, y + Q + 0.0022, a), 0.018, 0.0026, m, (0, 1, 0), 0.0008)
    k.done("shelf", root)
    for i, z in enumerate(L): ctx.col(root, (W if i == len(L) - 1 else W - 0.05, D, T), (0, 0, z - T / 2))
    for sx in (-1, 1): ctx.col(root, (0.025, D, H - T), (sx * x, 0, (H - T) / 2))
    return ctx.hs(root, {"name": "shelf"})
