"""Small things of the workbench and the wall round it. kind:
jar (note = j_8 j_washers j_what j_brass, fill 0..1), drill (Torvik, battery in it), battery, charger (with a battery), radio (paint spots, two knobs, power key), brush_mug, step_note (Mark's cardboard), hand_plane (Ray's),
caps_tin (coffee tin full of bottle caps), cap (one bottle cap), remote_open (opener remote, back off, waits for a coin cell), remote_cover, teacup (doll's cup with dried glue), glue_bottle, offcut (piece for the vise), scrap (cut-off pieces), book (n = 0 porches, 1 engine),
shop_light (fixed, hangs under the shelf or ceiling), schedule (poster), plate (old licence plate), heap (saw dust and dirt before the broom), cardboard (under the oil spot), floor_mark (n = 0 oil, 1 tyre).
CORD = where the mains cord leaves the charger and the radio, in their own frames: the layout hangs a kitchen/appliance_cord on it."""
from garage_common import *
META = {"id": "bench_things", "size": [0.12, 0.12, 0.12], "room": ROOM}
CORD = {"charger": (0.035, 0.0905, 0.016), "radio": (-0.100, 0.0600, 0.024)}

# ------------------------------------------------------------------ jars and tins
def jar(k, note="j_8", fill=0.6, **_):
    """Half pint food jar, screw lid. The screws are one lumpy filling, only the top layer is real."""
    R, H, t = 0.0360, 0.092, 0.0026; k.lathe("@k_glass_thin", [(0, 0.0012), (0.026, 0.0012), (0.0300, 0), (0.0345, 0.0030), (R, 0.0090), (R, H - 0.022), (0.0345, H - 0.016), (0.0305, H - 0.012), (0.0305, H)], n=32, dens=2.4 * 0.25)
    r = k.r; top = 0.006 + (H - 0.034) * fill; cell = {"j_8": "phosphate", "j_washers": "zinc_screw", "j_what": "steel_dark", "j_brass": "brass"}[note]; Ri = R - t
    k.lathe(cell, [(0, 0.0036), (Ri - 0.004, 0.0036), (Ri, 0.008), (Ri, top - 0.003), (Ri * 0.8, top + 0.0005), (Ri * 0.4, top - 0.0015), (0, top)], n=18, dens=3.2)
    for i in range(26 if note != "j_washers" else 18):
        a, q, z = r.uniform(0, 6.28), Ri * 0.88 * math.sqrt(r.random()), top + r.uniform(-0.0015, 0.0035); p = (q * math.cos(a), q * math.sin(a), z)
        if note == "j_washers": rr = r.choice((0.0075, 0.0060, 0.0090)); rr = min(rr, max(0.004, Ri - q - 0.001)); k.lathe(cell, [(rr * 0.42, 0), (rr, 0), (rr, 0.0012), (rr * 0.42, 0.0012), (rr * 0.42, 0)], p, (r.uniform(-35, 35), r.uniform(-35, 35), 0), n=12)
        else:
            L = 0.024 if q < Ri * 0.55 else 0.013; d = Vector((math.cos(b := r.uniform(0, 6.28)), math.sin(b), r.uniform(-0.3, 0.3))).normalized(); e = Vector(p) + d * L; m = math.hypot(e.x, e.y)
            if m > Ri * 0.93: e.x *= Ri * 0.93 / m; e.y *= Ri * 0.93 / m
            k.tube(cell, [p, tuple(e)], 0.0016, 5, scale=[1.0, 0.35]); k.sphere(cell, 0.0032, p, 6, scale=(1, 1, 0.6))
    k.lathe("steel" if k.seed % 2 else "aged_white", [(0, H + 0.0015), (0.0300, H + 0.0015), (0.0312, H + 0.0010), (0.0345, H + 0.0004), (0.0350, H - 0.0010), (0.0350, H - 0.0130), (0.0338, H - 0.0130), (0.0338, H - 0.0010), (0, H - 0.0002)], n=30)
    w, h = k.size_of("#" + note); s = math.degrees(w / 2 / R); a = r.uniform(-8, 8); k.wrap("#" + note, R + 0.0005, h, (0, 0, 0.030), a - s, a + s, 12); k.col((2 * R, 2 * R, H), (0, 0, H / 2), kind="cylinder"); k.done(0.16 + 0.34 * fill, "glass", "jar", com=(0, 0, 0.036), breakable=True)

