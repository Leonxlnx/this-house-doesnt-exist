"""US coins, tails up. kind = quarter, dime, nickel, penny (n = 1: old and brown): one coin. few n = 0..2: SET of 5 to 7 emptied out of a pocket."""
import math, random
import hl
from desk_common import child, lay, paint, prop
META = {"id": "coins", "size": [0.0243, 0.0243, 0.00175], "room": "f1_entry"}
KIND = {"quarter": (0.02426, 0.00175, 0.00567, "coin_q", "m_nickel"), "dime": (0.01791, 0.00135, 0.00227, "coin_d", "m_nickel"), "nickel": (0.02121, 0.00195, 0.0050, "coin_n", "m_nickel"), "penny": (0.01905, 0.00152, 0.0025, "coin_p", "m_copper")}
FEW = [["quarter", "penny", "dime", "quarter", "nickel", "penny"], ["dime", "penny", "penny", "nickel", "quarter"], ["quarter", "dime", "penny", "quarter", "penny", "nickel", "dime"]]

def coin(ctx, root, kind, n=0):
    D, t, m, pic, sw = KIND[kind]; R = D / 2; pic = "coin_p2" if kind == "penny" and n % 2 else pic; o = hl.lathe("coin", [(0, 0), (R - 0.0003, 0), (R, 0.0003), (R, t - 0.0003), (R - 0.0003, t), (0, t)], n=30); paint(ctx, o, sw); lay(ctx, o, pic, "z", dot=0.9); lay(ctx, o, pic, "-z", dot=0.9); o.parent = root; q = hl.cyl("col_coin", R, t, (0, 0, 0), None, root, 0, 14); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; return prop(ctx, root, m, "metal", kind)

def build(ctx, seed=0, kind="quarter", n=0):
    root = ctx.root("coins"); r = random.Random(seed * 5 + n)
    if kind != "few": return coin(ctx, root, kind, n)
    at = []
    for i, k in enumerate(FEW[n % 3]):
        R = KIND[k][0] / 2
        for t in range(500):
            a, d = r.uniform(0, 6.28), r.random() ** 0.6 * (0.022 + 0.0001 * t); x, y = d * math.cos(a) * 1.3, d * math.sin(a)
            if all(math.hypot(x - X, y - Y) > R + S + 0.0004 for X, Y, S in at): break
        at.append((x, y, R)); coin(ctx, child(ctx, root, f"coin_{i}", (x, y, 0), (0, 0, r.uniform(0, 360))), k, i)
    return root
