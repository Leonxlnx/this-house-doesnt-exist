"""Wooden train with a motor in the engine and magnets between the wagons, runs on kids/track and on the pieces of small/family_things. kind:
engine (0.086 long, green with an orange cab roof, chimney, red button: a click starts and stops it, app/src/behaviors/train.js; front to -Y), gondola (open wagon 0.070, color 0..2, hollow: what lies in it rides along),
tunnel (a shoe box turned over, two holes cut with scissors, TUNEL on its side; the track runs through along Y). Wheels: tread 25.2 mm, r 8.8; in the groove the origin is 8.8 mm above the floor of the track piece (track.GROOVE). hs.train = {half: middle to magnet face, base: axle distance / 2}."""
from kid_common import *
META = {"id": "train", "size": [0.034, 0.086, 0.062], "room": "f2_kid"}
WR, WX, HZ = 0.0088, 0.0126, 0.0150

def _wheels(k, ys, col="kblack", hub="ksteel"):
    P = []
    for s in (-1, 1):
        for y in ys: P += [k.c(hl.cyl("wheel", WR, 0.0060, (s * WX, y, WR), None, None, 0.0012, 18, axis="x", origin="center"), col), k.c(hl.cyl("hub", 0.0034, 0.0072, (s * WX, y, WR), None, None, 0.0006, 8, axis="x", origin="center"), hub)]
    return P
def _axles(ys): return [((0.0058, 0.0110, 0.0125), (s * WX, y, 0.0125 / 2 + GAP)) for s in (-1, 1) for y in ys]

def engine(ctx, k, root, **_):
    L = 0.086; half = L / 2 + 0.0032; g, o_ = "pgreen", "porange"; ys = (-0.0235, 0.0235); P = _wheels(k, ys)
    P += [k.c(softbox("frame", (0.0300, L, 0.0085), 0.0024, 0.03, 2, None, None, None, (0, 0, 0.0150)), "pnavy"), k.beech(hl.cyl("boiler", 0.0135, 0.0500, (0, -0.0390 + 0.0500, 0.0310), None, None, 0.0022, 32, axis="y"), 3)]          # the boiler stays natural wood, it runs from y = 0.011 to -0.039
    P += [k.c(softbox("cab", (0.0290, 0.0300, 0.0330), 0.0026, 0.03, 2, None, None, None, (0, 0.0250, 0.0350)), g), k.c(softbox("roof", (0.0330, 0.0370, 0.0050), 0.0022, 0.03, 2, None, None, None, (0, 0.0250, 0.0535)), o_)]
    for s in (-1, 1): P.append(k.c(hl.cyl("window", 0.0068, 0.0006, (s * 0.0146, 0.0245, 0.0400), None, None, 0, 18, axis="x", origin="center"), "kblack")); P.append(k.c(hl.box("step", (0.0040, 0.0180, 0.0040), (s * 0.0150, 0.0, 0.0195), None, None, 0.0010, 1), o_))
    P += [k.c(hl.lathe("chimney", [(0, 0.0400), (0.0050, 0.0400), (0.0046, 0.0520), (0.0066, 0.0560), (0.0068, 0.0590), (0.0050, 0.0594), (0.0044, 0.0560), (0, 0.0550)], (0, -0.0295, 0), n=20), "kblack"), k.c(hl.lathe("button", [(0.0072, 0.0425), (0.0074, 0.0455), (0.0060, 0.0458), (0.0058, 0.0490), (0.0050, 0.0499), (0, 0.0502)], (0, -0.0070, 0), n=20), "kred"), k.c(hl.cyl("front", 0.0118, 0.0018, (0, -0.0386, 0.0310), None, None, 0.0006, 26, axis="y"), "kblack"), k.c(hl.cyl("lamp", 0.0040, 0.0030, (0, -0.0398, 0.0385), None, None, 0.0008, 16, axis="y"), "kyellow")]
    for s in (-1, 1): P.append(k.c(hl.cyl("magnet", 0.0044, 0.0050, (0, s * (L / 2 + 0.0007), HZ), None, None, 0.0006, 16, axis="y", origin="center"), "ksteel"))
    k.one(root, P, "engine", 0.105, "wood", "train engine", cols=[((0.0300, L, 0.0090), (0, 0, 0.0150 + GAP)), ((0.0270, 0.0500, 0.0270), (0, -0.0140, 0.0330)), ((0.0320, 0.0360, 0.0370), (0, 0.0250, 0.0375))] + _axles(ys), friction=0.35, rolls=True, com=[0, 0.004, 0.018], train={"half": half, "base": 0.0235, "motor": True}, behavior="train")
    return root

