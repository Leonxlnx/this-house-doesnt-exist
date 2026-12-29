"""Traces of use, small and few, for a well-kept house. Placed on a vanity (on=<vanity>) at the counter top.
kind 'drops': splashed water round a faucet; origin = origin of the faucet. basin rect | oval and faucet widespread | single say which places stay dry.
kind 'soap': a used bar of soap in a ribbed china dish, both loose props; origin = middle of the dish on the counter.
kind 'paste': a dried dab of toothpaste with a few specks (children's bath); origin = middle of the dab on the counter."""
import os, sys, math, random, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc, bath_fixtures_tile as bt
from bath_fixtures_common import at, skin, superoval
META = {"id": "bath_traces", "size": [0.30, 0.12, 0.03], "room": "f1_powder"}
PI = math.pi

def dome(S, x, y, r, h, rnd, squash=1.0, turn=0.0, bend=0.0, n=None):
    """Flat drop with a slightly uneven outline: three rings and a top, exact normals of a cap."""
    n = n or (9 if r < 0.0013 else 14); ph = [rnd.uniform(0, 6.3) for _ in range(2)]; ca, sa = math.cos(turn), math.sin(turn)
    out = [r * (1 + 0.10 * math.sin(2 * a + ph[0]) + 0.05 * math.sin(3 * a + ph[1])) for a in [2 * PI * i / n for i in range(n)]]; R = []
    for k, f in ((1.0, 0.0), (0.90, 0.36), (0.62, 0.78), (0.0, 1.0)):
        ring = []
        for i in range(n):
            a = 2 * PI * i / n; u, v = out[i] * k * math.cos(a), out[i] * k * math.sin(a) * squash; v += bend * u * u / r; t = k * 0.98; ring.append(((x + u * ca - v * sa, y + u * sa + v * ca, h * f), (math.cos(a + turn) * t, math.sin(a + turn) * t, 0.25 + 1.1 * f)))
        R.append(ring)
    for p, q in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % n; Q = [p[i], p[j], q[j], q[i]] if q is not R[-1] else [p[i], p[j], q[i]]; S.poly([c[0] for c in Q], [c[1] for c in Q], [(c[0][0], c[0][1]) for c in Q], 0)

def drops(ctx, root, rnd, basin, faucet, count):
    a, b, _ = bc.BASIN[basin]; yb = bc.SINK_Y - bc.FAUCET_Y; e = 2.15 if basin == "oval" else 9.0; dry = [(0, 0, 0.0285)] + ([(s * 0.1015, 0, 0.0250) for s in (-1, 1)] if faucet == "widespread" else []); S = bt.Mesh(); done = []
    def free(x, y, r):
        if y > 0.066 or (abs(x) / (a + 0.0035 + r)) ** e + (abs(y - yb) / (b + 0.0035 + r)) ** e < 1: return False
        return all(math.hypot(x - q[0], y - q[1]) > q[2] + r for q in dry) and all(math.hypot(x - q[0], y - q[1]) > q[2] + r + 0.0007 for q in done)
    tries = 0
    while len(done) < count and tries < 4000:
        tries += 1; r = min(0.0036, 0.00075 * math.exp(rnd.gauss(0.35, 0.55))); c = rnd.random()
        x, y = (rnd.gauss(0, 0.045), rnd.gauss(-0.030, 0.016)) if c < 0.62 else (rnd.gauss(0, 0.095), rnd.gauss(0.010, 0.026)) if c < 0.86 else (rnd.choice((-1, 1)) * (a + rnd.uniform(0.006, 0.040)), yb + rnd.uniform(-0.02, 0.13))
        if free(x, y, r): done.append((x, y, r)); dome(S, x, y, r, r * rnd.uniform(0.30, 0.40), rnd, rnd.uniform(0.82, 1.0), rnd.uniform(0, 3.1))
    S.make("water_drops", [ctx.mat("bath_fixtures_drop")], root)