def caps_tin(k, **_):
    R, H = 0.0760, 0.158; k.lathe("aged_white", [(0, 0.003), (R - 0.004, 0.003), (R - 0.001, 0), (R + 0.0012, 0.0012), (R, 0.004), (R, H - 0.004), (R + 0.0014, H - 0.0014), (R, H), (R - 0.0014, H - 0.0016), (R - 0.0012, H - 0.006), (R - 0.0012, 0.0046), (0, 0.0046)], n=40); k.wrap("#tin_coffee", R + 0.0003, 0.146, (0, 0, 0.0055), -180, 180, 40); r = k.r; top = 0.118
    k.lathe("steel", [(0, 0.006), (R - 0.004, 0.006), (R - 0.004, top - 0.006), (0, top + 0.004)], n=20, dens=1.0)
    for i in range(30):
        a, q = r.uniform(0, 6.28), 0.060 * math.sqrt(r.random()); i0 = len(k.parts); _cap(k, r.random() < 0.7); k.turn(Matrix.Translation((q * math.cos(a), q * math.sin(a), top + 0.004 - 0.05 * q + r.uniform(0, 0.006))) @ Matrix.Rotation(r.uniform(-0.7, 0.7), 4, "X") @ Matrix.Rotation(r.uniform(-0.7, 0.7) + (math.pi if r.random() < 0.35 else 0), 4, "Y"), i0)
    k.col((2 * R, 2 * R, H), (0, 0, H / 2), kind="cylinder"); k.done(0.72, "metal_thin", "tin of bottle caps", com=(0, 0, 0.06), rolls=True)

def _cap(k, amber=True):
    n = 21; P = lambda r, z, w: [(r * (1 + w * math.cos(n * a)) * math.cos(a), r * (1 + w * math.cos(n * a)) * math.sin(a), z) for a in [2 * math.pi * i / (2 * n) for i in range(2 * n)]]; k.loft("steel", [P(0.0128, 0.0056, 0), P(0.0134, 0.0046, 0.01), P(0.0148, 0.0, 0.055), P(0.0138, 0.0002, 0.055), P(0.0124, 0.0044, 0.01), P(0.0118, 0.0048, 0)], caps=True, angle=60)
    o = k.lathe("#cap" if amber else ("red" if k.r.random() < 0.5 else "sky"), [(0, 0.0059), (0.0126, 0.0058)], n=20)
    if amber: uv = get_co(o); c = sheet("atlas")["cells"]["cap"]; S = sheet("atlas")["size"]; me = o.data; set_uv(o, np.array([((c["x"] + (0.5 + uv[v][0] / 0.0300) * c["w"]) / S, 1 - (c["y"] + (0.5 - uv[v][1] / 0.0300) * c["h"]) / S) for p in me.polygons for v in p.vertices]))

def cap(k, amber=True, **_): _cap(k, amber); k.done(0.0022, "metal_thin", "bottle cap")

def brush_mug(k, **_):
    """A mug from Ashby Lumber with a broken handle, now for brushes: bristles up, two are stiff for ever."""
    R, H = 0.0410, 0.096; k.lathe("aged_white", [(0, 0.004), (R - 0.008, 0.004), (R - 0.006, 0), (R - 0.002, 0.002), (R, 0.008), (R, H - 0.002), (R - 0.0020, H), (R - 0.0040, H - 0.002), (R - 0.0042, 0.012), (R - 0.010, 0.008), (0, 0.008)], n=36); w, h = 0.092, 0.0322; s = math.degrees(w / 2 / R); k.wrap("#stick_lumber", R + 0.0004, h, (0, 0, 0.034), -s, s, 14)
    for z in (0.026, 0.074): k.box("cream", (0.007, 0.011, 0.012), (R + 0.0015, 0, z), bev=0.002)          # the stumps of the handle
    r = k.r
    for i, (cell, wd, L, br, paint) in enumerate((("ash", 0.036, 0.150, "bristle_tan", "sage"), ("red_wood", 0.024, 0.165, "bristle_dark", None), ("ash", 0.014, 0.190, "bristle_dark", "white"), ("yellow", 0.030, 0.140, "bristle_tan", "cream"), ("red_wood", 0.006, 0.205, "bristle_dark", "red"))):
        i0 = len(k.parts); th = max(0.007, wd * 0.32); S = [ring_xy(max(0.008, wd * a), th * b, z, None, 3) for z, a, b in ((0, 0.30, 0.7), (0.03, 0.42, 1.0), (L * 0.5, 0.36, 1.0), (L * 0.80, 0.62, 1.1), (L * 0.88, 0.98, 1.1), (L * 0.90, 1.0, 1.1))]; k.loft(cell, S, mode="fit" if cell in ("ash", "red_wood") else "fold", dens=0.6); k.loft("steel", [ring_xy(wd * 1.03, th * 1.2, z, th * 0.3, 2) for z in (L * 0.89, L)], dens=2.0)
        B = [ring_xy(wd * a, th * b, z, th * 0.3, 2, dx) for z, a, b, dx in ((L, 0.98, 1.1, 0), (L + 0.018, 1.05, 1.15, 0.001), (L + 0.034, 1.10 - 0.2 * (paint is None), 0.9, 0.003), (L + 0.040, 0.95, 0.5, 0.004))]; k.loft(br, B, dens=0.4)
        if paint: k.loft(paint, [[(x * 1.015, y * 1.03, z) for x, y, z in ring_xy(wd * 1.04, th * 1.16, z0, th * 0.3, 2, 0.002)] for z0 in (L + 0.012, L + 0.026)], caps=False, dens=0)
        a = 2.51 * i + 0.4; tilt = 9 + 2 * (i % 3); off = (R - 0.012) * 0.55; k.turn(Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((-off, 0, 0.0125 + 0.004)) @ Matrix.Rotation(RAD(tilt), 4, "Y") @ Matrix.Rotation(r.uniform(-1.2, 1.2), 4, "Z"), i0)
    k.col((2 * R, 2 * R, H), (0, 0, H / 2), kind="cylinder"); k.col((0.070, 0.070, 0.110), (0, 0, H + 0.050)); k.done(0.46, "ceramic", "mug with brushes", com=(0, 0, 0.055), breakable=True)

