"""What comes out when somebody is ill or cold. kind: heatpad (heating pad folded once, flex wound up on it, the control on top), heatbox (its box), aid (Patchy first aid box, the lid opens, half of it is used up), hotwater (rubber hot water bottle in a knitted cover), heater (small ceramic space heater, waits for November; n 0).
Origin: base, middle; front -Y."""
import math
import hl
from hall_kit import st, assembler
META = {"id": "hall_care", "size": [0.30, 0.21, 0.07], "room": "f2_hall"}

def heatpad(k, **_):
    """12 x 24 in, folded once: 30 x 20 x 3.6 cm."""
    w, d, h = 0.296, 0.205, 0.036; k.fold("%heat_cloth", w, d, h, 1, soft=1.1, ragged=0.012); z = k.top_at(-0.060, 0.010, 0.09)
    k.coil("aged_white", (-0.062, 0.006, z), 0.058, 0.044, 2.6, 0.0026, step=14, tail=((0.004, 0.030, z + 0.013), (0.030, 0.046, z + 0.0040), (0.060, 0.056, z + 0.0032), (0.086, 0.052, z + 0.0070)))
    zc = k.top_at(0.090, -0.005, 0.05); a = len(k.parts); k.soft("aged_white", (0.050, 0.108, 0.020), (0, 0, 0.010), r=0.006, step=0.05, segs=2, dens=0.9); k.lay("%heat_ctl", (0, 0, 0.0203), w=0.0440); k.turn(st.Matrix.Translation((0.090, -0.004, zc)) @ st.Matrix.Rotation(math.radians(-11), 4, "Z"), a)
    k.col((w * 0.96, d * 0.96, h), (0, 0, h / 2)); k.col((0.050, 0.106, 0.020), (0.090, -0.004, zc + 0.010), (0, 0, -11)); k.col((0.124, 0.096, 0.014), (-0.062, 0.006, z + 0.007)); k.done(0.62, "fabric", "heating pad", friction=0.9)

def heatbox(k, **_): w, d, h = 0.330, 0.092, 0.217; k.carton("%heat_box", w, d, h, "aged_white", dent=0.010); k.col((w, d, h), (0, 0, h / 2)); k.done(0.16, "cardboard", "heating pad box")

AID = (0.262, 0.184, 0.076)
def aid(k, **_):
    """Tin box with rounded corners, lid 18 mm with a hinge behind, a wire catch in front. Inside: strips, a gauze roll, tape, ointment, scissors that belong to the kitchen."""
    w, d, h = AID; t = 0.0010; b = h - 0.018; k.keep(st.tray_mesh("p", [(w - 0.006, d - 0.006, 0, 0.012), (w, d, 0.003, 0.015), (w, d, b, 0.015)], t), "%shell_white", dens=1.0); k.stick("%aid_front", (0, -d / 2 - 0.0004, 0.030), w=w - 0.032)
    r = k.r; f = t + 0.0004
    for i in range(7): k.box("$strip", (0.072, 0.019, 0.0010), (-0.070 + r.uniform(-0.012, 0.012), -0.040 + r.uniform(-0.022, 0.030), f + 0.0010 + i * 0.0013), (0, r.uniform(-1, 1), r.uniform(-24, 30)), bev=0, segs=1, mode="cover")
    k.carton("$plasters", 0.098, 0.022, 0.050, "$paper", at=(-0.060, 0.072, f)); k.cyl("$bandage", 0.0190, 0.050, (0.012, 0.012, f + 0.0190), axis="x", n=16, bev=0.004); k.cyl("$bandage", 0.0140, 0.050, (0.020, -0.052, f + 0.0140), (0, 0, 14), axis="x", n=14, bev=0.003)
    k.cyl("white", 0.0240, 0.014, (0.096, 0.048, f), n=20, bev=0.001); k.cyl("aged_white", 0.0236, 0.0004, (0.096, 0.048, f + 0.0141), n=20, bev=0); k.box("$ointment", (0.090, 0.024, 0.018), (0.076, 0.005, f + 0.0090), (0, 0, -7), bev=0.006, segs=2)
    k.box("white", (0.052, 0.052, 0.011), (0.094, -0.050, f + 0.0055), (0, 0, 9), bev=0.002, segs=1); k.box("$paper", (0.050, 0.050, 0.010), (0.090, -0.047, f + 0.0162), (0, 0, -6), bev=0.002, segs=1)
    k.tub(w, d, b, 0.004, 0.004); k.join(rest="drop")
    L = k.child("lid", (0, d / 2 + 0.0012, b + 0.0012)); o = -d / 2 - 0.0012
    L.keep(st.tray_mesh("p", [(w - 0.006, d - 0.006, 0, 0.012), (w + 0.0016, d + 0.0016, 0.003, 0.0155), (w + 0.0016, d + 0.0016, 0.0190, 0.0155)], t), "%shell_white", dens=1.0); L.turn(st.Matrix.Translation((0, o, 0.0190)) @ st.Matrix.Rotation(math.pi, 4, "X")); L.lay("%aid_lid", (0, o, 0.0190 + 0.0003), w=w - 0.012)
    L.lathe("steel", [(0.0036, 0), (0.0036, 0.150), (0, 0.150)], (-0.075, 0.0024, 0.0020), axis="x", n=10, dens=0); L.box("steel", (0.024, 0.0030, 0.020), (0, o - d / 2 - 0.0032, 0.0030), bev=0.001, segs=1, dens=0)
    L.col((w, d, 0.016), (0, o, 0.0110)); L.joint(joint="hinge", axis="-x", min=0, max=108, name="first aid box", feel="lid")
    k.ctx.hs(k.root, {"prop": True, "mass": 0.72, "mat": "metal_thin", "collider": "compound", "name": "first aid box"})

