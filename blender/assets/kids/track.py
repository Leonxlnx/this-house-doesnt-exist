"""Wooden train track, same size and joints as small/family_things kind=track (40 mm wide, 12 mm high, grooves 6.5 mm wide with their floor at 8.8 mm, curve radius 0.182 over 45 degrees), so the curve that lies in the living room closes this ring.
kind: straight (length 0.144, also 0.072 and 0.216), curve (arc 45, turns left when one goes from the slot to the peg), ramp (length 0.216, rise +0.048 goes up towards the peg, -0.048 comes down; stands on a pier at its high end).
Origin: middle of the piece on the floor, +Y = the way from the slot end to the peg end. hs.track tells app/src/behaviors/train.js the line: {len, r, arc, rise, z}. place(x, y, heading, piece) -> pose of the piece and the next (x, y, heading) for the layout."""
from kid_common import *
META = {"id": "track", "size": [0.040, 0.144, 0.012], "room": "f2_kid"}
R, ARC, GROOVE, E = 0.182, 45.0, 0.0088, 0.0165
PROFILE = [(-0.0200, 0.0010), (-0.0200, 0.0108), (-0.0190, 0.0118), (-0.0160, 0.0118), (-0.0160, GROOVE), (-0.0095, GROOVE), (-0.0095, 0.0118), (0.0095, 0.0118), (0.0095, GROOVE), (0.0160, GROOVE), (0.0160, 0.0118), (0.0190, 0.0118), (0.0200, 0.0108), (0.0200, 0.0010), (0.0190, 0), (-0.0190, 0)]

def place(x, y, heading, kind="straight", length=0.144, r=R, arc=ARC, **_):
    """heading in degrees (0 = east). Gives ((x, y) of the origin, rot for ctx.place, next x, next y, next heading)."""
    h = RAD(heading)
    if kind != "curve": return (x + math.cos(h) * length / 2, y + math.sin(h) * length / 2), heading - 90, x + math.cos(h) * length, y + math.sin(h) * length, heading
    phi = heading + arc / 2 - 90; a, p = RAD(arc / 2), RAD(phi); loc = lambda s: (r * math.cos(a) - r, s * r * math.sin(a)); W = lambda q: (q[0] * math.cos(p) - q[1] * math.sin(p), q[0] * math.sin(p) + q[1] * math.cos(p)); s, e = W(loc(-1)), W(loc(1)); ox, oy = x - s[0], y - s[1]; return (ox, oy), phi, ox + e[0], oy + e[1], heading + arc

def _piece(ctx, k, root, line, tr, mass, cols):
    """line(t) -> (x, y, z, direction (dx, dy)) for t = 0 .. 1 from the slot to the peg."""
    L = tr["len"]; n = 16 if "arc" in tr else 13 if tr.get("rise") else 2; e = E / L; T = [e] + [t for t in np.linspace(0, 1, n) if t > e * 1.15]; rings = []
    for t in T: x, y, z, (dx, dy) = line(t); rings.append([(x + dy * u, y - dx * u, z + w) for u, w in PROFILE])
    P = [loft("rail", rings, angle=35)]; x, y, z, (dx, dy) = line(0.0); at = lambda f, s: (x + dx * f + dy * s, y + dy * f - dx * s); yaw = math.degrees(math.atan2(dy, dx)) - 90
    for s in (-1, 1): P.append(hl.box("cheek", (0.0122, E, 0.0106), (*at(E / 2, s * 0.0137), z + 0.0056), None, None, 0.0009, 2, (0, 0, yaw))); P.append(hl.box("lip", (0.0054, 0.0052, 0.0106), (*at(0.0026, s * 0.0058), z + 0.0056), None, None, 0.0009, 2, (0, 0, yaw)))
    x, y, z, (dx, dy) = line(1.0); yaw = math.degrees(math.atan2(dy, dx)) - 90; P.append(hl.box("neck", (0.0046, 0.0090, 0.0092), (*at(0.0040, 0), z + 0.0058), None, None, 0.0006, 1, (0, 0, yaw))); P.append(hl.cyl("peg", 0.0056, 0.0092, (*at(0.0112, 0), z + 0.0012), None, None, 0.0009, 18))
    if tr.get("rise"):                                       # pier below the high end and a web with an arch, both 14 mm behind the joint
        hi = 1 if tr["rise"] > 0 else 0; yh = (hi - 0.5) * L; s = 1 if hi else -1; H = abs(tr["rise"]); y0 = yh - s * (0.024 if hi else 0.030); P.append(hl.box("pier", (0.036, 0.022, H + 0.002), (0, y0, (H + 0.002) / 2), None, None, 0.0016, 2, grain="z"))
        U = []
        for f in np.linspace(0.34, 0.86, 10): t = f if hi else 1 - f; q = line(t); U.append((q[1], q[2] + 0.0015))
        web = U + [(y0 - s * 0.009, 0.004), (y0 - s * 0.016, 0.004), (y0 - s * 0.022, H * 0.42), (y0 - s * 0.040, H * 0.62), (y0 - s * 0.066, H * 0.44)]; P.append(hl.extrude("web", [(float(a), float(b)) for a, b in (web if s > 0 else web[::-1])], 0.012, (-0.006, 0, 0), None, None, 0.0008, 1, plane="yz"))
    o = hl.join([bake(p) for p in P], "track"); k.beech(o, k.seed); o.data.transform(Matrix.Translation((0, 0, GAP))); o.data.update(); join_at([o], "track_body", root)
    for c in cols: ctx.col(root, *c)
    return k.prop(root, mass, "wood", "train track", "compound", friction=0.55, track={"z": round(GROOVE + GAP, 5), **tr})

