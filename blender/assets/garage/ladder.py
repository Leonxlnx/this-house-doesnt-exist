"""kind: step6 (six foot step ladder, orange fibreglass rails, aluminium steps, paint drops; open=True stands with spread legs, one rigid thing either way), hooks (two empty wall hooks of the extension ladder, which is at the Hendersons' in the yard).
step6: origin on the floor, front -Y, 0.49 wide, 0.14 deep when folded, 1.74 high. LEAN = (angle, distance of the origin from the wall, lift): folded against a wall behind it, place rot=(-angle, 0, yaw).
hooks: origin on the wall between the two hooks, 1.30 apart."""
from garage_common import *
META = {"id": "ladder", "size": [0.49, 0.14, 1.74], "room": ROOM}
LEAN = (4.0, 0.203, 0.0047)          # top cap (y 0.0795, z 1.74) on the wall: 1.74 sin 4 + 0.0795 cos 4 = 0.2007; it stands on the back edge of the rear feet (0.060 sin 4)
PIV = Vector((0, 0.030, 1.680)); FA, RA = -17.0, 17.45          # spread: with these two angles the lowest edges of all four feet are level

def _spread(k, i0, c0, a):
    M = Matrix.Translation(PIV) @ Matrix.Rotation(RAD(a), 4, "X") @ Matrix.Translation(-PIV); k.turn(M, i0)
    for o in k.cols[c0:]: o.matrix_basis = M @ o.matrix_basis
    return M

def step6(k, open=False, **_):
    hx = lambda z: 0.2329 - 0.04286 * z; b = 2.454          # middle of a front rail; the rails lean 2.45 degrees towards each other
    for s in (-1, 1):
        k.box("#orange", (0.024, 0.066, 1.680), (s * hx(0.86), -0.012, 0.860), (0, -s * b, 0), bev=0.003); k.box("rubber", (0.036, 0.078, 0.030), (s * hx(0.015), -0.012, 0.0155), (0, -s * b, 0), bev=0.004); k.box("#alu", (0.0290, 0.071, 0.060), (s * hx(0.055), -0.012, 0.055), (0, -s * b, 0), bev=0.0015)
        k.col((0.030, 0.072, 1.700), (s * hx(0.85), -0.012, 0.8505), (0, -s * b, 0))
    for i, z in enumerate((0.300, 0.605, 0.910, 1.215, 1.520)):
        w = 2 * (hx(z) - 0.0118); i0 = len(k.parts); k.box("#alu", (w, 0.084, 0.004), (0, 0, 0.0), bev=0.001, segs=1); k.box("#alu", (w, 0.004, 0.026), (0, -0.040, -0.012), bev=0.001, segs=1); k.box("#alu", (w, 0.004, 0.026), (0, 0.040, -0.012), bev=0.001, segs=1)
        for y in (-0.030, -0.018, -0.006, 0.006, 0.018, 0.030): k.box("#alu", (w - 0.004, 0.0030, 0.0016), (0, y, 0.0026), bev=0.0006, segs=1)
        for _j in range((0, 1, 5, 9, 3)[i]): r_ = k.r.uniform(0.0018, 0.0055); k.cyl(("aged_white", "cream", "cream")[_j % 3], r_, 0.0006, (k.r.uniform(-w * 0.42, w * 0.42), k.r.uniform(-0.034, 0.034), 0.0032), n=9, bev=0.0002)          # paint of the hall
        k.turn(Matrix.Translation((0, -0.012, z)) @ Matrix.Rotation(RAD(17), 4, "X"), i0); k.col((w, 0.084, 0.016), (0, -0.012, z - 0.006), (17, 0, 0))
    for s in (-1, 1): k.box("#alu", (0.200, 0.003, 0.018), (s * 0.115, -0.012, 0.215), (0, -s * 38, 0), bev=0.001, segs=1)          # struts under the lowest step
    i0 = len(k.parts); k.box("#orange", (0.372, 0.137, 0.050), (0, 0.011, 1.715), bev=0.012, segs=3)
    for x, r_ in ((-0.120, 0.016), (-0.070, 0.011), (0.125, 0.013)): k.cyl("black", r_, 0.0006, (x, 0.040, 1.7400), n=18, bev=0)          # holes for tools
    k.lay("#haldane", (0.02, -0.010, 1.7405), k=1.1); k.picture("#warning", 0.054, 0.049, (hx(1.18) + 0.0138, -0.012, 1.18), (0, 0, 90)); k.picture("#warning", 0.054, 0.049, (-hx(0.74) - 0.0138, -0.012, 0.74), (0, 0, -90))
    k.col((0.372, 0.137, 0.050), (0, 0.011, 1.715))
    if open: _spread(k, 0, 0, FA)
    i1, c1 = len(k.parts), len(k.cols); rx = lambda z: 0.2146 - 0.0389 * z; b2 = 2.228
    for s in (-1, 1):
        k.box("#alu", (0.018, 0.032, 1.640), (s * rx(0.84), 0.040, 0.840), (0, -s * b2, 0), bev=0.002); k.box("rubber", (0.028, 0.040, 0.030), (s * rx(0.015), 0.040, 0.0155), (0, -s * b2, 0), bev=0.004); k.col((0.022, 0.034, 1.655), (s * rx(0.83), 0.040, 0.828), (0, -s * b2, 0))
    for z in (0.250, 0.620, 0.990, 1.360): w = 2 * rx(z); k.box("#alu", (w, 0.005, 0.028), (0, 0.0535, z), bev=0.001, segs=1); k.col((w, 0.008, 0.028), (0, 0.0535, z))
    k.rod("#alu", (-rx(0.27), 0.053, 0.265), (rx(0.60), 0.053, 0.605), 0.0050, 8)
    if open:
        M1 = _spread(k, i1, c1, RA); M0 = Matrix.Translation(PIV) @ Matrix.Rotation(RAD(FA), 4, "X") @ Matrix.Translation(-PIV)
        for s in (-1, 1): a, e = M0 @ Vector((s * (hx(0.95) - 0.015), 0.015, 0.950)), M1 @ Vector((s * (rx(0.95) - 0.012), 0.030, 0.950)); k.rod("steel", a, e, 0.0040, 6)
    else:
        for s in (-1, 1): k.box("steel", (0.0030, 0.016, 0.220), (s * (hx(1.055) - 0.0145), 0.012, 1.055), bev=0.0008, segs=1)          # spreaders, folded up
    k.done(8.4, "metal", "step ladder", heavy=True, friction=0.9)

def hooks(k, **_):
    for x in (-0.65, 0.65):
        k.box("zinc", (0.032, 0.0030, 0.110), (x, -0.0015, 0.0), bev=0.001, segs=1); k.bars("red", [(x, -0.0030, 0.030), (x, -0.150, 0.026), (x, -0.172, 0.078)], 0.0075, 10, 0.030); k.rod("zinc", (x, -0.004, -0.040), (x, -0.095, 0.020), 0.0045, 8); k.sphere("red", 0.0090, (x, -0.172, 0.078), 10)
        for z in (0.045, -0.047): k.bolt((x, -0.0030, z), 0.0060, axis="y")
        k.col((0.020, 0.175, 0.020), (x, -0.0875, 0.028)); k.col((0.018, 0.018, 0.060), (x, -0.168, 0.058))
    k.static()

KINDS = {"step6": step6, "hooks": hooks}
build = assembler(KINDS)