# ------------------------------------------------------------------ power tools
def _battery(k, at=(0, 0, 0)):
    """20 volt pack, 116 long (Y), 75 wide, 62 high; the top is its slide."""
    i0 = len(k.parts); k.soft("#graphite", (0.076, 0.116, 0.044), (0, 0, 0.022), r=0.008, step=0.05, segs=2, dens=1.6); k.box("#torvik", (0.0775, 0.090, 0.012), (0, 0, 0.034), bev=0.003, dens=1.2); k.box("black", (0.054, 0.086, 0.016), (0, 0.006, 0.050), bev=0.003, dens=1.2); k.picture("#battery_badge", 0.050, 0.0192, (0, -0.0585, 0.019)); k.box("black", (0.022, 0.006, 0.014), (0, -0.0585, 0.040), bev=0.002)
    for i in range(3): k.cyl("@garage_led" if i < 2 else "dark_grey", 0.0018, 0.0010, (0.026 + 0.005 * i - 0.004, -0.0580, 0.020), axis="y", n=8, bev=0)
    k.turn(Matrix.Translation(at), i0)

def battery(k, **_): _battery(k); k.done(0.63, "plastic", "drill battery")

def drill(k, **_):
    """Stands on its battery, chuck towards -Y. Parts: drill_trigger (press), drill_chuck (turns), empty bit (tip of the bit)."""
    _battery(k, (0, 0.012, 0)); g = "#graphite"; o = "#torvik"
    k.loft(g, [[(x, y + cy, z) for x, y, _z in ring_xy(w, d, 0, None, 5)] for z, w, d, cy in ((0.056, 0.060, 0.086, 0.010), (0.066, 0.052, 0.070, 0.008), (0.082, 0.036, 0.052, 0.004), (0.120, 0.034, 0.050, 0.001), (0.155, 0.038, 0.056, -0.002), (0.176, 0.044, 0.066, -0.004))], angle=70)          # grip
    k.lathe(g, [(0, 0.082), (0.020, 0.082), (0.0285, 0.078), (0.0310, 0.066), (0.0315, 0.020), (0.0300, -0.030), (0.0290, -0.052), (0, -0.052)][::-1], (0, 0, 0.198), axis="y", rot=(0, 0, 180), n=30, dens=2.4)          # motor housing, its back at +Y
    k.lathe(o, [(0.0318, -0.020), (0.0325, -0.018), (0.0325, 0.024), (0.0318, 0.026)], (0, 0, 0.198), axis="y", rot=(0, 0, 180), n=30); k.lathe("black", [(0.0295, 0.050), (0.0305, 0.052), (0.0310, 0.074), (0.0290, 0.078), (0, 0.078)], (0, 0, 0.198), axis="y", n=30)          # orange belt, torque ring in front
    for s in (-1, 1): k.picture("#drill_badge", 0.062, 0.0182, (s * 0.0329, 0.004, 0.200), (0, 0, 90 * s))
    for i in range(5):
        for s in (-1, 1): k.box("black", (0.0012, 0.020, 0.0028), (s * 0.0295, 0.056, 0.184 + i * 0.0062), (0, 0, s * 4), bev=0)          # vents
    k.box("black", (0.010, 0.014, 0.008), (0.022, -0.012, 0.166), bev=0.002); k.box("black", (0.018, 0.030, 0.006), (0, 0.030, 0.2300), bev=0.002)          # direction key, gear switch
    k.col((0.076, 0.116, 0.058), (0, 0.012, 0.029)); k.col((0.036, 0.054, 0.120), (0, 0.002, 0.116)); k.col((0.062, 0.160, 0.062), (0, 0.002, 0.198))
    t = k.child("drill_trigger", (0, -0.030, 0.146)); t.sweep(o, [(0, 0.004, 0.017), (0, -0.004, 0.009), (0, -0.005, -0.006), (0, 0.000, -0.017)], hl.rounded_rect(0.018, 0.010, 0.003, 2), up=(0, 1, 0), smooth=3); t.joint(joint="press", axis="y", depth=0.006, name="drill trigger", feel="button", part="drill_trigger")
    c = k.child("drill_chuck", (0, -0.080, 0.198)); c.lathe("black", [(0, 0), (0.0205, 0), (0.0215, 0.003), (0.0215, 0.030), (0.0200, 0.033), (0.0120, 0.047), (0.0060, 0.048), (0, 0.048)], axis="y", n=20)
    for i in range(10): a = 2 * math.pi * i / 10; c.box("dark_grey", (0.0022, 0.024, 0.0018), (0.0216 * math.cos(a), -0.017, 0.0216 * math.sin(a)), (0, -math.degrees(a), 0), bev=0)
    c.rod("steel", (0, -0.046, 0), (0, -0.072, 0), 0.0032, 6); c.rod("steel_dark", (0, -0.072, 0), (0, -0.094, 0), 0.0024, 8); c.joint(joint="rotary", axis="-y", min=-3600000, max=3600000, name="drill chuck", feel="generic", mass=0.05, friction=0.02, damping=0.05, part="drill_chuck")
    k.fx("bit", {"fx": "bit"}, (0, -0.175, 0.198)); k.col((0.043, 0.050, 0.043), (0, -0.104, 0.198)); k.done(1.75, "plastic", "cordless drill", rest=None, com=(0, 0.004, 0.085), behavior="drill", grip={"rot": [0, 0, 0], "dist": 0.42, "right": 0.12, "up": -0.24, "upright": True})

