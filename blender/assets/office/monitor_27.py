"""27 inch monitor on its stand (Merrin), 61 x 57 x 21 cm. Origin: under the foot, screen to -Y. The picture is drawn by the behaviour computer (role "screen", n = 0 first, 1 second display).
cam=True: small camera clipped to the upper edge. edge = distance from the origin to the back edge of the desk: there the cable disappears; None = no cable.
Parts: head (tilts, hinge), screen (0-1 UVs, 597 x 336 mm), power (key under the lower right corner)."""
import hl
from office_common import Kit, lay, screen
META = {"id": "monitor_27", "size": [0.612, 0.210, 0.566], "room": "f2_office"}
W, H, SW, SH, C = 0.612, 0.362, 0.5970, 0.3360, 0.385       # outside, picture (27 inch 16:9), height of the middle: the lower edge is 20 cm above the desk
DZ = 0.0055                                                 # the picture sits higher than the middle: 7.5 mm rim above, 18.5 below

def build(ctx, seed=0, n=0, cam=False, edge=None):
    root = ctx.root("monitor"); k = Kit(ctx, seed)
    # foot: steel plate with rubber under it, column
    k.ext(hl.rounded_rect(0.250, 0.200, 0.018, 5), 0.0105, (0, 0.005, 0.0015), "office_plastic", "xy", 0.003); k.ext(hl.rounded_rect(0.236, 0.186, 0.014, 4), 0.0020, (0, 0.005, 0), "p_soft", "xy", 0)
    k.sweep([(0, 0.060, 0.010), (0, 0.0600, 0.180), (0, 0.0575, C + 0.040)], hl.rounded_rect(0.066, 0.020, 0.008, 4), "office_plastic", (0, 1, 0)); k.cyl(0.016, 0.0006, (0, 0.0503, 0.130), "p_soft", "y", 0, 20); k.cyl(0.016, 0.0006, (0, 0.0703, 0.130), "p_soft", "y", 0, 20)            # the hole for cables: a dark disc on each side of the column
    k.done("stand", root); ctx.col(root, (0.250, 0.200, 0.012), (0, 0.005, 0.006)); ctx.col(root, (0.066, 0.020, C), (0, 0.060, C / 2 + 0.012))
    head = hl.empty("head", (0, 0.040, C), root)            # tilts around the joint behind the panel; below everything is measured from there, front = -0.050
    f = -0.050; o = [(x, z) for x, z in hl.rounded_rect(W, H, 0.0065, 4)]; hole = [(x, z + DZ) for x, z in hl.rounded_rect(SW + 0.0006, SH + 0.0006, 0.0012, 1)][::-1]
    k.ext(o, 0.0030, (0, f + 0.0030, 0), "p_black", "xz", 0.0008, 1, holes=(hole,)); k.ext([(x * 0.998, z * 0.997) for x, z in o], 0.0110, (0, f + 0.0139, 0), "office_plastic", "xz", 0.0030)
    k.ext(hl.rounded_rect(0.430, 0.235, 0.030, 5), 0.0220, (0, f + 0.0350, -0.012), "office_plastic", "xz", 0.012, 3); k.box((-0.050, f + 0.034, -0.050), (0.050, -0.004, 0.050), "office_plastic", 0.004); k.box((-0.028, -0.006, -0.028), (0.028, 0.012, 0.028), "office_plastic", 0.004)   # the last one is the neck: 4 mm deep in the column (its front is at +0.008 here), also when tilted
    for i in range(9): k.box((-0.150, f + 0.0350, 0.060 + i * 0.0045), (0.150, f + 0.0356, 0.0620 + i * 0.0045), "p_soft", 0, 1)
    k.print("spec", 0.056, 0.034, (0.120, f + 0.0351, -0.070), "y"); k.print("merrin", 0.034, 0.0079, (0, f - 0.0001, -H / 2 + 0.0098), "-y", 0.00012)
    for i in range(3): k.box((-0.085 + i * 0.026, f + 0.0195, -0.1235), (-0.068 + i * 0.026, f + 0.0285, -0.1300), "p_soft", 0.0006, 1)      # sockets in the lower side of the bulge (its lower side is at -0.1295 where it is thickest)
    if cam:                                                 # webcam: clip over the edge, body, lens, its lid is pushed half over it
        z = H / 2; k.box((-0.0450, f - 0.0070, z + 0.0008), (0.0450, f + 0.0180, z + 0.0265), "p_black", 0.0085, 3); k.box((-0.020, f - 0.0045, z - 0.0050), (0.020, f - 0.0002, z + 0.0040), "p_black", 0.001); k.box((-0.018, f + 0.0142, z - 0.0330), (0.018, f + 0.0175, z + 0.0040), "p_black", 0.001)
        k.cyl(0.0088, 0.0014, (0, f - 0.0068, z + 0.0138), "p_gloss", "y", 0.0004, 24); k.cyl(0.0042, 0.0004, (0, f - 0.0081, z + 0.0138), "chrome", "y", 0, 16); k.cyl(0.0036, 0.0005, (0, f - 0.0083, z + 0.0138), "p_gloss", "y", 0, 16); k.box((0.0030, f - 0.0098, z + 0.0050), (0.0160, f - 0.0084, z + 0.0226), "p_dark", 0.0008, 1)
        k.tube(hl.catmull([(0.012, f + 0.0175, z + 0.012), (0.030, f + 0.040, z + 0.004), (0.034, f + 0.046, z - 0.060), (0.030, f + 0.041, -0.060), (0.010, f + 0.046, -0.130)], 5), 0.0017, "p_black", 6)
    if edge is not None:
        for x in (-0.0765, -0.0505): k.box((x - 0.0065, f + 0.0200, -0.1515), (x + 0.0065, f + 0.0280, -0.1295), "p_black", 0.0020, 2)      # plugs, pointing down
    k.done("panel", head); screen(ctx, head, SW, SH, (0, f + 0.0026, DZ), (90, 0, 0), "screen", "screen", 0.001, 0.0010, n=n)
    b = k.box((-0.0100, -0.0030, -0.0022), (0.0100, 0.0030, 0.0008), "p_dark", 0.0006, 1); p = k.done("power", head, (W / 2 - 0.045, f + 0.0080, -H / 2 - 0.0002)); ctx.hs(p, {"joint": "press", "axis": "z", "depth": 0.0010, "feel": "button", "part": "power", "name": "monitor"}); ctx.col(p, (0.020, 0.007, 0.005), (0, 0, -0.001))
    led = k.box((-0.0016, -0.0002, -0.0005), (0.0016, 0.0003, 0.0005), "dsk_led", 0, 1); led = k.done("led", head, (W / 2 - 0.018, f - 0.0002, -H / 2 + 0.0070)); ctx.hs(led, {"part": "led"})
    ctx.col(head, (W, 0.0140, H), (0, f + 0.0070, 0)); ctx.col(head, (0.430, 0.0240, 0.235), (0, f + 0.0250, -0.012))
    ctx.hs(head, {"joint": "hinge", "axis": "x", "min": -14, "max": 4, "rest": 0, "feel": "generic", "friction": 26, "part": "head", "name": "monitor"})
    if edge is not None:                                    # power and picture lead, tied together with a strip, over the back edge of the desk
        for i, (x, r, px) in enumerate(((0.007, 0.0030, -0.0505), (-0.007, 0.0034, -0.0765))):     # out of the plug, through the hole in the column, down behind it, over the desk
            q = [(px, 0.0140, C - 0.146), (px + 0.002, 0.0150, C - 0.178), (px * 0.55 + x * 0.45, 0.0280 - 0.004 * i, 0.158 - 0.006 * i), (x, 0.0500, 0.133), (x, 0.0720, 0.124), (x, 0.0960 + 0.006 * i, 0.070), (x + 0.004, 0.128 + 0.008 * i, 0.0065 + r), (x * 1.6 + 0.006, max(edge - 0.045, 0.165), 0.0010 + r), (x * 1.9, edge + 0.004, 0.0030 + r), (x * 1.8, edge + 0.014, -0.030), (x * 1.8, edge + 0.012, -0.100)]
            k.tube(hl.catmull(q, 5), r, "p_black", 8)
        k.done("cables", root)
    return ctx.hs(root, {"prop": True, "mass": 5.6 if not cam else 5.8, "mat": "plastic", "collider": "compound", "name": "monitor", "behavior": "computer", "role": "screen", "n": n, "com": [0, 0.030, 0.20], "breakable": False})
