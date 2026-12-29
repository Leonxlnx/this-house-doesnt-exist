"""Keys on a split ring, lie on the table, spread as they fell. n = 0 house keys with a leather loop (carries "key_front_door": opens the front door), 1 car keys with a remote, 2 the kid's key with a woven tag, 3 the shed key on a paper tag.
hang=True: they hang from a hook, origin = top of the ring, front -Y."""
import math, random
import hl
from desk_common import join, lay, move, paint, prop, rest
from desk_device import edge, patch, shell
META = {"id": "key_ring", "size": [0.100, 0.090, 0.012], "room": "f1_entry"}

def key_form(ctx, form=0, sw="m_brass", seed=0, z=0.0):
    """One key in the plane z..z + 2 mm, the hole at the origin, the blade along -Y."""
    r = random.Random(seed * 3 + form); hole = hl.circle(0.0032, 12)
    if form == 0: bow = [(0.0117 * math.sin(a), -0.0062 + 0.0117 * math.cos(a)) for a in [math.radians(d) for d in range(22, 338, 19)]]; bow = [(0.0046, 0.0044)] + bow[1:-1] + [(-0.0046, 0.0044)]; top = -0.0160
    elif form == 1: bow = [(x, y - 0.0050) for x, y in hl.rounded_rect(0.0235, 0.0200, 0.0055, 4)]; bow = sorted(bow, key=lambda p: -math.atan2(p[0], p[1] + 0.0050) % (2 * math.pi), reverse=False); top = -0.0140
    else: bow = [(0.0130 * math.sin(a) * (1 + 0.16 * math.cos(3 * a)), -0.0046 + 0.0112 * math.cos(a) * (1 - 0.10 * math.cos(3 * a))) for a in [math.radians(d) for d in range(0, 360, 18)]]; top = -0.0170
    head = hl.extrude("bow", bow if form != 1 else [(x, y - 0.0050) for x, y in hl.rounded_rect(0.0235, 0.0200, 0.0055, 4)], 0.0021, (0, 0, z), None, None, 0.0003, 1, holes=[hole]); L = [0.0300, 0.0330, 0.0270][form % 3]; w = 0.0041; e = top - L; cut = []; k = 6
    for i in range(k): y = e + 0.0040 + (L - 0.0110) * i / k; d = r.choice((0.0006, 0.0014, 0.0022, 0.0028)); s = (L - 0.0110) / k; cut += [(-w + 0.0002 + 0.0004, y), (-w + d, y + s * 0.34), (-w + d, y + s * 0.62)]
    blade = hl.extrude("blade", [(-0.0012, e), (0.0016, e), (w, e + 0.0030), (w, top + 0.0030), (-w - 0.0008, top + 0.0030), (-w - 0.0008, top - 0.0022), (-w, top - 0.0030), *cut[::-1]], 0.0021, (0, 0, z), None, None, 0.00025, 1); g = [hl.box("groove", (0.0011, L - 0.0060, 0.0001), (0.0012, top - L / 2 + 0.0020, z + 0.0021 * q), None, None, 0) for q in (0, 1)]; P = [head, blade, *g]
    for o in P[:2]: paint(ctx, o, sw)
    for o in g: paint(ctx, o, "m_steel_dark")
    if form == 2: c = hl.extrude("sleeve", [(x * 1.12, (y + 0.0046) * 1.12 - 0.0046) for x, y in bow], 0.0036, (0, 0, z - 0.00075), None, None, 0.0009, 2, holes=[hl.circle(0.0040, 12)]); P[0:1] = [paint(ctx, c, "p_blue")]; hl.delete(head)
    return join(P, "key")

def ring(ctx, R=0.0150):
    pts = [(R * math.cos(a), R * math.sin(a), 0.0021 + 0.0008 * math.sin(a * 0.5 - 0.6)) for a in [2 * math.pi * i / 22 for i in range(-1, 45)]]; o = hl.sweep("ring", pts, hl.rounded_rect(0.0017, 0.0011, 0.0004, 1)); return paint(ctx, o, "m_steel")

