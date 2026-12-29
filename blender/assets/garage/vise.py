"""Bench vise with 4 inch jaws, cast body in worn blue grey paint. Origin: middle of its base on the bench top, front -Y; the jaws open towards -Y.
The back jaw face is at y = -0.040. On this bench the origin stands 0.054 behind the front edge, so the closed jaws are 14 mm behind it and an open one reaches over it: long boards lie across the jaws, they do not hang down between them.
Parts: vise_jaw (slide, 0 to 0.100 m), vise_handle (rotary on the jaw, no end). app/src/behaviors/vise.js: a turn of the handle moves the jaw 6 mm."""
from garage_common import *
META = {"id": "vise", "size": [0.18, 0.36, 0.16], "room": ROOM}
JAW_Y, JAW_TOP, BAR_TOP = -0.040, 0.148, 0.082          # back jaw face, top of the jaws, top of the slide bar (a piece in the jaws rests on it)

def jaw_plate(k, y, s):
    """Hardened plate with a criss cross face, s = side of the face."""
    k.box("steel_dark", (0.100, 0.009, 0.030), (0, y, JAW_TOP - 0.017), bev=0.0008)
    for i in range(13): k.box("steel", (0.0012, 0.0006, 0.028), (-0.045 + i * 0.0075, y + s * 0.0046, JAW_TOP - 0.017), (0, 32, 0), bev=0, segs=1)
    for x in (-0.030, 0.030): k.cyl("steel_dark", 0.0042, 0.0008, (x, y + (0.0046 if s > 0 else -0.0040), JAW_TOP - 0.017), axis="y", n=12, bev=0.0002)

def vise(k, **_):
    p = "#hammertone"
    k.lathe(p, [(0, 0), (0.066, 0), (0.067, 0.002), (0.067, 0.011), (0.064, 0.014), (0.050, 0.017), (0.046, 0.022), (0.046, 0.030), (0, 0.030)], n=40)                     # swivel base
    for a in (40, 140, 220, 320): k.bolt((0.055 * math.cos(RAD(a)), 0.055 * math.sin(RAD(a)), 0.0135), 0.0075)
    for s in (-1, 1): k.rod("steel", (s * 0.060, 0.012, 0.024), (s * 0.098, 0.012, 0.024), 0.0045); k.sphere("steel", 0.0068, (s * 0.098, 0.012, 0.024), 12); k.box(p, (0.022, 0.026, 0.020), (s * 0.052, 0.012, 0.022), bev=0.004)      # swivel locks
    # body: a housing round the bar, the back jaw, a small anvil
    k.extrude(p, [(-0.030, 0.026), (0.100, 0.026), (0.118, 0.040), (0.120, 0.092), (0.112, 0.098), (0.012, 0.098), (0.004, 0.112), (-0.004, 0.146), (-0.030, 0.146)], 0.064, (-0.032, 0, 0), plane="yz", bev=0.005, segs=3)
    k.box(p, (0.102, 0.022, 0.052), (0, -0.022, 0.120), bev=0.006, segs=3); k.box("steel_dark", (0.048, 0.044, 0.007), (0, 0.090, 0.1005), bev=0.0015); jaw_plate(k, JAW_Y + 0.0045 + 0.0005, -1)
    k.box("steel_dark", (0.044, 0.003, 0.044), (0, -0.0310, 0.059), bev=0.001)                                                                                                                # shadow gap round the bar
    k.text("@k_zinc", "HALDANE", 0.013, (0.0326, 0.055, 0.070), (90, 0, 90)); k.text("@k_zinc", "HALDANE", 0.013, (-0.0326, 0.055, 0.070), (90, 0, -90))
    k.col((0.132, 0.132, 0.030), (0, 0, 0.015)); k.col((0.064, 0.150, 0.072), (0, 0.045, 0.062)); k.col((0.102, 0.036, 0.050), (0, JAW_Y + 0.0185, JAW_TOP - 0.025))
    # the moving jaw with its bar; closed = the plates touch (0.5 mm air)
    j = k.child("vise_jaw", (0, JAW_Y, 0)); j.box(p, (0.102, 0.026, 0.056), (0, -0.022, 0.118), bev=0.006, segs=3); jaw_plate(j, -0.0050, 1)
    j.extrude(p, [(-0.052, 0.040), (-0.034, 0.034), (-0.012, 0.034), (-0.010, 0.060), (-0.010, 0.140), (-0.034, 0.140), (-0.046, 0.100), (-0.056, 0.078)], 0.060, (-0.030, 0, 0), plane="yz", bev=0.005, segs=3)
    j.box("steel_dark", (0.036, 0.150, 0.036), (0, 0.060, BAR_TOP - 0.018), bev=0.002); j.rod("steel", (0, -0.050, 0.058), (0, -0.090, 0.058), 0.0095, 16)                                   # slide bar in the housing, screw
    j.lathe("steel", [(0, 0), (0.0155, 0), (0.0165, 0.002), (0.0165, 0.006), (0.0130, 0.008), (0, 0.008)], (0, -0.052, 0.058), axis="y", n=24)
    j.col((0.102, 0.036, 0.056), (0, -0.018, 0.118)); j.col((0.060, 0.044, 0.070), (0, -0.032, 0.070)); j.col((0.036, 0.150, 0.036), (0, 0.060, BAR_TOP - 0.018))
    h = j.child("vise_handle", (0, -0.092, 0.058)); h.cyl("steel", 0.0140, 0.026, (0, 0.013, 0), axis="y", n=20, bev=0.002); q = 0.048                                                       # the rod has slid down by q
    h.rod("steel", (0, 0, 0.080 - q), (0, 0, -0.080 - q), 0.0060, 14)
    for z in (0.082 - q, -0.082 - q): h.sphere("steel", 0.0095, (0, 0, z), 14)
    h.col((0.020, 0.020, 0.182), (0, 0, -q)); h.joint(joint="rotary", axis="-y", min=-9000, max=9000, name="vise handle", feel="generic", friction=0.4, mass=0.35, part="vise_handle")
    j.joint(joint="slide", axis="-y", min=0, max=0.100, name="vise jaw", feel="drawer_old", mass=2.2, friction=14, part="vise_jaw")
    k.static(part="vise", behavior="vise")

build = one(vise, "vise")
