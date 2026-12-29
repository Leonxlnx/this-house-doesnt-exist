"""Light bulbs. kind: bulb (n 0 white LED, 1 clear filament, 2 dead one with a grey spot; lies), box (printed carton, lid open, `left` bulbs of four in it, each its own thing), sleeve (single paper carton, empty, top open)."""
import math
import hl
from mathutils import Matrix
from st_common import Kit, assembler
META = {"id": "light_bulbs", "size": [0.124, 0.124, 0.114], "room": "garage"}

def _bulb(k, n=0):
    """A19 with E26 cap, 108 mm, standing on its cap, z = 0 at the contact."""
    cap = [(0, 0), (0.0045, 0.0002), (0.0050, 0.0018), (0.0095, 0.0045), (0.0118, 0.0062)]
    for i in range(5): z = 0.0072 + i * 0.0035; cap += [(0.0131, z), (0.0131, z + 0.0012), (0.0122, z + 0.0024)]
    cap += [(0.0128, 0.0262), (0.0128, 0.0275), (0, 0.0275)]; k.lathe("zinc_screw", cap, n=18, dens=1.6); k.lathe("rubber", [(0.0046, 0.0016), (0.0092, 0.0042), (0.0050, 0.0008), (0.0046, 0.0016)], n=12)
    dome = [(0.0185, 0.050), (0.0250, 0.058), (0.0292, 0.070), (0.0300, 0.079), (0.0285, 0.090), (0.0235, 0.100), (0.0150, 0.1062), (0.0065, 0.1085), (0, 0.1088)]
    if n == 1:
        k.lathe("@dt_clear", [(0.0126, 0.0272), (0.0130, 0.034), (0.0155, 0.044)] + dome, n=28, dens=0.3); k.lathe("white", [(0, 0.028), (0.0060, 0.030), (0.0035, 0.044), (0, 0.045)], n=10)
        for i in range(4): a = math.pi / 2 * i + 0.4; k.tube("yellow", [(0.0035 * math.cos(a), 0.0035 * math.sin(a), 0.047), (0.0120 * math.cos(a + 0.5), 0.0120 * math.sin(a + 0.5), 0.082)], 0.0008, 5)
    else:
        k.lathe("white", [(0.0127, 0.0270), (0.0145, 0.0290), (0.0152, 0.034), (0.0180, 0.0470), (0.0195, 0.0485), (0.0195, 0.0500), (0.0180, 0.0505), (0, 0.0505)], n=28, dens=1.1); k.lathe("paint_white" if n == 0 else "aged_white", dome[:1] + dome, n=30, smooth=0, dens=0.25)

def bulb(k, n=0, stand=False, **_):
    _bulb(k, n)
    if not stand: k.turn(Matrix.Rotation(math.radians(82), 4, "Y"))
    k.done(0.062 if n != 1 else 0.034, "glass", "light bulb", rest="drop" if stand else "lie", heavy=True, breakable=True)

def box(k, left=3, **_):
    w, h, t = 0.128, 0.116, 0.0007; r = k.r; k.box("@cardboard", (w, w, t), (0, 0, t / 2), bev=0)
    for q in range(4):
        i0 = len(k.parts); k.box("@cardboard", (w, t, h), (0, -w / 2 + t / 2, h / 2), bev=0)
        if q % 2 == 0: k.picture("bulb_front", w, h, (0, -w / 2 - 0.0002, h / 2))
        else: k.picture("bulb_side", w * 0.5, h, (-w * 0.25, -w / 2 - 0.0002, h / 2)); k.picture("bulb_front", w * 0.5, h, (w * 0.25, -w / 2 - 0.0002, h / 2)); u = k.parts[-1].data.uv_layers["UVMap"].data; c = [l.uv[0] for l in u]; m = max(c); [setattr(l, "uv", (m - (m - l.uv[0]) * 0.5, l.uv[1])) for l in u]
        k.turn(Matrix.Rotation(math.radians(90 * q), 4, "Z"), i0)
    i0 = len(k.parts); a = -(100 + 22 * r.random()); k.picture("bulb_top", w, w * 0.54, (0, -w * 0.27, 0.0006), (-90, 0, 0)); k.box("@cardboard", (w - 0.001, w, t), (0, -w / 2, 0), bev=0); k.box("@cardboard", (w - 0.004, 0.016, t), (0, -w - 0.0065, -0.0050), (40, 0, 0), bev=0); k.turn(Matrix.Translation((0, w / 2, h)) @ Matrix.Rotation(math.radians(a), 4, "X"), i0)          # lid thrown back
    for s in (-1, 1): k.box("@cardboard", (0.034, w - 0.006, t), (s * (w / 2 + 0.012), 0, h + 0.011), (0, s * -42, 0), bev=0)
    k.box("@cardboard", (w - 0.002, t, h * 0.62), (0, 0, h * 0.31), bev=0); k.box("@cardboard", (t, w - 0.002, h * 0.62), (0, 0, h * 0.31), bev=0); k.tub(w, w, h, 0.0012, 0.0012); k.col((w - 0.002, 0.0012, h * 0.60), (0, 0, h * 0.30)); k.col((0.0012, w - 0.002, h * 0.60), (0, 0, h * 0.30)); k.done(0.045, "cardboard", "box of light bulbs")
    for i in range(left):          # caps down, as they are packed, each a little loose
        x, y = [(-1, -1), (1, -1), (1, 1), (-1, 1)][i]; c = k.child(f"bulb_{i}", (x * w * 0.249, y * w * 0.249, 0.0014), (0, 0, 70 * i), seed=0); bulb(c, 0, True)

def sleeve(k, **_):
    w, h, t = 0.063, 0.114, 0.0006
    for q in range(4):
        i0 = len(k.parts); k.box("@cardboard", (w, t, h), (0, -w / 2 + t / 2, h / 2), bev=0); k.picture("bulb_side", w, h, (0, -w / 2 - 0.0002, h / 2)); k.box("@cardboard", (w - 0.003, 0.030 if q % 2 else 0.055, t), (0, -w / 2 - (0.012 if q % 2 else 0.018), h + (0.009 if q % 2 else 0.021)), (-35 if q % 2 else -50, 0, 0), bev=0); k.turn(Matrix.Rotation(math.radians(90 * q), 4, "Z"), i0)
    k.box("@cardboard", (w, w, t), (0, 0, t / 2), bev=0); k.tub(w, w, h, 0.0012, 0.0012); k.done(0.012, "cardboard", "light bulb carton")

build = assembler({"box": box, "bulb": bulb, "sleeve": sleeve})
