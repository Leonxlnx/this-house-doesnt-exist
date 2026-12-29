"""Alcove tub 1.524 x 0.768 x 0.455, white enamel, one form from the basin over a 15 mm front edge down the apron: rim 88 mm in front, pitched 1.5 degrees inwards, 6.5 mm deep recessed panel with round corners, 22 mm tile flange on the three wall sides,
steep drain end, sloping back, 71 mm overflow plate, 70 mm drain, faint slip-resistant dots on the floor.
Origin: finished wall (y = 0) on the floor, middle of the long side, drain and faucet end at -X, back rest at +X. Behaviour: sink_basin (parts basin, drain, stopper). Seat: tub floor at +X, looking to the faucet."""
import os, sys, math, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import at, skin, sc, table
META = {"id": "tub_alcove", "size": [1.524, 0.768, 0.477], "room": "f2_hallbath"}
L, D, H, FLOOR, DRAIN = 1.524, 0.768, 0.455, 0.0640, (-0.545, -0.3760)
PITCH = 0.0017          # how much lower the rim lies at the basin than at the edge
RAD = math.radians

def build(ctx, seed=0, mat=bc.CHROME, id="tub_hall"):
    root = ctx.root("tub_alcove"); ctx.hs(root, {"behavior": "sink_basin", "name": "bathtub", "kind": "tub", "drain": 0.8, "id": id}); m = ctx.mat("bath_fixtures_china"); X = L / 2 - 0.0005; Q = (9, 16, 8); fn = bc.wave(0.00012, 0.120, 21 + seed)
    #        z      x0      x1      y0       y1      r
    rows = [(H - 0.0130, -0.6680, 0.6680, -0.6760, -0.0690, 0.118), (0.4000, -0.6630, 0.6480, -0.6700, -0.0750, 0.118), (0.3200, -0.6550, 0.6080, -0.6600, -0.0860, 0.122), (0.2400, -0.6460, 0.5650, -0.6490, -0.0990, 0.126), (0.1700, -0.6370, 0.5230, -0.6370, -0.1120, 0.128), (0.1200, -0.6270, 0.4880, -0.6230, -0.1270, 0.128),
            (0.0920, -0.6150, 0.4600, -0.6060, -0.1450, 0.122), (0.0760, -0.5990, 0.4300, -0.5850, -0.1670, 0.110), (0.0680, -0.5820, 0.4000, -0.5620, -0.1900, 0.098), (0.0650, -0.5640, 0.3700, -0.5400, -0.2120, 0.086), (FLOOR, -0.5450, 0.3400, -0.5180, -0.2340, 0.070)]
    ring = lambda z, x0, x1, y0, y1, r: at(z, sc.rrect(x0, x1, y0, y1, r, *Q)); hz = H - PITCH; lip = lambda z, d: ring(z, -0.6690 + d, 0.6700 - d, -0.6770 + d, -0.0680 - d, 0.120 - d * 0.4)
    # rim: straight outline outside, the oval of the basin inside, 1.5 degrees between them; its front edge rolls over into the apron
    k = 0.0150; yf = -D + k + 0.008; P = [ring(H, -X, X, yf, -0.0005, 0.0004), lip(hz, -0.0110), lip(hz - 0.0007, -0.0074), lip(hz - 0.0023, -0.0044), lip(hz - 0.0052, -0.0018), lip(hz - 0.0088, -0.0004)] + [ring(*q) for q in table(rows, 2)]; b = skin("tub", P, m, root, cap1=True, fn=fn)
    n = 40; line = lambda y, z: [(-X + 2 * X * i / n, y, z) for i in range(n + 1)]; roll = [(yf, H), (-D + k, H)] + [(-D + k - k * math.sin(RAD(a)), H - k + k * math.cos(RAD(a))) for a in range(10, 100, 10)] + [(-D, H - k - 0.010), (-D, H - k - 0.030)]; zt = H - k - 0.030
    edge = skin("tub", [line(y, z) for y, z in roll], m, root, closed=False, fn=fn, flip=True)
    # apron: outer frame, then the panel sunk 6.5 mm with soft 6 mm edges and 40 mm corners
    A = lambda y, d, r: [(x, y, z) for x, z in sc.rrect(-X + d, X - d, 0.0080 + (d if d < 0.05 else 0.062 + d - 0.0800), zt - (d if d < 0.05 else 0.030 + d - 0.0800), r, 9, 24, 4)]
    ap = [A(-D, 0.0, 0.0004), A(-D, 0.0800, 0.0400)] + [A(-D + 0.0065 * (1 - math.cos(RAD(a))) / 2, 0.0800 + 0.0110 * a / 180, 0.0400 - 0.0110 * a / 180) for a in (25, 50, 75, 100, 125, 150, 180)]; apron = skin("tub", ap, m, root, cap1=True, fn=fn)
    foot = skin("tub", [line(y, z) for y, z in ((-D, 0.0080), (-D + 0.0008, 0.0045), (-D + 0.0030, 0.0026), (-D + 0.0300, 0.0024))], m, root, closed=False, fn=fn, flip=True)
    # tile flange with a cove, hidden behind the tile once the wall is done
    fl = hl.sweep("tub", [(-X, -D + 0.030, H), (-X, -0.0005, H), (X, -0.0005, H), (X, -D + 0.030, H)], [(0, -0.0010), (0.0095, -0.0010), (0.0095, 0.0001), (0.0066, 0.0010), (0.0046, 0.0032), (0.0038, 0.0064), (0.0036, 0.0205), (0.0030, 0.0216), (0.0020, 0.0220), (0, 0.0220)], mat=m, parent=root)
    hl.join([b, edge, apron, foot, fl], "tub"); hl.sweep("caulk", [(-X, -D + 0.0006, 0), (X, -D + 0.0006, 0)], [(-0.010, 0.0001), (0.0032, 0.0001), (0.0018, 0.0010), (0.0004, 0.0036), (-0.010, 0.0036)], mat=ctx.mat("bath_fixtures_caulk"), parent=root)
    # slip-resistant dots: matt, 0.25 mm high, a field that stops before the drain and the back rest
    S = []
    for i in range(17):
        for q in range(6):
            x, y = -0.4900 + 0.0470 * i + (0.0235 if q % 2 else 0), DRAIN[1] - 0.1125 + 0.0450 * q
            if x < 0.300 and math.dist((x, y), DRAIN) > 0.066: S.append(hl.lathe("slip", [(0.0112, -0.0004), (0.0108, 0.00020), (0, 0.00028)], (x, y, FLOOR + 0.0001), ctx.mat("bath_fixtures_slip"), root, 14))
    hl.join(S, "slip")
    # overflow on the drain end: domed 71 mm plate, two screws, slot underneath
    e = hl.empty("over", (-0.6572, DRAIN[1], 0.3420), root, (-4.8, 0, 90)); hl.lathe("overflow", [(0.0350, 0.0), (0.0355, 0.0010), (0.0355, 0.0050), (0.0349, 0.0064), (0.0325, 0.0084), (0.0200, 0.0108), (0, 0.0114)], (0, 0.0006, 0), ctx.mat(mat), e, 64, axis="y")
    for s in (-1, 1): bc.flat_screw(ctx, "overflow_screw", (s * 0.0205, -0.0100, 0), ctx.mat(mat), e, (90, 0, -s * 5), 0.0042)
    hl.box("overflow_gap", (0.030, 0.0050, 0.0012), (0, -0.0030, -0.0353), ctx.mat("bath_fixtures_shadow"), e, 0.0003)
    bc.popup(ctx, "popup", (*DRAIN, FLOOR + 0.0004), mat, root, 0.0350, lift=0.012)
    ctx.fx("basin", {"part": "basin", "fx": "basin", "shape": [1.20, 0.55], "max": 0.265, "basin": {"type": "rect", "size": [1.290, 0.590], "depth": 0.300, "corner": 0.125, "taper": 0.80, "center": [round(-DRAIN[0] - 0.024, 3), 0]}}, (*DRAIN, FLOOR), root)
    ctx.fx("seat_1", {"seat": True, "eye": 0.70, "name": "tub"}, (0.225, DRAIN[1], FLOOR + 0.004), root, (0, 0, -90))
    # colliders: floor, rim boxes down to the floor, sloping back rest
    ctx.col(root, (1.20, 0.52, 0.030), (-0.02, DRAIN[1], FLOOR - 0.0150)); ctx.col(root, (L, 0.090, H), (0, -D + 0.045, H / 2)); ctx.col(root, (L, 0.072, H), (0, -0.036, H / 2)); ctx.col(root, (0.110, D, H), (-L / 2 + 0.055, -D / 2, H / 2)); ctx.col(root, (0.094, D, H), (L / 2 - 0.047, -D / 2, H / 2)); ctx.col(root, (0.10, 0.60, 0.44), (0.625, DRAIN[1], 0.235), rot=(0, 28, 0))
    return root
