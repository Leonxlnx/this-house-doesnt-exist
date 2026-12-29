"""Rolling tool chest, red enamel, 26 inches wide: a cabinet on casters with three drawers and a door-less bottom drawer, a smaller chest with a lid and three flat drawers on top.
Origin: middle of the footprint on the floor, front -Y. Size 0.68 x 0.47 x 1.32 (lid closed). Parts: chest_lid (hinge), chest_drawer_0..2 (top box, from above), chest_drawer_3..5 (cabinet).
Drawers are plain slides ("drawer_old"). Inner sizes for the layout: see DRAWERS (x0 x1 y0 y1 floor height), TRAY (under the lid)."""
from garage_common import *
META = {"id": "tool_chest", "size": [0.68, 0.47, 1.32], "room": ROOM}
W, D, Z0, Z1, Z2 = 0.660, 0.440, 0.130, 0.880, 1.300      # casters, top of the cabinet, top of the lid
TW, TD, TZ = 0.640, 0.310, 0.888                          # top box: a rubber mat of 8 mm below it, its back is flush with the cabinet
TY = (D - TD) / 2
# front panels: z of the lower edge, height
F0 = [(1.128, 0.066), (1.054, 0.070), (0.900, 0.150)]     # top box
F1 = [(0.722, 0.146), (0.520, 0.198), (0.146, 0.370)]     # cabinet
DRAWERS = [(-0.292, 0.292, TY - TD / 2 + 0.006, TY + TD / 2 - 0.020, z + 0.0075, h - 0.016) for z, h in F0] + [(-0.300, 0.300, -D / 2 + 0.006, D / 2 - 0.024, z + 0.0075, h - 0.016) for z, h in F1]
TRAY = (-0.310, 0.310, TY - TD / 2 + 0.012, TY + TD / 2 - 0.012, 1.202, 0.085)

def _drawer(k, i, w, d, yf, z, h):
    """Sheet steel drawer: the front has a rolled grip of aluminium along its upper edge."""
    q = k.child(f"chest_drawer_{i}", (0, yf, z)); t = 0.0012; iw = w - 0.052; red = "@garage_red"
    q.box(red, (w - 0.030, 0.0140, h), (0, -0.0070, h / 2), bev=0.0022); q.extrude("#alu", [(-0.002, h - 0.022), (-0.0150, h - 0.022), (-0.0265, h - 0.0165), (-0.0290, h - 0.0050), (-0.0270, h - 0.0040), (-0.0240, h - 0.0140), (-0.0150, h - 0.0185), (-0.002, h - 0.0185)], w - 0.034, (-(w - 0.034) / 2, 0, 0), plane="yz", bev=0.0006, segs=1)
    b = min(h - 0.014, 0.090); y1 = d - 0.016
    for s in (-1, 1): q.box("steel", (t, y1, b), (s * (iw / 2 + t / 2), y1 / 2, 0.006 + b / 2), bev=0); q.box("zinc", (0.010, y1 - 0.02, 0.030), (s * (iw / 2 + 0.0068), y1 / 2 + 0.01, 0.006 + b / 2), bev=0.001, segs=1); q.col((0.006, y1, b), (s * (iw / 2 + 0.003), y1 / 2, 0.006 + b / 2))
    q.box("steel", (iw, t, b), (0, y1 - t / 2, 0.006 + b / 2), bev=0); q.box("steel", (iw, y1, t), (0, y1 / 2, 0.006), bev=0); q.box("rubber", (iw - 0.006, y1 - 0.008, 0.0010), (0, y1 / 2, 0.0070), bev=0)
    q.col((iw, y1, 0.006), (0, y1 / 2, 0.0045)); q.col((iw, 0.006, b), (0, y1 - 0.003, 0.006 + b / 2)); q.col((w - 0.030, 0.0140, h), (0, -0.0070, h / 2)); q.col((w - 0.034, 0.014, 0.020), (0, -0.0220, h - 0.012))
    q.joint(joint="slide", axis="-y", min=0, max=round(d * 0.80, 3), name="tool drawer", feel="drawer_old", mass=round(1.2 + 9 * h, 2), friction=5, mat="metal_thin", part=f"chest_drawer_{i}")

