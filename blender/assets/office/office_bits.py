"""Second round of the office (cook/lanes/C/office.md): what a person hangs up, drops or never puts away. Everything uses the office atlas. kind:
board     cork board 60 x 45 cm in a thin oak frame, fixed. Origin: middle on the wall, front -Y. On it: Theo's bridge, the start number of last year, the invitation, phone numbers, a curled receipt, spare pins
plan      training plan with two strips of blue tape, a corner has come off. Origin: middle of the upper edge on the wall, front -Y
chalk     block of gym chalk, one corner gone
loop      wide rubber loop, dropped: stands on its edge as such loops do
pump      hand pump for the exercise ball, lies along X, its handle half out
medal     medal of the 5K on a ribbon, hangs over a hook like the bands of gym_soft (origin = hook)
shoebox   box of the running shoes, 33 cm along X, lid not quite straight. Front label at -Y
wrapper   wrapper of an oat bar, twisted once, lies along X"""
import numpy as np
import hl
from office_common import PAPER, Kit, dk, lay, limp, math, move, prop, random, rest, sheet_mesh, slab
META = {"id": "office_bits", "size": [0.60, 0.030, 0.45], "room": "f2_office"}
HANG = ["gadget_stuck", "use_sticky", "use_target"]

def hung(ctx, k, name, w, h, x, z, y, a=0.0, lift=0.010, side=0.4, seed=0, nx=4, ny=7):
    """Sheet that hangs from its upper edge on a wall plane y (front -Y): middle at (x, z), turned by a degrees, its lower end stands off by `lift`, more on one side (side -1 to 1)."""
    L = limp(seed, 0.0004, 13); fn = lambda X, Y: (X, Y, 0.0004 + L(X, Y) * np.clip((h / 2 - Y) / h * 3, 0, 1) + lift * np.clip((h / 2 - Y) / h, 0, 1) ** 2.6 * (1 + side * 2 * X / w))
    o = slab(ctx, "sheet", w, h, name, fn=fn, nx=nx, ny=ny); move(o, (0, 0, 0), (90, 0, 0)); move(o, (x, y, z), (0, a, 0)); return k.add(o)

def pin(k, x, z, y, m, s=1.0):
    """Head of a push pin: foot disc, waist, cap."""
    k.lathe([(0, 0), (0.0046 * s, 0), (0.0046 * s, 0.0012), (0.0026 * s, 0.0026), (0.0026 * s, 0.0070), (0.0040 * s, 0.0085), (0.0040 * s, 0.0098), (0, 0.0100)], (x, y, z), m, "y", 10)

def board(ctx, seed):
    root = ctx.root("cork_board"); k = Kit(ctx, seed); W, H, w, d = 0.600, 0.450, 0.018, 0.014; y = -0.0080
    for s in (-1, 1): k.box((-W / 2, -d, s * (H / 2 - w / 2) - w / 2), (W / 2, -0.0008, s * (H / 2 - w / 2) + w / 2), "oak_furniture", 0.0015, 1, grain="x"); k.box((s * (W / 2 - w / 2) - w / 2, -d, -H / 2 + w), (s * (W / 2 - w / 2) + w / 2, -0.0008, H / 2 - w), "oak_furniture", 0.0015, 1, grain="z")
    k.print("cork", W - 2 * w + 0.004, H - 2 * w + 0.004, (0, y + 0.0040, 0), "-y", 0.0040, sw="kraft")                 # front of the cork = y
    hung(ctx, k, "kid_bridge", 0.216, 0.160, -0.142, 0.104, y - 0.0002, -2.5, 0.007, 0.5, 1); pin(k, -0.226, 0.172, y - 0.0012, "b_red"); pin(k, -0.050, 0.178, y - 0.0012, "b_white")
    hung(ctx, k, "phones", 0.100, 0.150, -0.206, -0.106, y - 0.0002, 1.6, 0.012, -0.7, 2); pin(k, -0.203, -0.043, y - 0.0012, "b_blue")
    hung(ctx, k, "bib", 0.200, 0.150, 0.146, -0.102, y - 0.0002, 4.2, 0.016, 0.6, 3); pin(k, 0.059, -0.0285, y - 0.0012, "b_yellow"); pin(k, 0.243, -0.042, y - 0.0012, "b_red")
    hung(ctx, k, "invite", 0.152, 0.102, 0.170, 0.108, y - 0.0002, -5.0, 0.004, -0.4, 4, 3, 4); pin(k, 0.166, 0.150, y - 0.0012, "b_green")
    # receipt under one pin: a strip that rolls itself up from below
    R = lambda X, Y: (X, Y, 0.0005 + 0.034 * np.clip((0.02 - Y) / 0.085, 0, 1) ** 1.7); o = slab(ctx, "receipt", 0.057, 0.130, "paper", fn=R, nx=2, ny=9); move(o, (0, 0, 0), (90, 0, 0)); move(o, (-0.052, y - 0.0002, -0.075), (0, 3.0, 0)); k.add(o); pin(k, -0.050, -0.018, y - 0.0012, "b_blue")
    for x, z, m in ((-0.062, -0.186, "b_red"), (-0.044, -0.181, "b_yellow"), (-0.029, -0.188, "b_blue"), (-0.013, -0.183, "b_white"), (0.020, 0.186, "b_yellow")): pin(k, x, z, y, m)
    k.tube([(0.020 + 0.0145 * math.sin(a) * (1 + 0.25 * math.sin(2 * a)), y - 0.0060, 0.163 + 0.0230 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]], 0.0009, "leather_tan", 5, closed=True)                 # rubber band over the last pin
    k.done("board", root); ctx.col(root, (W, d - 0.001, H), (0, -d / 2 - 0.0005, 0)); return ctx.hs(root, {"name": "cork board"})