def charger(k, **_):
    """Charger with a pack on it, upside down, its rail (14 mm) in the slot of the charger. The cord is a thing of its own (CORD)."""
    k.soft("#graphite", (0.130, 0.150, 0.052), (0, 0, 0.026), r=0.010, step=0.06, segs=2); k.box("black", (0.060, 0.110, 0.006), (0, -0.004, 0.053), bev=0.002); k.picture("#drill_badge", 0.058, 0.0171, (-0.020, -0.0757, 0.028)); k.cyl("@garage_led", 0.0024, 0.0012, (0.044, -0.0748, 0.030), axis="y", n=10, bev=0); i0 = len(k.parts); _battery(k); k.turn(Matrix.Translation((0, -0.004, 0.1005)) @ Matrix.Rotation(math.pi, 4, "Y"), i0)          # shoulder of the pack (44 mm above its base) half a millimetre over the plate (56 mm)
    x, y, z = CORD["charger"]; k.rod("rubber", (x, 0.073, z), (x, y, z), 0.0044, 10)          # sleeve of the cord
    for x in (-0.05, 0.05): k.cyl("rubber", 0.006, 0.003, (x, 0.05, 0), n=10, bev=0); k.cyl("rubber", 0.006, 0.003, (x, -0.05, 0), n=10, bev=0)
    k.col((0.130, 0.150, 0.056), (0, 0, 0.028)); k.col((0.076, 0.116, 0.0445), (0, -0.004, 0.07825)); k.done(1.25, "plastic", "battery charger", com=(0, 0, 0.05))

def radio(k, **_):
    """Old portable set with a handle, spotted with every paint of the house. Parts: radio_volume, radio_tune (knobs), radio_power (press). app/src/behaviors/garage_radio.js"""
    w, d, h = 0.300, 0.092, 0.175; k.soft("#ivory", (w, d, h), (0, 0, h / 2 + 0.004), r=0.010, step=0.08, segs=2); y = -d / 2; k.box("dark_grey", (0.150, 0.0030, 0.125), (-0.062, y - 0.0005, 0.076), bev=0.001)
    for i in range(17): k.box("#ivory" if i % 2 else "grey", (0.144, 0.0022, 0.0034), (-0.062, y - 0.0026, 0.0190 + i * 0.0071), bev=0.0006, segs=1)
    k.stick("#radio_dial", (0.0, y - 0.0006, 0.155)); k.bars("chrome", [(-0.128, 0, 0.150), (-0.128, 0.0, h + 0.030), (0.128, 0.0, h + 0.030), (0.128, 0, 0.150)], 0.0050, 10, 0.018); k.box("black", (0.120, 0.016, 0.016), (0, 0, h + 0.030), bev=0.005); r = k.r
    x, z = CORD["radio"][0], CORD["radio"][2]; k.rod("rubber", (x, d / 2 - 0.002, z), CORD["radio"], 0.0042, 10); k.rod("chrome", (0.120, 0.034, h - 0.002), (0.248, 0.040, h + 0.260), 0.0022, 8); k.sphere("chrome", 0.0040, (0.248, 0.040, h + 0.260), 8)
    for i in range(46):                                                                                    # specks: many small ones, a few drops, on the top and the front
        c = ("sage", "paint_white", "cream", "paint_white", "sage", "teal")[int(r.random() * 5)]; q = 0.0007 + 0.0032 * r.random() ** 5; top = r.random() < 0.55; p = (r.uniform(-0.14, 0.14), r.uniform(-0.036, 0.036), h + 0.0040) if top else (r.uniform(-0.14, 0.14), y - 0.0002, r.uniform(0.014, h - 0.030)); k.lathe(c, [(0, q * 0.22), (q * 0.7, q * 0.16), (q, 0)], p, (0, 0, 0) if top else (90, 0, 0), n=8, dens=0)
    k.col((w, d, h), (0, 0, h / 2 + 0.004)); k.col((0.260, 0.014, 0.014), (0, 0, h + 0.030))
    for nm, x, part in (("radio volume", 0.055, "radio_volume"), ("radio tuning", 0.112, "radio_tune")):
        c = k.child(part, (x, y - 0.0006, 0.078)); c.lathe("dark_grey", [(0, 0), (0.0205, 0), (0.0210, 0.002), (0.0190, 0.017), (0.0175, 0.019), (0, 0.019)], axis="y", n=24); c.box("chrome", (0.0018, 0.0006, 0.010), (0, -0.0193, 0.011), bev=0); c.joint(joint="rotary", axis="y", min=0, max=300, name=nm, feel="knob", part=part, start=0 if part == "radio_volume" else 118)
    p = k.child("radio_power", (0.083, y - 0.0006, 0.034)); p.box("red", (0.024, 0.008, 0.012), (0, -0.004, 0), bev=0.002); p.joint(joint="press", axis="y", depth=0.003, name="radio power", feel="button", part="radio_power")
    k.done(1.45, "plastic", "radio", rest=None, com=(0, 0.004, 0.08), behavior="garage_radio")