def soap(ctx, root, rnd):
    """Dish with a rolled rim and five ribs; the bar is worn: hollow on top, thin at one end, its edges round."""
    n = 56; O = lambda z, L, W, e=2.3: at(z, superoval(L, W, e, n)); R = [O(0.0, 0.0780, 0.0480), O(0.0, 0.0860, 0.0550), O(0.0009, 0.0880, 0.0570), O(0.0040, 0.0930, 0.0610), O(0.0120, 0.1110, 0.0750), O(0.0190, 0.1240, 0.0850), O(0.0206, 0.1262, 0.0868), O(0.0214, 0.1256, 0.0862), O(0.0212, 0.1228, 0.0836), O(0.0190, 0.1190, 0.0800), O(0.0120, 0.1060, 0.0690), O(0.0068, 0.0920, 0.0580), O(0.0052, 0.0800, 0.0480), O(0.0048, 0.0500, 0.0280)]
    d = skin("soap_dish", R, ctx.mat("bath_fixtures_china"), root, cap0=True, cap1=True); L = [d]
    for i in range(5): x = (i - 2) * 0.0150; L.append(hl.box("rib", (0.0040, 0.0440 - 0.0025 * abs(i - 2) ** 1.6, 0.0050), (x, 0, 0.0072), ctx.mat("bath_fixtures_china"), d, 0.0016, 3))
    d = hl.join(L, "soap_dish"); ctx.hs(d, {"prop": True, "mass": 0.24, "mat": "ceramic", "collider": "compound", "breakable": True, "name": "soap dish"}); ctx.col(d, (0.088, 0.056, 0.0095), (0, 0, 0.0048))
    for s in (-1, 1): ctx.col(d, (0.0060, 0.076, 0.014), (s * 0.0565, 0, 0.0140)); ctx.col(d, (0.106, 0.0060, 0.014), (0, s * 0.0375, 0.0140))
    wear = lambda v: hl.Vector((v.x * (1 - 0.05 * v.y / 0.03), v.y * (1 - 0.09 * v.x / 0.04) + 0.0010 * math.sin(v.x * 55), v.z * (1 - 0.13 * (v.x / 0.04 + 1) / 2) + 0.0003 * math.sin(v.x * 140 + 1.0) * (v.z / 0.02)))
    q = [(0.0, 0.0560, 0.0320), (0.0006, 0.0650, 0.0400), (0.0026, 0.0712, 0.0452), (0.0062, 0.0745, 0.0480), (0.0110, 0.0748, 0.0482), (0.0150, 0.0725, 0.0462), (0.0176, 0.0680, 0.0422), (0.0190, 0.0610, 0.0366), (0.0193, 0.0520, 0.0296), (0.0189, 0.0380, 0.0210), (0.0183, 0.0200, 0.0110)]
    s = skin("soap", [O(*k, 2.5) for k in q], ctx.mat("bath_fixtures_soap"), root, cap0=True, cap1=True, fn=wear, at=(0.0020, -0.0010, 0.0102), rot=(0, 0, 7)); ctx.hs(s, {"prop": True, "mass": 0.085, "mat": "plastic", "collider": "compound", "name": "soap", "slippery": True}); ctx.col(s, (0.070, 0.044, 0.018), (0, 0, 0.0092))
    S = bt.Mesh()          # a little water left between the ribs
    for i in range(4): dome(S, (i - 1.5) * 0.0150 + rnd.uniform(-0.002, 0.002), rnd.uniform(-0.016, 0.016), 0.0030, 0.0008, rnd, 0.8)
    w = S.make("dish_water", [ctx.mat("bath_fixtures_drop")], d); w.location = (0, 0, 0.0052)

def paste(ctx, root, rnd):
    S = bt.Mesh(); dome(S, 0, 0, 0.0062, 0.0013, rnd, 0.46, 0.5, 0.16, 20); dome(S, 0.0062, 0.0030, 0.0030, 0.0009, rnd, 0.55, 0.9, 0.0, 14)
    for _ in range(5): dome(S, rnd.uniform(-0.020, 0.026), rnd.uniform(-0.016, 0.018) , rnd.uniform(0.0004, 0.0010), 0.0003, rnd, 0.9)
    S.make("toothpaste", [ctx.mat("bath_fixtures_paste")], root)

def build(ctx, seed=0, kind="drops", basin="oval", faucet="widespread", count=44):
    root = ctx.root("bath_traces"); rnd = random.Random(9100 + seed)
    if kind == "drops": drops(ctx, root, rnd, basin, faucet, count)
    elif kind == "soap": soap(ctx, root, rnd)
    else: paste(ctx, root, rnd)
    return root
