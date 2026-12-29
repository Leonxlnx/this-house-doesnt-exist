"""Desk stapler, stands, the mouth towards -X. n = 0 black, 1 red. The arm goes down when it is pressed. kind = stapler or staples (a small box of them)."""
import hl
from desk_common import join, lay, move, paint, prop, rest
META = {"id": "stapler", "size": [0.15, 0.037, 0.058], "room": "f2_office"}

def build(ctx, seed=0, n=0, kind="stapler"):
    root = ctx.root("stapler")
    if kind == "staples":
        o = hl.box("box", (0.120, 0.030, 0.028), (0, 0, 0.014), None, None, 0.0009, 2); move(o); lay(ctx, o, "staples", "z", rest="p_teal"); lay(ctx, o, "staples", "-y"); lay(ctx, o, "staples", "y"); o.parent = root; rest(o); ctx.col(root, (0.120, 0.030, 0.028), (0, 0, 0.014)); return prop(ctx, root, 0.16, "cardboard", "box of staples")
    sw = ["p_black", "p_red"][n % 2]; P = []
    base = hl.extrude("base", hl.rounded_rect(0.150, 0.036, 0.009, 4), 0.0062, (0, 0, 0.0014), None, None, 0.0012, 2); paint(ctx, base, sw); foot = hl.extrude("foot", hl.rounded_rect(0.142, 0.030, 0.007, 3), 0.0016, (0, 0, 0), None, None, 0.0003, 1); paint(ctx, foot, "rubber_black"); anvil = hl.box("anvil", (0.012, 0.016, 0.0010), (-0.062, 0, 0.0078), None, None, 0.0003, 1); paint(ctx, anvil, "m_steel"); P += [base, foot, anvil]
    post = hl.extrude("post", [(0.040, 0.006), (0.069, 0.006), (0.068, 0.034), (0.052, 0.036)], 0.022, (0, 0.011, 0), None, None, 0.0010, 1, plane="xz"); paint(ctx, post, "m_steel_dark"); pin = hl.cyl("pin", 0.0026, 0.029, (0.0585, 0.0145, 0.0305), None, None, 0.0005, 12, axis="y"); paint(ctx, pin, "m_chrome"); P += [post, pin]; o = join(P, "base", root)
    A = [hl.extrude("cover", hl.catmull([(-0.0745, 0.030), (-0.0750, 0.040), (-0.0700, 0.0475), (-0.040, 0.0530), (0.010, 0.0540), (0.050, 0.0490), (0.0690, 0.0400), (0.0700, 0.0320)], 3), 0.031, (0, 0.0155, 0), None, None, 0.0045, 3, plane="xz")]; paint(ctx, A[0], sw)
    ch = hl.extrude("channel", [(-0.0720, 0.0225), (0.050, 0.0290), (0.050, 0.0375), (-0.0720, 0.0335)], 0.0165, (0, 0.00825, 0), None, None, 0.0006, 1, plane="xz"); paint(ctx, ch, "m_steel"); nose = hl.box("nose", (0.0016, 0.0190, 0.0150), (-0.0732, 0, 0.0285), None, None, 0.0004, 1); paint(ctx, nose, "m_chrome"); pad = hl.extrude("pad", hl.rounded_rect(0.030, 0.021, 0.006, 3), 0.0012, (-0.052, 0, 0.0508), None, None, 0.0004, 1); paint(ctx, pad, "rubber_black"); move(pad, (0, 0, 0)); A += [ch, nose, pad]
    arm = join(A, "arm", root, (0, 0, 0)); ctx.hs(arm, {"joint": "press", "axis": "-z", "depth": 0.011, "name": "stapler", "feel": "button", "part": "arm"}); ctx.col(arm, (0.142, 0.031, 0.026), (-0.002, 0, 0.0400)); ctx.col(root, (0.150, 0.036, 0.0080), (0, 0, 0.0040)); ctx.col(root, (0.028, 0.022, 0.018), (0.055, 0, 0.0170)); return prop(ctx, root, 0.29, "metal", "stapler", behavior="gadget_desk", kind="stapler")