# ------------------------------------------------------------------ hand work
def step_note(k, **_):
    k.soft("@k_cardboard", (0.300, 0.200, 0.0045), (0, 0, 0.00225), r=0.0010, step=0.03, segs=1, deform=lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.010 * np.clip((np.abs(P[:, 0]) - 0.096) / 0.054, 0, 1) ** 2], 1)); k.lay("%step_note", (-0.004, 0.004, 0.0050), -1.0, k=0.62); k.col((0.300, 0.200, 0.005), (0, 0, 0.0025)); k.done(0.040, "cardboard", "note on cardboard", friction=0.7)

def hand_plane(k, **_):
    """Bench plane no. 4, 245 mm, japanned bed, rosewood tote; Ray used it for forty years. Lies on its side as he taught."""
    w = 0.0610; k.box("steel", (0.245, w, 0.0050), (0, 0, 0.0025), bev=0.0006)
    for s in (-1, 1): k.extrude("steel", [(-0.120, 0.004), (0.120, 0.004), (0.118, 0.012), (0.070, 0.016), (0.030, 0.036), (-0.015, 0.041), (-0.055, 0.020), (-0.115, 0.012)], 0.0034, (0, s * (w / 2 - 0.0017) + 0.0017, 0), plane="xz", bev=0.0006, segs=1)
    k.box("black_enamel", (0.232, w - 0.008, 0.0020), (0, 0, 0.0060), bev=0, segs=1); k.extrude("black_enamel", [(-0.040, 0.006), (0.022, 0.006), (-0.016, 0.050), (-0.030, 0.050)], 0.044, (0, 0.022, 0), plane="xz", bev=0.002); k.box("steel", (0.178, 0.0508, 0.0022), (-0.0155, 0, 0.0640), (0, 45, 0), bev=0.0003, segs=1); k.box("chrome", (0.120, 0.050, 0.0040), (-0.0200, 0, 0.0720), (0, 45, 0), bev=0.0018); k.cyl("brass", 0.0145, 0.010, (-0.046, 0, 0.040), (0, -90, 0), n=20)
    k.lathe("red_wood", [(0, 0), (0.0150, 0), (0.0130, 0.006), (0.0100, 0.014), (0.0120, 0.026), (0.0185, 0.038), (0.0190, 0.046), (0.0130, 0.054), (0, 0.056)], (0.078, 0, 0.0065), n=26); k.cyl("brass", 0.0050, 0.002, (0.078, 0, 0.0620), n=12, bev=0.0004)
    S = [[(x + dx * math.cos(t), wd / 2 * math.sin(t), z + 0.0) for t in [2 * math.pi * j / 20 for j in range(20)]] for x, dx, wd, z in ((-0.084, 0.030, 0.022, 0.0065), (-0.086, 0.026, 0.023, 0.020), (-0.090, 0.018, 0.024, 0.045), (-0.097, 0.018, 0.024, 0.070), (-0.108, 0.022, 0.023, 0.090), (-0.120, 0.020, 0.020, 0.102), (-0.124, 0.012, 0.012, 0.106))]; k.loft("red_wood", S, mode="fit", angle=70)
    k.turn(Matrix.Rotation(RAD(90), 4, "X")); k.col((0.245, 0.018, w), (0, -0.009, 0)); k.col((0.045, 0.105, 0.024), (-0.100, -0.055, 0)); k.col((0.036, 0.060, 0.036), (0.078, -0.032, 0)); k.col((0.110, 0.070, 0.048), (-0.020, -0.045, 0)); k.done(1.62, "metal", "hand plane", rest="drop", com=(-0.010, -0.030, 0.0))

