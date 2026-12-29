"""Our lot: lawn with trimmed edges, driveway, front walk, patio, stoop and stepping stones, bins, hose and sprinkler. World metres. Heights and rectangles: blender/assets/outside/site_common.py."""
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PACK = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "outside"))
if PACK not in sys.path: sys.path.insert(0, PACK)
import site_common as S

BINS = ((23.65, 2.55, -88, "trash", 0.62, 3), (23.66, 3.42, -94, "recycle", 0.75, 5))
TAP = (5.42, 12.014, 0.194)                              # thread of the back tap (hose_bib_back of the exterior)
SPRINKLER = (1.25, 18.55)

def beds():
    """Outlines of the beds and places of the trunks of topic green, so that no blade of grass grows through mulch or bark."""
    class Rec:
        def __init__(s): s.beds, s.trunks = [], []
        def place(s, asset, at=(0, 0, 0), rot=0, id=None, params=None, **k):
            p = params or {}
            if asset == "green/bed": s.beds.append([[round(at[0] + a, 2), round(at[1] + b, 2)] for a, b in p["outline"]])
            elif asset == "green/tree" and p.get("lod", 0) < 2: s.trunks.append([round(at[0], 2), round(at[1], 2), 0.42])
            elif asset == "green/hedge": s.trunks.append([round(at[0], 2), round(at[1], 2), 0.55])
    r = Rec()
    for f in (os.path.join(HERE, "green.py"), os.path.join(HERE, "..", "ext_street_parts", "green.py")):
        try: _load(f, "green_part_rec").place(r)
        except Exception as e: print("site: beds of", f, "not readable:", repr(e))
    return r.beds, r.trunks

