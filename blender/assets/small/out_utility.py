"""What the utilities left at the house and in the strip. kind: gas_meter (meter set at a wall: origin = soil at the wall plane y 0, front -Y), pedestal (cable box of Brightwire, 88 cm), transformer (pad box of Halden G&E), flag (what gas, water, comm; lean: wire flag of the surveyors, soil z 0),
mark (spray paint, what = gas_line 1.5 x 0.12 m, gas_text 1.04 x 0.30, gas_arrow 0.5 x 0.22, water_line, comm_line, white_box; lies at z 0, 2.5 mm above the ground is enough)."""
import math
import numpy as np
import hl
from out_kit import RAD, assembler
META = {"id": "out_utility", "size": [0.62, 0.32, 0.86], "room": "ext_yard"}

def _flange(k, c, p, r, h, axis="z", n=20): k.cyl(c, r, h, p, axis=axis, n=n, origin="center", bev=0.0015)

def gas_meter(k, **_):
    g, y = "grey", -0.165; r = 0.0135                                                          # 3/4 inch pipe is 26.7 mm thick
    k.tube(g, [(-0.255, y, -0.06), (-0.255, y, 0.800), (-0.075, y, 0.800), (-0.075, y, 0.655)], r, 14, fillet=0.030); k.tube(g, [(0.075, y, 0.655), (0.075, y, 0.800), (0.075, 0.010, 0.800)], r, 14, fillet=0.030); k.lathe("aged_white", [(0.0140, 0), (0.0350, 0.0), (0.0330, 0.006), (0.0140, 0.007), (0.0140, 0)], (0.075, 0.0, 0.800), axis="y", n=24)
    for p in ((-0.255, y, 0.800), (-0.075, y, 0.800), (0.075, y, 0.800)): k.sphere(g, 0.0215, p, n=16)                        # elbows
    k.sphere(g, 0.0235, (-0.255, y, 0.300), n=16); k.cyl(g, 0.0100, 0.030, (-0.255, y - 0.016, 0.300), axis="y", n=14); k.box("steel_dark", (0.0080, 0.014, 0.046), (-0.255, y - 0.050, 0.300), (0, 6, 0), bev=0.002)          # lock wing valve, open: along the pipe
    k.lathe(g, [(0, -0.038), (0.030, -0.036), (0.052, -0.020), (0.0760, -0.008), (0.0830, -0.004), (0.0830, 0.004), (0.0760, 0.008), (0.046, 0.022), (0.024, 0.038), (0.0200, 0.058), (0, 0.060)], (-0.255, y, 0.560), axis="y", n=36); [k.bolt((-0.255 + 0.0775 * math.cos(a), y - 0.0040, 0.560 + 0.0775 * math.sin(a)), 0.0042, "y") for a in (2 * math.pi * i / 8 + 0.2 for i in range(8))]; k.tube(g, [(-0.255 - 0.074, y, 0.560), (-0.255 - 0.106, y, 0.560), (-0.255 - 0.106, y, 0.525)], 0.0095, 10, fillet=0.012)          # regulator with its vent looking down
    for x in (-0.075, 0.075): _flange(k, g, (x, y, 0.648), 0.0230, 0.030, n=8)                # unions
    k.box(g, (0.232, 0.150, 0.262), (0, y, 0.505), bev=0.030, segs=4); k.box(g, (0.250, 0.012, 0.280), (0, y + 0.004, 0.505), bev=0.004); [k.bolt((sx * 0.1175, y - 0.0020, 0.505 + z), 0.0045, "y") for sx in (-1, 1) for z in (-0.110, -0.037, 0.037, 0.110)]
    k.box("dark_grey", (0.150, 0.016, 0.082), (0, y - 0.0800, 0.560), bev=0.004); k.stick("#gas_dials", (0, y - 0.0886, 0.560), k=1.0); k.stick("#gas_tag", (0.022, y - 0.0756, 0.445), (0, -2.5, 0)); k.lathe("yellow", [(0.0150, 0), (0.0160, 0.001), (0.0160, 0.006), (0.0150, 0.007)], (-0.255, y, 0.120), n=16)
    k.box("steel_brushed", (0.022, 0.166, 0.004), (0.150, y / 2, 0.700), (0, 0, 0), bev=0.001); k.tube("steel_brushed", [(0.150, y, 0.700), (0.075, y, 0.700)], 0.0040, 6)          # strut to the wall
    k.col((0.250, 0.170, 0.300), (0, y, 0.520)); k.col((0.040, 0.040, 0.800), (-0.255, y, 0.400)); k.col((0.170, 0.110, 0.170), (-0.255, y, 0.560)); k.col((0.360, 0.040, 0.040), (-0.090, y, 0.800)); k.static("gas meter")