def remote_open(k, **_):
    """Remote no. 2: its back is off and the coin cell is missing. Part opener_btn (press); empty cell_slot: a coin cell that is let go here snaps in (app/src/behaviors/garage_remote.js)."""
    w, d, h = 0.036, 0.062, 0.0125; k.keep(st.tray_mesh("p", [(w - 0.004, d - 0.004, 0.0, 0.006), (w, d, 0.002, 0.008), (w, d, h, 0.008)], 0.0016), "dark_grey"); k.box("green", (w - 0.005, d - 0.006, 0.0012), (0, 0, 0.0046), bev=0, segs=1); k.lathe("steel", [(0.0085, 0.0), (0.0114, 0.0), (0.0114, 0.0022), (0.0108, 0.0022), (0.0108, 0.0006), (0.0085, 0.0006), (0.0085, 0.0)], (0, 0.010, 0.0052), n=24)
    k.box("black", (0.008, 0.008, 0.0014), (0.006, -0.013, 0.0059), bev=0.0002, segs=1); k.box("steel", (0.004, 0.003, 0.0020), (-0.008, -0.016, 0.0061), bev=0.0002, segs=1); k.bars("#copper", [(-0.012, -0.024, 0.0056), (0.012, -0.024, 0.0056), (0.012, 0.026, 0.0056)], 0.0004, 4)
    k.fx("cell_slot", {"fx": "cell_slot"}, (0, 0.010, 0.0060)); b = k.child("opener_btn", (0, -0.0145, 0.0076)); b.box("aged_white", (0.012, 0.009, 0.0030), (0, 0, 0.0015), bev=0.0008); b.joint(joint="press", axis="-z", depth=0.0008, name="remote key", feel="button", part="opener_btn")
    k.col((w, d, 0.006), (0, 0, 0.003))
    for s in (-1, 1): k.col((0.0016, d, h), (s * (w - 0.0016) / 2, 0, h / 2)); k.col((w, 0.0016, h), (0, s * (d - 0.0016) / 2, h / 2))
    k.done(0.024, "plastic", "garage remote", rest=None, behavior="garage_remote", target="door_garage_big")

def remote_cover(k, **_):
    w, d = 0.036, 0.062; k.keep(st.tray_mesh("p", [(w, d, 0.0, 0.008), (w, d, 0.0036, 0.008)], 0.0014), "dark_grey"); k.box("steel", (0.012, 0.030, 0.0016), (0, 0.004, 0.0030), bev=0.0004, segs=1); k.col((w, d, 0.0036), (0, 0, 0.0018)); k.done(0.007, "plastic", "remote cover")

def teacup(k, **_):
    """From a doll's tea set, now half full of dry wood glue with a match in it."""
    k.lathe("pink", [(0, 0.0015), (0.010, 0.0015), (0.0112, 0), (0.0122, 0.001), (0.0120, 0.004), (0.0190, 0.013), (0.0222, 0.027), (0.0226, 0.030), (0.0214, 0.0302), (0.0208, 0.027), (0.0178, 0.014), (0.0105, 0.0045), (0, 0.004)], n=32); k.lathe("yellow", [(0, 0.0158), (0.0120, 0.0160), (0.0182, 0.0172)], n=24, dens=1.0); k.lathe("cream", [(0, 0.0160), (0.0110, 0.0164), (0.0184, 0.0176)], n=24, dens=0)
    k.tube("pink", [(0.0205, 0, 0.024), (0.0290, 0, 0.0245), (0.0315, 0, 0.0170), (0.0265, 0, 0.0100), (0.0172, 0, 0.0105)], 0.0018, 7, smooth=4); k.tube("pine_bare", [(0.004, 0.002, 0.012), (-0.022, -0.008, 0.036)], 0.0011, 4); k.sphere("red", 0.0016, (-0.0225, -0.0082, 0.0364), 6)
    k.col((0.036, 0.036, 0.030), (0, 0, 0.015), kind="cylinder"); k.done(0.021, "ceramic", "doll's tea cup", com=(0, 0, 0.012), breakable=True)

def glue_bottle(k, **_):
    k.loft("aged_white", [ring_xy(w, d, z, 0.014, 4) for z, w, d in ((0, 0.056, 0.034), (0.003, 0.062, 0.040), (0.100, 0.062, 0.040), (0.120, 0.050, 0.036), (0.134, 0.028, 0.026), (0.144, 0.026, 0.0255))]); k.picture("#glue", 0.052, 0.060, (0, -0.0206, 0.052)); k.lathe("orange", [(0, 0.140), (0.0150, 0.140), (0.0150, 0.150), (0.0095, 0.156), (0.0050, 0.176), (0.0032, 0.184), (0, 0.184)], n=20); k.lathe("yellow", [(0.0036, 0.180), (0.0046, 0.172), (0.0062, 0.165), (0.0050, 0.164)], n=10, dens=0)
    k.col((0.062, 0.040, 0.120), (0, 0, 0.060)); k.col((0.028, 0.026, 0.060), (0, 0, 0.150)); k.done(0.21, "plastic", "wood glue", com=(0, 0, 0.055))

def offcut(k, L=0.300, w=0.089, t=0.0375, axis="y", **_):
    """Cut-off piece of 2x4 for the vise: t across the jaws (Y), standing; one end is sawn, the other has a pencil line."""
    k.box("@garage_lumber", (L, t, w), (0, 0, w / 2), bev=0.0022, grain="x"); k.box("dark_grey", (0.0008, t + 0.0004, w - 0.004), (L / 2 - 0.052, 0, w / 2), (0, 1.2, 0), bev=0); k.done(round(480 * L * w * t, 3), "wood", "cut-off piece")

def scrap(k, n=0, **_):
    L, w, t = ((0.210, 0.089, 0.038), (0.140, 0.064, 0.019), (0.330, 0.038, 0.019), (0.095, 0.089, 0.038), (0.260, 0.140, 0.019))[n % 5]; k.box("@garage_lumber", (L, w, t), (0, 0, t / 2), bev=0.002, grain="x"); k.done(round(480 * L * w * t, 3), "wood", "cut-off piece")

