"""The linen press of the upstairs hall (lane D, part closets, cook/lanes/D/closets.md): Carol's low painted cupboard on the north wall below the clock. World metres, floor z 3.40.
There is no closet in this wall (spec/house.json), so it is furniture: 86 x 38 x 118 cm, x 14.17-15.03, back 28 mm off the wall (shoe moulding), front at y 5.93; 1.07 m stay free to the south wall. The doors swing over an empty floor and end 0.45 m before the basket.
Everything inside is placed in the frame of the press (x to the east, y to the wall, z over the floor): what lies on a shelf stays between x -0.412 and 0.412, y -0.156 and 0.180; heights are summed up from size(), nothing is guessed."""
import hl
C = "closet/"; S = "small/"; K = C + "hall_more"; PX, PY, PZ = 14.600, 6.122, 3.400; AIR = 0.0005; GAP = 0.0006

def place(ctx):
    P = lambda asset, x, y, z, rot, id, seed=None, open=None, **p: ctx.place(asset, at=(PX + x, PY + y, PZ + z + AIR), rot=rot, id="cl_" + id, params=p or None, seed=seed, open=open)
    ctx.place(C + "hall_press", at=(PX, PY, PZ), rot=0, id="cl_linen_press", params={"kind": "linen"}, open={"left door": 0.13}, seed=1)          # the left door never stays shut by itself: 15 degrees
    M = hl.load_asset(C + "hall_press"); z0, z1, z2 = (s[0] for s in M.shelves("linen"))
    ill_and_paper(P, z0); towels(P, z1); sheets(P, z2); drawer(P, M.DRAWER); on_top(P, M.CASE["linen"][2])

def pile(P, x, y, z, items):
    """Pile from below: (id, kind, n, turn, dx, dy, params)."""
    size = hl.load_asset(C + "hall_linen").size
    for id, kind, n, r, dx, dy, p in items: P(C + "hall_linen", x + dx, y + dy, z, r, id, n + 1, kind=kind, n=n, **p); z += size(kind, n)[2] + GAP
    return z

def ill_and_paper(P, z):
    """Below: "cold season" on the left, the pack from Billow on the right, torn open on top, two rolls already gone, one half used that came back from the bath, and the empty core somebody put back into the gap instead of the bin. Throat drops on the box."""
    P(C + "hall_care", -0.232, 0.124, z, 2, "heating_pad_box", 1, kind="heatbox"); P(C + "hall_care", -0.191, -0.038, z, 93.5, "hot_water_bottle", 2, kind="hotwater"); P(S + "inside_medicine", -0.158, 0.121, z + 0.2175, 14, "throat_drops", 3, kind="drops")
    R = hl.load_asset(C + "hall_paper"); x, y = 0.226, 0.049; P(C + "hall_paper", x, y, z, 2.5, "paper_pack", 3, kind="pack")
    for i, (s, n, dx, dy) in enumerate(((0, 0, 0.001, 0.0), (3, 0, 0.0, -0.001), (4, 0, 0.001, 0.0), (2, 1, -0.004, 0.006))): a, b = R.SPOTS[s]; P(C + "hall_paper", x + a + dx - 0.044 * b, y + b + dy + 0.044 * a, z + R.PACK_Z, (31, 164, 262, 97)[i], f"toilet_paper_{i}", i + 1, kind="roll", n=n, packed=n == 0)
    a, b = R.SPOTS[5]; P(S + "rest_bits", x + a - 0.044 * b - 0.004, y + b + 0.044 * a, z + R.PACK_Z, 52, "empty_core", 2, kind="tube")

def towels(P, z):
    """Middle: white ones for guests, still in a proper pile; the children's, purple is Nora's, green Theo's, who has folded his himself; grey is what the parents use. The heating pad went back onto the wrong pile. Washcloths of every colour lie where they fit."""
    pile(P, -0.272, 0.008, z, [("towel_guest_0", "towel", 0, 0.8, 0, 0, {"tone": "white"}), ("towel_guest_1", "towel", 3, -1.0, 0.002, 0.003, {"tone": "white"}), ("towel_guest_2", "towel", 1, 1.6, -0.002, 0.001, {"tone": "white"}), ("mat_guest", "mat", 2, -1.4, 0.003, 0.008, {"tone": "white"})])
    t = pile(P, 0.000, 0.009, z, [("towel_nora_0", "towel", 2, -1.8, 0, 0, {"tone": "purple"}), ("towel_theo_0", "towel", 4, 2.6, 0.003, -0.002, {"tone": "green"}), ("towel_theo_1", "towel", 0, -4.2, -0.004, 0.002, {"tone": "green"})])
    pile(P, 0.022, -0.028, t, [("washcloth_0", "cloth", 0, 3.0, 0, 0, {"tone": "purple"}), ("washcloth_1", "cloth", 3, -7.5, 0.006, 0.004, {"tone": "green"}), ("washcloth_2", "cloth", 1, 12.0, -0.003, 0.007, {"tone": "white"}), ("washcloth_3", "cloth", 4, -2.0, 0.004, -0.003, {"tone": "grey"})])
    t = pile(P, 0.273, 0.007, z, [("towel_us_0", "towel", 1, 1.2, 0, 0, {"tone": "grey"}), ("towel_us_1", "towel", 3, -2.4, 0.001, 0.002, {"tone": "sand"})]); P(C + "hall_care", 0.274, 0.006, t, 87, "heating_pad", 4, kind="heatpad")

