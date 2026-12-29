"""Desk that goes up and down (white oak top on black steel legs, two motors), 160 x 76 cm, 73.5 cm high at rest. Origin: floor under the middle of the top, the person sits at -Y.
Part "top" is a vertical slide joint (0 to 42 cm) that carries everything standing on it; the two keys under the front edge move it (behaviour office_desk). Without that behaviour it stays where it is: its friction is 900 N.
plug = place of the receptacle in the frame of the desk (x, y, z): the lead of the desk ends there. pc = the sockets of the tower in the same frame: two picture leads go from them into the tray.
Part "lead": all of them; the behaviour lets their upper ends ride along when the desk goes up (hs x = from where to where along the desk that begins). tray=True: cable tray with power strip and too many cables.
TOP, EDGE: height and half size of the top for the layout."""
import hl
from office_common import Kit, board_top, lay, patch, RAD, math
META = {"id": "desk_office", "size": [1.60, 0.76, 0.735], "room": "f2_office"}
W, D, TOP, T = 1.60, 0.76, 0.735, 0.027            # 27 mm glued oak, usual for such tops
LX = 0.60                                          # middle of the legs; the feet are 60 cm deep, so the desk does not tip
LIFT = 0.42

def feet(k):
    for s in (-1, 1):
        x = s * LX
        k.box((x - 0.035, -0.300, 0.010), (x + 0.035, 0.300, 0.034), "metal_black", 0.004); k.box((x - 0.040, -0.025, 0.030), (x + 0.040, 0.025, 0.560), "metal_black", 0.003, grain="z")      # foot, outer tube
        k.box((x - 0.050, -0.045, 0.034), (x + 0.050, 0.045, 0.038), "metal_black", 0.0008)
        for y in (-0.27, 0.27): k.cyl(0.016, 0.0105, (x, y, 0), "p_soft", n=16, bev=0.002)
        for y in (-0.034, 0.034): k.bolt((x + 0.041, y, 0.038), "steel_dark", 0.004)

def top_parts(k, ctx):
    u = TOP - T                                    # underside
    for s in (-1, 1):
        x = s * LX; k.box((x - 0.034, -0.019, 0.110), (x + 0.034, 0.019, u - 0.040), "steel_dark", 0.002, grain="z")                      # inner tube, runs inside the outer one
        k.box((x - 0.020, -0.320, u - 0.012), (x + 0.020, 0.320, u - 0.0002), "metal_black", 0.002); k.box((x - 0.046, -0.060, u - 0.075), (x + 0.046, 0.060, u - 0.010), "office_plastic", 0.008)       # cross arm, motor box
        for y in (-0.30, 0.30): k.bolt((x, y, u - 0.0125), "steel_dark", 0.0045, "-z")
    for y in (-0.040, 0.040): k.box((-LX, y - 0.012, u - 0.046), (LX, y + 0.012, u - 0.022), "metal_black", 0.002)
    k.box((-0.110, -0.055, u - 0.060), (0.130, 0.055, u - 0.020), "office_plastic", 0.006); k.print("spec", 0.060, 0.036, (0.030, -0.0552, u - 0.040), "-y", 0.0002)

def tray(k, ctx, seed):
    """Wire tray under the back edge with what every desk hides."""
    u = TOP - T; z = u - 0.105; y0, y1 = 0.175, 0.300; r = 0.0022; ys = [y0, y0 + 0.031, y0 + 0.063, y0 + 0.094, y1]
    for y in ys: k.rod((-0.46, y, z), (0.46, y, z), r, "metal_black", 6)
    for y in (y0, y1): k.rod((-0.46, y, z + 0.040), (0.46, y, z + 0.040), r, "metal_black", 6)
    for i in range(12): x = -0.451 + i * 0.082; k.tube([(x, y0, z + 0.042), (x, y0, z), (x, y1, z), (x, y1, z + 0.042)], r, "metal_black", 6)
    for x in (-0.34, 0.34):
        for y in (y0, y1): k.rod((x, y, z + 0.040), (x, y, u - 0.0002), 0.003, "metal_black", 8)
    # power strip, two power supplies, loops of cable that nobody ever cuts to length. The wires of the tray are 4.4 mm thick, things lie on them
    b = z + r; k.box((-0.36, 0.205, b), (-0.02, 0.255, b + 0.034), "p_white", 0.006)
    for i in range(6): x = -0.325 + i * 0.054; k.box((x - 0.013, 0.218, b + 0.033), (x + 0.013, 0.242, b + 0.0346), "p_light", 0.002); k.box((x - 0.012, 0.217, b + 0.034), (x + 0.012, 0.243, b + (0.062 if i in (0, 2, 3, 5) else 0.0345)), "p_black" if i != 3 else "p_white", 0.004)
    k.box((0.060, 0.190, b), (0.180, 0.242, b + 0.031), "office_plastic", 0.005); k.box((0.235, 0.200, b), (0.330, 0.245, b + 0.028), "office_plastic", 0.005)
    rn = k.rng
    for i, (x, c) in enumerate(((-0.271, "p_black"), (-0.163, "p_black"), (-0.055, "p_black"), (-0.40, "p_light"), (0.21, "p_black"))):
        p = [(x, 0.230, b + 0.060)] + [(x + 0.10 * (j + 1) + rn.uniform(-0.02, 0.02), 0.236 + rn.uniform(-0.034, 0.034), b + 0.008 + rn.uniform(0.002, 0.030) + 0.030 * (j in (1,))) for j in range(4)] + [(x + 0.44 + 0.02 * i, 0.276, b + 0.030), (x + 0.46 + 0.02 * i, 0.340, u + 0.004)]
        p = [(min(q[0], 0.445), q[1], q[2]) for q in p]; k.tube(hl.catmull(p, 4), 0.0027 + 0.0004 * (i % 2), c, 6)
    a = [(0.10 + 0.045 * math.cos(t * 0.9), 0.268 + 0.018 * math.sin(t * 0.9), b + 0.040 + 0.0016 * t) for t in range(24)]; k.tube(a, 0.0022, "p_light", 6)