def plan(ctx, seed):
    root = ctx.root("training_plan"); k = Kit(ctx, seed); w, h = 0.2159, 0.2794; L = limp(seed, 0.0005, 12)
    def fn(X, Y): t = np.clip((h / 2 - Y) / h, 0, 1); c = np.clip((X + w / 2) / 0.09, 0, 1); e = np.clip((h / 2 - Y) / 0.09, 0, 1); return X, Y, 0.0003 + L(X, Y) * t * 2 + 0.013 * t ** 2.4 * (1 + 0.5 * X / w) + 0.010 * np.clip((X - Y * 0 - 0.050) / 0.058, 0, 1) ** 2 * np.clip((Y - 0.055) / 0.085, 0, 1) ** 1.5          # the upper right corner is loose, its tape gave up
    o = slab(ctx, "sheet", w, h, "plan5k", fn=fn, nx=6, ny=9); move(o, (0, 0, 0), (90, 0, 0)); move(o, (0, -0.0002, -h / 2)); k.add(o)
    for x, z, a, s in ((-0.094, -0.004, 38, 0.052), (0.004, 0.002, -3, 0.060)): t = hl.box("tape", (s, 0.0003, 0.024), (0, 0, 0), None, None, 0, 1); hl.update(); move(t, (x, -0.0014, z), (0, a, 0)); k.add(t, "p_blue")
    k.done("plan", root); ctx.col(root, (w - 0.004, 0.0012, h - 0.004), (0, -0.0012, -h / 2)); return prop(ctx, root, 0.0046, "paper", "training plan", behavior=HANG, hang=[0, 0, 0], **dk.reading(0.38, -14, -0.07))

def chalk(ctx, seed):
    root = ctx.root("chalk"); k = Kit(ctx, seed); o = k.ext([(-0.028, -0.026), (0.016, -0.026), (0.027, -0.013), (0.028, 0.026), (-0.027, 0.027)], 0.026, (0, 0, 0), "p_white", "xy", 0.0040, 2)
    k.done("chalk", root); ctx.col(root, (0.054, 0.052, 0.026), (0, 0, 0.013)); return prop(ctx, root, 0.054, "paper", "gym chalk")

def loop(ctx, seed):
    """Rubber 60 cm around, 50 mm wide, 0.9 mm thick."""
    root = ctx.root("loop_band"); k = Kit(ctx, seed); P = []
    for i in range(26): a = 2 * math.pi * i / 26; q = 1 + 0.13 * math.sin(2 * a + 0.7) + 0.07 * math.sin(3 * a + seed); P.append((0.112 * q * math.cos(a), 0.070 * q * math.sin(a) - 0.024 * math.exp(-((math.cos(a) - 0.2) / 0.35) ** 2) * (math.sin(a) > 0), 0.0252))
    k.sweep(P, hl.rounded_rect(0.0010, 0.0500, 0.0003, 1), "p_teal", (0, 0, 1), True); k.done("band", root); ctx.col(root, (0.200, 0.110, 0.050), (0, 0, 0.0252)); return prop(ctx, root, 0.031, "rubber", "loop band")

