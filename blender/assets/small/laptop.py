"""14 inch laptop, the user sits at -Y. n = 0 silver, 1 dark. The lid is a hinge (0 shut to 130 degrees), it wakes when it opens (gadget_screen). place(open=0.8) shows it open."""
import json, math
import numpy as np
import hl
from desk_common import join, lay, move, np_mesh, paint, prop, rest
from desk_device import edge, patch, pyramid, screen, shell
META = {"id": "laptop", "size": [0.304, 0.215, 0.0158], "room": "f2_office"}
W, D, B, L = 0.304, 0.215, 0.0098, 0.0044            # width, depth, height of base and lid
# key caps [x, y, w, h] in mm on 276.2 x 104.5, y down: same table as KB in _gen_desk_art.mjs, which draws the labels
KEYS = json.load(open(f"{hl.ROOT}/blender/assets/small/desk_keys.json"))

def build(ctx, seed=0, n=0):
    root = ctx.root("laptop"); alu = ["dsk_alu", "dsk_alu_dark"][n % 2]; z = 0.0014; T = z + B
    base = shell(ctx, "base", W, D, 0.0105, [(0.0060, z), (0.0022, z + 0.0009), (0.0004, z + 0.0032), (0, z + 0.0056), (0, T - 0.0006), (0.0002, T - 0.0001), (0.0006, T)], mat=alu, seg=5)
    pad = hl.extrude("pad", hl.rounded_rect(0.1250, 0.0780, 0.0040, 4), 0.00012, (0, -D / 2 + 0.0440, T), None, None, 0, 1); pad.data.materials.append(ctx.mat(alu)); hl.uv_box(pad); metal = join([base, pad], "metal"); metal.parent = root
    kw, kh = KEYS["size"][0] / 1000, KEYS["size"][1] / 1000; ky = D / 2 - 0.0165 - kh / 2; V, F = [], []
    for x, y, w, h in KEYS["keys"]: v, f = pyramid(x / 1000 - kw / 2, ky + kh / 2 - y / 1000, w / 1000, h / 1000, T, T + 0.00095, 0.00035); F += [[i + len(V) for i in q] for q in f]; V += v
    keys = np_mesh("keys", V, F, np.zeros((len(F) * 4, 2)), ctx.mat("dsk_atlas"), None, 30); paint(ctx, keys, "p_black"); lay(ctx, keys, "keyboard", "z", (-kw / 2, ky - kh / 2, kw / 2, ky + kh / 2), dot=0.9)
    P = [keys, patch(ctx, "well", kw + 0.0022, kh + 0.0022, 0.0028, (0, ky, T), "p_black", 0.00006), patch(ctx, "gap", 0.1256, 0.0786, 0.0043, (0, -D / 2 + 0.0440, T), "p_darkgrey", 0.00005)]
    P += [patch(ctx, "foot", 0.018, 0.007, 0.0030, (sx * 0.118, sy * 0.086, z + 0.0004), "rubber_black", z + 0.0004, 3, "-z", 0.0004) for sx in (-1, 1) for sy in (-1, 1)]
    P += [patch(ctx, "port", w, 0.0030, 0.0014, (s * (W / 2 + 0.00001), y, T - 0.0042), "p_black", 0.00006, 3, "x" if s > 0 else "-x") for s, y, w in ((-1, 0.076, 0.0088), (-1, 0.060, 0.0088), (1, 0.072, 0.0150), (1, 0.052, 0.0034))]
    P.append(patch(ctx, "notch", 0.052, 0.0016, 0.0007, (0, -D / 2 + 0.0004, T), "p_darkgrey", 0.00005)); P.append(hl.cyl("barrel", 0.0034, W - 0.034, (-(W - 0.034) / 2, D / 2 - 0.0052, T - 0.0012), None, None, 0.0004, 14, axis="x")); paint(ctx, P[-1], "p_soft"); join(P, "keyboard", root)
    ctx.col(root, (W, D, B), (0, 0, z + B / 2)); ctx.col(root, (0.24, 0.17, z + 0.001), (0, 0, (z + 0.001) / 2))
    lid = hl.empty("lid", (0, D / 2 - 0.0052, T + 0.0012), root); y0 = -D / 2 + 0.0052; out = shell(ctx, "cover", W, D - 0.0010, 0.0105, [(0.0010, 0), (0.0002, 0.0004), (0, 0.0010), (0, L - 0.0022), (0.0006, L - 0.0008), (0.0022, L)], mat=alu, seg=5); move(out, (0, y0 - 0.0002, 0)); out.parent = lid; out.name = "cover"
    Q = [patch(ctx, "bezel", W - 0.0040, D - 0.0052, 0.0088, (0, y0, 0), "p_blackgloss", 0.0002, 5, "-z", 0), patch(ctx, "eye", 0.0032, 0.0032, 0.0015, (0, -D + 0.0095, -0.0002), "p_soft", 0.00003, 3, "-z"), patch(ctx, "mark", 0.0170, 0.0170, 0.0080, (0, y0, L), "m_chrome", 0.00005, 6)]
    Q += [patch(ctx, "bump", 0.030, 0.0012, 0.0005, (s * 0.10, -D + 0.0072, -0.0002), "rubber_black", 0.0004, 2, "-z") for s in (-1, 1)]; join(Q, "bezel", lid); screen(ctx, lid, 0.2900, 0.1815, 0.0040, (0, -0.0052 - 0.0140 - 0.1815 / 2, -0.0002), (180, 0, 0), 0.0002)
    ctx.hs(lid, {"joint": "hinge", "axis": "-x", "min": 0, "max": 130, "name": "laptop", "feel": "lid", "part": "lid"}); ctx.col(lid, (W, D - 0.0020, L), (0, y0, L / 2)); return prop(ctx, root, 1.38, "metal_thin", "laptop", behavior="gadget_screen", kind="laptop", look=n % 2)
