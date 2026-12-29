"""TV remote, 152 x 38 x 14 mm: soft-touch shell, rubber keys, ring pad. Prop. Behaviour `remote` on the root; every key is a press joint with
hs.part = power | mute | home | up | down | left | right | ok | vol_up | vol_down | ch_up | ch_down | play | c1..c4. Lies flat, keys up, the top points to +Y."""
import math
import hl
from living_common import join_at, softbox, thin
import lean
META = {"id": "remote", "size": [0.038, 0.152, 0.015], "room": "f1_living"}

@lean.on
def build(ctx, seed=0):
    root = ctx.root("remote"); m = ctx.mat; shell, key, pr = m("liv_plastic_black"), m("liv_rubber"), m("liv_print_light"); W, L, H = 0.038, 0.152, 0.0125
    def form(P): q = P.copy(); u = P[:, 1] / (L / 2); q[:, 2] -= (P[:, 2] < 0) * 0.0012 * abs(P[:, 0] / (W / 2)) ** 2 * -1; q[:, 2] += 0.0004 * u; return q
    P = [thin(softbox("shell", (W, L, H), 0.0045, 0.010, 4, form, shell, None, (0, 0, 0.0008 + H / 2)), 0.4)]; top = 0.0008 + H
    P.append(hl.box("ir", (0.016, 0.0012, 0.0052), (0, L / 2 - 0.0002, 0.0068), m("liv_glass_smoke"), None, 0.0004)); P.append(thin(hl.text("brand", "orvane", 0.0044, 0.0001, (0, -L / 2 + 0.0085, top + 0.00005), pr, None, (0, 0, 0)), 0.45))
    P.append(hl.lathe("ring", [(0.0062, 0), (0.0148, 0), (0.0148, 0.0006), (0.0143, 0.0010), (0.0068, 0.0010), (0.0062, 0.0006), (0.0062, 0)], (0, 0.022, top - 0.0002), key, None, 48)); join_at(P, "remote_shell", root)
    def button(part, name, x, y, shape, label=None, mat=None, ls=0.0036, hidden=False):
        b = hl.extrude(f"key_{part}", shape, 0.0017, (0, 0, 0), mat or key, None, 0.0004, 1) if not hidden else hl.cyl(f"key_{part}", 0.0011, 0.0004, (0, 0, 0.0008), pr, None, 0.0001, 10); parts = [b]
        if label and not hidden: parts.append(thin(hl.text("t", label, ls, 0.0001, (0, 0, 0.00178), pr, None, (0, 0, 0)), 0.45))
        o = join_at(parts, f"key_{part}", root, (x, y, top - 0.0006)); ctx.hs(o, {"joint": "press", "axis": "-z", "depth": 0.0008, "name": name, "feel": "button", "part": part}); xs = [p[0] for p in shape]; ys = [p[1] for p in shape]; ctx.col(o, (max(xs) - min(xs), max(ys) - min(ys), 0.0024), (0, 0, 0.0008))
    dot = hl.circle(0.0042, 16); pill = hl.rounded_rect(0.0090, 0.0052, 0.0024, 5); wide = hl.rounded_rect(0.0064, 0.0046, 0.0020, 4)
    button("power", "power", -0.0110, 0.0625, dot, None, key); button("mute", "mute", 0.0110, 0.0625, dot, "x"); button("home", "home", 0, 0.0485, pill, "home", ls=0.0026)
    for i in range(4): button(f"c{i + 1}", f"channel {i + 1}", -0.0120 + i * 0.0080, -0.0360, wide, str(i + 1))
    for part, a in (("up", 90), ("down", 270), ("left", 180), ("right", 0)): button(part, part, 0.0105 * math.cos(math.radians(a)), 0.022 + 0.0105 * math.sin(math.radians(a)), hl.circle(0.0032, 12), hidden=True)
    button("ok", "ok", 0, 0.022, hl.circle(0.0054, 24), "ok", ls=0.0030)
    tall = hl.rounded_rect(0.0082, 0.0105, 0.0030, 5)
    for part, name, x, y, lab in (("vol_up", "volume up", -0.0110, -0.0040, "+"), ("vol_down", "volume down", -0.0110, -0.0155, "–"), ("ch_up", "next channel", 0.0110, -0.0040, "+"), ("ch_down", "previous channel", 0.0110, -0.0155, "–")): button(part, name, x, y, tall, lab, ls=0.0052)
    button("play", "pause", 0, -0.0100, dot, "ll", ls=0.0030)
    ctx.hs(root, {"prop": True, "mass": 0.115, "mat": "plastic", "collider": "compound", "behavior": "remote", "name": "remote", "grip": {"rot": [62, 0, 0], "dist": 0.42, "right": 0.10, "up": -0.16, "upright": True}}); ctx.col(root, (W, L, H), (0, 0, 0.0008 + H / 2))
    return root