def pedestal(k, **_):
    g = "@site_box_green"; k.box(g, (0.215, 0.185, 0.760), (0, 0, 0.340), bev=0.022, segs=4); k.loft(g, [[(x, y, z) for x, y in hl.rounded_rect(w, d, r, 5)] for w, d, z, r in ((0.226, 0.196, 0.700, 0.026), (0.228, 0.198, 0.704, 0.027), (0.228, 0.198, 0.830, 0.027), (0.216, 0.186, 0.858, 0.030), (0.170, 0.140, 0.876, 0.030), (0.080, 0.060, 0.882, 0.020))]); [k.box(g, (0.004, 0.120, 0.012), (s * 0.1145, 0, 0.750 + 0.030 * i), bev=0.001) for s in (-1, 1) for i in range(3)]
    k.stick("#ped_label", (0.004, -0.0930, 0.560), (0, 1.4, 0)); k.cyl("steel_dark", 0.0110, 0.010, (0, -0.099, 0.728), axis="y", n=6, bev=0.001); k.stick("#sticker_comet", (-0.040, -0.0929, 0.410), (0, 17, 0), k=0.8); k.col((0.228, 0.198, 0.880), (0, 0, 0.440)); k.static("cable box")

def transformer(k, **_):
    g = "@site_box_green"; k.box("@site_conc_curb", (1.12, 1.06, 0.150), (0, 0, 0.010), bev=0.012); W, D, H = 0.760, 0.740, 0.640; z = 0.0855
    side = [(-D / 2, 0.0), (-D / 2, H - 0.080), (-D / 2 + 0.050, H - 0.020), (D / 2, H), (D / 2, 0.0)]; k.extrude(g, side, W, (-W / 2, 0, z), plane="yz", bev=0.006, segs=2); k.box(g, (W + 0.030, D * 0.62, 0.0120), (0, 0.120, z + H - 0.0025), (1.6, 0, 0), bev=0.003)          # flap of the lid
    for s in (-1, 1): k.box(g, (0.012, 0.012, 0.480), (s * (W / 2 - 0.030), -D / 2 - 0.004, z + 0.270), bev=0.002); k.cyl("steel_dark", 0.0090, 0.080, (s * (W / 2 + 0.006), -D / 2 + 0.020, z + 0.520), n=10)
    k.box("steel_brushed", (0.020, 0.024, 0.100), (0.0, -D / 2 - 0.010, z + 0.330), bev=0.003); k.box("brass", (0.040, 0.020, 0.034), (0.0, -D / 2 - 0.020, z + 0.258), bev=0.004); k.tube("steel", [(-0.013, -D / 2 - 0.020, z + 0.274), (-0.013, -D / 2 - 0.020, z + 0.294), (0.0, -D / 2 - 0.020, z + 0.306), (0.013, -D / 2 - 0.020, z + 0.294), (0.013, -D / 2 - 0.020, z + 0.274)], 0.0035, 8, smooth=3)          # lock
    k.stick("#tx_warn", (-0.200, -D / 2 - 0.0006, z + 0.420)); k.stick("#tx_plate", (0.205, -D / 2 - 0.0006, z + 0.470)); k.col((1.12, 1.06, 0.150), (0, 0, 0.010)); k.col((W, D, H), (0, 0, z + H / 2 - 0.005)); k.static("transformer")

def flag(k, what="gas", lean=(0, 0), h=0.46, **_):
    w = 0.102; r = k.r; a, b = r.uniform(0.006, 0.013), r.uniform(0, 6.28); k.tube("steel", [(0, 0, -0.08), (0.001, 0, h * 0.5), (0, 0, h)], 0.0011, 5)
    def cloth(m):          # m = -1: the back, mirrored, so that its print reads from behind too
        def fn(P): x = P[:, 0] * m; d = (x + w / 2) / w; return np.stack([x, P[:, 1] + a * np.sin(d * w * 62 + b) * d, P[:, 2] - 0.010 * d * d], 1)
        return fn
    for m in (1, -1): k.stick("#flag_" + what, (w / 2 + 0.0008, -0.0004 * m, h - 0.041), nx=9, ny=1, fn=cloth(m))
    k.sunk(0.014, "metal_thin", "survey flag", 0.03, lean, [((0.006, 0.006, h - 0.02), (0, 0, h / 2)), ((0.10, 0.008, 0.074), (w / 2, 0, h - 0.041))])

def mark(k, what="gas_line", scale=1.0, **_): k.lay("%" + what, k=scale, nx=6, ny=1); k.static()

build = assembler({"gas_meter": gas_meter, "pedestal": pedestal, "transformer": transformer, "flag": flag, "mark": mark})