def straight(ctx, k, root, length=0.144, **_): return _piece(ctx, k, root, lambda t: (0.0, (t - 0.5) * length, 0.0, (0.0, 1.0)), {"len": length}, 0.31 * length, [((0.040, length, GROOVE), (0, 0, GROOVE / 2 + GAP))])

def curve(ctx, k, root, r=R, arc=ARC, **_):
    A = RAD(arc)
    def line(t): a = (t - 0.5) * A; return r * math.cos(a) - r, r * math.sin(a), 0.0, (-math.sin(a), math.cos(a))
    # three boxes. The inner corner of the first and last one would stand 0.02 * tan(7.5 deg) = 2.6 mm over the end and lift the next piece: those two are 3 mm shorter at the open end
    C = [((0.040, 2 * r * math.tan(A / 6) * 1.01 - (0.003 if i != 1 else 0), GROOVE), (*line((i + 0.5) / 3 + (1 - i) * 0.0015 / (r * A))[:2], GROOVE / 2 + GAP), (0, 0, math.degrees(((i + 0.5) / 3 - 0.5) * A))) for i in range(3)]; return _piece(ctx, k, root, line, {"len": round(r * A, 5), "r": r, "arc": arc}, 0.31 * r * A, C)

def ramp(ctx, k, root, length=0.216, rise=0.048, **_):
    """Height runs like t * t * (3 - 2 t): level at both ends, 18 degrees in the middle."""
    base = max(0.0, -rise); f = lambda t: base + rise * t * t * (3 - 2 * t); line = lambda t: (0.0, (t - 0.5) * length, f(t), (0.0, 1.0)); C = []; n = 6
    for i in range(n): a, b = i / n, (i + 1) / n; za, zb = f(a), f(b); d = math.hypot(length / n, zb - za); an = math.atan2(zb - za, length / n); C.append(((0.040, d, 0.0080), (0, ((a + b) / 2 - 0.5) * length + math.sin(an) * 0.0040, (za + zb) / 2 + GROOVE - 0.0040 * math.cos(an) + GAP), (math.degrees(an), 0, 0)))
    hi = 1 if rise > 0 else -1; C.append(((0.036, 0.040, abs(rise)), (0, hi * (length / 2 - 0.022), abs(rise) / 2 + GAP))); C.append(((0.040, 0.030, 0.0080), (0, -hi * (length / 2 - 0.015), 0.0040 + GAP))); return _piece(ctx, k, root, line, {"len": length, "rise": rise}, 0.105, C)

build = assembler({"straight": straight, "curve": curve, "ramp": ramp}, "track_")
