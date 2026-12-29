"""Chest freezer "Halvorn", 7 cubic feet, and what lies in it. kind: chest (0.94 x 0.56 x 0.85, lid opens up and back, lamp under the lid, dial below right), pizza, waffles, peas, ice_cream, bag (label = f_corn | f_patties | f_what | f_chili | f_stock), loaf, magnet (lighthouse of Harbor Point; stands 0.5 mm in front of the steel and sticks to it).
Origin: middle of the footprint, front -Y; magnet: middle of its back. Free space for the layout: INSIDE and STEP = (x0, x1, y0, y1, height of the floor) in the frame of the chest; free height up to RIM. The lid needs 6 cm of air behind the chest.
Parts: freezer_lid (hinge), freezer_dial (rotary). Light group garage_freezer. app/src/behaviors/garage_freezer.js: lamp, hum, cold air."""
from garage_common import *
from st_common import tray_mesh
META = {"id": "freezer", "size": [0.94, 0.58, 0.85], "room": ROOM}
W, D, T, H = 0.940, 0.560, 0.052, 0.800          # body, wall, height of the rim
INSIDE, STEP, RIM = (-0.410, 0.208, -0.220, 0.220, 0.0985), (0.226, 0.410, -0.220, 0.220, 0.3385), 0.770

def chest(k, **_):
    w = "@garage_white"
    k.keep(tray_mesh("p", [(W - 0.012, D - 0.012, 0.045, 0.020), (W, D, 0.053, 0.026), (W, D, H - 0.006, 0.026), (W - 0.006, D - 0.006, H, 0.024)], T), w)
    k.box(w, (0.202, D - 2 * T - 0.004, 0.241), (0.317, 0, 0.2175), bev=0.010, segs=3)                                                     # step over the compressor
    for sx in (-1, 1):
        for sy in (-1, 1): k.cyl("black", 0.022, 0.050, (sx * 0.405, sy * 0.215, 0.0), n=14)
    for i in range(9): k.box("dark_grey", (0.150, 0.0024, 0.0050), (0.330, -D / 2 - 0.0002, 0.105 + 0.013 * i), bev=0.0005, segs=1)           # grille
    k.box("grey", (0.190, 0.0030, 0.075), (0.330, -D / 2 - 0.0010, 0.265), bev=0.001); k.cyl("green", 0.0032, 0.0040, (0.265, -D / 2 - 0.0020, 0.278), axis="y", n=10)
    k.text("@k_zinc", "H A L V O R N", 0.0165, (-0.330, -D / 2 - 0.0003, 0.690), (90, 0, 0), 0.0006)
    q = k.child("freezer_dial", (0.345, -D / 2 - 0.0025, 0.265)); q.cyl("aged_white", 0.0210, 0.015, axis="y", n=22, bev=0.002); q.box("dark_grey", (0.0030, 0.0008, 0.015), (0, -0.0152, 0.011), bev=0); q.col((0.044, 0.016, 0.044), (0, -0.008, 0)); q.joint(joint="rotary", axis="y", min=0, max=270, start=160, name="freezer dial", feel="knob", part="freezer_dial")
    # frost: a rough white skin on the upper part of the walls
    for (x, y, a, L) in ((0, 0.2265, 0, 0.70), (-0.4165, 0, 90, 0.36), (0, -0.2265, 180, 0.60)): k.soft("aged_white", (L, 0.005, 0.150), (x, y, 0.600), (0, 0, a), 0.0024, 0.05, deform=lambda P, s=a: P + np.stack([0 * P[:, 0], 0.004 * noise(P, 22, s), 0.018 * noise(P, 9, s + 1) * (P[:, 2] < 0)], 1))
    for s in (-1, 1): k.box("steel", (0.050, 0.004, 0.050), (s * 0.330, D / 2 + 0.002, H - 0.030), bev=0.001, segs=1); k.rod("steel", (s * 0.330 - 0.025, D / 2 + 0.0055, H + 0.001), (s * 0.330 + 0.025, D / 2 + 0.0055, H + 0.001), 0.0045, 8)          # hinges
    for s in (-1, 1): k.col((T, D, H - 0.045), (s * (W - T) / 2, 0, (H + 0.045) / 2)); k.col((W, T, H - 0.045), (0, s * (D - T) / 2, (H + 0.045) / 2))
    k.col((W, D, 0.054), (0, 0, 0.0715)); k.col((0.204, D - 2 * T, 0.241), (0.317, 0, 0.2175)); k.col((W - 0.03, D - 0.03, 0.046), (0, 0, 0.023))
    # lid: hollow shell, white inside; closed it lies on its seal
    l = k.child("freezer_lid", (0, D / 2 + 0.0055, H + 0.001)); y = -D / 2 - 0.0055
    o = tray_mesh("p", [(W - 0.004, D - 0.004, 0.0, 0.026), (W + 0.004, D + 0.004, 0.006, 0.030), (W + 0.006, D + 0.006, 0.040, 0.031)], 0.0030); o.data.transform(Matrix.Translation((0, y, 0.047)) @ Matrix.Rotation(math.pi, 4, "X")); l.keep(o, w)          # a tray upside down, top at 47 mm
    l.box("aged_white", (W - 0.016, D - 0.016, 0.022), (0, y, 0.0200), bev=0.003); l.box("aged_white", (W - 0.170, D - 0.170, 0.014), (0, y, 0.0040), bev=0.006, segs=3)
    l.sweep("grey", [(a, b + y, 0.0050) for a, b in hl.rounded_rect(W - 0.060, D - 0.060, 0.020, 4)], [(-0.010, -0.0050), (0.010, -0.0050), (0.008, 0.0050), (-0.008, 0.0050)], closed=True)          # seal
    l.box(w, (0.170, 0.024, 0.024), (0, y - D / 2 - 0.0120, 0.0230), bev=0.008, segs=3); l.box("dark_grey", (0.150, 0.010, 0.0030), (0, y - D / 2 - 0.0130, 0.0105), bev=0.001, segs=1)
    l.box("@garage_bulb", (0.090, 0.034, 0.012), (0.180, y + 0.040, -0.0070), bev=0.004); l.picture("#warning", 0.080, 0.0725, (-0.260, y, -0.0034), (90, 0, 0))          # the print looks down
    l.lay("%dust", (0.05, y + 0.02, 0.0474), 6, w=0.46)
    l.col((W, D, 0.036), (0, y, 0.0290)); l.col((0.170, 0.024, 0.024), (0, y - D / 2 - 0.012, 0.023))
    l.joint(joint="hinge", axis="-x", min=0, max=78, name="freezer lid", feel="lid", mass=4.5, gravity=False, friction=5, mat="plastic", part="freezer_lid")
    k.light("freezer_lamp", "garage_freezer", (0.150, 0.0, H - 0.020), 3.5, [0.20, 0.06], 4200)
    k.static(name="chest freezer", behavior="garage_freezer")

