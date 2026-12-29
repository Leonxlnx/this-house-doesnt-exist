"""Soft animals, loved for years. kind: rex (the green dinosaur, sits, 0.23 high, cream belly, felt spikes, one of them half off), mop (grey long haired thing without a face you can be sure of, 0.18, lies flat, squeezed), rabbit (long ears, cream, one ear folded; from the time before the dinosaurs).
Bodies are ellipsoids melted together (kid_common.grow, like small/toys bear), eyes and stitches sit where a ray meets the skin. hs name fits the growth marks on the door. Origin under the middle, front -Y. Props, hull."""
from kid_common import *
META = {"id": "plush", "size": [0.20, 0.24, 0.24], "room": "f2_kid"}

def _worn(o, seed, amp=0.016, f=22):
    """Uneven filling and a flat seat."""
    c = coords(o); m = c.mean(0); return set_coords(o, m + (c - m) * (1 + amp * noise(c, f, seed))[:, None])
def _fur(k, o, mat, size=None): k.m_(o, mat); hl.uv_box(o); return o

def rex(ctx, k, root, **_):
    E = [((0, 0.004, 0.078), (0.056, 0.058, 0.076)), ((0, 0.000, 0.040), (0.062, 0.062, 0.040)), ((0, -0.010, 0.142), (0.038, 0.036, 0.046)), ((0, -0.020, 0.186), (0.042, 0.044, 0.036)), ((0, -0.058, 0.178), (0.033, 0.036, 0.024)), ((0, -0.052, 0.166), (0.029, 0.032, 0.018))]
    for s in (-1, 1): E += [((s * 0.049, -0.034, 0.026), (0.026, 0.044, 0.025)), ((s * 0.053, -0.074, 0.021), (0.021, 0.026, 0.020)), ("limb", [((s * 0.034, -0.026, 0.120), 0.0130), ((s * 0.050, -0.050, 0.112), 0.0110), ((s * 0.049, -0.064, 0.118), 0.0095)])]
    E.append(("limb", [((0, 0.045, 0.034), 0.034), ((0.004, 0.085, 0.024), 0.024), ((0.016, 0.120, 0.017), 0.0155), ((0.034, 0.146, 0.013), 0.0095)])); o = grow("rex", E, 0.0046, 7, 3400); _worn(o, 3); press(o, 0.004); c = coords(o)
    lean = 0.10; up = np.clip((c[:, 2] - 0.09) / 0.10, 0, 1); c[:, 0] += up ** 1.5 * lean * 0.10; set_coords(o, c); _fur(k, o, "kid_plush_green"); T = tree(o); P = [o]
    # belly: a patch of short pile, 1 mm above the skin
    g = [[tuple(stick(T, (0.030 * a * math.sqrt(max(0, 1 - 0.80 * b * b)) + 0.002, -0.2, 0.075 + 0.056 * b), (0, 1, 0)) + Vector((0, -0.0012, 0))) for a in np.linspace(-1, 1, 7)] for b in np.linspace(-1, 1, 10)]; P.append(k.m_(sheet("belly", g, angle=120), "liv_teddy"))
    # spikes: felt triangles down the back, the fourth hangs
    line_ = [(0.0095, 0.022, 0.224), (0.008, 0.032, 0.196), (0.006, 0.033, 0.164), (0.002, 0.052, 0.128), (0.0, 0.066, 0.088), (0.001, 0.084, 0.052), (0.006, 0.108, 0.036)]
    for i, (x, y, z) in enumerate(line_):
        h = stick(T, (x, y + 0.10, z + 0.02), (0, -1, -0.2)); q = 0.0125 - 0.0011 * abs(i - 2); s = hl.extrude("spike", [(-q, 0), (q, 0), (0.25 * q, q * 1.7), (-0.1 * q, q * 1.75)], 0.0040, (0, 0, 0), None, None, 0.0012, 2); a = [-15, 5, 30, 40, 48, 62, 75][i]
        s.data.transform(Matrix.Translation(h) @ _spike(a if i != 3 else a + 62)); s.data.update(); P.append(k.c(s, "korange"))
    for s in (-1, 1): e = stick(T, (0.0085 + s * 0.026, -0.2, 0.200), (0, 1, 0)); P += [k.c(blob("white", 0.0085, e + Vector((0, 0.0030, 0)), 12), "kwhite"), k.c(blob("eye", 0.0056, e + Vector((s * 0.0004, -0.0024, 0.0005)), 12), "kblack")]; n = stick(T, (0.0075 + s * 0.010, -0.2, 0.186), (0, 1, 0)); P.append(k.c(blob("nostril", 0.0016, n, 6), "kdark"))
    m = [tuple(stick(T, (0.007 + x, -0.2, 0.170 - 0.003 * math.cos(x * 60)), (0, 1, 0)) + Vector((0, -0.0004, 0))) for x in np.linspace(-0.022, 0.022, 9)]; P.append(k.c(hl.tube("mouth", m, 0.0010, n=5), "kdark"))
    return k.one(root, P, "rex", 0.17, "fabric", "Rex")

