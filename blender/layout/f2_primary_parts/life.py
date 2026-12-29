"""The primary bedroom, lived in (lane D, part life_bedrooms; cook/lanes/D/life_bedrooms.md). World metres, tops of furniture in the frame of that furniture as in f2_primary.py. Saturday, about four: Jess has changed out of the dress she wore on the bridge at eleven,
Mark has thrown his jeans over the bench and gone out in shorts, his pockets lie on the dresser. The furniture and its first things: f2_primary.py. Floor, sills, hooks: small.py (runs after this file and steps aside). Drawers: inside.py. Heights: nightstand 0.660, dresser 0.84, bench 0.4645 on the rug, side table 0.520, seat of the chair 0.416."""
import importlib.util, math, os, sys
import hl
def _kit():
    if "lb_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "lb_kit.py"); s = importlib.util.spec_from_file_location("lb_kit", f); m = importlib.util.module_from_spec(s); sys.modules["lb_kit"] = m; s.loader.exec_module(m)
    return sys.modules["lb_kit"]
K = _kit(); F2, A = 3.40, 0.0005; CLOTH, BITS = "small/lb_cloth", "small/lb_bits"

def jess(s):
    """Left nightstand (+x of it is towards the bed): lamp, carafe, ring dish and clock are there."""
    T = s.top("nightstand_l", (5.283, 10.870), -90, 0.60, 0.44, F2 + 0.660, back=True); T.round("lamp", -0.105, 0.035, 0.069, 0.6); T.round("carafe", 0.215, 0.115, 0.049, 0.2); T.round("dish", 0.185, -0.105, 0.064, 0.03); T.solid("clock", -0.150, -0.150, 0.096, 0.046, 0.115, 10)
    T.raw("study/book", 0.035, -0.100, A, -5, "book_rivers", params={"n": 31, "pose": "flat"}); b = T.solid("book", 0.035, -0.100, 0.155, 0.229, 0.028, -5, bears=True)          # from the library, she is on page forty since Tuesday
    T.at("lip_balm", 0.064, -0.148, 62, id="balm", on=b); T.at("hair_tie", -0.002, -0.043, look=1, id="tie_book", on=b)
    T.at("theo_card", 0.082, 0.143, 6, id="card", r=0.02); T.at("glass", 0.246, 0.010, look=0, id="glass", r=0.02); T.at("hand_cream_up", -0.247, 0.128, 24, look=1, id="cream", r=0.03)
    T.at("hair_tie", -0.236, 0.016, look=4, id="tie_1", r=0.05); T.at("hair_tie", 0.128, 0.030, look=2, id="tie_2", r=0.05); T.at("ear_plugs", -0.262, -0.080, 100, id="plugs", r=0.05); T.at("tissue_used", -0.245, -0.175, id="tissue", r=0.05)
    B = s.top("shelf_l", (5.283, 10.870), -90, 0.52, 0.38, F2 + 0.1150, clear=0.20); B.solid("books", 0.100, -0.014, 0.250, 0.175, 0.11, 2); B.at("cable_coil", -0.150, 0.020, 20, look=1, id="shelf_cable", r=0.05)

def mark(s):
    """Right nightstand (-x is towards the bed): lamp, two books with his glasses on them, the phone on its cord."""
    T = s.top("nightstand_r", (5.283, 8.030), -90, 0.60, 0.44, F2 + 0.660, back=True); T.round("lamp", 0.105, 0.035, 0.069, 0.6); T.solid("books", -0.148, -0.052, 0.155, 0.240, 0.115, 5); T.solid("phone", 0.030, -0.146, 0.078, 0.153, 0.013, 80)
    P = [(0.105, -0.162), (0.165, -0.150), (0.226, -0.080), (0.236, 0.050), (0.222, 0.165), (0.215, 0.220)]
    for (ax, ay), (bx, by) in zip(P, P[1:]): T.solid("cable", (ax + bx) / 2, (ay + by) / 2, math.hypot(bx - ax, by - ay) + 0.008, 0.010, 0.006, math.degrees(math.atan2(by - ay, bx - ax)))
    q = T.at("sketch", -0.168, 0.148, 86, id="sketch", r=0.02); T.at("pencil", -0.160, 0.150, 58, look=2, id="pencil", on=q, r=0.03) if q else None          # member 6 of the truss, half past eleven at night
    T.at("receipt", 0.052, 0.164, 95, look=0, id="receipt", r=0.03); T.at("pill_bottle", -0.012, 0.036, 200, id="pills", r=0.012)                              # his back, April
    for i, (c, x, y) in enumerate((("quarter", 0.136, -0.078), ("penny", 0.158, -0.106), ("dime", 0.176, -0.068))): T.at(c, x, y, id=f"coin_{i}", r=0.025)
    T.at("gum_wrapper", 0.268, -0.130, look=0, id="gum", r=0.04)
    B = s.top("shelf_r", (5.283, 8.030), -90, 0.52, 0.38, F2 + 0.1150, clear=0.20); B.solid("books", -0.024, -0.014, 0.245, 0.170, 0.075, 0); B.at("throat_drops", 0.185, 0.020, 74, id="shelf_drops", r=0.04)