def sheets(P, z):
    """Above: queen sheets with the fitted one nobody can fold on top of them; flannel until October and Theo's stars; two small towels from a set of four. Pillowcases whose sets are on the beds, lavender and two soaps in their paper, that is how Carol does it."""
    pile(P, -0.258, 0.010, z, [("sheets_queen", "sheets", 2, -1.2, 0, 0, {}), ("sheet_fitted", "fitted", 0, 5.0, 0.004, 0.004, {})]); t = pile(P, 0.053, 0.011, z, [("sheets_flannel", "flannel", 1, 1.4, 0, 0, {}), ("sheets_stars", "sheets", 4, -2.2, -0.002, 0.003, {}), ("pillowcase_0", "case", 3, 4.5, -0.030, 0.0, {}), ("pillowcase_1", "case", 1, -6.0, -0.018, 0.005, {})]); P(K, 0.036, -0.062, t, -38, "lavender", 2, kind="sachet")
    for i, (r, dx, dy) in enumerate(((88.5, 0, 0), (93, -0.002, 0.006))): P("small/inside_linen", 0.306 + dx, 0.012 + dy, z + i * 0.0452, r, f"hand_towel_{i}", 5 + i, kind="hand_towel", n=2 + i)
    t = z + 2 * 0.0452; P(K, 0.282, -0.060, t, 17, "soap_0", 1, kind="soap"); P(K, 0.330, 0.048, t, -68, "soap_1", 2, kind="soap")

def drawer(P, D):
    """The quilt of Carol's mother, with her note on it, and what one looks for when the power is out. In the corner behind the flashlight lies the brass knob the left door has been waiting for since the move."""
    _w, _d, _h, z, y = D; P(C + "hall_linen", -0.106, y, z, 0.6, "quilt", 6, kind="quilt"); P(C + "hall_bits", 0.262, y - 0.004, z, 87, "candles", 2, kind="candles"); P("small/flashlight", 0.352, y + 0.002, z, 94, "flashlight", 3, kind="metal", colour="red")
    P(S + "fire_things", 0.258, y - 0.066, z + 0.0275, 22, "matches", 2, kind="matches", open=0.0); P(S + "fire_things", 0.272, y + 0.044, z + 0.0275, 0, "tealight_0", 1, kind="tealight"); P(S + "fire_things", 0.247, y + 0.090, z + 0.0275, 130, "tealight_1", 3, kind="tealight", level=0.4); P(K, 0.350, y + 0.121, z, 25, "lost_knob", 1, kind="knob")

def on_top(P, z):
    """Not put back: the first aid box (Theo's knee, this morning), the screwdriver from the new knob, and washing that has been folded but not carried on; one sock without its partner, a hair tie. Beside the clock, not below it."""
    P(C + "hall_care", 0.258, 0.010, z, -7, "first_aid_box", 5, kind="aid"); P("small/hand_tools", 0.104, -0.066, z, 205, "screwdriver", 4, kind="screwdriver", n=1); P(K, 0.040, 0.046, z, 9, "lost_sock", 2, kind="sock", tone="green"); P(S + "toiletries", -0.078, -0.062, z, 40, "hair_tie", 6, kind="hair_tie", color=2); size = hl.load_asset(C + "folded").size
    for i, (kind, n, mat, r, dx, dy) in enumerate((("jeans", 1, None, 9, 0, 0), ("tee", 3, "bed_jersey_navy", 3, 0.006, -0.004), ("tee", 0, None, 14, -0.003, 0.004))): P(C + "folded", -0.258 + dx, 0.004 + dy, z, r, f"wash_{i}", 3 + i, kind=kind, n=n, **({"mat": mat} if mat else {})); z += size(kind, n)[2] + 0.0008
