"""The powder room as it was left this morning (lane D, life_baths; status cook/lanes/D/life_baths.md). World metres. Everybody washes the garden off here, guests too: pump soap that is nearly empty, what they took off or put down while washing, the rolls that somebody brought but did not hang up.
Floor bin, stool, magazine, window sill (diffuser, matches, car) and the notes are in small.py, soap dish in bath_fixtures.py, what stands behind the doors in inside.py."""
import sys
import hl
sys.path.append(hl.ROOT + "/blender/assets/small")
from lw_kinds import Life

def place(ctx):
    s = Life(ctx, "f1_powder", seed=31, known=("bath/toilet", "bath/vanity_powder"))
    s.solid("toilet", 9.843, 0.860, 0.780, 0.470, 0.77); s.solid("vanity", 11.255, 1.120, 0.572, 0.960, 0.892); s.solid("register", 10.50, 0.36, 0.352, 0.140, 0.005); s.swing(10.10, 2.54, 0.80, 0, -100); s.way((10.32, 0.80), (10.90, 2.40))
    # places of small.py: bin, tube, tissue, stool, rolls, magazine, hair tie
    for n, x, y, r in (("bin", 9.615, 1.250, 0.13), ("tube", 9.800, 1.352, 0.06), ("tissue", 9.700, 1.455, 0.06), ("rolls", 9.560, 0.205, 0.06), ("roll", 9.692, 0.232, 0.06), ("tie", 10.935, 1.700, 0.04)): s.round(n, x, y, r, 0.30)
    s.round("brush", 9.548, 0.350, 0.055, 0.40)
    s.solid("stool", 9.605, 1.850, 0.23, 0.37, 0.205); s.solid("magazine", 9.985, 0.372, 0.30, 0.24, 0.02, 22)
    # ---- counter, 0.892 high, the low splash is its east side. The basin (0.36 x 0.46), the faucet with its handles and the soap dish are there; in front of the basin it stays empty
    c = s.plane("counter", 10.984, 11.516, 0.655, 1.586, 0.892, "E"); s.block(c, 11.215, 1.120, 0.370, 0.470, 0.12, name="basin"); s.block(c, 11.400, 1.120, 0.190, 0.360, 0.20, name="faucet"); s.block(c, 11.430, 1.462, 0.120, 0.250, 0.22, name="soap set")
    # south corner, where the light of the window arrives: a candle and two clovers in the little vase
    s.at("candle", 11.420, 0.800, look=0, b=c, r=0.02, id="candle"); s.at("bud_vase", 11.455, 0.706, 40, b=c, r=0.02, id="vase"); s.at("hand_cream", 11.300, 0.738, -128, look=0, b=c, r=0.04, id="cream"); s.at("hair_tie", 11.214, 0.762, look=0, b=c, r=0.03, id="tie_1")
    # Jess took off what is in the way when the hands are full of earth
    s.at("ring_dish", 11.112, 0.722, 20, b=c, r=0.03, id="dish"); s.at("bracelet", 11.040, 0.812, 60, b=c, r=0.03, id="bracelet")
    # in front of them the splinter that the raised bed left in Theo: tweezers, the box, one strip that would not stick, its paper
    s.at("lw_plasters_flat", 11.172, 0.838, -9, b=c, r=0.03, id="plasters"); s.at("tweezers", 11.252, 1.392, 17, look=0, b=c, r=0.03, id="tweezers"); s.at("plaster", 11.062, 1.396, 8, look=1, b=c, r=0.03, id="strip"); s.at("scrap", 11.160, 1.388, -21, look=0, b=c, r=0.03, id="paper")
    # north corner behind the soap: a clip, the candle for guests, a stone that came in with somebody's pocket. The pencil of Mark rolled behind the faucet (FAMILY part 12)
    s.at("claw_clip", 11.306, 1.563, 4, look=1, b=c, r=0.02, id="clip"); s.at("stone", 11.392, 1.560, 30, look=1, b=c, r=0.03, id="stone")
    s.raw("small/pen", (11.4975, 1.130, 0.8925), (0, 0, 91.5), {"kind": "pencil"}, id="pencil", seed=2)
    # ---- on the tank (lid 0.7718 high, wall behind it): the spare roll, the box of tissues, the spray that wins every argument
    t = s.plane("tank", 9.482, 9.684, 0.642, 1.078, 0.7718, "W"); s.at("loo_roll", 9.590, 0.712, 25, b=t, r=0.01, id="roll"); s.at("tissue_flat", 9.572, 0.886, 93, look=1, b=t, r=0.015, id="tissues"); s.at("room_spray", 9.572, 1.032, 118, look=0, b=t, r=0.015, id="spray"); s.at("gum_wrapper", 9.655, 1.006, look=None, b=t, r=0.03, id="wrapper")
    # ---- window sill beside the things of small.py (diffuser, matches, car) and the little vase of decor.py: a snail shell of Theo, a feather
    w = s.plane("sill", 10.215, 10.785, 0.040, 0.142, 1.345, "S")          # the board is only as deep as this between the jambs, its ends are not
    for x, r in ((10.290, 0.050), (10.420, 0.050), (10.545, 0.042), (10.660, 0.050)): s.disc(w, x, 0.090, r)
    s.at("snail_shell", 10.486, 0.062, 100, b=w, r=0.015, id="shell"); s.at("feather", 10.750, 0.103, 82, b=w, r=0.02, id="feather")
    # ---- floor: south of the vanity the basket for guests (a roll, a small towel that nobody uses because it is folded so nicely), a ball that belongs to somebody with four legs
    b = s.at("basket", 11.270, 0.360, 12, id="basket", r=0.08); s.into(b, "washcloth", 1, id="guest_towel"); s.into(b, "loo_roll", id="roll_in"); s.at("tennis_ball", 10.980, 0.215, look=0, id="ball", r=0.10)
    # reading for the seat: the crossword of Friday, folded twice, with the pen in arm's reach; Theo has helped with a crayon
    s.at("newspaper_quarter", 9.690, 0.462, 96, id="crossword", r=0.05); s.at("pen", 9.880, 0.560, 24, look=2, id="pen", r=0.06); s.at("crayon", 9.590, 0.352, 48, id="crayon", r=0.05)
    # Mark began with the handle in May ("Working on it"): his short screwdriver is still down here
    s.at("stubby", 10.110, 0.575, 31, id="stubby", r=0.06)
    s.at("paper_ball", 9.875, 1.215, look=0, id="ball_paper", r=0.10); s.at("lw_kid_sock", 9.780, 2.200, 40, id="sock", r=0.20); s.at("thread", 10.020, 1.520, look=1, id="thread", r=0.10); s.at("button", 9.540, 1.610, look=0, id="button", r=0.05); s.at("brick", 9.870, 1.700, look=6, id="brick", r=0.06)
    # Biscuit sleeps here in August because the tiles are cool, and he moves in with his things
    s.at("dog_rope", 9.690, 2.395, 17, id="rope", r=0.08)
    # beside the door: shoes of the garden, thrown off without hands, the stick that had to stay outside, what came in with them
    s.at("one_shoe", 11.330, 1.830, 158, look=0, id="shoe", r=0.12); s.at("one_shoe", 11.250, 2.060, 74, look=1, id="shoe_2", r=0.10); s.at("stick", 11.430, 2.300, 81, id="stick", r=0.08); s.at("maple_seed", 11.180, 2.330, id="seed_1", r=0.12); s.at("maple_seed", 11.300, 2.210, id="seed_2", r=0.12); s.at("maple_seed", 11.060, 1.690, id="seed_3", r=0.08)
    s.at("penny", 11.440, 1.980, id="penny_floor", r=0.10); s.at("tissue_used", 10.040, 1.215, id="tissue", r=0.10, look=None); s.at("lint", 11.480, 0.150, id="lint", r=0.06); s.at("bottle_cap", 11.030, 2.430, 30, look=0, id="cap", r=0.06); s.at("twist_tie", 11.010, 0.560, id="twist", r=0.06); s.at("nickel", 10.970, 1.450, id="nickel", r=0.05)
    s.done()