def place(ctx):
    P = lambda a, id, at=(0, 0, 0), rot=0, seed=0, **p: ctx.place("outside/" + a, at=at, rot=rot, id="y_" + id, params=p, seed=seed)
    g = lambda x, y: round(float(S.ground(x, y) + S.uneven(x, y)), 4)
    P("driveway", "driveway"); P("front_walk", "walk", part="walk"); P("front_walk", "stoop", part="stoop"); P("front_walk", "stones", part="stones"); P("patio", "patio")
    drive, walk, patio, stoop = [*S.DRIVE, -11.1, S.DRIVE_Y + 0.02], [*S.WALK, -11.1, S.WALK_Y + 0.02], [*S.PATIO], [*S.STOOP]; side = [-400, 400, -12.6, -11.1]; house = [list(r) for r in S.HOUSE]; x0, x1, y0, y1 = S.LOT; y1 += 0.6; pad = [23.36, 24.16, 6.80, 7.60]
    L = (("front_w", [x0, 11.0, y0, 1.0], 36, [walk, side], house, 70, 11, 1), ("front_e", [11.0, x1, y0, 1.0], 36, [drive, side], house, 70, 8, 2), ("back_w", [x0, 11.0, 1.0, y1], 0, [patio], house, 60, 12, 3), ("back_e", [11.0, x1, 1.0, y1], 0, [drive, patio, stoop], [*house, pad], 60, 10, 4))
    for n, r, lanes, holes, cut, fringe, clouds, seed in L: P("lawn", "lawn_" + n, rect=r, holes=holes, cut=cut, lanes=lanes, fringe=fringe, clouds=clouds, seed=seed)
    for x, y, r, k, f, s in BINS: P("bin_cart", "bin_" + k, (x, y, round(float(S.ground(x, y)) - 0.002, 4)), r, s, kind=k, fill=f)
    # Mark mowed yesterday ("mow before Sat"): what flew over the edges and nobody swept. Not on the chalk, not evenly
    x0, x1 = S.DRIVE; w0, w1 = S.WALK
    P("ground_bits", "clippings_drive", kind="clippings", on="drive", runs=[[x1, -10.6, x1, -5.6, -1, 0, 980], [x1, -3.4, x1, -0.6, -1, 0, 260], [x0, -4.9, x0, -1.2, 1, 0, 760], [x0, -10.9, x0, -8.4, 1, 0, 220]], clods=[[22.06, -8.72], [17.02, -3.12]], seed=1)
    P("ground_bits", "clippings_walk", kind="clippings", on="path", runs=[[w0, -10.4, w0, -4.6, 1, 0, 680], [w1, -8.8, w1, -6.2, -1, 0, 430]], clods=[[5.21, -8.03]], seed=2)
    P("ground_bits", "clippings_patio", kind="clippings", on="patio", runs=[[6.4, 16.55, 13.9, 16.55, 0, -1, 820], [4.9, 13.4, 4.9, 16.2, 1, 0, 300]], clods=[[10.72, 16.31]], seed=3)
    P("ground_bits", "damp_hose", kind="damp", on="patio", spots=[[5.72, 12.72, 1.05, 0.74, 24]])          # the coil still drips
    # hose: down the wall from the tap, thrown into a coil on the patio, over its west edge, in two lazy bends to the sprinkler
    ox, oy = TAP[0], 12.0; sx, sy = SPRINKLER; sr = -65; end = _inlet(sx, sy, sr); rel = lambda x, y: [round(x - ox, 4), round(y - oy, 4)]; path = [rel(5.50, 12.200), rel(5.60, 12.285), ["coil", round(5.66 - ox, 3), round(12.66 - oy, 3), 0.27, 3, -1.25, 0.95], rel(5.42, 13.16), rel(5.10, 13.70), rel(5.17, 14.45), rel(5.03, 15.30), rel(4.62, 16.05), rel(3.85, 16.55), rel(3.20, 17.25), rel(2.98, 18.05), rel(2.62, 18.68), rel(2.10, 18.90), *[rel(*p) for p in end]]
    P("garden_hose", "hose", (ox, oy, 0), 0, 5, start=[[0, TAP[1] - oy, TAP[2]], [0, 0.032, TAP[2] - 0.040], [0.002, 0.058, 0.070], [0.006, 0.078, -0.010], [0.020, 0.112, -0.088]], path=path, origin=[ox, oy, 0])
    P("sprinkler", "sprinkler", (sx, sy, g(sx, sy) + 0.006), sr, 0, hose="hose_bib_back")
    # pop-up heads of the irrigation; the last four are the ones life_garden.js lets run at six and at half past eight
    HEADS = ((-5.55, -10.72, 30), (4.62, -10.80, 80), (10.9, -10.78, 200), (16.40, -10.74, 10), (22.85, -10.80, 120), (4.55, -4.35, 300), (16.42, -5.30, 20), (28.4, -10.7, 60), (-2.6, -6.4, 0), (11.6, -7.2, 90), (2.6, 19.4, 40), (12.4, 20.2, 130)); VALVES = (24.35, 0.15, 86)
    for i, (x, y, r) in enumerate(HEADS): P("irrigation", f"head{i}", (x, y, g(x, y) + 0.001), r, kind="head")
    P("irrigation", "valves", (*VALVES[:2], g(*VALVES[:2]) + 0.002), VALVES[2], kind="valve_box")
    B, T = beds(); rects = [drive, walk, patio, stoop, pad, side, *house]; bare, lying = small_things(); discs = [*T, *bare, *[[x, y, 0.062] for x, y, _ in HEADS], [27.55, -10.35, 0.12]]; lid = _corners(*VALVES, 0.43 + 0.024, 0.30 + 0.024); pad = _corners(30.60, -10.00, 1.5, 1.16, 1.10);          # nothing grows through a lid: 12 mm of soil round it, and round every head. The cable box and the pad of the transformer stand where the two small_out.py put them
    pressed = [*lying, [sx, sy, 0.16], *[[x, y, 0.27] for x, y in S.STONES], *[[x, y, 0.40] for x, y, *_ in BINS], [27.76, -13.86, 0.15]]          # the last one: the lost shoe in the strip, no blade grows out of it
    street = _load(os.path.join(HERE, "..", "ext_street_parts", "site.py"), "street_site"); near = [c for c in street.driveways()[1] if c[1] > -13 and c[0] < 35]; aprons = [[[street.flare(c)[0], -14.6], [street.flare(c)[1], -14.6], [c[1], -12.6], [c[0], -12.6]] for c in near]; pieces = [(r, lanes, seed) for _, r, lanes, *_, seed in L] + list(street.LAWNS.values())
    dry = [c for _, r, _, holes, cut, _, n, seed in L for c in S.lawn_clouds(r, seed, n, [*holes, *cut])] + [c for n, k in street.CLOUDS.items() for c in S.lawn_clouds(street.LAWNS[n][0], street.LAWNS[n][2], k, street.WALK_N)]
    P("lawn_field", "lawn_field", clouds=dry, rects=[[round(float(v), 3) for v in r] for r in [*rects, [-400, 400, -15.0, -14.6], *beside_us()]], polys=[*B, *aprons, lid, pad], discs=[*discs, *street_things(street)], pressed=pressed, regions=[[*r, lanes, *S.lawn_offset(r, seed)] for r, lanes, seed in pieces], cuts=[list(street.flare(c)) for c in near], area=[-22.0, 40.4, -14.6, 26.6])

