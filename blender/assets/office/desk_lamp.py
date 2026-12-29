"""Desk lamp with an LED bar: weight, two thin arms, bar 34 cm. Origin: under the weight; the bar hangs in front (-Y) of it, 52 cm high. One prop.
Parts: arm (turns on the weight), riser (two hinges), head (the bar tilts), switch (knob on the weight), beam. Behaviour lamp_study, light group `group`. edge = distance to the back edge of the desk: the cord disappears there."""
import hl
from office_common import Kit, math
META = {"id": "desk_lamp", "size": [0.340, 0.330, 0.545], "room": "f2_office"}
A, B, C = (0, 0, 0.0620), (0, 0.112, 0.4050), (0, -0.215, 0.5180)

def build(ctx, seed=0, group="f2_office_accent", watts=8, edge=None):
    root = ctx.root("desk_lamp"); k = Kit(ctx, seed); m = "p_dark"
    k.cyl(0.0860, 0.0020, (0, 0, 0), "p_soft", n=36, bev=0.0004); k.lathe([(0, 0.0018), (0.0880, 0.0018), (0.0900, 0.0034), (0.0900, 0.0150), (0.0884, 0.0170), (0.0220, 0.0182), (0.0140, 0.0205), (0.0130, 0.0420), (0, 0.0420)], (0, 0, 0), m, n=44)
    if edge is not None:
        r = 0.0024; k.tube(hl.catmull([(0.010, 0.086, 0.0085), (0.014, 0.108, 0.0040), (0.030, max(edge * 0.6, 0.13), r), (0.022, edge - 0.012, r), (0.021, edge + 0.0052, r - 0.0004), (0.021, edge + 0.0085, -0.030), (0.022, edge + 0.0085, -0.120)], 5), r, "p_black", 7)
    k.done("weight", root); ctx.col(root, (0.160, 0.160, 0.0170), (0, 0, 0.0085)); ctx.col(root, (0.026, 0.026, 0.026), (0, 0, 0.030))
    k.lathe([(0, 0), (0.0068, 0), (0.0074, 0.0008), (0.0070, 0.0082), (0.0060, 0.0090), (0, 0.0090)], (0, 0, 0), "steel", n=20); k.box((-0.0006, 0.0010, 0.0084), (0.0006, 0.0062, 0.0093), "p_white", 0, 1); s = k.done("switch", root, (0.0560, -0.0400, 0.0172)); ctx.hs(s, {"joint": "rotary", "axis": "z", "min": 0, "max": 90, "detents": [0, 90], "feel": "knob_click", "part": "switch", "name": "lamp switch"}); ctx.col(s, (0.016, 0.016, 0.010), (0, 0, 0.005))
    k.cyl(0.0135, 0.0060, (0, 0, 0.0425), m, n=24)
    for q in (-1, 1): k.box((q * 0.0100, -0.0090, 0.0470), (q * 0.0072, 0.0090, A[2] + 0.0090), m, 0.0020)
    a = k.done("arm", root, (0, 0, 0.0425), pivot=(0, 0, 0.0425)); ctx.hs(a, {"joint": "rotary", "axis": "z", "min": -150, "max": 150, "feel": "knob", "friction": 1.6, "mass": 0.2, "part": "arm", "name": "lamp arm"}); ctx.col(a, (0.024, 0.024, 0.026), (0, 0, 0.016))
    def pin(p): k.cyl(0.0032, 0.0250, (p[0] - 0.0125, p[1], p[2]), "steel", "x", 0.0006, 12)
    def bars(p, q, x, mat=m):
        for t in (-1, 1): k.rod((t * x, p[1], p[2]), (t * x, q[1], q[2]), 0.0036, mat, 12)
    def eye(p, w): k.cyl(0.0078, 2 * w, (p[0] - w, p[1], p[2]), m, "x", 0.0010, 20)
    def flat(o, p, q):                                          # collider along the bar
        d = [q[i] - p[i] for i in range(3)]; L = math.hypot(d[1], d[2]); ctx.col(o, (0.016, 0.012, L - 0.020), [(q[i] - p[i]) / 2 for i in range(3)], (math.degrees(math.atan2(-d[1], d[2])), 0, 0))
    def joint(name, parent, at, up, lo, hi, part, label, mass, friction): o = k.done(name, parent, [at[i] - up[i] for i in range(3)], pivot=at); ctx.hs(o, {"joint": "rotary", "axis": "x", "min": lo, "max": hi, "rest": 0, "feel": "knob", "friction": friction, "mass": mass, "part": part, "name": label}); return o
    pin(A); eye(A, 0.0068); bars(A, B, 0.0042); eye(B, 0.0068); lo = joint("lower", a, A, (0, 0, 0.0425), -34, 30, "riser", "lamp arm", 0.25, 3.0); flat(lo, A, B)
    pin(B); [k.box((q * 0.0125, B[1] - 0.0090, B[2] - 0.0090), (q * 0.0080, B[1] + 0.0090, B[2] + 0.0090), m, 0.0020) for q in (-1, 1)]; bars(B, C, 0.0102); up = joint("upper", lo, B, A, -30, 34, "riser", "lamp arm", 0.22, 2.4); flat(up, B, C)
    # bar: aluminium profile, diffuser under it, one end cap scratched by the shelf it used to hit
    z = C[2]; pin(C); eye(C, 0.0072); k.box((-0.0120, C[1] - 0.0100, z - 0.0165), (0.0120, C[1] + 0.0100, z - 0.0060), m, 0.0020); k.box((-0.168, C[1] - 0.0170, z - 0.0290), (0.168, C[1] + 0.0170, z - 0.0155), "p_dark", 0.0030, 3)
    for q in (-1, 1): k.box((q * 0.1700, C[1] - 0.0166, z - 0.0288), (q * 0.1675, C[1] + 0.0166, z - 0.0158), "p_black", 0.0010)
    hd = joint("head", up, C, B, -45, 60, "head", "lamp", 0.3, 1.2); ctx.col(hd, (0.338, 0.034, 0.014), (0, 0, -0.0222)); g = hl.box("strip", (0.310, 0.022, 0.0016), (0, 0, -0.0292), ctx.mat("light_lens"), hd, 0.0004, 1); g["group"] = group; g.visible_shadow = False
    ctx.fx("beam", {"part": "beam", "watts": watts}, (0, 0, -0.034), hd); ctx.fx("glow", {"light": {"group": group, "type": "rect", "size": [0.30, 0.03], "watts": round(watts * 0.5, 2), "kelvin": 3300}}, (0, 0, -0.045), hd)
    return ctx.hs(root, {"prop": True, "mass": 2.3, "mat": "metal", "collider": "compound", "behavior": "lamp_study", "group": group, "name": "desk lamp", "com": [0, 0, 0.05]})