def pizza(k, **_):
    k.box("aged_white", (0.302, 0.302, 0.036), (0, 0, 0.018), bev=0.002, segs=1); k.lay("#pizza", (0, 0, 0.0365), 0, k=1.0); k.done(0.62, "cardboard", "frozen pizza", "box")

def waffles(k, **_):
    k.box("yellow", (0.240, 0.062, 0.154), (0, 0, 0.077), bev=0.0015, segs=1); k.stick("#waffles", (0, -0.0314, 0.0770)); i0 = len(k.parts); k.stick("#waffles", (0, 0, 0)); k.turn(Matrix.Translation((0, 0.0314, 0.0770)) @ Matrix.Rotation(math.pi, 4, "Z"), i0); k.done(0.38, "cardboard", "waffles", "box")

def _pouch(k, cell, w, h, t, seed):
    """Closed bag lying on its back: the content has slid, the edge is flat."""
    P = []
    f = lambda X, Y: np.clip((1 - np.abs(X / (w / 2)) ** 3.0), 0, 1) ** 0.6 * np.clip((1 - np.abs((Y + 0.05 * h) / (h * 0.52)) ** 3.0), 0, 1) ** 0.6
    def d(Q): a = np.clip(f(Q[:, 0], Q[:, 1]), 0, 1); return np.stack([Q[:, 0], Q[:, 1], np.where(Q[:, 2] > 0, 0.0016 + a * t * (1 + 0.16 * noise(Q * [1, 1, 0], 26, seed)), 0.0004 + 0 * a)], 1)
    k.soft(cell, (w, h, 0.004), (0, 0, 0), r=0.0010, step=0.014, segs=1, deform=d); return d