def gondola(ctx, k, root, color=0, **_):
    c = ("pred", "pblue", "pyellow")[color % 3]; L = 0.070; ys = (-0.0190, 0.0190); P = _wheels(k, ys, hub=("ksteel", "kyellow", "ksteel")[color % 3]); P.append(k.c(softbox("bed", (0.0310, L, 0.0070), 0.0020, 0.03, 2, None, None, None, (0, 0, 0.0162)), "kbeech"))
    for s in (-1, 1): P.append(k.c(softbox("wall", (0.0032, L - 0.0020, 0.0150), 0.0012, 0.03, 1, None, None, None, (s * 0.0139, 0, 0.0262)), c)); P.append(k.c(softbox("end", (0.0260, 0.0032, 0.0150), 0.0012, 0.03, 1, None, None, None, (0, s * (L / 2 - 0.0026), 0.0262)), c)); P.append(k.c(hl.cyl("magnet", 0.0042, 0.0046, (0, s * (L / 2 + 0.0008), HZ), None, None, 0.0006, 14, axis="y", origin="center"), "ksteel"))
    return k.one(root, P, "gondola", 0.046, "wood", "train wagon", cols=[((0.0310, L, 0.0070), (0, 0, 0.0162 + GAP))] + [((0.0032, L, 0.0145), (s * 0.0139, 0, 0.0265)) for s in (-1, 1)] + [((0.0250, 0.0032, 0.0145), (0, s * (L / 2 - 0.0026), 0.0265)) for s in (-1, 1)] + _axles(ys), friction=0.35, rolls=True, com=[0, 0, 0.012], train={"half": L / 2 + 0.0031, "base": 0.0190})

def tunnel(ctx, k, root, **_):
    W, L, H, t = 0.185, 0.300, 0.112, 0.0016; hw, hh = 0.038, 0.080; P = []; r = k.r
    # ends with a hole: scissors go round a curve in short straight cuts
    arc = [(-hw + 0.001, 0.0)] + [(-hw * math.cos(a) + r.uniform(-0.0016, 0.0016), 0.042 + (hh - 0.042) * math.sin(a) + r.uniform(-0.0014, 0.0014)) for a in np.linspace(0, math.pi, 9)] + [(hw + 0.002, 0.0)]
    for s in (-1, 1):
        o = hl.extrude("end", [(-W / 2, 0)] + arc + [(W / 2, 0), (W / 2, H), (-W / 2, H)], t, (0, s * L / 2 + (t if s > 0 else 0), 0), None, None, 0, 1, plane="xz"); k.c(o, "kboard"); k.pic(o, "shoebox_end", "y" if s > 0 else "-y", rect=(-W / 2, W / 2, 0, H)); P.append(o)
        o = hl.box("side", (t, L, H), (s * (W / 2 - t / 2), 0, H / 2), None, None, 0, 1); k.c(o, "kboard"); k.pic(o, "shoebox", "x" if s > 0 else "-x"); P.append(o)
    U, V = np.meshgrid(np.linspace(0, 1, 11), np.linspace(0, 1, 15)); sag = H - 0.006 * np.sin(np.pi * U) * np.sin(np.pi * V) * (1 + 0.4 * np.sin(5 * U)); P.append(k.c(sheet("top", np.stack([(U - 0.5) * W, (V - 0.5) * L, sag], 2), t=t, side=-1), "kboard"))
    C = [((W, L, 0.004), (0, 0, H - 0.0045))] + [((0.003, L, H), (s * (W / 2 - 0.0015), 0, H / 2)) for s in (-1, 1)] + [((W / 2 - hw - 0.002, 0.003, H), (q * (W / 2 + hw + 0.002) / 2, s * (L / 2 - 0.0015), H / 2)) for s in (-1, 1) for q in (-1, 1)] + [((2 * hw + 0.004, 0.003, H - hh - 0.002), (0, s * (L / 2 - 0.0015), (H + hh + 0.002) / 2)) for s in (-1, 1)]
    return k.one(root, P, "tunnel", 0.075, "cardboard", "shoe box tunnel", cols=C, friction=0.5)

build = assembler({"engine": engine, "gondola": gondola, "tunnel": tunnel}, "train_")