def beside_us():
    """The front lawns of the two neighbours get standing grass too, up to 3 m before their houses: rectangles that stay free, from homes_lots.json."""
    out = [[-400, S.LOT[0] - 0.15, -3.0, 400], [S.LOT[1] + 0.15, 400, -3.0, 400]]
    try: lots = json.load(open(os.path.join(HERE, "..", "ext_street_parts", "homes_lots.json"), encoding="utf-8"))["lots"]
    except Exception as e: print("site: lots of the neighbours not readable:", repr(e)); return out
    return out + [[q[0] - 0.05, q[1] + 0.05, -11.1, -2.9] for l in lots if l.get("side") == "north" and -30 < l["s"] < 45 for q in (l.get("drive"), l.get("path")) if q]
def small_things():
    """What the topics outside_small and yard have put into the grass: [x, y, radius], first the bare soil (fire pit, pool, tee, hoop, below the swings), then what only presses the grass down."""
    bare, out = [], []
    for f, name in (("small_out.py", "yard_small_rec"), ("yard.py", "yard_things_rec")):
        try:
            m = _load(os.path.join(HERE, f), name); soil = [q[:2] for q in (getattr(m, n, None) for n in ("PIT", "POOL", "TEE", "HOOP")) if q] + [[x, y + s * 0.22] for x, y in getattr(m, "_sw", ()) for s in (-1, 1)]
            for d in m.DISCS: (bare if any(abs(d[0] - a) + abs(d[1] - b) < 0.004 for a, b in soil) else out).append([round(float(v), 3) for v in d[:3]])
        except Exception as e: print("site: DISCS of", f, "not readable:", repr(e))
    return bare, out
def street_things(street):
    """What stands in the planting strip and in the lawn along the street: [x, y, radius]."""
    class Rec:
        def __init__(s): s.out = []
        def place(s, asset, at=(0, 0, 0), **k):
            r = {"outside/street_lamp": 0.24, "outside/hydrant": 0.19, "outside/mailbox": 0.09, "outside/irrigation": {"meter_lid": 0.18, "cleanout": 0.078}.get((k.get("params") or {}).get("kind"), 0.19)}.get(asset)
            if r: s.out.append([round(at[0], 2), round(at[1] + (0.21 if asset.endswith("mailbox") else 0), 2), r])         # the post of the mailbox stands behind its box
    r = Rec(); street.place(r); return r.out
def _corners(x, y, deg, w, d):
    """A turned rectangle as four points."""
    import math; c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return [[round(x + a * c - b * s, 3), round(y + a * s + b * c, 3)] for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
def _load(path, name): spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def _inlet(x, y, rot):
    """Two last points of the hose, so that it meets the inlet of the sprinkler straight on."""
    import math; c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); return [(round(x - s * d, 4), round(y + c * d, 4)) for d in (0.55, 0.34, 0.214)]
