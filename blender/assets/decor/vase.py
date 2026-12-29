"""Vases, six forms that living/vessel does not have, all with a real inside. kind: bottle (old green medicine bottle, 19 cm) | jug (ochre glaze, one handle, 20) | bud (teal, 12) | ribbed (white, 21) | belly (raw clay, 25) | cylinder (speckled, pressed in at one side by a thumb, 17).
stems: None | euca (dried eucalyptus) | grass (dry grass) | twig (one bare twig); count, length (metres above the rim). One prop with its stems. HEIGHT[kind] = rim. Origin: base, middle."""
from decor_common import *
META = {"id": "vase", "size": [0.15, 0.13, 0.20], "room": "f2_hall"}
# outer profile (r, z) from the foot to the rim, wall, material, mass
FORM = {"bottle": ([(0.0330, 0.0), (0.0365, 0.0030), (0.0370, 0.0090), (0.0370, 0.1060), (0.0355, 0.1160), (0.0280, 0.1270), (0.0170, 0.1340), (0.0130, 0.1420), (0.0125, 0.1700), (0.0125, 0.1740), (0.0165, 0.1755), (0.0168, 0.1860), (0.0155, 0.1890)], 0.0030, "decor_glass_green", 0.24),
        "jug": ([(0.0440, 0.0), (0.0470, 0.0040), (0.0580, 0.0300), (0.0680, 0.0660), (0.0685, 0.0920), (0.0590, 0.1240), (0.0440, 0.1500), (0.0385, 0.1700), (0.0410, 0.1880), (0.0455, 0.1990)], 0.0046, "decor_glaze_ochre", 0.62),
        "bud": ([(0.0210, 0.0), (0.0240, 0.0030), (0.0340, 0.0160), (0.0390, 0.0330), (0.0350, 0.0520), (0.0210, 0.0680), (0.0115, 0.0800), (0.0098, 0.0960), (0.0120, 0.1120), (0.0160, 0.1190)], 0.0032, "decor_glaze_teal", 0.16),
        "ribbed": ([(0.0400, 0.0), (0.0430, 0.0030), (0.0460, 0.0200), (0.0490, 0.0700), (0.0500, 0.1200), (0.0470, 0.1680), (0.0420, 0.1980), (0.0415, 0.2080)], 0.0048, "liv_ceramic_white", 0.66),
        "belly": ([(0.0480, 0.0), (0.0520, 0.0040), (0.0820, 0.0440), (0.0980, 0.0880), (0.0960, 0.1300), (0.0740, 0.1720), (0.0460, 0.2000), (0.0330, 0.2160), (0.0320, 0.2300), (0.0390, 0.2460), (0.0420, 0.2500)], 0.0056, "liv_ceramic_clay", 1.25),
        "cylinder": ([(0.0440, 0.0), (0.0475, 0.0035), (0.0480, 0.0400), (0.0475, 0.1000), (0.0480, 0.1500), (0.0490, 0.1680)], 0.0050, "ceramic_speckled", 0.70)}
HEIGHT = {k: v[0][-1][1] for k, v in FORM.items()}