def _spike(a):
    """Puts a felt triangle (drawn in xy: x along the back, y outwards, thickness z) on the back: x -> down the spine, y -> out, z -> sideways. a = slope of the spine, 0 = upright back."""
    t = RAD(a); d = Vector((0, math.sin(t), -math.cos(t))); n = Vector((0, math.cos(t), math.sin(t))); w = Vector((1, 0, 0)); M = Matrix.Identity(4)
    for i in range(3): M[i][0], M[i][1], M[i][2] = d[i], n[i], w[i]
    return Matrix.Translation((-0.0020, -n[1] * 0.0035, -n[2] * 0.0035)) @ M

def mop(ctx, k, root, **_):
    E = [((0, 0.010, 0.036), (0.058, 0.080, 0.036)), ((0.004, -0.072, 0.034), (0.042, 0.040, 0.034)), ((0.006, -0.100, 0.028), (0.024, 0.020, 0.018))]
    for s in (-1, 1): E += [("limb", [((s * 0.040, -0.030, 0.022), 0.019), ((s * 0.078, -0.050, 0.016), 0.0150)]), ("limb", [((s * 0.036, 0.066, 0.022), 0.021), ((s * 0.052, 0.108, 0.016), 0.0160)]), ((s * 0.043, -0.070, 0.030), (0.013, 0.026, 0.024))]
    o = grow("mop", E, 0.0048, 5, 2600); c = coords(o); lock = np.abs(np.sin(c[:, 0] * 260 + 2.0 * noise(c, 40, 1)) * np.sin(c[:, 1] * 150 + 2.4 * noise(c, 34, 2))); m = np.array([0, 0, 0.02]); d = c - m; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); c = c + d * ((lock - 0.4) * 0.0060)[:, None]; set_coords(o, c); press(o, 0.006); _fur(k, o, "kid_plush_grey"); T = tree(o); P = [o]
    for s in (-1, 1): e = stick(T, (0.004 + s * 0.017, -0.090, 0.2), (0, 0, -1)); P.append(k.c(blob("eye", 0.0046, e + Vector((0, -0.002, -0.0012)), 10), "kblack"))
    n = stick(T, (0.006, -0.3, 0.032), (0, 1, 0)); P.append(k.c(blob("nose", 0.0072, n + Vector((0, 0.0016, 0)), 12, (1.2, 0.8, 0.8)), "kdark"))
    # red ribbon, washed pink, tied by Nora
    a = [(0.004 + 0.0405 * math.cos(q), -0.040 + 0.006 * math.sin(q * 2), 0.034 + 0.0330 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 25)[:-1]]; P.append(k.c(hl.tube("ribbon", a, 0.0032, n=6, closed=True), "kpink")); return k.one(root, P, "mop", 0.11, "fabric", "Mop")

def rabbit(ctx, k, root, **_):
    E = [((0, 0, 0.062), (0.046, 0.044, 0.060)), ((0, -0.006, 0.034), (0.050, 0.048, 0.034)), ((0, -0.012, 0.146), (0.037, 0.035, 0.034)), ((0, -0.040, 0.138), (0.019, 0.016, 0.014)), ((0, 0.046, 0.034), (0.017, 0.015, 0.016))]
    for s in (-1, 1): E += [((s * 0.034, -0.052, 0.018), (0.018, 0.040, 0.017)), ("limb", [((s * 0.036, -0.012, 0.100), 0.0130), ((s * 0.056, -0.034, 0.074), 0.0110), ((s * 0.052, -0.050, 0.060), 0.0115)])]
    E += [("limb", [((0.014, 0.000, 0.172), 0.0115), ((0.019, 0.006, 0.212), 0.0135), ((0.022, 0.012, 0.250), 0.0090)]), ("limb", [((-0.015, 0.000, 0.172), 0.0115), ((-0.024, 0.004, 0.205), 0.0125), ((-0.042, -0.004, 0.214), 0.0115), ((-0.060, -0.018, 0.186), 0.0095)])]
    o = grow("rabbit", E, 0.0046, 7, 3000); _worn(o, 8, 0.02); press(o, 0.004); _fur(k, o, "liv_teddy"); T = tree(o); P = [o]
    for s in (-1, 1): e = stick(T, (s * 0.017, -0.2, 0.152), (0, 1, 0)); P.append(k.c(blob("eye", 0.0042, e + Vector((0, 0.0012, 0)), 10), "kbrown"))
    n = stick(T, (0, -0.2, 0.142), (0, 1, 0)); P.append(k.c(blob("nose", 0.0046, n + Vector((0, 0.0010, 0)), 10, (1.2, 0.7, 0.8)), "kpink")); return k.one(root, P, "rabbit", 0.12, "fabric", "rabbit")

build = assembler({"rex": rex, "mop": mop, "rabbit": rabbit}, "plush_")