def build(ctx, seed=0, n=0, hang=False):
    root = ctx.root("key_ring"); n %= 4; R = 0.0150; P = [ring(ctx, R)]; hs = {}
    # [form, metal, angle on the ring, twist, height]
    K = [[(0, "m_brass", 200, 6, 0.0), (1, "m_nickel", 232, -14, 0.0022), (2, "m_brass", 262, 10, 0.0046), (0, "m_nickel", 300, -8, 0.0006)], [(1, "m_nickel", 228, 8, 0.0), (0, "m_brass", 262, -10, 0.0022)], [(2, "m_brass", 250, 6, 0.0006)], [(0, "m_brass", 262, 8, 0.0), (1, "m_steel_dark", 292, -8, 0.0021)]][n]
    if hang: K = [(f, m, 262 + 6 * i, 0, 0.0024 * i) for i, (f, m, *_) in enumerate(K)]
    for i, (form, m, a, tw, z) in enumerate(K): k = key_form(ctx, form, m, seed + i); q = math.radians(a); move(k, (R * math.cos(q), R * math.sin(q), z + 0.0002), (0, 0, a - 270 + tw)); P.append(k)
    if n == 0:
        s = [(R * math.cos(math.radians(60)), R * math.sin(math.radians(60))), 60 - 90]; f = hl.sweep("fob", hl.catmull([(0, -0.0035, 0.0034), (0, -0.0052, 0.0020), (0, 0.0, 0.0002), (0, 0.030, 0.0010), (0, 0.066, 0.0014), (0, 0.071, 0.0032), (0, 0.066, 0.0050), (0, 0.030, 0.0046), (0, 0.002, 0.0052), (0, -0.0035, 0.0034)], 4), hl.rounded_rect(0.0165, 0.0018, 0.0005, 1), up=(0, 0, 1)); paint(ctx, f, "tan_leather"); rv = hl.lathe("rivet", [(0, 0.0000), (0.0030, 0.0002), (0.0030, 0.0060), (0.0022, 0.0068), (0, 0.0070)], (0, 0.0115, 0), n=14); paint(ctx, rv, "m_brass"); f = join([f, rv], "fob"); move(f, (*s[0], 0), (0, 0, s[1] if not hang else 176)); P.append(f); hs = {"key": "key_front_door"}
    if n == 1:
        b = shell(ctx, "remote", 0.0350, 0.0600, 0.0110, edge(0, 0.0125, 0.0035, 0.0040), "p_soft", None, 4); b.data.transform(hl.Matrix.Translation((0, 0.0340, 0))); q = [patch(ctx, "key", 0.0200, 0.0100, 0.0035, (0, 0.0480 - i * 0.0125, 0.0124), "rubber_black", 0.0010, 3, "z", 0.0004) for i in range(3)] + [patch(ctx, "sign", 0.0050, 0.0012, 0.0004, (0, 0.0480 - i * 0.0125, 0.0134), ["p_white", "p_white", "p_red"][i], 0.00004) for i in range(3)]; eye = hl.sweep("eye", [(0.0042 * c, 0.0012 + 0.0042 * s, 0.0050) for c, s in hl.circle(1, 14)], hl.circle(0.0012, 6), closed=True); paint(ctx, eye, "m_steel"); f = join([b, *q, eye], "remote"); a = math.radians(75); move(f, (R * math.cos(a), R * math.sin(a), 0), (0, 0, -15 if not hang else 183)); P.append(f)
    if n == 2: f = hl.sweep("tag", [(0, -0.004, 0.0024), (0, 0.0, 0.0008), (0, 0.030, 0.0016), (0, 0.062, 0.0012), (0, 0.090, 0.0022)], hl.rounded_rect(0.0150, 0.0016, 0.0004, 1), up=(0, 0, 1)); paint(ctx, f, "p_orange"); bars = [patch(ctx, "weave", 0.0150, 0.0022, 0, (0, 0.012 + i * 0.0085, 0.0026), "p_teal" if i % 2 else "p_offwhite", 0.0002) for i in range(9)]; f = join([f, *bars], "tag"); a = math.radians(80); move(f, (R * math.cos(a), R * math.sin(a), 0.0002), (0, 0, -10 if not hang else 180)); P.append(f)
    if n == 3: f = shell(ctx, "tag", 0.030, 0.056, 0.0045, [(0, 0), (0, 0.0007)], "paper_cream", None, 3); lay(ctx, f, "keytag", "z", turn=2); f.data.transform(hl.Matrix.Translation((0, 0.0230, 0))); eye = hl.lathe("eyelet", [(0.0020, 0.0009), (0.0036, 0.0009), (0.0034, 0.0013), (0.0022, 0.0013), (0.0020, 0.0009)], n=14); paint(ctx, eye, "m_brass"); f = join([f, eye], "tag"); a = math.radians(88); move(f, (R * math.cos(a), R * math.sin(a), 0.0004), (0, 0, 8 if not hang else 180)); P.append(f)
    o = join(P, "keys"); boxes = [((0.034, 0.034, 0.0040), (0, 0, 0.0021), 0)] + [((0.022, 0.056, 0.0045), ((R + 0.0200) * math.cos(math.radians(a + tw * 0.6)), (R + 0.0200) * math.sin(math.radians(a + tw * 0.6)), z + 0.0024), a - 270 + tw) for _, _, a, tw, z in K]
    boxes += {0: [((0.0165, 0.070, 0.0056), (R * 0.5 + 0.030 * math.sin(math.radians(30)), R * 0.87 + 0.034 * math.cos(math.radians(30)), 0.0028), -30)], 1: [((0.035, 0.060, 0.0125), (R * 0.26 + 0.034 * math.sin(math.radians(15)), R * 0.97 + 0.034 * math.cos(math.radians(15)), 0.0063), -15)], 2: [((0.015, 0.090, 0.0024), (R * 0.17 + 0.045 * math.sin(math.radians(10)), R * 0.98 + 0.045 * math.cos(math.radians(10)), 0.0014), -10)], 3: [((0.030, 0.056, 0.0014), (0.0, R + 0.023, 0.0009), 8)]}[n]; M = hl.Matrix.Translation((0, -0.004, -R)) @ hl.Matrix.Rotation(math.radians(90), 4, "X") if hang else hl.Matrix.Identity(4); rest(o); o.data.transform(M); o.data.update(); o.parent = root
    if hang: ctx.col(root, (0.036, 0.012, 0.076), (0, -0.008, -0.039)); hs["hang"] = [0, 0, 0]                 # on its hook until somebody takes it (app/src/behaviors/tumble.js)
    else: [ctx.col(root, s, a, (0, 0, t)) for s, a, t in boxes]
    return prop(ctx, root, [0.058, 0.082, 0.021, 0.020][n], "metal", ["house keys", "car keys", "key", "shed key"][n], **hs)
