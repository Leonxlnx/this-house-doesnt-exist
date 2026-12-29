"""Fitting for the cupboard under the stairs: closet rod between two cleats, a hat shelf on them. Inside width W 1.07 m, built for the world place x 8.27-9.34, y 2.80, floor z 0.
Origin: on the floor, below the middle of the rod; the rod runs along X, front -Y (rot 180 there: the front looks to the door in the north). kind: rod, puck (battery push light under the shelf, origin = its back, shines down).
ROD_Z = axis of the rod, SHELF_Z = upper side of the hat shelf, SHELF_Y = (front, back)."""
import hl
from hall_kit import ROD_R, assembler
META = {"id": "hall_rod", "size": [1.07, 0.36, 1.80], "room": "f1_foyer"}
W, ROD_Z, SHELF_Z, SHELF_Y = 1.070, 1.700, 1.800, (-0.180, 0.180)

def rod(k, paint="@paint_trim_white", **_):
    """Pine shelf 18 mm, cleats 19 x 130 mm screwed to the studs, chromed tube 31 mm in two cups. Nothing sags yet, the shelf is a little scuffed on its edge (wear shader)."""
    zc = SHELF_Z - 0.018; g = 0.0006; y0, y1 = SHELF_Y; ym, dy = (y0 + y1) / 2, y1 - y0
    k.box(paint, (W - 2 * g, dy, 0.018), (0, ym, SHELF_Z - 0.009), bev=0.0018, segs=2, grain="x"); k.col((W - 2 * g, dy, 0.018), (0, ym, SHELF_Z - 0.009))
    for s in (-1, 1):
        x = s * (W / 2 - g - 0.0095); k.box(paint, (0.019, dy - 0.020, 0.130), (x, ym + 0.004, zc - 0.065), bev=0.0018, segs=2, grain="y"); k.col((0.019, dy - 0.020, 0.130), (x, ym + 0.004, zc - 0.065))
        c = s * (W / 2 - g - 0.019); k.lathe("chrome", [(0, 0), (0.0290, 0), (0.0290, 0.0022), (0.0205, 0.0040), (0.0200, 0.0150), (0.0168, 0.0150), (0.0168, 0.0050), (0, 0.0050)], (c, 0, ROD_Z), (0, 0, 180 if s > 0 else 0), axis="x", n=24)          # cup, opens to the middle
        for z, y in ((zc - 0.030, -0.110), (zc - 0.095, -0.118), (zc - 0.028, 0.125), (zc - 0.098, 0.118)): k.cyl("zinc_screw", 0.0042, 0.0012, (c, y, z), (0, 0, 180 if s > 0 else 0), axis="x", n=10, bev=0.0005)
    k.stick("%tape_push", (W / 2 - 0.265, y0 - 0.0004, SHELF_Z - 0.0092), (0, 0.8, 0), w=0.076)          # Theo's sign for the push light, on the front edge of the shelf; the light sits 25 cm from the west wall
    k.cyl("chrome", ROD_R, W - 0.050, (-(W - 0.050) / 2, 0, ROD_Z), axis="x", n=24, bev=0.0006); k.col((W - 0.040, 2 * ROD_R, 2 * ROD_R), (0, 0, ROD_Z)); k.fixed("closet rod")

def puck(k, **_):
    """Stick-on LED light, 68 mm, three small cells. A push switches it. Origin = the glued back, the lens looks down (-Z)."""
    k.lathe("white", [(0, 0), (0.0330, 0), (0.0340, -0.0015), (0.0340, -0.0130), (0.0318, -0.0170), (0.0270, -0.0178), (0.0270, -0.0166), (0, -0.0166)], n=32); k.lathe("aged_white", [(0.0268, -0.0166), (0.0240, -0.0196), (0.0140, -0.0212), (0, -0.0216)], n=28)
    k.fx("beam", {"fx": "beam"}, (0, 0, -0.0222), (90, 0, 0)); k.col((0.062, 0.062, 0.0200), (0, 0, -0.0105)); k.fixed("push light", behavior="flashlight", watts=55, angle=62, kelvin=4000, lens=0.0240)

build = assembler({"rod": rod, "puck": puck})
TRY = [{"kind": "rod"}, {"kind": "puck"}]