def hotwater(k, **_):
    """2 litres, empty, lies flat; the cover is a leftover of Carol's wool, its rib shows the neck."""
    S = []
    for y, w, t in ((-0.150, 0.120, 0.010), (-0.146, 0.160, 0.018), (-0.120, 0.186, 0.026), (-0.040, 0.192, 0.031), (0.050, 0.188, 0.028), (0.090, 0.160, 0.024), (0.112, 0.090, 0.024), (0.126, 0.062, 0.024), (0.150, 0.066, 0.026), (0.168, 0.074, 0.026)):
        S.append([(x, y + 0.004 * math.sin(x * 30), t / 2 + z * (1 if z < 0 else 1 + 0.05 * math.sin(x * 40 + y * 30))) for x, z in hl.rounded_rect(w, t, t * 0.48, 3)])
    k.loft("%knit_rib", S, angle=70, dens=0.4); k.cyl("%rubber_red", 0.0155, 0.030, (0, 0.166, 0.0165), (0, 0, 180), axis="y", n=16, r2=0.0190, bev=0.002); k.cyl("%rubber_red", 0.0135, 0.016, (0, 0.196, 0.0165), (0, 0, 180), axis="y", n=12, bev=0.002); k.box("%rubber_red", (0.030, 0.014, 0.008), (0, 0.217, 0.0165), bev=0.003)
    k.lathe("%ribbon_white", [(0.0040, 0), (0.0095, 0.0002), (0.0095, 0.0012), (0.0040, 0.0012)], (0.040, -0.060, 0.0322), n=14, dens=0); k.col((0.184, 0.240, 0.028), (0, -0.030, 0.014)); k.col((0.070, 0.120, 0.028), (0, 0.150, 0.0145)); k.done(0.34, "rubber", "hot water bottle", friction=1.0)

def heater(k, **_):
    """1500 W ceramic heater 19 x 14 x 26 cm: rounded shell, louvres in front, two knobs on top, foot, the flex wound round it behind."""
    w, d, h = 0.190, 0.140, 0.262; k.soft("%heater_grey", (w, d, h - 0.022), (0, 0, 0.022 + (h - 0.022) / 2), r=0.022, step=0.09, segs=3); k.box("dark_grey", (w - 0.024, d - 0.016, 0.024), (0, 0, 0.012), bev=0.004)
    k.box("dark_grey", (w - 0.030, 0.006, 0.150), (0, -d / 2 - 0.0010, 0.128), bev=0.003); k.stick("%grille", (0, -d / 2 - 0.0044, 0.128), w=0.1540); k.lay("%heater_top", (0, -0.006, h + 0.0003), w=0.126)
    for s in (-1, 1): x = s * 0.0290; k.cyl("dark_grey", 0.0150, 0.013, (x, -0.002, h), n=20, r2=0.0130, bev=0.002); k.box("white", (0.0018, 0.011, 0.0010), (x + 0.002, 0.004, h + 0.0132), (0, 0, 18 * s), bev=0)
    q = [(0.055 * math.cos(a), d / 2 + 0.0040 + 0.0062 * (i // 12), 0.120 + 0.070 * math.sin(a)) for i in range(38) for a in (2 * math.pi * i / 12 + 0.4,)]; k.cord("dark_grey", q, 0.0030, 5, 1); k.box("dark_grey", (0.012, 0.024, 0.060), (0.0, d / 2 + 0.010, 0.120), bev=0.003)
    k.col((w, d, h), (0, 0, h / 2)); k.done(1.35, "plastic", "space heater")

build = assembler({"heatpad": heatpad, "heatbox": heatbox, "aid": aid, "hotwater": hotwater, "heater": heater})
TRY = [{"kind": q} for q in ("heatpad", "heatbox", "aid", "hotwater", "heater")]