def dresser(s):
    """Dresser (its front looks north). What he had in his pockets, what she put on and took off, and the crown of Father's Day that nobody may throw away."""
    s.move("receipt_dresser", -0.180, 0.297, 21)                                      # makes room for the crown: now in front of the tray, 0.049 from the edge
    T = s.top("dresser", (1.020, 6.730), 180, 1.52, 0.48, F2 + 0.840, back=True); T.round("vase", -0.560, -0.010, 0.121, 0.6); T.solid("jewel_box", 0.590, 0.030, 0.230, 0.160, 0.08, -9); T.solid("tray", 0.030, 0.020, 0.478, 0.304, 0.09, 3); T.solid("frame", 0.345, 0.097, 0.176, 0.112, 0.23, 14)
    T.solid("watch", 0.560, -0.165, 0.050, 0.120, 0.05, -84); T.solid("wallet", 0.345, -0.140, 0.116, 0.095, 0.024, 24); T.solid("coins", -0.345, -0.085, 0.130, 0.110, 0.003, 15); T.solid("receipt", -0.155, -0.192, 0.084, 0.190, 0.022, 83)
    T.at("crown", -0.326, 0.142, 14, id="crown", r=0.03); T.solid("lint_roller", 0.598, 0.187, 0.236, 0.066, 0.05, 174); T.raw("small/laundry_bits", 0.598, 0.187, 0.0037, (-35.1, 0, 174), "lint_roller", params={"kind": "lint_roller"}); T.at("necklace", 0.226, -0.183, id="necklace", r=0.03); T.at("studs", 0.716, -0.158, id="studs", r=0.03)
    T.at("receipt", -0.640, -0.186, 84, look=1, id="receipt_1", r=0.02); T.at("ticket", -0.475, -0.158, 64, look=1, id="ticket", r=0.03); T.at("hair_tie", 0.735, -0.052, look=0, id="tie", r=0.04); T.at("gum_wrapper", 0.030, -0.192, look=0, id="gum_2", r=0.04); T.at("button", 0.452, -0.050, id="button", r=0.04);
    if s.ajar("dresser", "dresser_drawer_20", 0.03 / 0.34):                           # white tees since this morning: the drawer stands 3 cm open, and what lies in it has come along
        for q in [i["id"] for i in s.ctx.items if i.get("id", "").startswith("drawer_20_")]: s.move(q, 0.0, 0.03)

def bench(s):
    """Over the bench: jeans and work shirt. Both were dropped on this very bench by cook/lanes/D/life_bedrooms/cloth.mjs, so they have its frame and its turn."""
    M = hl.load_asset(CLOTH); T = s.top("bench", (2.945, 9.450), -90, 1.42, 0.44, F2 + 0.0075 + 0.4645)
    for k in ("jeans", "shirt"): x, y, z = M.AT[k]; T.raw(CLOTH, x + (0.137 if k == "jeans" else 0), y, z - 0.4645 + A, 0, k + "_bench", params={"kind": k})          # the jeans 14 cm along the bench: they went through the folded throw
    # what fell out of the pockets on the way: on the rug in front of the bench
    s.at("quarter", 2.560, 9.300, id="fell_quarter", r=0.10); s.at("receipt_ball", 2.505, 9.700, look=1, id="fell_receipt", r=0.10); s.at("dime", 2.610, 9.180, id="fell_dime", r=0.10)

