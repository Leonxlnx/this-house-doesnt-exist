"""Street, gutters, curbs, sidewalks, planting strips, land of the neighbours, street furniture. World metres (stations along the street where it bends).
Section and heights: blender/assets/outside/site_common.py. Driveways of the neighbours come from homes_lots.json of the topic homes (see curb_cuts)."""
import importlib.util, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PACK = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "outside"))
if PACK not in sys.path: sys.path.insert(0, PACK)
import site_common as S
_q = importlib.util.spec_from_file_location("site_mail", os.path.join(PACK, "mail.py")); MAIL = importlib.util.module_from_spec(_q); _q.loader.exec_module(MAIL)          # by its path: assets/small has a mail.py too

# lawns beside ours that you can walk up to: name, rectangle, direction of the mowing lanes, seed. ext_yard_parts/site.py tells them to the standing grass (lawn.js)
LAWNS = {"strip_n": ([-24, 40, -14.6, -12.6], 90, 3), "lot_w": ([-24, -6, S.LOT[2], S.LOT[3] + 0.6], 0, 11), "lot_e": ([29, 40.5, S.LOT[2], S.LOT[3] + 0.6], -90, 12)}
FALLBACK = {1: [(-19.6, -14.4), (33.2, 38.2)], -1: [(-12.4, -7.2), (8.6, 13.8), (34.0, 39.2), (-27.0, -21.8)]}          # driveways of the neighbours at the sidewalk as long as homes_lots.json is missing

def flare(c): return (round(c[0] - 0.6, 3), round(c[1] + 0.6, 3))          # a driveway is 60 cm wider on both sides at the curb
def ours(c): return S.LOT[0] < (c[0] + c[1]) / 2 < S.LOT[1]
def driveways():
    """Driveways at the sidewalk on both sides of the street, ours among them."""
    c = curb_cuts(); return {1: sorted([q for q in c[1] if not ours(q)] + [S.DRIVE]), -1: sorted(c[-1])}
def curb_cuts():
    """{1: [(x0, x1), ...] north side, -1: south side}: driveways at the sidewalk. Reads every lot that names a side and a driveway."""
    f = os.path.join(HERE, "homes_lots.json")
    if not os.path.exists(f): return FALLBACK
    out = {1: [], -1: []}; data = json.load(open(f, encoding="utf-8")); lots = data.get("lots", data) if isinstance(data, dict) else data
    for k, v in (lots.items() if isinstance(lots, dict) else enumerate(lots)):
        if not isinstance(v, dict): continue
        d = v.get("drive", v.get("driveway")); d = [d.get("x0"), d.get("x1")] if isinstance(d, dict) else d; side = v.get("side", "north"); s = -1 if side in (-1, "south", "s", "S") else 1
        if isinstance(d, (list, tuple)) and len(d) >= 2 and all(isinstance(q, (int, float)) for q in d[:2]) and 1.8 < abs(d[1] - d[0]) < 9: out[s].append((min(d[:2]), max(d[:2])))
    return {s: sorted(v) for s, v in out.items()} if any(out.values()) else FALLBACK

CRACKS = {(1, 8): [[14.32, -12.59, 14.99, -11.88]], (1, -8): [[-6.95, -12.59, -6.58, -11.11]], (-1, -8): [[5.34, -25.61, 5.02, -27.09]], (1, 24): [[31.9, -11.11, 32.75, -12.59]]}          # hairlines in single squares, never over a joint
WALK_N = [[-400, 400, -12.6, -11.1]]; CLOUDS = {"lot_w": 8, "lot_e": 7}          # trimmed edge of the lots at our sidewalk, dry and lush places on the two lots beside us

