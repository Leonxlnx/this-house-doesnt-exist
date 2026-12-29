"""Jars with dry goods. A set: jar (with its filling) and lid are two loose things; the lid lies on it, so it can be lifted off. Origin: middle of the base.
kind: clip (1.5 l, glass lid and rubber ring, wire clip), mason (pint, screw band), wood_s, canister, wood_l, tall (glass cylinder with a beech lid), ceramic (stoneware, nothing to see inside; what = tin colour of the glaze).
what = rice | beans | lentils | oats | penne | coffee | sugar | flour | chips | popcorn | almonds | brown; full = 0..1; label = name of a handwritten tape ("rice", "flour", "sugar", "oats", "coffee", "penne", "popcorn", "chips") or None;
lid = True (on), False (none: place kind="lid" with of=<kind> somewhere else). scoop=True leaves a small steel scoop standing in the goods (wide jars)."""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "storage_jar", "size": [0.12, 0.12, 0.20], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math
KG = {"rice": 0.85, "beans": 0.80, "lentils": 0.85, "oats": 0.40, "penne": 0.38, "coffee": 0.38, "sugar": 0.85, "flour": 0.58, "chips": 0.66, "popcorn": 0.80, "almonds": 0.60, "brown": 0.72}          # kg per litre
LID_T = {"clip": 0.0235, "band": 0.0150, "wood": 0.0200, "ceramic": 0.0220}                             # what a lid adds above the rim of the glass

def glass(k, r, h, t=0.0030, floor=0.0060, neck=None):
    """Closed skin of a jar: outside up, rim, inside down. neck = (radius, height) of a narrower mouth."""
    rb = r - 0.0060
    if neck: rn, hn = neck; out = [(0, 0.0014), (rb * 0.55, 0.0014), (rb * 0.86, 0), (rb, 0), (r - 0.0014, 0.0022), (r, 0.0070), (r, h - hn - 0.0160), (r - 0.0016, h - hn - 0.0090), (rn + 0.0012, h - hn - 0.0010), (rn, h - hn + 0.0010), (rn, h - 0.0010), (rn - 0.0008, h)]; ins = [(rn - t + 0.0006, h), (rn - t, h - 0.0010), (rn - t, h - hn), (r - t - 0.0016, h - hn - 0.0110), (r - t, h - hn - 0.0180), (r - t, floor + 0.0060), (r - t - 0.0050, floor), (0, floor)]
    else: out = [(0, 0.0014), (rb * 0.55, 0.0014), (rb * 0.86, 0), (rb, 0), (r - 0.0014, 0.0022), (r, 0.0070), (r, h - 0.0010), (r - 0.0008, h)]; ins = [(r - t + 0.0008, h), (r - t, h - 0.0010), (r - t, floor + 0.0060), (r - t - 0.0050, floor), (0, floor)]
    return hl.lathe("glass", out + ins, mat=k.m("k_glass_thin"), n=44)

