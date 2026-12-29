"""Undermount china basin: glazed bowl a shade darker and cooler than the stone, raw rim, open overflow channel, pop-up drain, P-trap, stop valves and hoses in the cabinet below.
Origin: middle of the basin on top of the counter (vanity frame: x of the sink, y -0.322, z 0.892), front -Y. The rim hangs under the 30 mm stone. kind: rect | oval.
Behaviour: sink_basin, parts basin, drain, stopper."""
import os, sys, math, random, hl
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import at, skin, basin_ring
META = {"id": "sink_undermount", "size": [0.52, 0.38, 0.17], "room": "f2_primary_bath"}

def build(ctx, seed=0, kind="rect", mat="k_brass", spread=0.1015, id=None, valves=-0.392):
    root = ctx.root("sink_undermount"); ctx.hs(root, {"behavior": "sink_basin", "name": "sink", "drain": 0.22, **({"id": id} if id else {})}); N = (6, 9, 6)          # an odd number of parts: the overflow sits in the middle of one
    T, D = -bc.TOP_T - 0.0002, 0.1440; F = T - D; G = lambda d: basin_ring(kind, d, None, N); a, b, c = bc.BASIN[kind]; dr = 0.0235                  # T rim, F floor
    circ = lambda P, r, z: [(r * math.cos(q), r * math.sin(q), z) for q in (math.atan2(p[1], p[0]) for p in P)]; n = len(G(0)); rnd = random.Random(80 + seed); ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    def G2(d, amp, fr=(5, 13, 23)):          # an outline that wanders by amp
        A, B = G(d - 0.001), G(d + 0.001); w = [sum(math.sin(f * 2 * math.pi * i / n + ph[k]) for k, f in enumerate(fr)) / 1.7 * amp / 0.001 for i in range(n)]; return [((p[0] + q[0]) / 2 + (q[0] - p[0]) / 2 * u, (p[1] + q[1]) / 2 + (q[1] - p[1]) / 2 * u) for p, q, u in zip(A, B, w)]
    # underside: coarse glaze with a few runs, then the raw rim that carries the stone, then the bowl from an uneven glaze edge
    base = G(0.075); drip = lambda z, d: at(z, G2(d, 0.0005, (7, 17, 26))); edge = at(T, G2(-0.0022, 0.0009))
    U = [circ(base, 0.030, F - 0.020), circ(base, 0.040, F - 0.0200), at(F - 0.0165, G(0.095)), drip(F - 0.0120, 0.060), drip(F + 0.0060, 0.032), drip(F + 0.0400, 0.014), drip(T - 0.050, -0.004), at(T - 0.022, G(-0.0085)), at(T - 0.0120, G(-0.0130)), at(T - 0.0100, G(-0.0180)), at(T - 0.0092, G(-0.0245))]
    skin("basin_under", U, ctx.mat("bath_fixtures_under"), root, cap0=True); skin("basin_rim", [U[-1], at(T - 0.0060, G(-0.0262)), at(T - 0.0010, G(-0.0258)), at(T, G(-0.0245)), at(T, G(-0.0120)), edge], ctx.mat("bath_fixtures_bisque"), root)
    # bowl. Extra rows and columns round the overflow, the four inner points pushed back: a real opening
    zc = T - 0.0380; h0, h1, deep = 0.0080, 0.0086, 0.0130; i0 = min(range(n), key=lambda i: abs(G(0)[i][0] + G(0)[(i + 1) % n][0]) * 50 - G(0)[i][1])
    def cols(P): p, q = P[i0], P[(i0 + 1) % n]; return P[:i0 + 1] + [tuple(p[k] + (q[k] - p[k]) * (x - p[0]) / (q[0] - p[0]) for k in range(3)) for x in (h1, h0, -h0, -h1)] + P[i0 + 1:]
    def row(z, push=False):
        t = (T - 0.0200 - z) / 0.0400; R = cols([tuple(p[k] + (q[k] - p[k]) * t for k in range(3)) for p, q in zip(at(T - 0.0200, G(0.0060)), at(T - 0.0600, G(0.0105)))])
        if push: R[i0 + 2], R[i0 + 3] = [(p[0], p[1] + deep, p[2] + 0.0014) for p in R[i0 + 2:i0 + 4]]
        return R
    R = [cols(q) for q in (edge, at(T - 0.0002, G(0.0004)), at(T - 0.0009, G(0.0021)), at(T - 0.0026, G(0.0035)), at(T - 0.0060, G(0.0045)), at(T - 0.0200, G(0.0060)))] + [row(zc + h1), row(zc + h0, True), row(zc - h0, True), row(zc - h1)] + [cols(q) for q in (at(T - 0.0600, G(0.0105)), at(T - 0.0950, G(0.0160)), at(F + 0.0260, G(0.0240)), at(F + 0.0130, G(0.0330)), at(F + 0.0055, G(0.0450)), at(F + 0.0020, G(0.0620)))]
    last = R[-1]; C = circ(last, dr, F - 0.0035)
    for t in (0.35, 0.70, 0.92, 1.0): R.append([tuple(Vector(p).lerp(Vector(q), t)) for p, q in zip(last, C)])
    R.append(circ(last, dr, F - 0.018)); skin("basin", R, ctx.mat("bath_fixtures_basin"), root, fn=bc.wave(0.00012, 0.095, 31 + seed))
    q = [(x, y, T + 0.0002) for x, y in basin_ring(kind, -0.0024)]; hl.sweep("bead", q, [(-0.0012, 0.0), (0.0018, 0.0), (0.0006, 0.0010), (-0.0012, 0.0014)], mat=ctx.mat("bath_fixtures_joint"), parent=root, closed=True)
    # overflow: 25 mm ring, 16 mm opening, a channel that goes dark
    e = hl.empty("over", (0, b - 0.0080, zc), root, (-6.4, 0, 0)); bc.turned("overflow", [(0.0079, -0.0030), (0.0079, 0.0009), (0.0084, 0.0015), (0.0100, 0.0017), (0.0114, 0.0013), (0.0123, 0.0006), (0.0125, -0.0002), (0.0125, -0.0015)], (0, 0, 0), ctx.mat(mat), e, 36, axis="y"); O = lambda r, y: [(r * math.cos(2 * math.pi * i / 20), y, r * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    skin("overflow_channel", [O(0.0079, -0.0004), O(0.0078, 0.0045)], ctx.mat("bath_fixtures_trap_a"), e); skin("overflow_channel", [O(0.0078, 0.0045), O(0.0077, 0.0100)], ctx.mat("bath_fixtures_trap_b"), e); skin("overflow_channel", [O(0.0077, 0.0100), O(0.0076, 0.0115)], ctx.mat("bath_fixtures_shadow"), e, cap1=True)
    bc.popup(ctx, "popup", (0, 0, F - 0.0030), mat, root, 0.0310)
    ctx.fx("basin", {"part": "basin", "fx": "basin", "shape": [round(2 * a - 0.03, 3), round(2 * b - 0.03, 3)], "max": 0.105, "basin": {"type": "rect" if kind == "rect" else "ellipse", "size": [round(2 * a - 0.014, 3), round(2 * b - 0.014, 3)], "depth": 0.138, "corner": 0.055, "taper": 0.90, "center": [0, 0]}}, (0, 0, F - 0.0010), root)
    # pipes: tailpiece, trap, wall flange on the back panel of the cabinet, two stops
    ypb = -bc.SINK_Y - bc.SERVICE - 0.0072; pipe, nut = ctx.mat(bc.CHROME), ctx.mat(bc.CHROME); zt = F - 0.170; r = 0.0160; P = [hl.lathe("trap", [(0.0235, F - 0.020), (0.0330, F - 0.0205), (0.0335, F - 0.0330), (0.0250, F - 0.0345), (0.0215, F - 0.0350), (0.0215, F - 0.075), (0.0160, F - 0.0755), (0.0160, zt)], mat=pipe, parent=root, n=28)]
    J = 0.074; P.append(hl.tube("trap", [(0, 0, zt + 0.045), (0, 0, zt - 0.030), (0, J, zt - 0.030), (0, J, zt + 0.032), (0, ypb, zt + 0.034)], r, mat=pipe, parent=root, n=24, fillet=0.036))
    NT = [(0.0165, -0.013), (0.0215, -0.013), (0.0222, -0.011), (0.0222, 0.009), (0.0205, 0.012), (0.0165, 0.013)]
    for p, rt in (((0, 0, zt + 0.040), (0, 0, 0)), ((0, 0.012, zt - 0.018), (0, 0, 0)), ((0, J + 0.050, zt + 0.0330), (90, 0, 0))): P.append(hl.lathe("trap", NT, p if p[1] != 0.012 else (0, 0, zt + 0.002), nut, root, 28, rot=rt))
    P.append(bc.escutcheon("trap", 0.034, 0.008, (0, ypb, zt + 0.034), pipe, root, n=36)); hl.join(P, "trap")
    yf = bc.FAUCET_Y - bc.SINK_Y
    for s in (-1, 1): bc.stop_valve(ctx, s * 0.118, valves, (s * spread, yf, -bc.TOP_T - 0.060), root, wall=ypb); hl.lathe("shank", [(0.0095, -0.004), (0.0095, -bc.TOP_T - 0.001), (0.0230, -bc.TOP_T - 0.0012), (0.0230, -bc.TOP_T - 0.0050), (0.0150, -bc.TOP_T - 0.0060), (0.0150, -bc.TOP_T - 0.0180), (0.0095, -bc.TOP_T - 0.0185), (0.0095, -bc.TOP_T - 0.062)], (s * spread, yf, 0), ctx.mat("k_steel"), root, 14)
    # colliders: floor, four walls
    ctx.col(root, (2 * a, 2 * b, 0.010), (0, 0, F - 0.008))
    for s in (-1, 1): ctx.col(root, (0.014, 2 * b + 0.02, D), (s * (a - 0.005), 0, T - D / 2), rot=(0, s * 5, 0)); ctx.col(root, (2 * a, 0.014, D), (0, s * (b - 0.005), T - D / 2), rot=(-s * 5, 0, 0))
    return root