def pump(ctx, seed):
    root = ctx.root("ball_pump"); k = Kit(ctx, seed); r = 0.0190; k.lathe([(0, 0), (0.0120, 0), (0.0170, 0.003), (0.0190, 0.008), (0.0190, 0.020), (0.0180, 0.022), (0.0180, 0.168), (0.0190, 0.170), (0.0190, 0.182), (0.0150, 0.186), (0, 0.186)], (-0.130, 0, r), "p_blue", "x", 20)
    k.cyl(0.0045, 0.0750, (0.055, 0, r), "steel", "x", 0.0003, 10); k.box((0.126, -0.046, r - 0.0110), (0.148, 0.046, r + 0.0110), "p_black", 0.0070, 3); k.lathe([(0, 0), (0.0040, 0), (0.0062, 0.010), (0.0090, 0.024), (0, 0.024)], (-0.152, 0, r), "p_white", "x", 12)                  # rod, handle, cone for the valve
    k.done("pump", root); ctx.col(root, (0.206, 0.036, 0.038), (-0.047, 0, r)); ctx.col(root, (0.090, 0.012, 0.012), (0.100, 0, r)); ctx.col(root, (0.022, 0.092, 0.022), (0.137, 0, r)); return prop(ctx, root, 0.21, "plastic", "ball pump")

def medal(ctx, seed):
    """The strands come down left and right of the hook wire (it sticks out of the wall) and meet at the ring. Same numbers at the hook as `bands` in gym_soft.py: the lower side of the ribbon 4.2 mm over the origin."""
    root = ctx.root("medal"); k = Kit(ctx, seed); y = -0.030; D = 0.388; P = [(-0.0040, y - 0.0015, -D), (-0.0170, y - 0.0030, -D * 0.72), (-0.0150, y - 0.0010, -D * 0.34), (-0.0062, y, -0.020), (-0.0046, y, 0.0010), (0, y, 0.0048), (0.0046, y, 0.0010), (0.0066, y, -0.020), (0.0190, y - 0.0010, -D * 0.38), (0.0160, y - 0.0030, -D * 0.76), (0.0040, y - 0.0015, -D)]
    k.sweep(hl.catmull(P, 4), hl.rounded_rect(0.0011, 0.0220, 0.0004, 1), "p_teal", (0, 1, 0)); c = -D - 0.0330; k.tube([(0.0085 * math.sin(a), y - 0.0015, -D - 0.0030 + 0.0060 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], 0.0011, "brass", 6, closed=True)
    k.cyl(0.0250, 0.0030, (0, y, c), "brass", "y", 0.0008, 30); k.print("medal", 0.0470, 0.0470, (0, y - 0.0030, c), "-y", 0.0002, 0.0230)
    k.done("medal", root); ctx.col(root, (0.050, 0.004, 0.050), (0, y - 0.0015, c)); ctx.col(root, (0.030, 0.020, 0.350), (0, y - 0.0015, -0.205)); ctx.col(root, (0.030, 0.012, 0.028), (0, y, -0.010)); return prop(ctx, root, 0.085, "metal", "5K medal", hang=[0, y, 0.0])

def shoebox(ctx, seed):
    root = ctx.root("shoe_box"); k = Kit(ctx, seed); W, D, H = 0.330, 0.200, 0.120; k.box((-W / 2, -D / 2, 0), (W / 2, D / 2, H - 0.002), "p_teal", 0.0015, 1); k.box((-W / 2 - 0.0035, -D / 2 - 0.0035, H - 0.0330), (W / 2 + 0.0035, D / 2 + 0.0035, H), "p_cream", 0.0015, 1, rot=(0, 0.5, 0.8))
    k.print("tarn", 0.092, 0.050, (0.095, -D / 2, 0.046), "-y", 0.0003); k.box((-0.080, -D / 2 - 0.0008, 0.0855), (-0.020, -D / 2 + 0.0002, 0.0870), "p_soft", 0, 1); k.done("box", root); ctx.col(root, (W + 0.006, D + 0.006, H), (0, 0, H / 2)); return prop(ctx, root, 0.31, "cardboard", "shoe box")

def wrapper(ctx, seed):
    root = ctx.root("wrapper"); L = limp(seed, 0.0011, 34); q = 0.9 + 0.2 * math.sin(seed); f = lambda X, Y: (X * 0.93, Y * np.cos(X * 6 * q) * 0.94, 0.0045 + L(X, Y) + 0.0085 * np.sin(X * 23 * q + 0.6) ** 2 * (0.4 + 0.6 * np.cos(Y * 60)) + Y * np.sin(X * 6 * q) * 0.55); o = slab(ctx, "wrapper", 0.150, 0.066, "bar", "steel", fn=f, nx=14, ny=4, t=0.00012); rest(o, 0.0002); o.parent = root
    ctx.col(root, (0.134, 0.050, 0.010), (0, 0, 0.0052)); return prop(ctx, root, 0.0014, "plastic", "wrapper", behavior=PAPER)

def build(ctx, seed=0, kind="board"): return {"board": board, "plan": plan, "chalk": chalk, "loop": loop, "pump": pump, "medal": medal, "shoebox": shoebox, "wrapper": wrapper}[kind](ctx, seed)
