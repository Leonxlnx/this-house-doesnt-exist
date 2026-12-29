"""Desk calculator that works (gadget_desk): every key is a press joint with part "k:<label>". n = 0 grey with pale keys, 1 dark. Lies face up, the display towards +Y."""
import json, math
import hl
from desk_common import join, lay, np_mesh, paint, prop, reading
from desk_device import edge, patch, pyramid, screen, shell
import numpy as np
META = {"id": "calculator", "size": [0.080, 0.150, 0.0150], "room": "f2_office"}
KEYS = json.load(open(f"{hl.ROOT}/blender/assets/small/desk_calc.json", encoding="utf-8"))

def build(ctx, seed=0, n=0):
    root = ctx.root("calculator"); n %= 2; W, H, T = 0.080, 0.150, 0.0128; b = shell(ctx, "body", W, H, 0.0085, edge(0.0010, T, 0.0032, 0.0016), ["p_darkgrey", "p_soft"][n], None, 5); lay(ctx, b, f"calc_{n}", "z", (-W / 2, -H / 2, W / 2, H / 2), dot=0.9)
    P = [b, patch(ctx, "bed", 0.0720, 0.0800, 0.0030, (0, H / 2 - 0.0980, T), "p_black", 0.00006), patch(ctx, "bezel", 0.0690, 0.0250, 0.0030, (0, H / 2 - 0.0310, T), "p_blackgloss", 0.0005, 4, "z", 0.0002), patch(ctx, "sun", 0.0320, 0.0085, 0.0010, (0.0180, H / 2 - 0.0505, T), "p_blackgloss", 0.00012)]
    P += [patch(ctx, "bar", 0.0002, 0.0079, 0, (0.0100 + i * 0.0053, H / 2 - 0.0505, T + 0.00012), "m_steel_dark", 0.00003) for i in range(4)]; P += [patch(ctx, "foot", 0.0080, 0.0080, 0.0038, (sx * 0.030, sy * 0.064, 0.0011), "rubber_black", 0.0011, 4, "-z") for sx in (-1, 1) for sy in (-1, 1)]; join(P, "body", root)
    screen(ctx, root, 0.0610, 0.0180, 0.0008, (0, H / 2 - 0.0310, T + 0.0005), (0, 0, 0), 0.00012); ctx.col(root, (W, H, T), (0, 0, T / 2))
    for t, cx, cy, w, h, kind in KEYS:
        x, y = cx / 1000 - W / 2, H / 2 - cy / 1000; w, h = w / 1000, h / 1000; V, F = pyramid(0, 0, w, h, -0.0010, 0.0022, 0.0006); k = np_mesh("key", V, F, np.zeros((len(F) * 4, 2)), ctx.mat("dsk_atlas"), None, 30); lay(ctx, k, f"calc_{n}", "z", (-W / 2 - x, -H / 2 - y, W / 2 - x, H / 2 - y), dot=-0.5); k.parent = root; k.location = (x, y, T); k.name = "key_" + str(KEYS.index([t, cx, cy, w * 1000, h * 1000, kind]) if False else round(cx)) + f"_{round(cy)}"
        ctx.hs(k, {"joint": "press", "axis": "-z", "depth": 0.0012, "name": t, "feel": "button", "part": "k:" + t}); ctx.col(k, (w, h, 0.0030), (0, 0, 0.0007))
    return prop(ctx, root, 0.118, "plastic", "calculator", behavior="gadget_desk", kind="calculator", look=n, **reading(0.32, 58))