def build(ctx, seed=0, plug=None, pc=(), has_tray=True):
    root = ctx.root("desk_office"); k = Kit(ctx, seed); feet(k); k.done("legs", root)
    for s in (-1, 1): ctx.col(root, (0.07, 0.60, 0.034), (s * LX, 0, 0.017)); ctx.col(root, (0.08, 0.05, 0.530), (s * LX, 0, 0.295))
    top = hl.empty("top", (0, 0, 0), root); m = ctx.mat("oak_furniture")
    o = board_top("oak", hl.rounded_rect(W, D, 0.018, 4), T, 6, m, m, top, (0, 0, TOP), edge=0.0035, seed=seed + 5, grain="x", segs=2); o.name = "oak"
    top_parts(k, ctx)
    # cover of the cable hole and what lies on the back edge
    k.lathe([(0.0, 0.0012), (0.024, 0.0012), (0.0246, 0.0020), (0.031, 0.0020), (0.0322, 0.0010), (0.0324, 0.0), (0.0, 0.0)], (0.060, 0.330, TOP), "p_black", n=28)
    if has_tray: tray(k, ctx, seed)
    box = (0.625, -D / 2 + 0.014); k.box((box[0] - 0.043, box[1] - 0.010, TOP - T - 0.030), (box[0] + 0.043, box[1] + 0.055, TOP - T - 0.0002), "p_black", 0.004); k.print("desk_lcd", 0.070, 0.022, (box[0], box[1] - 0.0101, TOP - T - 0.0155), "-y", 0.0003)
    k.done("frame", top)
    # invisible keys in front of the printed arrows would look the same as no keys: these stand out 1.2 mm
    for name, dx in (("up", -0.0245), ("down", 0.0245)):
        k.box((-0.0075, -0.0012, -0.0065), (0.0075, 0.0004, 0.0065), "p_dark", 0.0005, 1); b = k.done("key_" + name, top, (box[0] + dx, box[1] - 0.0104, TOP - T - 0.0155)); ctx.hs(b, {"joint": "press", "axis": "y", "depth": 0.0009, "feel": "button", "part": name, "name": "desk " + name}); ctx.col(b, (0.016, 0.004, 0.014), (0, 0, 0))
    ctx.col(top, (W, D, T), (0, 0, TOP - T / 2)); ctx.col(top, (1.24, 0.13, 0.060), (0, 0, TOP - T - 0.030))
    if has_tray: ctx.col(top, (0.92, 0.13, 0.100), (0, 0.2375, TOP - T - 0.057))
    ctx.hs(top, {"joint": "slide", "axis": "z", "min": 0, "max": LIFT, "feel": "generic", "friction": 900, "damping": 400, "hand": 1, "mass": 34, "stop": 0, "part": "top", "name": "desk"})
    if plug:                                       # the lead of the strip: out of the tray, a slack loop, up to the wall
        x, y, z = plug; e = [(-0.44, 0.245, TOP - T - 0.085), (-0.50, 0.300, 0.52), (-0.53, 0.335, 0.30), (-0.60, 0.358, 0.115), (x + 0.050, y - 0.038, 0.150), (x - 0.017, y - 0.036, 0.205), (x - 0.021, y - 0.044, z - 0.085), (x - 0.006, y - 0.038, z - 0.016)]          # passes beside the plug below it, behind the lead of the computer
        k.tube(hl.catmull(e, 6), 0.0034, "p_white", 8); k.box((x - 0.0140, y - 0.050, z - 0.017), (x + 0.0140, y - 0.0065, z + 0.017), "p_white", 0.005)
    for i, (x, y, z) in enumerate(pc):            # picture leads: plug, a wide bow behind the leg (the foot ends at y 0.30), up over the end of the tray, down between the other cables
        k.box((x - 0.0075, y, z - 0.0055), (x + 0.0075, y + 0.036, z + 0.0055), "p_black", 0.0025); q = [(x, y + 0.034, z), (x + 0.008, y + 0.058, z + 0.004), (x + 0.075, y + 0.066, z + 0.045 - 0.020 * i), (-0.735 + 0.020 * i, 0.336, 0.205 - 0.040 * i), (-0.600 + 0.012 * i, 0.326 - 0.012 * i, 0.420 - 0.030 * i), (-0.515, 0.292 - 0.014 * i, 0.600), (-0.455, 0.262 - 0.020 * i, 0.630), (-0.390, 0.246 - 0.014 * i, 0.632), (-0.345, 0.230, 0.646)]
        k.tube(hl.catmull(q, 5), 0.0034 - 0.0005 * i, "p_black", 8)
    if plug or pc: l = k.done("lead", root); ctx.hs(l, {"part": "lead", "x": [-0.64, -0.47]})
    return ctx.hs(root, {"behavior": "office_desk", "name": "desk"})