def bed(s):
    """Thrown across the bed: the rust linen dress and its belt; her book on its face on her side, where she read for ten minutes. Frame of the bed: head +y, her side -x."""
    M = hl.load_asset(CLOTH); H = hl.load_asset("bedroom/bed_made").heights("king"); T = s.top("bed", (4.415, 9.450), -90, 1.93, 2.03, F2)
    for k in ("dress", "belt"): x, y, z = M.AT[k]; T.raw(CLOTH, x, y, z, 0, k, params={"kind": k})
    x, y, yaw = -0.560, 0.240, 14; top = max(z for a, b, z in H if b > y - 0.13 and a < y + 0.13); T.raw("study/book", x, y, top + A + 0.017, (180, 0, yaw), "book_down", params={"n": 32, "pose": "open"})          # turned over: its pages press into the duvet, the collider ends 17 mm above its middle
    top = next(z for a, b, z in H if a <= -0.130 < b); T.raw("small/toiletries", 0.600, -0.130, top, 40, "tie_bed", params={"kind": "hair_tie", "n": 1, "color": 3})

def corner(s):
    """Reading chair: her clean laundry has been sorted once and sits where nobody can sit now. The seat falls back by 4.5 degrees."""
    C = s.top("chair", (0.840, 10.860), 41, 0.74, 0.84, F2); F = hl.load_asset("closet/folded"); t = math.radians(4.5); x, y, z = 0.012, -0.095, 0.4168 + 0.0010
    for i, (kind, mat, n, yaw) in enumerate((("sweat", "bed_jersey_olive", 1, -6), ("tee", "bed_jersey_white", 0, 5), ("tee", "bed_jersey_black", 2, -11), ("knit", "bed_knit_moss", 0, 9))):
        a = math.radians(yaw); C.raw("closet/folded", x + 0.006 * (-1) ** i, y, z, (-4.5 * math.cos(a), 4.5 * math.sin(a), yaw), f"wash_{i}", params={"kind": kind, "mat": mat, "n": n}); h = F.size(kind, n)[2] + 0.0007; z += h * math.cos(t); y += h * math.sin(t)
    T = s.top("side_table", (1.470, 11.130), 20, 0.42, 0.42, F2 + 0.5203, round_=True); T.round("vase", -0.110, 0.085, 0.045, 0.3); b = T.solid("book", 0.045, -0.045, 0.150, 0.238, 0.030, 32, bears=True)
    T.at("glasses_folded", 0.060, -0.030, 70, look=1, id="glasses", on=b, r=0.03); T.at("tea_mug", -0.085, -0.085, 150, look=1, id="tea", r=0.08); T.at("hair_tie", 0.080, 0.150, look=2, id="tie_table", r=0.05)

def place(ctx):
    s = K.Life(ctx, "f2_primary", seed=41, known=("bedroom/bed_king", "bedroom/bedding", "bedroom/bed_made", "bedroom/bedding_king", "bedroom/nightstand", "bedroom/bench_end", "bedroom/bench_bed", "bedroom/dresser", "bedroom/curtain_panel", "bedroom/mirror", "closet/shoe", "living/floor_lamp", "living/furniture_small", "living/lounge_chair", "living/rug", "green/house_plant"))
    # no blocks for the nightstands: their open shelves are inside of them, and nothing of mine lies on the floor there
    s.solid("bed", 4.415, 9.450, 2.22, 2.12, 0.75); s.solid("bench", 2.945, 9.420, 0.46, 1.44, 0.48); s.solid("dresser", 1.020, 6.730, 1.54, 0.52, 0.84); s.solid("legs of the jeans", 2.650, 9.425, 0.18, 0.42, 0.45); s.solid("sleeve", 2.600, 8.800, 0.26, 0.24, 0.30)
    s.rug(3.220, 9.450, 2.74, 3.66, 0.0078); s.way((1.75, 8.10), (2.40, 10.60))
    jess(s); mark(s); dresser(s); bench(s); bed(s); corner(s); s.done()