def tool_chest(k, **_):
    red, bk = "@garage_red", "black_enamel"; t = 0.0016
    # cabinet: sides, back, floor, rails between the drawers
    for s in (-1, 1): k.box(red, (0.012, D, Z1 - Z0), (s * (W - 0.012) / 2, 0, (Z0 + Z1) / 2), bev=0.004)
    k.box(red, (W - 0.024, t, Z1 - Z0 - 0.01), (0, D / 2 - 0.004, (Z0 + Z1) / 2), bev=0); k.box(red, (W - 0.024, D - 0.006, 0.010), (0, 0, Z0 + 0.005), bev=0.001); k.box(red, (W, D, 0.010), (0, 0, Z1 - 0.005), bev=0.003)
    for z in (Z0 + 0.012, F1[1][0] - 0.004, F1[0][0] - 0.004, Z1 - 0.012 - 0.002): k.box(bk, (W - 0.024, 0.020, 0.004), (0, -D / 2 + 0.014, z), bev=0)
    k.box("rubber", (W - 0.02, D - 0.02, 0.008), (0, 0, Z1 + 0.004), bev=0.001, segs=1)
    # top box: back, sides, floor, a deck above the drawers (the tray under the lid)
    zt = 1.200; f = TY - TD / 2
    for s in (-1, 1): k.box(red, (0.010, TD, 1.292 - TZ), (s * (TW - 0.010) / 2, TY, (TZ + 1.292) / 2), bev=0.003)
    k.box(red, (TW - 0.020, 0.0040, 1.292 - TZ), (0, TY + TD / 2 - 0.002, (TZ + 1.292) / 2), bev=0); k.box(red, (TW - 0.020, TD - 0.006, 0.006), (0, TY, TZ + 0.003), bev=0); k.box("steel", (TW - 0.020, TD - 0.008, 0.0020), (0, TY, zt), bev=0); k.box("rubber", (TW - 0.030, TD - 0.020, 0.0010), (0, TY, zt + 0.0015), bev=0)
    k.box(red, (TW - 0.020, 0.010, 0.094), (0, f + 0.005, 1.245), bev=0.003); k.picture("#haldane", 0.090, 0.0205, (0.0, f - 0.0004, 1.247)); k.picture("#stick_otters", 0.075, 0.075, (-0.225, f - 0.0004, 1.2435), (0, 7, 0)); k.picture("#stick_lumber", 0.100, 0.035, (0.222, f - 0.0004, 1.228), (0, -3, 0))
    for z in (F0[2][0] - 0.004, F0[1][0] - 0.0035, F0[0][0] - 0.0035): k.box(bk, (TW - 0.020, 0.018, 0.0036), (0, f + 0.013, z), bev=0)
    k.box("steel", (TW - 0.040, 0.0012, 0.026), (0, TY + TD / 2 + 0.0007, 1.2885), bev=0, segs=1)          # leaf of the piano hinge: from the back of the box up to the rod of the lid (axis at z 1.2995)
    # casters: two fixed ones left, two that turn right, one of them has turned
    for x, y, a in ((-0.275, -0.165, 0), (-0.275, 0.165, 0), (0.275, -0.165, 38), (0.275, 0.165, -20)):
        i0 = len(k.parts); k.box("zinc", (0.070, 0.060, 0.004), (0, 0, Z0 - 0.002), bev=0.001, segs=1); k.cyl("zinc", 0.022, 0.010, (0, 0, Z0 - 0.014), n=20)
        for s in (-1, 1): k.extrude("zinc", [(-0.022, Z0 - 0.014), (0.022, Z0 - 0.014), (0.040, 0.052), (0.028, 0.040), (0.008, 0.052)], 0.0026, (s * 0.0195 - 0.0013, 0, 0), plane="yz", bev=0.0006, segs=1)
        k.lathe("rubber", [(0, -0.015), (0.024, -0.015), (0.030, -0.016), (0.0490, -0.016), (0.0510, -0.013), (0.0510, 0.013), (0.0490, 0.016), (0.030, 0.016), (0.024, 0.015), (0, 0.015)], (0, 0.026, 0.0515), (0, 0, 90), axis="y", n=28); k.rod("steel", (-0.024, 0.026, 0.0515), (0.024, 0.026, 0.0515), 0.0045, 8); k.turn(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(RAD(a), 4, "Z"), i0)
        k.col((0.034, 0.100, 0.102), (x, y, 0.0515))
    k.bars("chrome", [(W / 2 - 0.002, -0.150, 0.800), (W / 2 + 0.040, -0.150, 0.800), (W / 2 + 0.040, 0.150, 0.800), (W / 2 - 0.002, 0.150, 0.800)], 0.0095, 12, 0.020); k.col((0.020, 0.310, 0.020), (W / 2 + 0.040, 0, 0.800))                    # side handle
    for s in (-1, 1): k.col((0.012, D, Z1 - Z0), (s * (W - 0.012) / 2, 0, (Z0 + Z1) / 2)); k.col((0.010, TD, 1.292 - TZ), (s * (TW - 0.010) / 2, TY, (TZ + 1.292) / 2))
    k.col((W, D, 0.018), (0, 0, Z1 - 0.001)); k.col((W, D, 0.010), (0, 0, Z0 + 0.005)); k.col((W, 0.010, Z1 - Z0), (0, D / 2 - 0.005, (Z0 + Z1) / 2)); k.col((TW, 0.008, 1.292 - TZ), (0, TY + TD / 2 - 0.004, (TZ + 1.292) / 2)); k.col((TW - 0.02, TD - 0.01, 0.010), (0, TY, zt - 0.003)); k.col((TW - 0.02, 0.010, 0.094), (0, f + 0.005, 1.245))
    k.lay("%dust", (0.03, -D / 2 + 0.063, Z1 + 0.0085), 0, w=0.110)
    for i, (z, h) in enumerate(F0): _drawer(k, i, TW, TD, f, z, h)
    for i, (z, h) in enumerate(F1): _drawer(k, i + 3, W, D, -D / 2, z, h)
    # lid: a shallow tray upside down, hinge at the upper back edge
    l = k.child("chest_lid", (0, TY + TD / 2 + 0.001, 1.2935)); l.box(red, (TW + 0.004, TD + 0.006, 0.0040), (0, -TD / 2, 0.0180), bev=0.0016); l.box(red, (TW + 0.004, 0.0030, 0.026), (0, -TD - 0.0015, 0.0060), bev=0.0010, segs=1)
    for s in (-1, 1): l.box(red, (0.0024, TD + 0.002, 0.018), (s * (TW / 2 + 0.0010), -TD / 2, 0.0095), bev=0)
    l.box("#alu", (0.120, 0.012, 0.0100), (0, -TD - 0.0085, 0.0030), bev=0.003); l.rod("steel", (-TW / 2 + 0.02, 0.0010, 0.0060), (TW / 2 - 0.02, 0.0010, 0.0060), 0.0040, 8)
    l.col((TW, TD, 0.005), (0, -TD / 2, 0.0180)); l.col((TW, 0.004, 0.026), (0, -TD - 0.0015, 0.006)); l.col((0.120, 0.012, 0.010), (0, -TD - 0.0085, 0.003))
    l.joint(joint="hinge", axis="-x", min=0, max=96, name="tool chest lid", feel="lid", mass=2.4, mat="metal_thin", part="chest_lid")
    k.static()

build = one(tool_chest, "tool_chest")