def lid_parts(k, kind, seed=0):
    """Lid with its underside collar at z = 0 upwards; `rest` = height of the face that lies on the rim."""
    d = S.JARS[kind]; r = d["r"]; t = 0.0030; ri = r - t
    if d["lid"] == "wood":
        a = hl.lathe("top", [(0, 0.0080), (r + 0.0006, 0.0080), (r + 0.0016, 0.0092), (r + 0.0016, 0.0195), (r + 0.0002, 0.0212), (r - 0.0014, 0.0216), (0, 0.0216)], n=44); b = hl.lathe("plug", [(0, 0.0), (ri - 0.0026, 0.0), (ri - 0.0018, 0.0008), (ri - 0.0018, 0.0082), (0, 0.0082)], n=36); k.wood(a, "beech", "x"); k.wood(b, "beech", "x"); g = k.c(hl.lathe("seal", [(ri - 0.0030, 0.0034), (ri - 0.0007, 0.0040), (ri - 0.0007, 0.0052), (ri - 0.0030, 0.0058), (ri - 0.0030, 0.0034)], n=36), "offwhite"); return [a, b, g], 0.0080, [(ri - 0.0012, 0.0, 0.0080), (r + 0.0014, 0.0080, 0.0216)], 0.012 + 700 * math.pi * r * r * 0.0136
    if d["lid"] == "band":
        rn = 0.0360; band = hl.lathe("band", [(rn - 0.0040, 0.0148), (rn + 0.0012, 0.0148), (rn + 0.0024, 0.0138), (rn + 0.0024, 0.0008), (rn + 0.0030, 0.0), (rn + 0.0012, 0.0), (rn + 0.0012, 0.0132), (rn - 0.0040, 0.0136), (rn - 0.0040, 0.0148)], mat=k.m("k_brass") if seed % 3 == 1 else k.satin(), n=44); disc = hl.lathe("disc", [(0, 0.0126), (rn + 0.0008, 0.0126), (rn + 0.0008, 0.0134), (rn - 0.0070, 0.0140), (0, 0.0140)], mat=k.steel(), n=36); return [band, disc], 0.0126, [(rn + 0.0026, 0.0122, 0.0148)], 0.019
    if d["lid"] == "clip":
        gl = hl.lathe("lid", [(0, 0.0040), (ri - 0.0050, 0.0040), (ri - 0.0022, 0.0), (ri - 0.0012, 0.0008), (ri - 0.0012, 0.0048), (r - 0.0002, 0.0052), (r + 0.0010, 0.0066), (r + 0.0006, 0.0110), (r - 0.0060, 0.0160), (r - 0.0200, 0.0182), (0, 0.0186)], mat=k.m("k_glass_thin"), n=44); ring = k.c(hl.lathe("rubber", [(ri - 0.0008, 0.0030), (r + 0.0026, 0.0030), (r + 0.0030, 0.0040), (r + 0.0026, 0.0050), (ri - 0.0008, 0.0050), (ri - 0.0008, 0.0030)], n=40), "rust"); tab = k.c(hl.box("tab", (0.013, 0.013, 0.0022), (0, r + 0.0070, 0.0040), k.sheet, None, 0.0006), "rust"); st = k.steel()
        w = [hl.tube("wire", [(-0.030, 0, 0.0195), (-0.018, 0, 0.0218), (0.018, 0, 0.0218), (0.030, 0, 0.0195), (r + 0.0045, 0, 0.0090), (r + 0.0045, 0, -0.0160)], 0.0011, mat=st, n=6, fillet=0.006), hl.tube("wire", [(-0.030, 0, 0.0195), (-r - 0.0045, 0, 0.0090), (-r - 0.0045, 0, -0.0160)], 0.0011, mat=st, n=6, fillet=0.006), hl.tube("latch", [(r + 0.0046, -0.012, -0.0160), (r + 0.0046, 0.012, -0.0160), (r + 0.0075, 0.010, -0.0400), (r + 0.0085, 0.0, -0.0440), (r + 0.0075, -0.010, -0.0400)], 0.0011, mat=st, n=6, closed=True)]
        return [gl, ring, tab] + w, 0.0030, [(ri - 0.0012, 0.0, 0.0050), (r + 0.0024, 0.0030, 0.0186)], 0.165
    a = hl.lathe("top", [(0, 0.0050), (ri - 0.0060, 0.0050), (ri - 0.0030, 0.0), (ri - 0.0016, 0.0008), (ri - 0.0016, 0.0076), (r + 0.0004, 0.0080), (r + 0.0014, 0.0092), (r + 0.0008, 0.0120), (r - 0.0100, 0.0178), (0.0150, 0.0222), (0.0095, 0.0240), (0.0088, 0.0270), (0.0135, 0.0318), (0.0142, 0.0345), (0.0110, 0.0375), (0, 0.0384)], mat=k.m("k_stoneware"), n=44); return [a], 0.0080, [(ri - 0.0018, 0.0, 0.0080), (r + 0.0012, 0.0080, 0.0200), (0.0140, 0.0200, 0.0384)], 0.21

