"""Small writing desk of the guest room: hand-me-down, frame painted misty blue by Jess, top in bare oak, two shallow drawers. One of the two wooden knobs has been replaced by a brass one, a sticker on the right drawer.
Origin: floor, middle; back edge at +Y. drawer_floor() = height of the inside of the drawers, TOP = height of the top, X = middle of the left and right drawer. drops = ((x, y, radius), ...): dried drops of teal nail polish on the top, 0.5 mm high."""
from decor_common import *
META = {"id": "writing_desk", "size": [1.10, 0.50, 0.745], "room": "f2_guest"}
W, D, H, T, L = 1.10, 0.50, 0.745, 0.022, 0.044; AP = 0.104; G = 0.0025; TOP = H
HX, HY = W / 2 - 0.020, D / 2 - 0.018; DW = (2 * (HX - L) - 0.032) / 2 - 2 * G; DH = AP - 0.016 - 2 * G; ZD = H - T - G - DH / 2; X = (0.016 + G + DW / 2)
def drawer_floor(): return ZD - DH / 2 + 0.028

def wooden_knob(k, r=0.0155, mat="decor_paint_mist"): return hl.lathe("knob", [(0, 0), (0.0090, 0), (0.0082, 0.0040), (0.0078, 0.0085), (r * 0.80, 0.0135), (r, 0.0180), (r * 0.98, 0.0225), (r * 0.72, 0.0268), (0, 0.0285)], mat=k.m(mat), n=26, axis="y")

def build(ctx, seed=0, sticker=True, drops=()):
    k = K(ctx, seed); root = ctx.root("writing_desk"); N = hl.load_asset("bedroom/nightstand"); paint, oak, end, pine = k.m("decor_paint_mist"), k.m("oak_furniture"), k.m("cabinetry_oak_end"), k.m("oak_cabinet"); zt = H - T; P = [board_top("top", hl.rounded_rect(W, D, 0.010, 4), T, 4, oak, end, None, (0, 0, H), edge=0.0045, seed=seed + 3, grain="x")]
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        x, y = sx * (HX - L / 2), sy * (HY - L / 2); q = lambda s, dx, dy, z: [(x + dx + a * s / 2, y + dy + b * s / 2, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; P.append(block("post", q(L, 0, 0, zt - AP - 0.018), q(L, 0, 0, zt), paint, None, bev=0.0020, seed=i)); f = L * 0.62; P.append(block("leg", q(f, sx * (L - f) / 2 * 0.4, sy * (L - f) / 2 * 0.4, 0.0040), q(L, 0, 0, zt - AP - 0.0175), paint, None, bev=0.0022, seed=i + 4)); P.append(hl.cyl("glide", 0.0095, 0.0045, (x + sx * (L - f) / 2 * 0.4, y + sy * (L - f) / 2 * 0.4, 0), k.m("liv_felt"), None, 0.0008, 14))
    for sx in (-1, 1): P.append(hl.box("side", (0.018, 2 * (HY - L) + 0.002, AP), (sx * (HX - 0.013), 0, zt - AP / 2), paint, None, 0.0012, 1, grain="y", seed=8 + sx))
    iw = 2 * (HX - L); P += [hl.box("back", (iw + 0.002, 0.018, AP), (0, HY - 0.013, zt - AP / 2), paint, None, 0.0012, 1, grain="x"), hl.box("rail", (iw + 0.002, 0.030, 0.016), (0, -HY + 0.019, zt - AP + 0.008), paint, None, 0.0012, 1, grain="x"), hl.box("divider", (0.032, 0.030, AP - 0.0158), (0, -HY + 0.019, zt - (AP - 0.016) / 2), paint, None, 0.0010, 1)]
    P += [hl.box("guide", (0.016, 2 * HY - 0.055, 0.016), (x, 0.012, zt - AP + 0.008), pine, None, 0.0008, 1, grain="y") for x in (-HX + 0.030, 0, HX - 0.030)]; P += [k.c(bake(hl.lathe("drop", [(0, 0.0005), (r * 0.62, 0.00045), (r * 0.92, 0.0002), (r, -0.0002)], (x, y, H), n=18)), "teal") for x, y, r in drops]; join_at([bake(p) for p in P], "desk_body", root)
    for s, n in ((-1, "left"), (1, "right")):
        o = N.drawer(ctx, root, f"desk_drawer_{n}", DW, DH, 2 * HY - 0.050, (s * X, -HY + 0.0062, ZD), paint, pine, seed + 20 + s, 0.29, end, t=0.018, knobs=(), sides=0.0110, label=f"{n} desk drawer")
        kn = N.knob(ctx, "knob", 0.0130, 5) if s < 0 else wooden_knob(k); kn.location = (0, 0.0002, 0); bits = [bake(kn)]
        if s > 0 and sticker: st = hl.cyl("sticker", 0.0135, 0.0003, (0.118, -0.0002, 0.008), None, None, 0, 20, rot=(0, 0, 0), axis="y"); bake(st); spin(st, (0, 14, 0), pivot=(0.118, 0, 0.008)); k.art(st, "st_smile", faces=lambda n, c: np.ones(len(n), bool)); bits.append(st)
        join_at(bits, "knob", o)
    ctx.col(root, (W, D, T), (0, 0, H - T / 2)); ctx.col(root, (iw, 0.018, AP), (0, HY - 0.013, zt - AP / 2)); ctx.col(root, (iw, 2 * HY - 0.02, 0.008), (0, 0, zt - AP + 0.004))
    for sx in (-1, 1):
        ctx.col(root, (0.018, 2 * HY - 0.02, AP), (sx * (HX - 0.013), 0, zt - AP / 2))
        for sy in (-1, 1): ctx.col(root, (L * 0.85, L * 0.85, zt), (sx * (HX - L / 2), sy * (HY - L / 2), zt / 2))
    ctx.fx("desk", {"socket": "desk"}, (0, 0, H), root); return root
