"""Remote control of the projector: 128 x 42 x 17 mm, white, rubber keys that light up in the real one, grey ring. Prop. Behaviour projector_remote; keys = press joints with hs.part power, menu, up, down, left, right, ok, play, vol_up, vol_down, mute, c1, c2."""
import math
import hl
from loft_common import *
META = {"id": "projector_remote", "size": [0.042, 0.128, 0.018], "room": "f3_loft"}

def build(ctx, seed=0):
    root = ctx.root("projector_remote"); m = ctx.mat; shell, key, grey, ink, red = m("loft_white_plastic"), m("loft_wire_white"), m("loft_grey_plastic"), m("loft_plastic_black"), m("loft_red"); W, L, H = 0.042, 0.128, 0.0150
    def form(P): q = P.copy(); u = P[:, 1] / (L / 2); q[:, 0] *= 1 - 0.10 * abs(u) ** 3; q[:, 2] -= (P[:, 2] > 0) * 0.0014 * abs(P[:, 0] / (W / 2)) ** 2.4; q[:, 2] += (P[:, 2] < 0) * 0.0026 * abs(P[:, 0] / (W / 2)) ** 2; return q
    P = [softbox("shell", (W, L, H), 0.0055, 0.018, 2, form, shell, None, (0, 0, 0.0008 + H / 2))]; top = 0.0008 + H; P.append(hl.box("ir", (0.018, 0.0012, 0.0060), (0, L / 2 - 0.0003, 0.0080), m("loft_plastic_black"), None, 0.0005))
    P.append(hl.lathe("ring", [(0.0068, 0), (0.0152, 0), (0.0152, 0.0006), (0.0146, 0.0011), (0.0074, 0.0011), (0.0068, 0.0006), (0.0068, 0)], (0, 0.014, top - 0.0003), grey, None, 24)); join_at(P, "remote_shell", root)
    def button(part, name, x, y, shape, label=None, mat=None, ls=0.0036, hidden=False):
        b = hl.extrude(f"key_{part}", shape, 0.0019, (0, 0, 0), mat or key, None, 0.0005, 1) if not hidden else hl.cyl(f"key_{part}", 0.0010, 0.0004, (0, 0, 0.0008), shell, None, 0.0001, 10); parts = [b]
        if label and not hidden: parts.append(hl.text("t", label, ls, 0.0001, (0, 0, 0.00198), ink if mat is None else shell, None, (0, 0, 0)))
        o = join_at(parts, f"key_{part}", root, (x, y, top - 0.0006)); ctx.hs(o, {"joint": "press", "axis": "-z", "depth": 0.0008, "name": name, "feel": "button", "part": part}); xs = [p[0] for p in shape]; ys = [p[1] for p in shape]; ctx.col(o, (max(xs) - min(xs), max(ys) - min(ys), 0.0026), (0, 0, 0.0009))
    dot, pill = hl.circle(0.0046, 14), hl.rounded_rect(0.0110, 0.0060, 0.0028, 3); button("power", "power", 0.0105, 0.0500, dot, None, red); button("mute", "mute", -0.0105, 0.0500, dot, "x"); button("menu", "menu", 0, 0.0355, pill, "menu", ls=0.0030)
    for part, a in (("up", 90), ("down", 270), ("left", 180), ("right", 0)): button(part, part, 0.0110 * math.cos(math.radians(a)), 0.014 + 0.0110 * math.sin(math.radians(a)), hl.circle(0.0034, 12), hidden=True)
    button("ok", "ok", 0, 0.014, hl.circle(0.0058, 16), "ok", ls=0.0032); button("play", "pause", 0, -0.0095, dot, "ll", ls=0.0032)
    for part, name, x, y, lab in (("vol_down", "volume down", -0.0110, -0.0165, "–"), ("vol_up", "volume up", 0.0110, -0.0165, "+")): button(part, name, x, y, dot, lab, ls=0.0056)
    button("c1", "film 1", -0.0080, -0.0330, pill, "1", ls=0.0040); button("c2", "film 2", 0.0080, -0.0330, pill, "2", ls=0.0040)
    ctx.hs(root, {"prop": True, "mass": 0.095, "mat": "plastic", "collider": "compound", "behavior": "projector_remote", "name": "projector remote", "grip": {"rot": [62, 0, 0], "dist": 0.42, "right": 0.10, "up": -0.16, "upright": True}}); ctx.col(root, (W, L, H), (0, 0, 0.0008 + H / 2)); return root