def peas(k, **_):
    d = _pouch(k, "bristle_green", 0.190, 0.226, 0.040, 3); P = lambda q: (lambda e: np.stack([e[:, 0], e[:, 1], e[:, 2] + 0.0006], 1))(d(np.stack([q[:, 0], q[:, 2], 0 * q[:, 0] + 0.002], 1))); k.picture("#peas", 0.186, 0.222, nx=12, ny=14, fn=P); k.done(0.45, "food_soft", "frozen peas", "hull")

def ice_cream(k, **_):
    r = 0.0637; k.lathe("aged_white", [(0, 0), (r - 0.004, 0), (r - 0.003, 0.002), (r, 0.106), (0, 0.106)], n=36); k.wrap("#ice_wrap", r + 0.0004, 0.102, (0, 0, 0.003), n=36, fn=lambda P: P * np.stack([1 - 0.04 * (1 - P[:, 2] / 0.105), 1 - 0.04 * (1 - P[:, 2] / 0.105), np.ones(len(P))], 1))
    k.lathe("aged_white", [(r + 0.0006, 0.098), (r + 0.0026, 0.098), (r + 0.0026, 0.110), (r + 0.0010, 0.1120), (r - 0.002, 0.1120), (r - 0.003, 0.1095), (0, 0.1095)], n=36); k.lay("#ice_lid", (0, 0, 0.1100), 18, w=0.0820); k.done(0.62, "cardboard", "ice cream", "cylinder")

def bag(k, label="f_corn", **_):
    c = {"f_corn": "yellow", "f_patties": "#copper", "f_what": "#dusty", "f_chili": "terracotta_plain", "f_stock": "#tan"}[label]; d = _pouch(k, c, 0.170, 0.190, {"f_corn": 0.036, "f_patties": 0.030, "f_what": 0.044, "f_chili": 0.032, "f_stock": 0.028}[label], len(label))
    k.box("blue", (0.168, 0.008, 0.0030), (0, 0.090, 0.0028), bev=0.0008, segs=1); a, b = k.size_of("#" + label); k.picture("#" + label, a, b, nx=8, ny=2, fn=lambda q: d(np.stack([q[:, 0] + 0.004, q[:, 2] - 0.010 + 0.06 * q[:, 0], 0 * q[:, 0] + 0.002], 1)) + [0, 0, 0.0007]); k.done(0.5, "food_soft", "freezer bag", "hull")

def loaf(k, **_):
    k.soft("@k_plastic_clear", (0.200, 0.118, 0.108), (0, 0, 0.054), r=0.030, step=0.03, deform=lambda P: P * (1 + 0.05 * noise(P, 18, 2))[:, None]); k.soft("ash", (0.176, 0.098, 0.090), (0, 0, 0.050), r=0.028, step=0.03, deform=lambda P: P * (1 + 0.05 * noise(P, 15, 4))[:, None]); k.done(0.35, "food_soft", "bread heels", "hull")

def magnet(k, **_):
    k.box("aged_white", (0.075, 0.0035, 0.052), (0, -0.00175, 0), bev=0.0010, segs=1); k.stick("#magnet", (0, -0.0038, 0)); k.done(0.018, "plastic", "Harbor Point magnet", "box", rest=None, com=(0, -0.0018, 0), behavior="gadget_stuck", hang=[0, 0, 0.020])

KINDS = {"chest": chest, "pizza": pizza, "waffles": waffles, "peas": peas, "ice_cream": ice_cream, "bag": bag, "loaf": loaf, "magnet": magnet}
build = assembler(KINDS)