def book(k, n=0, **_):
    """Lies flat, front up: Porches and Steps (hard cover, 1986) or Small Engine Repair (soft, greasy)."""
    w, h, t, hard, f, sp, back = ((0.178, 0.250, 0.024, True, "#porches", "#porches_spine", "#tan"), (0.190, 0.250, 0.013, False, "#engine", "#engine_spine", "aged_white"))[n % 2]; c = 0.0024 if hard else 0.0005; q = 0.003 if hard else 0.0
    k.box("#pages", (w - 0.004 - q, h - 2 * q - 0.0008, t - 2 * c), (0.002 - q / 2, 0, t / 2), bev=0.0006, segs=1); lift = (lambda P: P) if hard else (lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.012 * np.clip((P[:, 0] - 0.01) / 0.085, 0, 1) ** 2], 1))
    k.box(back, (w, h, c), (0, 0, c / 2), bev=min(0.0006, c * 0.4), segs=1); k.soft(back, (w, h, c), (0, 0, t - c / 2), r=c * 0.45, step=0.03, segs=1, deform=lift); k.box(back, (c, h, t), (-w / 2 - c / 2, 0, t / 2), bev=min(0.0006, c * 0.4), segs=1)
    i0 = len(k.parts); k.picture(f, w - 0.0012, h - 0.0012, (0, 0, 0), (0, 0, 0), 12, 1, lambda P: P - np.stack([0 * P[:, 0], (0 if hard else 0.012) * np.clip((P[:, 0] - 0.01) / 0.085, 0, 1) ** 2, 0 * P[:, 0]], 1)); k.turn(Matrix.Translation((0, 0, t + 0.0003)) @ Matrix.Rotation(-math.pi / 2, 4, "X"), i0); i0 = len(k.parts); k.picture(sp, t - 0.001, h - 0.002); k.turn(Matrix.Translation((-w / 2 - c - 0.0003, 0, t / 2)) @ BACK, i0)          # reads from top to bottom when the book stands
    k.col((w, h, t), (0, 0, t / 2)); k.done((0.62, 0.44)[n % 2], "paper", ("book Porches and Steps", "book Small Engine Repair")[n % 2])

# ------------------------------------------------------------------ on the wall, on the floor
def shop_light(k, group="garage_accent", z=0.42, **_):
    """Two tube LED shop light on chains, 1.17 m. Origin on the ceiling, hangs z metres down. Pull chain switch: part shop_light_chain."""
    L = 1.17
    for s in (-1, 1):
        x = s * 0.45; k.lathe("zinc_screw", [(0, 0), (0.008, 0), (0.007, -0.003), (0, -0.003)], (x, 0, 0), n=12)
        for i in range(int(z / 0.022)): a = 90 * (i % 2); k.sweep("zinc_screw", [(u * (1 if a == 0 else 0), u * (0 if a == 0 else 1), v) for u, v in ((0.0045, 0.008), (0.0045, -0.008), (0.0, -0.0125), (-0.0045, -0.008), (-0.0045, 0.008), (0.0, 0.0125))], hl.circle(0.0011, 5), closed=True, up=(0, 1, 0) if a == 0 else (1, 0, 0)); o = k.parts[-1]; o.data.transform(Matrix.Translation((x + 0.0006 * math.sin(i * 2.1), 0, -0.010 - i * 0.022)))
    zt = -z; k.extrude("@garage_white", [(-0.060, zt - 0.050), (-0.056, zt - 0.052), (-0.022, zt - 0.006), (0.022, zt - 0.006), (0.056, zt - 0.052), (0.060, zt - 0.050), (0.026, zt), (-0.026, zt)], L, (-L / 2, 0, 0), plane="yz", bev=0.0008, segs=1)
    for s in (-1, 1): k.box("@garage_white", (0.0016, 0.108, 0.048), (s * L / 2, 0, zt - 0.026), bev=0); k.rod("@garage_bulb", (-L / 2 + 0.030, s * 0.021, zt - 0.031), (L / 2 - 0.030, s * 0.021, zt - 0.031), 0.0130, 14); [k.cyl("aged_white", 0.0140, 0.022, (e * (L / 2 - 0.021), s * 0.021, zt - 0.031), axis="x", n=14, origin="center") for e in (-1, 1)]
    k.tube("white", [(-0.30, 0.012, zt + 0.001), (-0.30, 0.030, zt + 0.06), (-0.33, 0.07, zt * 0.45), (-0.36, 0.04, -0.03), (-0.36, 0.035, -0.0005)], 0.0032, 7, smooth=4); k.light("shop_light", group, (0, 0, zt - 0.048), 30, [1.05, 0.10], 4600); k.col((L, 0.120, 0.052), (0, 0, zt - 0.026))
    c = k.child("shop_light_chain", (0.40, -0.052, zt - 0.046)); c.rod("zinc_screw", (0, 0, 0), (0.002, 0, -0.150), 0.0010, 5); c.sphere("aged_white", 0.0055, (0.002, 0, -0.154), 10, scale=(1, 1, 1.5)); c.col((0.016, 0.016, 0.164), (0.001, 0, -0.080)); c.joint(joint="press", axis="-z", depth=0.012, name="shop light", feel="button", light=group, part="shop_light_chain"); k.static()

