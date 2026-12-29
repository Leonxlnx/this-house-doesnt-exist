"""The children's bath, an hour after the sprinkler (lane D, life_baths; status cook/lanes/D/life_baths.md). World metres. South basin (y 7.824) is Theo's, with the stool; north basin (y 8.976) is Nora's. Between them everything that belongs to both.
Tub: the water is gone, the fleet stayed. Floor, sill, hooks and hamper: small.py; the dried paste, stickers and the soap dish: traces.py, bath_fixtures.py; drawers: inside.py."""
import sys
import hl
sys.path.append(hl.ROOT + "/blender/assets/small")
from lw_kinds import Life
F = 3.40

def place(ctx):
    s = Life(ctx, "f2_hallbath", seed=63, known=("bath/tub_alcove", "bath/tub_surround", "bath/toilet", "bath/vanity_double", "bath/shower_curtain", "bath/shower_set"))
    s.solid("tub_front", 6.383, 10.938, 0.094, 1.524, 0.455); s.solid("tub_back", 5.695, 10.938, 0.070, 1.524, 0.455); s.solid("tub_n", 6.045, 11.560, 0.77, 0.280, 0.455); s.solid("tub_s", 6.045, 10.262, 0.77, 0.172, 0.455); s.solid("pipe_wall", 6.095, 10.116, 0.870, 0.120, 2.5); s.solid("curtain", 6.480, 11.300, 0.10, 0.80, 1.9, z=0.06); s.solid("toilet", 7.957, 10.350, 0.78, 0.46, 0.77); s.solid("vanity", 8.050, 8.400, 0.60, 1.86, 0.780, z=0.11); s.solid("kick", 8.105, 8.400, 0.47, 1.86, 0.103)
    s.swing(6.60, 6.46, 0.82, 0, 95); s.way((6.72, 7.20), (7.30, 9.70))
    # places of small.py on this floor
    for n, x, y, r, h in (("stool", 7.560, 8.020, 0.20, 0.21), ("tie", 7.450, 8.750, 0.04, 0.02), ("tie", 7.560, 9.060, 0.04, 0.02), ("clip", 7.480, 9.420, 0.06, 0.05), ("comb", 7.420, 7.640, 0.10, 0.02), ("hamper", 5.930, 8.660, 0.26, 0.52), ("sock", 6.340, 8.980, 0.15, 0.04), ("sock", 6.220, 8.250, 0.15, 0.04), ("bucket", 6.760, 11.440, 0.17, 0.40), ("submarine", 7.080, 11.300, 0.08, 0.10), ("cup", 7.080, 11.530, 0.06, 0.13),
                       ("rolls", 8.230, 10.790, 0.13, 0.21), ("tube", 7.700, 10.720, 0.07, 0.05), ("bin", 8.170, 9.660, 0.13, 0.28), ("tissue", 7.980, 9.830, 0.06, 0.04), ("glove", 5.900, 7.080, 0.18, 0.08), ("rag", 5.890, 7.500, 0.15, 0.15)): s.round(n, x, y, r, h)
    s.solid("tee", 6.030, 9.350, 0.66, 0.50, 0.07, 20); s.solid("comic", 8.060, 11.130, 0.24, 0.30, 0.02, 96)
    # ---- counter: 4.292 high, x 7.778..8.320, y 7.473..9.328; soap dish at 8.19/8.665, the dab of dried paste at 7.92/8.10
    c = s.plane("counter", 7.784, 8.316, 7.480, 9.320, 4.292, "E")
    for y in (8.976, 7.824): s.block(c, 8.005, y, 0.385, 0.500, 0.14, name="basin"); s.block(c, 8.200, y, 0.200, 0.370, 0.20, name="faucet")
    s.block(c, 8.190, 8.665, 0.110, 0.140, 0.05, -17, name="soap dish"); s.block(c, 7.920, 8.100, 0.070, 0.070, 0.02, name="dab")
    # both brushes in one tumbler, the chewed one is Theo's; the fox, squeezed in the middle, because nobody ever told him otherwise
    s.at("lw_tumbler", 8.236, 8.478, 100, b=c, r=0.02, id="cup"); s.at("lw_fox", 8.050, 8.414, 152, b=c, r=0.04, id="fox"); s.at("floss", 8.262, 8.560, -70, look=0, b=c, r=0.02, id="floss")
    # Nora's hair takes eleven minutes: spray, brush, gel for the end of camp, ties wherever the hand was
    s.at("lw_detangler", 8.254, 8.366, -108, b=c, r=0.02, id="detangler"); s.at("hairbrush", 7.990, 8.596, 66, look=1, seed=2, b=c, r=0.05, id="hairbrush"); s.at("lw_gel", 8.122, 8.300, 28, b=c, r=0.04, id="gel"); s.at("claw_clip", 7.880, 8.330, look=2, b=c, r=0.05, id="clip")
    s.at("hair_tie", 7.866, 8.470, look=3, b=c, r=0.04, id="tie_1"); s.at("hair_tie", 7.930, 8.246, look=2, b=c, r=0.04, id="tie_2"); s.at("hair_tie", 8.128, 8.588, look=1, b=c, r=0.04, id="tie_3"); s.at("hair_tie", 8.284, 8.746, look=4, b=c, r=0.03, id="tie_4"); s.at("bracelet", 7.846, 8.570, look=0, b=c, r=0.04, id="bracelet"); s.at("elastics", 8.070, 8.176, b=c, r=0.04, id="elastics")
    # the strips are out since the scooter: box open, one strip still in its paper, the paper of another; the thermometer from Tuesday
    s.at("lw_plasters_flat", 8.262, 8.196, -78, b=c, r=0.03, id="patchy"); s.at("plaster", 8.180, 8.120, 24, look=0, b=c, r=0.03, id="strip_1"); s.at("plaster", 8.140, 8.248, 110, look=2, b=c, r=0.04, id="strip_2"); s.at("scrap", 8.212, 8.260, look=1, b=c, r=0.03, id="paper"); s.at("thermometer", 8.268, 8.082, 14, b=c, r=0.03, id="thermometer")
    s.at("dino", 7.846, 8.196, 64, look=1, b=c, r=0.03, id="dino"); s.at("lip_balm", 7.812, 8.396, 15, look=0, b=c, r=0.04, id="balm")
    # the ends of the counter: medicine for children behind Theo's basin where he cannot reach it, Nora's cream and her second brush in front of the wall
    s.at("lw_syrup", 8.266, 7.532, -86, b=c, r=0.02, id="syrup"); s.at("hand_cream", 8.080, 7.530, 92, look=1, b=c, r=0.02, id="cream"); s.at("toy_car", 7.880, 7.534, 80, look=0, b=c, r=0.03, id="car")
    # hair ties of Nora on the spout of her faucet (8.242, 8.976, spout to the west, top of the bar 95.5 mm high at 45 mm and 94.0 at 58 mm, FAMILY part 12): they stay dry there, she says
    s.raw("small/lw_sink", (8.1970, 8.976, 4.3878), -90, {"kind": "tie", "cell": "&coral_plastic", "L": 0.0440, "drift": 0.004}, id="tie_faucet_1"); s.raw("small/lw_sink", (8.1838, 8.976, 4.3862), -90, {"kind": "tie", "cell": "black", "r": 0.0017, "L": 0.0400, "drift": -0.003}, id="tie_faucet_2")
    # the cloth with which Theo wipes his mouth, over the end of the counter beside his basin; no door on that side
    s.raw("small/lw_towel", (8.166, 7.4725, 4.292), 0, {"kind": "end", "cell": "@k_terry", "top": 0.078, "hang": 0.118, "w": 0.150, "askew": 0.012, "t": 0.0070, "name": "washcloth"}, id="face_cloth", seed=2)
    s.at("lotion", 8.262, 9.272, -96, look=0, b=c, r=0.02, id="lotion"); s.at("comb", 8.080, 9.276, 88, look=2, b=c, r=0.02, id="comb"); s.at("hair_tie", 7.930, 9.272, look=0, b=c, r=0.02, id="tie_5"); s.at("sticky_ball", 7.840, 9.276, look=0, b=c, r=0.02, id="blob")
    # ---- tank: the new roll that nobody hangs up, tissues, a car that waits for its driver
    t = s.plane("tank", 8.118, 8.318, 10.132, 10.568, 4.1718, "E"); s.at("loo_roll", 8.232, 10.196, 40, b=t, r=0.01, id="roll"); s.at("tissue_flat", 8.220, 10.448, 90, look=0, b=t, r=0.02, id="tissues"); s.at("toy_car", 8.178, 10.294, 84, look=3, b=t, r=0.02, id="car_2")
    # ---- in the tub: floor 0.064 above the room, x 5.80..6.27, y 10.39..11.45. Washcloth under the spout that drips; the pirate went overboard
    b = s.plane("tub_floor", 5.860, 6.230, 10.380, 11.330, F + 0.0645); s.at("lw_cloth_wet", 6.040, 10.520, 35, look=0, b=b, r=0.02, id="washcloth"); s.at("lw_tug", 6.090, 11.060, 28, b=b, r=0.03, id="tug"); s.at("lw_fisher", 5.955, 10.905, 205, b=b, r=0.03, id="fisher"); s.at("lw_rowboat", 6.120, 10.752, 118, b=b, r=0.03, id="rowboat"); s.at("lw_pirate_down", 5.966, 10.735, 62, b=b, r=0.03, id="pirate"); s.at("kid_cup", 5.968, 11.170, b=b, r=0.04, id="cup_tub"); s.at("lw_letter", 6.128, 10.925, 40, look=0, b=b, r=0.03, id="letter_t"); s.at("dino_down", 5.950, 11.045, 150, look=2, b=b, r=0.04, id="sauro")
    # ---- rim at the tiles, 57 mm deep: one bottle that everybody uses, one on its head; the letters that still stick
    w = s.plane("rim_back", 5.674, 5.730, 10.300, 11.600, F + 0.4552, "W"); s.at("lw_shampoo_up", 5.702, 11.180, 88, look=0, b=w, r=0.01, id="shampoo"); s.at("lw_shampoo", 5.702, 11.072, 97, look=2, b=w, r=0.01, id="wash"); s.at("lw_letter", 5.704, 10.760, 93, look=2, b=w, r=0.02, id="letter_e")
    for ch, n, y, z, roll in (("N", 1, 10.722, 0.812, -7), ("O", 4, 10.796, 0.828, 5), ("R", 0, 10.873, 0.806, 11), ("H", 5, 11.040, 0.640, -16)): s.raw("small/lw_sink", (5.6718, y, F + z), (0, roll, 90), {"kind": "letter", "ch": ch, "n": n, "tilt": roll}, id="letter_" + ch.lower())
    # ---- Theo's towel over the edge of the tub, Nora dropped hers two steps further, on the way to the door; on her hook hang the goggles
    s.raw("small/lw_towel", (6.375, 10.545, F + 0.4552), (0, 0, 88.5), {"kind": "over", "gap": 0.092, "front": 0.33, "back": 0.27, "w": 0.44, "askew": 0.035, "cell": "@fam_terry_blue"}, id="towel_rim", seed=6)
    s.at("lw_heap_small", 6.600, 9.660, 8, look=2, id="towel", r=0.04, way=False); s.raw("small/lw_sink", (5.660 + 0.0525, 9.860, F + 1.420 + 0.0275), (0, 0, 91), {"kind": "goggles"}, id="goggles")
    # ---- floor: the mat that slides, wet things on the way out, reading for the tub
    s.at("lw_mat", 6.930, 10.560, 96, look=1, id="mat", r=0.05, way=False); s.at("flip_flop", 7.250, 9.780, 30, id="flop", r=0.08, way=False); s.at("basket", 7.560, 11.420, 25, id="basket", r=0.05); s.at("story_book", 7.420, 11.060, 70, id="story", r=0.08)
    s.at("brick", 7.300, 8.260, look=1, id="brick", r=0.10, way=False); s.at("bouncy", 5.780, 8.150, look=2, id="bouncy", r=0.05); s.at("lw_kid_sock", 6.420, 7.720, id="sock", r=0.10, way=False); s.at("gum_wrapper", 7.980, 9.990, id="wrapper", r=0.06); s.at("bottle_cap", 5.760, 7.900, look=1, id="cap", r=0.06)
    s.done()
