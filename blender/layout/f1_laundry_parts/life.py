"""The laundry between two loads (lane D, life_baths; status cook/lanes/D/life_baths.md). World metres. Saturday is washing day: whites on the floor, darks in small.py's basket, the colours came out of the dryer onto the washer (f1_laundry.py).
Across the corner behind the machines runs a cord with what must not go into the dryer. Long handles, bin, sill and pegs: small.py; detergents, iron, socks, jar and the fold stack: f1_laundry.py."""
import math
import sys
import hl
sys.path.append(hl.ROOT + "/blender/assets/small")
from lw_kinds import Life
import lw_line as LL

def place(ctx):
    s = Life(ctx, "f1_laundry", seed=74, known=("laundry/counter", "laundry/sink_utility", "laundry/washer", "laundry/dryer", "laundry/hang_rail"))
    s.solid("counter", 12.555, 0.430, 1.79, 0.66, 0.92); s.solid("counter_e", 14.211, 0.430, 0.122, 0.66, 0.92); s.solid("sink_cabinet", 13.800, 0.430, 0.70, 0.66, 0.55); s.solid("washer", 14.640, 0.570, 0.69, 0.80, 0.985); s.solid("dryer", 15.345, 0.570, 0.69, 0.80, 0.985)
    s.swing(13.45, 2.54, 0.85, 180, 285); s.way((12.62, 1.20), (13.45, 2.50)); s.way((12.62, 1.05), (15.00, 1.75))
    # places of small.py on this floor
    for n, x, y, r, h in (("bucket", 15.450, 1.560, 0.17, 0.40), ("sock", 14.200, 1.800, 0.15, 0.04), ("sock_ball", 14.860, 1.520, 0.06, 0.07), ("sock", 15.020, 1.620, 0.15, 0.04), ("bin", 11.860, 1.120, 0.13, 0.30), ("lint", 12.055, 1.215, 0.05, 0.04), ("lint", 11.835, 1.345, 0.05, 0.04), ("broom", 15.290, 2.380, 0.18, 1.40), ("mop", 15.740, 2.020, 0.20, 1.30)): s.round(n, x, y, r, h)
    s.solid("darks", 14.840, 2.260, 0.62, 0.45, 0.40, 3); s.solid("bag", 13.980, 2.270, 0.46, 0.40, 0.03, 8); s.solid("tee", 14.180, 1.180, 0.66, 0.50, 0.07, 30); s.solid("steps", 11.730, 2.060, 0.14, 0.50, 0.75); s.solid("food_bin", 11.850, 1.745, 0.42, 0.36, 0.60)
    # ---- the whites wait for the darks to be finished, one of Theo's socks tried to get away
    s.at("laundry_basket", 12.270, 2.270, 184, look=0, seed=1, id="whites", r=0.06); s.at("lw_kid_sock", 12.420, 1.900, id="kid_sock", r=0.12)
    # ---- on the stone, z 0.92: the shirt that Jess looked for since May is a rag now; what one needs for a button that came off
    c = s.plane("counter", 11.664, 13.440, 0.104, 0.756, 0.92, "S")
    s.block(c, 11.800, 0.235, 0.300, 0.250, 0.25, name="iron"); s.block(c, 12.405, 0.328, 0.350, 0.400, 0.25, name="fold"); s.block(c, 12.490, 0.630, 1.260, 0.330, 0.04, name="nine socks"); s.disc(c, 13.240, 0.530, 0.125, 0.14, "pegs")
    for n, x, y, r in (("jug", 13.235, 0.205, 0.105), ("softener", 13.050, 0.200, 0.075), ("stain", 12.925, 0.190, 0.050), ("pods", 12.765, 0.215, 0.080)): s.disc(c, x, y, r, 0.30, n)
    s.at("lw_rag", 12.105, 0.300, 74, b=c, r=0.03, id="rag"); s.at("lw_roller", 12.880, 0.352, 12, b=c, r=0.04, id="roller"); s.at("button", 13.040, 0.418, b=c, r=0.03, look=0, id="button_1"); s.at("thread", 13.075, 0.365, b=c, r=0.03, look=1, id="thread_1"); s.at("peg", 12.690, 0.420, 20, look=2, b=c, r=0.03, id="peg_c")
    s.at("scrub_brush", 13.390, 0.330, 88, b=c, r=0.03, id="brush"); s.at("lint", 12.660, 0.330, b=c, r=0.03, id="lint_c")
    # the narrow strip behind the sink: the jar is full, so the last finds lie beside it
    e = s.plane("strip", 14.158, 14.268, 0.300, 0.740, 0.92, ""); s.at("penny", 14.216, 0.330, b=e, r=0.02, id="penny"); s.at("gum_wrapper", 14.200, 0.392, b=e, r=0.03, id="wrapper"); s.at("hair_tie", 14.214, 0.480, look=4, b=e, r=0.02, id="tie_1")
    # ---- on the dryer, z 0.985: pockets are emptied into the shallow bowl, nobody empties the bowl
    d = s.plane("dryer", 15.012, 15.678, 0.182, 0.958, 0.985, ""); s.block(d, 15.580, 0.330, 0.190, 0.130, 0.20, 7, name="dryer sheets")
    bowl = s.at("dish", 15.140, 0.402, b=d, r=0.03, id="bowl")
    if bowl: s.into(bowl, "button", 1, id="b_button"); s.into(bowl, "brick", 2, id="b_brick"); s.into(bowl, "stone", 1, id="b_stone"); s.into(bowl, "quarter", 0, id="b_quarter"); s.into(bowl, "penny", 0, id="b_penny")
    s.at("lw_coins", 15.284, 0.330, 40, look=1, b=d, r=0.03, id="coins"); s.at("ticket", 15.300, 0.440, 152, look=1, b=d, r=0.04, id="ticket"); s.at("lip_balm", 15.080, 0.292, 63, look=1, b=d, r=0.03, id="balm"); s.at("receipt_ball", 15.392, 0.392, b=d, r=0.04, id="receipt"); s.at("tennis_ball", 15.082, 0.560, b=d, r=0.03, id="ball")
    s.at("lint", 15.252, 0.560, b=d, r=0.04, id="lint_d"); s.at("hair_tie", 15.200, 0.640, look=1, b=d, r=0.04, id="tie_2"); s.at("bracelet", 15.340, 0.520, look=2, b=d, r=0.04, id="bracelet")
    s.stack(["folded_tee", "folded_tee", "folded_tee"], 15.505, 0.722, 184, looks=[1, 2, 0], b=d, ids=["tee_1", "tee_2", "tee_3"]); s.at("lw_sock", 15.170, 0.800, 24, look=0, b=d, r=0.04, id="sock_d")
    # ---- in the sink: garden gloves with half of the raised bed on them, a seed that came along
    s.raw("small/gloves", (13.985, 0.430, 0.6045), 34, {"kind": "garden"}, id="gloves", seed=5); s.raw("small/family_things", (13.655, 0.512, 0.6050), 40, {"kind": "maple"}, id="seed")
    # ---- the cord from wall to wall, 1.98 high; each piece hangs from two pegs that do not match
    ax, ay, bx, by = 14.980, s.face["N"], s.face["E"], 1.450; L = math.hypot(bx - ax, by - ay); t = math.degrees(math.atan2(by - ay, bx - ax)); S = 0.045; Z = 1.980; co, si = math.cos(math.radians(t)), math.sin(math.radians(t))
    on = lambda u, z=0.0: ((ax + bx) / 2 + u * co, (ay + by) / 2 + u * si, Z + LL.sag(u, L, S) + z)
    s.raw("small/lw_line", ((ax + bx) / 2, (ay + by) / 2, Z), t, {"kind": "line", "L": round(L, 4), "s": S, "yaw0": round(-t, 2), "yaw1": round(90 + t, 2)}, id="line")
    for k, u, pegs in (("jersey", -0.385, (0, 1)), ("swim", 0.020, (2, 0)), ("camp", 0.400, (0, 0))):
        s.raw("small/lw_line", on(u), t, {"kind": k, "pegs": pegs}, id=k, seed=3)
    # ---- on the rod in front of the window: three hangers from which something was taken (rod radius 13 mm, the hook is made for 15.5, so 2.5 mm lower)
    for i, (x, turn, p) in enumerate(((13.895, 98, {"kind": "wire"}), (13.946, 94, {"kind": "plastic", "look": "sky"}), (14.330, 93, {"kind": "wire"}))): s.raw("closet/hall_coat", (x, 0.315, 2.1375), turn, p, id=f"hanger_{i + 1}", seed=i)
    # ---- floor in front of the machines
    s.at("lint", 15.180, 1.075, id="lint_1", r=0.08, way=False); s.at("thread", 13.300, 1.000, look=2, id="thread_2", r=0.10, way=False); s.at("peg", 15.640, 1.840, 33, look=1, id="peg_1", r=0.10); s.at("button", 14.560, 1.180, look=2, id="button_2", r=0.10, way=False); s.at("dime", 15.780, 1.100, id="dime", r=0.06); s.at("lint", 12.000, 0.860, id="lint_2", r=0.06)
    s.done()