def schedule(k, **_):
    """Otters 2025, eleven by seventeen, held by four different things. Nobody took it down."""
    w, h = 0.2790, 0.4310; c = lambda P: P - np.stack([0 * P[:, 0], 0.0012 + 0.014 * np.clip((-P[:, 2] - 0.12) / 0.10, 0, 1) ** 2 * np.clip((P[:, 0] + 0.02) / 0.16, 0, 1) ** 1.5 + 0.0012 * np.sin(P[:, 2] * 21 + 1), 0 * P[:, 0]], 1); k.picture("#schedule", w, h, (0, -0.0004, 0), (0, 0, 0), 12, 18, c)
    k.back("cream", w, h, (0, -0.0002, 0), (0, 0, 0), 12, 18, c)
    for x, z, cell in ((-0.130, 0.205, "red"), (0.131, 0.207, "yellow"), (-0.131, -0.206, "aged_white")): k.lathe(cell, [(0, 0), (0.0050, 0), (0.0048, 0.003), (0.0028, 0.0050), (0.0046, 0.0090), (0.0042, 0.0104), (0, 0.0108)], (x, -0.0014, z), axis="y", n=14)
    k.static()

def plate(k, **_):
    w, h = 0.305, 0.152; k.box("#alu", (w, 0.0012, h), (0, -0.0022, 0), bev=0); k.picture("#plate", w - 0.002, h - 0.002, (0, -0.0031, 0)); [k.lathe("zinc_screw", [(0, 0.0016), (0.004, 0.0012), (0.0048, 0), (0, 0)], (s * 0.090, -0.0032, h / 2 - 0.013), axis="y", n=10) for s in (-1, 1)]; k.static()

def heap(k, **_):
    """What the broom has collected: saw dust, a leaf, grass, a screw. Somebody was called away."""
    r = k.r; n, m = 26, 9; P, F = [(0, 0, 0.0285)], []; q = [(r.uniform(0.85, 1.15), r.uniform(0, 6)) for _ in range(5)]
    for j in range(1, m + 1):
        t = j / m
        for i in range(n): a = 2 * math.pi * i / n; e = 1 + 0.10 * math.sin(2 * a + 1) + 0.07 * math.sin(5 * a + q[0][1]) * t + r.uniform(-0.03, 0.03) * t; P.append((0.165 * t * e * math.cos(a), 0.105 * t * e * math.sin(a), 0.0285 * (1 - t) ** 1.25 + 0.0006 + r.uniform(0, 0.0022) * (1 - t)))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + (j - 1) * n + i, 1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j - 1) * n + (i + 1) % n) for j in range(1, m) for i in range(n)]; UV = [P[v][:2] for f in F for v in f]; k.keep(np_mesh("p", P, F, UV, None, angle=80), "#sawdust"); k.lay("%sawdust", (0.03, -0.01, 0.0005), 12, k=1.15); k.lay("%sawdust", (-0.10, 0.05, 0.0007), 130, k=0.7)
    for i in range(46): a, e = r.uniform(0, 6.28), r.uniform(0.2, 1.15); L = r.uniform(0.008, 0.030); x, y = 0.165 * e * math.cos(a), 0.105 * e * math.sin(a); z = 0.0285 * max(0, 1 - e) ** 1.25 + 0.0016; b = r.uniform(0, 6.28); k.box("#grass" if i % 3 else "pine_bare", (L, 0.0016, 0.0009), (x, y, z), (0, r.uniform(-14, 14) if e < 0.9 else 0, math.degrees(b)), bev=0)
    k.static()

def cardboard(k, **_):
    """A flattened carton under the place where the pickup drips."""
    k.soft("@k_cardboard", (0.94, 0.62, 0.0050), (0, 0, 0.0025), r=0.0012, step=0.06, segs=1, deform=lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.012 * np.clip((P[:, 0] * 0.8 + P[:, 1] - 0.42) / 0.22, 0, 1) ** 2], 1)); k.lay("%oil_spot", (-0.06, 0.04, 0.0054), 20, k=0.86); k.lay("%oil_spot", (0.21, -0.12, 0.0055), 100, k=0.26); k.col((0.94, 0.62, 0.005), (0, 0, 0.0025)); k.done(0.33, "cardboard", "oily cardboard", friction=0.8)

def floor_mark(k, n=0, **_):
    (k.lay("%oil_spot", (0, 0, 0.0006), 0, k=1.0) if n == 0 else [k.lay("%tyre_mark", (i * 1.35 - 1.35, 0.0, 0.0006 + 0.0002 * i), 0) for i in range(3)]); k.static()

KINDS = {f.__name__: f for f in (jar, drill, battery, charger, radio, brush_mug, step_note, hand_plane, caps_tin, cap, remote_open, remote_cover, teacup, glue_bottle, offcut, scrap, book, shop_light, schedule, plate, heap, cardboard, floor_mark)}
build = assembler(KINDS)