def lid(ctx, k, root, kind, at, turn=0.0, jar=None):
    P, rest, cols, mass = lid_parts(k, kind, k.seed); e = root if at is None else hl.empty("lid", at, root, (0, 0, turn)); d = S.JARS[kind]; lift = 0.0
    if at is None: lift = max(0.0, G - cw.low([cw.bake(o) for o in P])) if d["lid"] == "clip" else G
    o = k.body(e, P, "lid"); o.location = (0, 0, lift)
    for r, a, b in cols: k.hull(e, pts=[(r * x, r * y, z + lift) for z in (a, b) for x, y in hl.circle(1.0, 16)])
    if d["lid"] == "clip": q = d["r"]; ctx.col(e, (0.0060, 0.026, 0.0440), (q + 0.0068, 0, -0.0225 + lift)); ctx.col(e, (0.0024, 0.0030, 0.0180), (-q - 0.0046, 0, -0.0075 + lift))          # latch and wire hang beside the glass; without them the lid would sink into a table
    if d["lid"] == "band":
        for i in range(4): a = math.radians(45 + 90 * i); ctx.col(e, (0.0018, 0.0220, 0.0122), (0.0382 * math.cos(a), 0.0382 * math.sin(a), 0.0061 + lift), (0, 0, 45 + 90 * i))          # skirt around the neck (0.036): the lid stays on its jar, and stands on the skirt when it lies alone
    k.done(e, round(mass, 3), {"wood": "wood", "band": "metal_thin", "clip": "glass"}.get(d["lid"], "ceramic"), "jar lid", "compound", **({"lid_for": jar} if jar else {})); return rest

