"""Drinks fridge with a glass door, 0.595 x 0.575 x 0.860 m: black steel body, brushed steel door frame with a tube handle, black inside, three wire shelves with steel fronts, light bar, air grille with louvres, display strip.
Front -Y, origin on the floor. Joint "door" (hinge on the right, opens 110 degrees), part "display" (screen), light group loft_fridge. Behaviour bar_fridge. SHELF = heights a bottle or can stands on, y range of the shelves in DEEP."""
import math
import hl
from loft_common import *
META = {"id": "bar_fridge", "size": [0.595, 0.640, 0.860], "room": "f3_loft"}
W, D, H, T, DOOR = 0.595, 0.530, 0.860, 0.034, 0.042; Z0, Z1 = 0.118, 0.800                       # body without door, wall, door thickness; inside from Z0 to Z1
SHELF = (Z0 + 0.0046, 0.3796, 0.5846); DEEP = (-0.205, 0.190)

def build(ctx, seed=0, group="loft_fridge"):
    m = ctx.mat; root = ctx.root("bar_fridge"); black, steel, dark, liner, chrome = m("loft_powder"), m("stainless_brushed"), m("loft_dark"), m("loft_arc_black"), m("loft_wire"); P = []; y0, y1 = -D / 2, D / 2; hw = W / 2
    # body
    for s in (-1, 1): a, b = sorted((s * hw, s * (hw - T))); B(P, "side", (a, y0, 0.012), (b, y1, H), black, 0.0025, 3)
    B(P, "top", (-hw + T, y0, Z1), (hw - T, y1, H), black, 0.0020); B(P, "back", (-hw + T, y1 - T, 0.10), (hw - T, y1, Z1), black, 0.0010); B(P, "floor", (-hw + T, y0, 0.082), (hw - T, y1 - T, Z0), liner, 0.0015); B(P, "liner", (-hw + T, y1 - T - 0.0030, Z0), (hw - T, y1 - T, Z1), liner, 0.0004)
    for s in (-1, 1): a, b = sorted((s * (hw - T), s * (hw - T - 0.0030))); B(P, "liner", (a, y0 + 0.004, Z0), (b, y1 - T - 0.003, Z1), liner, 0.0004)
    # machine bay: grille with louvres in front, feet
    zg0, zg1 = 0.016, 0.076; B(P, "bay", (-hw + T, y0 + 0.030, 0.014), (hw - T, y0 + 0.034, 0.082), dark, 0.0004); B(P, "rail", (-hw + T, y0 + 0.004, zg1), (hw - T, y0 + 0.030, 0.082), black, 0.0010); B(P, "rail", (-hw + T, y0 + 0.004, 0.012), (hw - T, y0 + 0.030, zg0), black, 0.0010)
    for i in range(6): P.append(hl.box("louvre", (W - 2 * T, 0.0016, 0.0115), (0, y0 + 0.016, zg0 + 0.0055 + (zg1 - zg0 - 0.006) * i / 5.4), black, None, 0.0004, 1, rot=(38, 0, 0)))
    for x in (-0.24, 0.24):
        for y in (y0 + 0.05, y1 - 0.05): P.append(hl.cyl("foot", 0.018, 0.0120, (x, y, 0.0005), dark, None, 0.0015, 20))
    # evaporator cover and fan at the back, light bar at the top
    B(P, "duct", (-0.190, y1 - T - 0.0250, 0.44), (0.190, y1 - T - 0.003, 0.76), liner, 0.006, 3); [P.append(hl.box("slot", (0.20, 0.0012, 0.0045), (0, y1 - T - 0.0254, 0.700 + 0.0100 * i), dark, None, 0.0005, 1)) for i in range(5)]; P.append(hl.lathe("fan_ring", [(0.050, 0), (0.0505, 0.0020), (0.046, 0.0030), (0.044, 0.0)], (0, y1 - T - 0.0250, 0.590), liner, None, 40, rot=(90, 0, 0))); P.append(hl.cyl("fan_hole", 0.0440, 0.0006, (0, y1 - T - 0.0250, 0.590), dark, None, 0, 36, rot=(90, 0, 0)))
    for r in (0.012, 0.022, 0.032, 0.042): P.append(hl.tube("guard", [(r * math.cos(2 * math.pi * i / 28), y1 - T - 0.0268, 0.590 + r * math.sin(2 * math.pi * i / 28)) for i in range(28)], 0.0009, mat=chrome, n=5, closed=True))
    B(P, "head", (-hw + T + 0.004, y0 + 0.004, Z1 - 0.0300), (hw - T - 0.004, y0 + 0.052, Z1), liner, 0.0030, 3); B(P, "tube_lens", (-0.190, y0 + 0.0560, Z1 - 0.0085), (0.190, y0 + 0.0700, Z1 - 0.0005), m("loft_white_plastic"), 0.0030, 3)
    # hinge plates, right
    for z in (0.0790, H - 0.0014): B(P, "hinge", (hw - 0.070, y0 - DOOR + 0.004, z - 0.0015), (hw - 0.004, y0 + 0.012, z + 0.0015), steel, 0.0006)
    # shelves: wires front to back on two cross rods, steel front, plastic runners at the walls
    ya, yb = DEEP; X = hw - T - 0.0085; n = 25
    for k, z in enumerate(SHELF):
        zr = z - 0.0021; w0 = []; rod(w0, (0, ya, zr), (0, yb, zr), 0.0021, chrome, 7, "wire"); P.append(merged("wires", (flat(w0[0]), [Matrix.Translation((-X + 0.012 + (2 * X - 0.024) * i / (n - 1), 0, 0)) for i in range(n)]), chrome)); [rod(P, (-X, y, zr - 0.0050), (X, y, zr - 0.0050), 0.0030, chrome, 10, "cross") for y in (ya + 0.018, (ya + yb) / 2, yb - 0.018)]
        if k: B(P, "trim", (-X, ya - 0.0100, z - 0.0165), (X, ya - 0.0010, z + 0.0050), steel, 0.0020, 3); [B(P, "runner", (min(s * (X + 0.0050), s * (X - 0.004)), ya, zr - 0.0165), (max(s * (X + 0.0050), s * (X - 0.004)), yb, zr - 0.0085), liner, 0.0015) for s in (-1, 1)]
    one(P, "fridge_body", root); c = lambda s, at: ctx.col(root, s, at)
    for s in (-1, 1): c((T, D, H - 0.012), (s * (hw - T / 2), 0, H / 2 + 0.006))
    c((W, D, H - Z1), (0, 0, (H + Z1) / 2)); c((W, T, H - 0.10), (0, y1 - T / 2, H / 2 + 0.05)); c((W - 2 * T, D, Z0 - 0.012), (0, 0, (Z0 + 0.012) / 2)); [c((2 * X, yb - ya + 0.010, 0.010), (0, (ya + yb) / 2 - 0.005, z - 0.005)) for z in SHELF]
    # display strip above the door opening: a small screen with the temperature
    s = np_mesh("display", [(-0.024, 0, -0.0085), (0.024, 0, -0.0085), (0.024, 0, 0.0085), (-0.024, 0, 0.0085)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], m("loft_led"), root, (-0.150, y0 + 0.0036, Z1 - 0.0150), angle=30); ctx.hs(s, {"part": "display"})
    ctx.fx("fridge_light", {"part": "lamp", "light": {"group": group, "type": "rect", "size": [0.36, 0.03], "watts": 3.2, "kelvin": 4300}}, (0, y0 + 0.063, Z1 - 0.0100), root)
    # door: mitred steel frame, black gasket, insulating glass with a black print round it, tube handle on the left
    # the pin sits in the front of the door: its hinge side turns on the spot and not 2 cm into the side of the bar
    za, zb = 0.0840, H - 0.0060; px, py = hw - 0.0060, y0 - DOOR + 0.0120; f = 0.0460; Q = []; yo, yi = y0 - DOOR, y0 - 0.0040; xa, xb = -hw + 0.0010, hw - 0.0010
    ring_ = [(xa, za), (xb, za), (xb, zb), (xa, zb)]; inner = [(xa + f, za + f), (xb - f, za + f), (xb - f, zb - f), (xa + f, zb - f)]
    Q.append(hl.extrude("frame", ring_, yi - yo, (0, yi, 0), steel, None, 0.0022, 3, plane="xz", holes=[inner], grain="z")); [B(Q, "mitre", (x, yo - 0.00005, z), (x + 0.0001, yo + 0.0001, z + 0.0001), dark, 0) for x, z in ()]
    g0 = [(x + (-0.004 if x < 0 else 0.004), z + (-0.004 if z < 0.4 else 0.004)) for x, z in inner]; Q.append(hl.extrude("print", g0, 0.0008, (0, yo + 0.0084, 0), dark, None, 0, 0, plane="xz", holes=[[(x + (0.016 if x < 0 else -0.016), z + (0.016 if z < 0.4 else -0.016)) for x, z in inner]]))
    Q.append(hl.extrude("gasket", [(x + (-0.012 if x < 0 else 0.012), z + (-0.012 if z < 0.4 else 0.012)) for x, z in inner], 0.0036, (0, y0 - 0.0002, 0), dark, None, 0.0012, 2, plane="xz", holes=[[(x + (0.002 if x < 0 else -0.002), z + (0.002 if z < 0.4 else -0.002)) for x, z in inner]]))
    hx = xa + f / 2; Q.append(hl.cyl("handle", 0.0080, 0.560, (hx, yo - 0.0380, (za + zb) / 2 - 0.280), steel, None, 0.0014, 24)); [Q.append(hl.cyl("post", 0.0062, 0.0380, (hx, yo - 0.0375, (za + zb) / 2 + q * 0.235), steel, None, 0.0004, 16, rot=(-90, 0, 0))) for q in (-1, 1)]
    d = one(Q, "fridge_door", root, (px, py, (za + zb) / 2)); g = hl.extrude("pane", g0, 0.0160, (0, yo + 0.0240, 0), m("glass_thin"), None, 0.0002, 1, plane="xz"); g = join_at([g], "fridge_glass", d, (0, 0, 0), pivot=(px, py, (za + zb) / 2))
    ctx.hs(d, {"joint": "hinge", "axis": "z", "min": 0, "max": 110, "feel": "fridge_door", "name": "door", "part": "door"}); ctx.col(d, (W - 0.004, DOOR - 0.006, zb - za), (-px, (yo + yi) / 2 - py, 0)); ctx.col(d, (0.018, 0.018, 0.560), (hx - px, yo - 0.0380 - py, 0))
    ctx.hs(root, {"behavior": "bar_fridge", "name": "drinks fridge", "mat": "metal"}); return root