def place(ctx):
    P = lambda a, id, at=(0, 0, 0), rot=0, seed=0, **p: ctx.place("outside/" + a, at=at, rot=rot, id="s_" + id, params=p, seed=seed)
    near = lambda a, b, L: [c for c in L if c[1] > a and c[0] < b]
    walks = driveways(); curbs = {s: [flare(c) for c in v] for s, v in walks.items()}
    # asphalt
    det = {-24: dict(cracks=[-20.6, -11.3], stains=3), -8: dict(patches=[[1.6, 4.15, -17.35, -15.2]], cracks=[-3.4, 6.2], stains=4), 8: dict(hole=[13.2, -18.35], patches=[[19.4, 20.5, -23.0, -15.2]], cracks=[9.1, 17.2], stains=4, oil=[[13.55, -16.05, 0.85]], drains=[[11.0, 1]]), 24: dict(cracks=[27.6, 36.4], stains=3)}
    for a, d in det.items(): P("site_street", f"street{a}", s0=a, s1=a + 16, seed=a + 40, **d)
    P("manhole", "manhole", (13.2, -18.35, round(float(S.road_z(0.75)), 4)), 17)
    for a, b in ((-150, -88), (-88, -24), (40, 100), (100, 162)): P("site_street", f"street_far{a}", s0=a, s1=b, far=True)
    # curbs, sidewalks, strips
    inlet = 11.0; pits = lambda s, a, b: [[c[0], c[1], *sorted((S.MID + s * S.D_CURB, S.MID + s * S.D_WALK0))] for c in curbs[s] if c[1] > a and c[0] < b]
    for s, n in ((1, "n"), (-1, "s")):
        ya, yb = sorted((S.MID + s * S.D_CURB, S.MID + s * S.D_WALK0)); ap = [(*flare(c), *c) for c in walks[s]]; edges = [[-400, 400, *sorted((S.MID + s * S.D_WALK0, S.MID + s * S.D_WALK1))], [-400, 400, *sorted((S.MID + s * 4.3, S.MID + s * S.D_CURB))]]
        for a in (-24, -8, 8, 24):
            b = a + 16; w0, w1 = {-24: (-24, -7.5), -8: (-7.5, 7.5), 8: (7.5, 24), 24: (24, 40.5)}[a]; mine = lambda L: [c for c in L if a <= (c[0] + c[1]) / 2 < b]
            P("site_curb", f"curb_{n}{a}", s0=a, s1=b, side=s, cuts=near(a - 1, b + 1, curbs[s]), inlet=inlet if s > 0 and a < inlet < b else None, seed=a + 40)
            P("site_walk", f"walk_{n}{a}", s0=w0, s1=w1, side=s, aprons=mine(ap), lifted=[-2] if s > 0 else [12], new=[4, 5] if s > 0 else [-5], cracks=CRACKS.get((s, a), []), seed=a + 40, **({"wet": [8.22, -11.47, 180]} if (s, a) == (1, 8) else {"damp": [[-10.32, -11.70, 2.60, 1.50]]} if (s, a) == (1, -24) else {}))          # the sprinkler of 414 waters the sidewalk too (FAMILY.md, ext_street 14)
        P("lawn", f"strip_{n}", rect=[-24, 40, round(ya, 2), round(yb, 2)], kind="strip", side=s, holes=pits(s, -30, 46) + edges, cuts=[list(c) for c in near(-30, 46, curbs[s])], taper=[list(c) for c in near(-30, 46, ap)], lanes=90, fringe=42 if s > 0 else 14, seed=3)
        for a, b in ((-150, -88), (-88, -24), (40, 100), (100, 162)):
            P("site_curb", f"curb_{n}_far{a}", s0=a, s1=b, side=s, cuts=near(a - 1, b + 1, curbs[s]), far=True); P("site_walk", f"walk_{n}_far{a}", s0=40.496 if a == 40 else a, s1=b, side=s, aprons=[c for c in ap if a <= (c[2] + c[3]) / 2 < b], far=True); P("lawn", f"strip_{n}_far{a}", rect=[a, b, ya, yb], kind="strip", side=s, cut=pits(s, a, b), cuts=[list(c) for c in near(a, b, curbs[s])], taper=[list(c) for c in near(a, b, ap)], lanes=90, far=True, step=6.0, seed=a)
    P("storm_drain", "drain", (inlet, S.MID + S.D_PAN, 0), 0)
    # land of the neighbours: light maps where you can walk past, probes further away. The houses stand on it (topic homes)
    y0, y1 = S.LOT[2], S.LOT[3] + 0.6; e1, e2 = WALK_N, [[-400, 400, -27.1, -25.6]]; at = lambda y: 2 * S.MID - y
    for n, tone in (("lot_w", ""), ("lot_e", "_b")): r, lanes, seed = LAWNS[n]; clouds = CLOUDS[n]; P("lawn", n, rect=r, holes=e1, lanes=lanes, tone=tone, fringe=16, clouds=clouds, seed=seed)
    P("lawn", "lot_s1", rect=[-24, 8.3, -46, at(y0)], side=-1, holes=e2, lanes=30, fringe=8, clouds=12, seed=13); P("lawn", "lot_s2", rect=[8.3, 40.5, -46, at(y0)], side=-1, holes=e2, lanes=0, fringe=8, clouds=11, tone="_b", seed=14)
    far = dict(far=True, step=9.0)
    for i, (a, b, c, d, t) in enumerate(((-150, -88, y0, 95, "_c"), (-88, -23.88, y0, 95, ""), (40.38, 100, y0, 95, "_b"), (100, 162, y0, 95, ""), (-24, 40.5, y1 - 0.12, 95, "_c"))): P("lawn", f"land_n{i}", rect=[a, b, c, d], tone=t, lanes=(i * 40) % 90, seed=20 + i, **far)
    for i, (a, b, c, d, t) in enumerate(((-150, -88, -118, at(y0), ""), (-88, -23.88, -118, at(y0), "_b"), (40.38, 100, -118, at(y0), ""), (100, 162, -118, at(y0), "_c"), (-24, 40.5, -118, -45.88, "_c"))): P("lawn", f"land_s{i}", rect=[a, b, c, d], side=-1, tone=t, lanes=(i * 35) % 90, seed=30 + i, **far)
    P("ground_far", "ground_far")
    for no, x, s in (("418", 14.655, 1), ("414", -15.58, 1), ("415", -7.72, -1), ("419", 26.48, -1)): P("curb_number", f"no{no}", no=no, s=x, side=s)          # beside the lowered curb of the driveway, clear of the joints (every 3 m)
    # clippings of two mowers (ours yesterday, Mr. Lindqvist's at nine: he sweeps, nearly), sand of the ants over joints
    P("ground_bits", "clippings", kind="clippings", on="walk", runs=[[7.2, -11.1, 16.2, -11.1, 0, -1, 1700], [22.9, -11.1, 28.6, -11.1, 0, -1, 900], [0.4, -11.1, 4.6, -11.1, 0, -1, 340], [8.4, -12.6, 15.8, -12.6, 0, 1, 650], [-5.6, -12.6, -3.2, -12.6, 0, 1, 210], [-17.0, -11.1, -13.2, -11.1, 0, -1, 60]], clods=[[12.62, -11.31], [26.08, -11.42]], seed=4)
    P("ground_bits", "ants", kind="ants", on="walk", hills=[[4.502, -11.63, 0.021], [4.497, -11.78, 0.012], [13.503, -12.21, 0.026], [28.498, -11.46, 0.018], [-10.501, -11.90, 0.023]], seed=2)
    # street furniture
    zs = lambda x, d: round(float(S.strip_top(x, d, [])), 4)
    P("hydrant", "hydrant", (27.4, -14.05, zs(27.4, 5.05)), 3); P("mailbox", "mailbox", (7.55, -14.22, zs(7.55, 4.88)), -2.5, flag=90); mz = zs(7.55, 4.88); tc, ts = math.cos(math.radians(-2.5)), math.sin(math.radians(-2.5))
    for i, (k, dx, dy, dz, r, *_) in enumerate(MAIL.pile(MAIL.PILE_FLOOR)): P("mail", f"mail_{k}", (round(7.55 + dx * tc - dy * ts, 4), round(-14.22 + dx * ts + dy * tc, 4), round(mz + dz, 5)), r - 2.5, i, kind=k, pile=i)          # as the carrier pushed them in, each sagging over the one below
    for i, (x, s) in enumerate(((-8.6, 1), (25.0, 1), (8.2, -1))): P("street_lamp", f"lamp{i}", (x, S.MID + s * 4.95, zs(x, 4.95)), 0 if s > 0 else 180)
    for i, (x, s) in enumerate(((-29.4, -1), (36.0, -1), (-42.5, 1), (59.0, 1), (76.0, -1), (-60.0, -1))): wx, wy = (float(v) for v in S.bend(x, S.MID + s * 4.95)); P("street_lamp", f"lamp_far{i}", (round(wx, 3), round(wy, 3), zs(0, 4.95)), 0 if s > 0 else 180, lod=1, light=abs(x - 8) < 40)
    # neighbours (cook/FAMILY.md, ext_street): the bin of the Parks across the street is still out since Wednesday, the flag of our mailbox is still up, party sign and cat poster on the lamp posts, the list for the party at the mailbox
    x, y = 2.05, S.MID - 5.02; P("bin_cart", "bin_parks", (x, y, round(float(S.strip_top(x, 5.02, [])) + 0.003, 4)), 171, 8, kind="trash", fill=0)
    P("notice", "party_sign", (25.0, S.MID + 4.95, zs(25.0, 4.95) + 0.62), 4, 1, kind="party", r=0.140, tie=0.0775, foot=0.62); P("notice", "cat_poster", (-8.6, S.MID + 4.95, zs(-8.6, 4.95) + 1.46), 200, 2, kind="cat", r=0.0628)
    P("notice", "party_list", (round(7.55 - 0.2536 * ts, 4), round(-14.22 + 0.2536 * tc, 4), round(mz + 0.695, 4)), 177.5, 3, kind="list")
    P("irrigation", "meter", (3.1, -13.55, zs(3.1, 5.55) - 0.006), 24, kind="meter_lid"); P("irrigation", "cleanout", (4.35, -10.35, round(float(S.ground(4.35, -10.35) + S.uneven(4.35, -10.35)), 4)), 40, kind="cleanout")
