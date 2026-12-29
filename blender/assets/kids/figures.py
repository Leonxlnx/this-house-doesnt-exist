"""Plastic dinosaurs of the kind that comes in a bag of twenty, 7 to 13 cm. kind: trex (stands on two feet and the tail), tricer, sauro (long neck), stego. skin 0..2 = moulded pattern (cells dino_a green, dino_b brown, dino_c grey), default by kind.
side=True: it has fallen over and lies on its flank. Origin under the middle, nose to -Y. Props, hull."""
from kid_common import *
META = {"id": "figures", "size": [0.05, 0.12, 0.07], "room": "f2_kid"}

def _done(k, root, o, extra, name, skin, side, mass):
    k.scrap(o, "dino_" + "abc"[skin % 3], 0.090); P = [o] + extra
    if side: o = bake(hl.join([bake(p) for p in P], name)); o.data.transform(Matrix.Rotation(RAD(90), 4, "Y")); o.data.update(); rest(o); center(o); P = [o]
    return k.one(root, P, "dinosaur", mass, "plastic", name)
def _eyes(k, T, x, y, z, r=0.0011): return [k.c(blob("eye", r, stick(T, (s * 0.05, y, z), (-s, 0, 0)), 6), "kblack") for s in (-1, 1)]
def _tip(k, a, b, r, col="kcream"): a, b = Vector(a), Vector(b); return k.c(hl.sweep("horn", [tuple(a), tuple(a.lerp(b, 0.55)), tuple(b)], hl.circle(r, 7), scale=[1, 0.62, 0.12]), col)

def trex(ctx, k, root, skin=0, side=False, **_):
    E = [((0, 0.002, 0.044), (0.0125, 0.0200, 0.0150)), ((0, -0.017, 0.054), (0.0100, 0.0120, 0.0120)), ("limb", [((0, -0.018, 0.058), 0.0085), ((0, -0.028, 0.068), 0.0075), ((0, -0.034, 0.074), 0.0082)]), ((0, -0.044, 0.0735), (0.0072, 0.0120, 0.0062)), ("limb", [((0, 0.014, 0.042), 0.0105), ((0.002, 0.034, 0.028), 0.0070), ((0.006, 0.052, 0.013), 0.0044), ((0.012, 0.066, 0.0035), 0.0026)])]
    for s in (-1, 1): E += [((s * 0.0105, 0.002, 0.034), (0.0068, 0.0110, 0.0125)), ("limb", [((s * 0.0120, 0.004, 0.026), 0.0052), ((s * 0.0125, 0.008, 0.013), 0.0036), ((s * 0.0125, 0.004, 0.0040), 0.0036)]), ((s * 0.0130, -0.003, 0.0028), (0.0056, 0.0092, 0.0028)), ("limb", [((s * 0.0085, -0.024, 0.050), 0.0024), ((s * 0.0105, -0.030, 0.045), 0.0019), ((s * 0.0090, -0.034, 0.046), 0.0016)])]
    o = grow("trex", E, 0.0017, 3, 1700, 0.5); T = tree(o); X = _eyes(k, T, 0, -0.039, 0.0772); X.append(k.c(hl.box("mouth", (0.0150, 0.0150, 0.0006), (0, -0.0480, 0.0722), None, None, 0, 1, (4, 0, 0)), "kdark")); return _done(k, root, o, X, "tyrannosaurus", skin, side, 0.026)

def tricer(ctx, k, root, skin=1, side=False, **_):
    E = [((0, 0.006, 0.027), (0.0165, 0.0260, 0.0150)), ((0, -0.028, 0.027), (0.0105, 0.0130, 0.0098)), ((0, -0.041, 0.022), (0.0060, 0.0080, 0.0062)), ((0, -0.021, 0.036), (0.0165, 0.0038, 0.0125), (-32, 0, 0)), ("limb", [((0, 0.028, 0.026), 0.0085), ((0.003, 0.044, 0.016), 0.0050), ((0.008, 0.056, 0.008), 0.0026)])]
    for s in (-1, 1):
        for y in (-0.010, 0.020): E.append(("limb", [((s * 0.0115, y, 0.020), 0.0062), ((s * 0.0130, y + 0.001, 0.0100), 0.0050), ((s * 0.0130, y, 0.0046), 0.0052)]))
    o = grow("tricer", E, 0.0017, 3, 1700, 0.5); press(o, 0.0008); T = tree(o); X = _eyes(k, T, 0, -0.033, 0.0300); X += [_tip(k, (s * 0.0060, -0.0310, 0.0340), (s * 0.0085, -0.0530, 0.0470), 0.0024) for s in (-1, 1)] + [_tip(k, (0, -0.0450, 0.0265), (0, -0.0520, 0.0340), 0.0020)]; return _done(k, root, o, X, "triceratops", skin, side, 0.031)