def build(ctx, seed=0, kind="canister", what="flour", full=0.7, label=None, lid_on=True, of="canister", scoop=False, glaze="k_stoneware"):
    k = cw.Kit(ctx, seed)
    if kind == "lid": root = ctx.root("jar_lid"); lid(ctx, k, root, of, None); return root
    d = S.JARS[kind]; root = ctx.root("jar_" + kind); r, H = d["r"], d["h"]; h = H - LID_T[d["lid"]] + (0.0009 if d["lid"] == "band" else 0.0); j = hl.empty("jar", (0, 0, 0), root); P = []; t, floor = 0.0030, 0.0060; ri = r - t
    if kind == "ceramic":
        prof = [(0, 0.0012), (r - 0.0200, 0.0012), (r - 0.0150, 0), (r - 0.0070, 0), (r - 0.0020, 0.0030), (r, 0.0120), (r + 0.0006, h * 0.5), (r, h - 0.0010), (r - 0.0010, h), (ri - 0.0014, h), (ri - 0.0022, h - 0.0012), (ri - 0.0020, h * 0.5), (ri - 0.0040, floor + 0.006), (ri - 0.0100, floor), (0, floor)]; P.append(hl.lathe("jar", prof, mat=ctx.mat(glaze), n=48)); mass = 0.74; full = 0.0; shell = ([(0, 0), (r - 0.007, 0), (r, 0.012), (r, h)], [(ri, h), (ri - 0.004, 0.012), (0, floor)])
    else: P.append(glass(k, r, h, t, floor, (0.0360, 0.0150) if d["lid"] == "band" else None)); mass = 2500 * (2 * math.pi * r * h * t + math.pi * r * r * floor) * 0.94; shell = ([(0, 0), (r - 0.006, 0), (r, 0.007), (r, h)] if d["lid"] != "band" else [(0, 0), (r - 0.006, 0), (r, 0.007), (r, h - 0.0240), (0.0348, h - 0.0145), (0.0348, h)], [(ri, h), (ri, 0.012), (0, floor)])
    if full > 0:
        top = h - (0.034 if d["lid"] == "band" else 0.014); z1 = floor + 0.0003 + (top - floor) * full; powder = what in ("flour", "sugar", "brown"); P.append(k.fill("goods", what, ri - 0.0003, floor + 0.0003, z1, 32, ri - 0.0048, k.r.uniform(-0.004, 0.006) if not powder else k.r.uniform(-0.006, 0.002), k.r.uniform(-0.006, 0.006), seed)); mass += 1000 * math.pi * ri * ri * (z1 - floor) * KG[what]
        if scoop:                                                  # short round scoop, two thirds in the goods, handle leans on the glass
            a = [(0, 0.0), (0.0150, 0.0), (0.0170, 0.0020), (0.0170, 0.0400), (0.0162, 0.0400), (0.0162, 0.0026), (0.0146, 0.0008), (0, 0.0008)]; s = hl.lathe("scoop", a, mat=k.steel(), n=22); q = cw.bar("scoop", [(0.0168, 0, 0.0370), (0.0190, 0, 0.0520), (0.0200, 0, 0.0830)], [0.0140, 0.0100, 0.0130], 0.0014, k.steel(), up=(1, 0, 0), n=10, p=4, round_ends=(0, 1)); w = k.r.uniform(0, 360); [cw.rot(o, y=14, z=w, at=(0, 0, z1 - 0.024)) for o in (s, q)]; P += [s, q]; mass += 0.045
    if label:                                                      # tape, put on by hand: not level, not centred
        a = 0.0195 if r > 0.045 else 0.0165; w = math.degrees(0.0780 * a / 0.0195 / r); z = h * k.r.uniform(0.52, 0.66); m = 14; mid = -90 + k.r.uniform(-9, 9); tl = k.r.uniform(-0.0018, 0.0018); V = [[((r + 0.00018) * math.cos(cw.RAD(mid + w * (i / m - 0.5))), (r + 0.00018) * math.sin(cw.RAD(mid + w * (i / m - 0.5))), z + a * (q - 0.5) + tl * (2 * i / m - 1)) for i in range(m + 1)] for q in (0, 1)]; o = cw.sheet("tape", V, None); lv, lf, lt, n = cw.loops(o); u0, v0, u1, v1 = cw.sh.RECT["tape_" + label]; k._sheet(o); uv = np.stack([u0 + (lv % (m + 1)) / m * (u1 - u0), v0 + (lv // (m + 1)) * (v1 - v0)], 1); P.append(cw.uv_set(o, uv))
    o = k.body(j, P, "jar"); o.location = (0, 0, G); k.cols_round(j, shell, *((12, 0.0040) if d["lid"] != "band" else (10, 0.0036)), tiers=None if d["lid"] != "band" else ((0.05, 0.78), (0.885, 1.0)))
    if full > 0: c = hl.cyl("col_goods", ri - 0.0015, z1 - floor, (0, 0, floor + G), None, j, 0, 12); c.display_type = "WIRE"; c.hide_render = True; ctx.hs(c, {"collider": "hull"})
    k.done(j, round(mass, 3), "ceramic" if kind == "ceramic" else "glass", "stoneware jar" if kind == "ceramic" else "empty jar" if full <= 0 else "jar of " + {"chips": "chocolate chips", "brown": "brown sugar", "coffee": "coffee beans", "penne": "pasta"}.get(what, what), "compound", breakable=True, uses=False, com=[0, 0, round(h * (0.30 + 0.12 * full), 4)])          # uses: its lid is a loose thing already, nothing to unscrew
    if lid_on: rest = {"wood": 0.0080, "band": 0.0126, "clip": 0.0030, "ceramic": 0.0080}[d["lid"]]; lid(ctx, k, root, kind, (0, 0, G + h + 0.0004 - rest), k.r.uniform(-40, 40))
    return root