def _stem(k, kind, i, n, h, rm, rb, zf, L):
    """One stem from the floor of the vase over the inner edge of the mouth: base opposite to the side it leans to."""
    r = k.r; a = 2 * math.pi * (i + 0.30 + r.uniform(-0.22, 0.22)) / n + 0.7; d = Vector((math.cos(a), math.sin(a), 0)); L = L * r.uniform(0.66, 1.08); lean = r.uniform(0.16, 0.42); w = 0.0016; q = max(rm - 0.0035, 0.002)
    p = [d * -min(rb * 0.35, rm * 1.2) + Vector((0, 0, zf + 0.002)), d * q * 0.35 + Vector((0, 0, h * 0.62)), d * q + Vector((0, 0, h)), d * (q + L * lean * 0.34) + Vector((0, 0, h + L * 0.42)), d * (q + L * lean) + Vector((r.uniform(-0.01, 0.01), r.uniform(-0.01, 0.01), h + L * (0.93 - lean * 0.25)))]
    c = [Vector(x) for x in hl.catmull([tuple(x) for x in p], 5)]; P = [hl.tube("stem", c, w, n=5, scale=[1.0 - 0.55 * j / (len(c) - 1) for j in range(len(c))])]; k.plain(P[0], {"euca": "walnut", "grass": "sand", "twig": "charcoal"}[kind]); up = c[11:]
    if kind == "euca":                                             # round leaves in pairs, smaller towards the tip
        for j, b in enumerate(up[1:-1]):
            for s in (-1, 1):
                sz = 0.0135 * (1.15 - 0.55 * j / max(len(up) - 2, 1)) * r.uniform(0.8, 1.15); lf = hl.cyl("leaf", sz, 0.0005, (0, 0, 0), None, None, 0, 9); bend(lf, lambda co: co + np.stack([0 * co[:, 0], 0 * co[:, 0], 0.22 * co[:, 0] ** 2 / sz], 1)); spin(lf, (r.uniform(-25, 25), r.uniform(-20, 40), 0), pivot=(0, 0, 0)); lift(lf, sz * 0.98, 0, 0); spin(lf, (0, r.uniform(-50, -5), math.degrees(a) + s * 90 * r.uniform(0.7, 1.2) + 65 * j), tuple(b)); k.plain(lf, "sage" if r.random() < 0.8 else "sand"); P.append(lf)
    elif kind == "grass":                                          # a soft ear: a spindle that nods
        e = up[-6:]; o = hl.tube("ear", e, 0.0052, n=7, scale=[0.25, 0.75, 1.0, 0.95, 0.62, 0.16][-len(e):]); k.plain(o, "sand" if i % 3 else "kraft"); P.append(o)
    else:
        for j in (3, 6): b = up[min(j, len(up) - 2)]; s = 1 if j == 3 else -1; t = Vector((-d.y, d.x, 0)) * s; o = hl.tube("side", [tuple(b), tuple(b + t * L * 0.10 + Vector((0, 0, L * 0.10))), tuple(b + t * L * 0.16 + Vector((0, 0, L * 0.24)))], 0.0010, n=5, scale=[1, 0.8, 0.4]); k.plain(o, "charcoal"); P.append(o)
    return P

def build(ctx, seed=0, kind="jug", stems=None, count=5, length=0.24, glaze=None):
    k = K(ctx, seed); root = ctx.root("vase_" + kind); out, t, mat, mass = FORM[kind]; h = out[-1][1]; rm = out[-1][0]; zf = 0.0065; m = k.m(glaze or mat); inn = [(max(r - t, 0.0030), max(z, zf)) for r, z in reversed(out) if z > zf + 0.002]; inn[0] = (rm - t, h - 0.0006)
    prof = [(0, 0.0012), (out[0][0] - 0.010, 0.0012), (out[0][0] - 0.007, 0.0)] + out[:-1] + [(rm, h - 0.0010), (rm - t * 0.25, h), (rm - t * 0.70, h + 0.0001)] + inn + [(inn[-1][0] * 0.86, zf), (0, zf)]; body = hl.lathe("vase", prof, mat=m, n=72 if kind == "ribbed" else 40, smooth_profile=False)
    if kind == "ribbed": bend(body, lambda c: c * np.stack([1 + 0.030 * np.cos(18 * np.arctan2(c[:, 1], c[:, 0])) * (np.hypot(c[:, 0], c[:, 1]) > 0.0405) * np.clip((0.200 - c[:, 2]) / 0.02, 0, 1) * np.clip(c[:, 2] / 0.012, 0, 1)] * 2 + [np.ones(len(c))], 1))
    if kind == "cylinder": bend(body, lambda c: c - np.stack([0 * c[:, 0], -0.0075 * np.exp(-((c[:, 0] / 0.020) ** 2 + ((c[:, 2] - 0.098) / 0.024) ** 2)) * (c[:, 1] < 0), 0 * c[:, 0]], 1))
    P = [body]
    if kind == "jug": P.append(hl.tube("handle", hl.catmull([(0.0400, 0, 0.1800), (0.0600, 0, 0.1860), (0.0840, 0, 0.1640), (0.0860, 0, 0.1300), (0.0660, 0, 0.0960)], 6), 0.0062, mat=m, n=10, scale=[1.05 - 0.2 * math.sin(math.pi * i / 24) for i in range(25)]))
    join_at(P, "vase_body", root); S = []
    if stems:
        for i in range(count): S += _stem(k, stems, i, count, h, rm - t, out[0][0] - t, zf, length)
        join_at(S, "stems", root)
    R = max(r for r, _ in out); f = out[0][0]; k.cols(root, ((f * 1.7, f * 1.7, 0.010), (0, 0, 0.005)), ((R * 1.62, R * 1.62, h - 0.012), (0, 0, h / 2)), *([((0.05, 0.05, length * 0.6), (0, 0, h + length * 0.3))] if stems else [])); return k.prop(root, mass + 0.006 * count * bool(stems), "glass" if kind == "bottle" else "ceramic", {"bottle": "old bottle", "jug": "jug"}.get(kind, "vase"), "compound", breakable=True)
