"""Earbuds in their charging case. SET: the case (hinged lid, 0 to 100 degrees) and two loose buds in it. n = 0 white, 1 black. kind = case or bud (one lost bud)."""
import hl
from desk_common import child, join, move, paint, prop, rest
from desk_device import oval, patch, shell
META = {"id": "earbuds", "size": [0.062, 0.047, 0.0265], "room": "f1_entry"}

def bud(ctx, root, n, s, lying):
    sw = ["p_white", "p_soft"][n % 2]; a = hl.sphere("bud", 1, n=18); a.data.transform(hl.Matrix.Diagonal((0.0088, 0.0076, 0.0070, 1))); paint(ctx, a, sw); t = hl.lathe("tip", [(0.0026, 0), (0.0030, 0.0040), (0.0058, 0.0050), (0.0062, 0.0068), (0.0046, 0.0096), (0.0024, 0.0104), (0.0018, 0.0090), (0, 0.0088)], n=16); paint(ctx, t, "p_grey" if n % 2 == 0 else "rubber_black"); move(t, (s * -0.0030, 0.0030, 0.0036), (-28, s * -34, 0)); r = hl.lathe("ring", [(0.0044, -0.0067), (0.0044, -0.0071), (0.0040, -0.0072), (0, -0.0072)], n=16); paint(ctx, r, "m_alu"); o = join([a, t, r], "bud")
    if not lying: move(o, (0, 0, 0), (128, s * 6, s * 30)); x, y = [[v.co[i] for v in o.data.vertices] for i in (0, 1)]; move(o, (-(min(x) + max(x)) / 2, -(min(y) + max(y)) / 2, 0))   # on its side, 15 mm high: 18 mm are free below the lid
    else: move(o, (0, 0, 0), (132, -1, 30))                                    # the pose with the lowest middle
    rest(o); o.parent = root; ctx.col_hull(o, root, 26); return prop(ctx, root, 0.0052, "plastic", "earbud")

def build(ctx, seed=0, n=0, kind="case"):
    root = ctx.root("earbuds"); n %= 2
    if kind == "bud": return bud(ctx, root, n, 1, True)
    sw = ["p_white", "p_soft"][n]; c = child(ctx, root, "case"); A, B = 0.0305, 0.0230; ol = lambda i: oval(A - i, B - i, 32, 2.7)
    b = shell(ctx, "lower", 0, 0, 0, [(0.0120, 0), (0.0050, 0.0007), (0.0016, 0.0036), (0.0002, 0.0085), (0, 0.0128), (0, 0.0146), (0.0004, 0.0150), (0.0022, 0.0150), (0.0026, 0.0142), (0.0034, 0.0066), (0.0070, 0.0046)], sw, {7: "p_soft", 8: "p_soft", 9: "p_soft", -2: "p_soft"}, outline=ol); w = patch(ctx, "wall", 0.0014, 0.036, 0, (0, 0, 0.0046), "p_soft", 0.0062); P = [b, w, patch(ctx, "lamp", 0.0018, 0.0018, 0.0008, (0, -B + 0.0003, 0.0095), "p_green", 0.0004, 3, "-y"), patch(ctx, "port", 0.0090, 0.0032, 0.0015, (0, B - 0.0006, 0.0068), "p_black", 0.0008, 3, "y")]
    h = hl.cyl("hinge", 0.0016, 0.0200, (-0.0100, B - 0.0008, 0.0150), None, None, 0.0003, 10, axis="x"); P.append(paint(ctx, h, "m_alu")); join(P, "lower", c); ctx.col(c, (0.050, 0.038, 0.0046), (0, 0, 0.0023)); [ctx.col(c, s, a) for s, a in (((0.0030, 0.030, 0.0104), (-A + 0.0018, 0, 0.0098)), ((0.0030, 0.030, 0.0104), (A - 0.0018, 0, 0.0098)), ((0.046, 0.0030, 0.0104), (0, -B + 0.0018, 0.0098)), ((0.046, 0.0030, 0.0104), (0, B - 0.0018, 0.0098)), ((0.0014, 0.036, 0.0062), (0, 0, 0.0077)))]
    lid = hl.empty("lid", (0, B - 0.0008, 0.0152), c); l = shell(ctx, "upper", 0, 0, 0, [(0.0072, 0.0078), (0.0034, 0.0060), (0.0024, 0.0004), (0.0020, 0), (0.0003, 0), (0, 0.0004), (0.0002, 0.0042), (0.0018, 0.0078), (0.0052, 0.0100), (0.0120, 0.0110)], sw, {0: "p_soft", 1: "p_soft", 2: "p_soft", -1: "p_soft"}, outline=ol); l = join([l], "upper", lid, pivot=(0, B - 0.0008, 0)); ctx.hs(lid, {"joint": "hinge", "axis": "-x", "min": 0, "max": 100, "name": "earbuds case", "feel": "lid", "part": "lid"}); ctx.col(lid, (0.052, 0.040, 0.0034), (0, -B + 0.0008, 0.0090)); [ctx.col(lid, (0.0026, 0.028, 0.0080), (s * (A - 0.0018), -B + 0.0008, 0.0042)) for s in (-1, 1)]; ctx.col(lid, (0.044, 0.0026, 0.0080), (0, -2 * B + 0.0030, 0.0042)); prop(ctx, c, 0.041, "plastic", "earbuds case")
    for s in (-1, 1): bud(ctx, child(ctx, root, "bud_left" if s < 0 else "bud_right", (s * 0.0142, 0.0004, 0.0050), (0, 0, s * -4)), n, s, False)
    return root
