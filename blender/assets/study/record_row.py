"""Row of records standing on a shelf, spines towards -Y: one static mesh. Origin: left end, floor, the spines lie at y = 0 and the sleeves run to +Y.
The spines come one after the other out of study_record_spines (151 different ones, 2 to 8 mm, two box sets; places and widths in record_spines.json), beginning with number `first`; no title comes twice in a row.
fill = length of the row in metres (count = at most so many). Heights differ by up to 3 mm, some stand deeper, some lean a little."""
import json, os, random
import hl
from study_common import np_mesh
import lean
META = {"id": "record_row", "size": [0.4, 0.315, 0.315], "room": "f1_study"}
S = 0.315; D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "record_spines.json"), encoding="utf8")); PX, SP = D["px"], D["spines"]

def length(fill=0.38, first=0, count=999):
    """Number of sleeves and the length they take."""
    x, n = 0.0, 0
    while n < min(count, len(SP)):
        t = SP[(first + n) % len(SP)][2] / 1000 + 0.0002
        if x + t > fill: break
        x += t; n += 1
    return n, x

@lean.on
def build(ctx, seed=0, fill=0.38, first=0, count=999, lean=0.0):
    root = ctx.root("record_row"); r = random.Random(seed * 7 + 3); m = ctx.mat("study_record_spines"); V, F, U = [], [], []; x = 0.0; n, _ = length(fill, first, count)
    for i in range(n):
        p0, p1, mm = SP[(first + i) % len(SP)]; t = mm / 1000; box = t > 0.012; y = max(0.0, r.gauss(0.0022, 0.0022)) if not box else 0.004; a = 0.0 if box else r.gauss(0, 0.0012); h = S - (0.001 if box else abs(r.gauss(0, 0.0013)) if r.random() < 0.6 else 0.0); u0, u1 = p0 / PX, p1 / PX; e = min(t * 0.30, 0.0012); o = len(V); d = 0.0009 if not box else 0.0004; q = 0.0008
        # lower edge, two rows near the head so that its rounded, knocked corner shows, upper edge
        for z, ins in ((0.0, 0.0), (h - 0.0014, 0.0), (h, 0.0007)): g = a * z / S; V += [(x + g + 0.00015 + ins * 0.3, y + d + ins, z), (x + g + e, y + ins, z), (x + g + t - e, y + ins, z), (x + g + t - 0.00015 - ins * 0.3, y + d + ins, z), (x + g + t - 0.00015, y + S, z), (x + g + 0.00015, y + S, z)]
        us = [u0 + 0.4 / PX, u0 + (u1 - u0) * e / t, u1 - (u1 - u0) * e / t, u1 - 0.4 / PX]; vs = [0.002, 1 - 0.0014 / S, 0.998]
        for l in range(2):
            for c in range(3): F.append((o + 6 * l + c, o + 6 * l + c + 1, o + 6 * l + 7 + c, o + 6 * l + 6 + c)); U += [(us[c], vs[l]), (us[c + 1], vs[l]), (us[c + 1], vs[l + 1]), (us[c], vs[l + 1])]
            for A, B, u in ((3, 4, us[3]), (5, 0, us[0])): F.append((o + 6 * l + A, o + 6 * l + B, o + 6 * l + 6 + B, o + 6 * l + 6 + A)); U += [(u, 0.3), (u, 0.31), (u, 0.61), (u, 0.60)]
        F.append(tuple(o + 12 + c for c in range(6))); U += [(us[0], 0.985), (us[1], 0.985), (us[2], 0.985), (us[3], 0.985), (us[3], 0.955), (us[0], 0.955)]; x += t + 0.0002; del q
    np_mesh("records", V, F, U, m, root, angle=30); ctx.col(root, (x, S, S), (x / 2, S / 2 + 0.002, S / 2)); return root