def sauro(ctx, k, root, skin=2, side=False, **_):
    E = [((0, 0.004, 0.036), (0.0165, 0.0260, 0.0170)), ("limb", [((0, -0.018, 0.042), 0.0100), ((0, -0.032, 0.058), 0.0068), ((0.001, -0.040, 0.078), 0.0052), ((0.002, -0.046, 0.094), 0.0048)]), ((0.002, -0.054, 0.0965), (0.0046, 0.0085, 0.0044)), ("limb", [((0, 0.026, 0.036), 0.0105), ((-0.003, 0.046, 0.022), 0.0060), ((-0.010, 0.064, 0.010), 0.0036), ((-0.021, 0.076, 0.0040), 0.0020)])]
    for s in (-1, 1):
        for y in (-0.012, 0.020): E.append(("limb", [((s * 0.0110, y, 0.026), 0.0068), ((s * 0.0125, y + 0.0015, 0.0130), 0.0054), ((s * 0.0125, y, 0.0052), 0.0058)]))
    o = grow("sauro", E, 0.0018, 3, 1700, 0.5); press(o, 0.0008); T = tree(o); return _done(k, root, o, _eyes(k, T, 0, -0.054, 0.0985, 0.0009), "brachiosaurus", skin, side, 0.034)

def stego(ctx, k, root, skin=0, side=False, **_):
    E = [((0, 0.002, 0.029), (0.0130, 0.0270, 0.0165)), ("limb", [((0, -0.022, 0.024), 0.0085), ((0, -0.036, 0.016), 0.0052), ((0, -0.045, 0.0125), 0.0044)]), ("limb", [((0, 0.022, 0.030), 0.0095), ((0.002, 0.040, 0.026), 0.0055), ((0.005, 0.058, 0.024), 0.0028)])]
    for s in (-1, 1): E += [("limb", [((s * 0.0100, 0.016, 0.020), 0.0066), ((s * 0.0110, 0.017, 0.0100), 0.0048), ((s * 0.0110, 0.015, 0.0046), 0.0050)]), ("limb", [((s * 0.0095, -0.014, 0.016), 0.0050), ((s * 0.0108, -0.014, 0.0046), 0.0045)])]
    o = grow("stego", E, 0.0017, 3, 1600, 0.5); press(o, 0.0008); T = tree(o); X = _eyes(k, T, 0, -0.045, 0.0145, 0.0009)
    for i, y in enumerate((-0.026, -0.014, -0.001, 0.012, 0.025, 0.037)):
        q = (0.0060, 0.0085, 0.0105, 0.0100, 0.0078, 0.0052)[i]; h = stick(T, ((-1) ** i * 0.0022, y, 0.08), (0, 0, -1)); p = hl.extrude("plate", [(-q * 0.62, -0.0022), (q * 0.62, -0.0022), (q * 0.95, q * 0.85), (0.1 * q, q * 1.9), (-q * 0.85, q * 0.8)], 0.0014, (h[0] - 0.0007, 0, h[2]), None, None, 0.0003, 1, plane="yz"); bake(p); p.data.transform(Matrix.Translation((0, y, 0))); p.data.update(); X.append(k.c(p, "korange"))
    X += [_tip(k, (0.0045, 0.0540, 0.0250), (0.0045 + s * 0.0100, 0.0580 + 0.002 * s, 0.0330), 0.0013) for s in (-1, 1)]; return _done(k, root, o, X, "stegosaurus", skin, side, 0.028)

build = assembler({"trex": trex, "tricer": tricer, "sauro": sauro, "stego": stego}, "dino_")
