"""The bath of Jess and Mark on Saturday afternoon (lane D, life_baths; status cook/lanes/D/life_baths.md). World metres. She took a bath last night and showered this morning, he shaved in a hurry before the bridge was opened.
South basin (y 4.574) and the middle: Jess, make-up bag spilled a little. North basin (y 5.726): Mark. Both faucets keep their free space in front. Floor beside the tub, hooks and the middle things of the sill: small.py. Drawers: inside.py."""
import sys
import hl
sys.path.append(hl.ROOT + "/blender/assets/small")
from lw_kinds import Life
F = 3.40

def place(ctx):
    s = Life(ctx, "f2_primary_bath", seed=52, known=("bath/tub_freestanding", "bath/tub_filler", "bath/toilet", "bath/shower_walkin", "bath/vanity_double"))
    s.solid("tub", 0.775, 4.800, 0.80, 1.72, 0.60); s.solid("filler", 0.290, 4.800, 0.10, 0.20, 1.1); s.solid("toilet", 1.560, 5.950, 0.470, 0.780, 0.77); s.solid("shower_side", 1.555, 3.830, 0.150, 1.12, 2.1); s.solid("shower_front", 2.370, 4.326, 1.76, 0.130, 2.1); s.solid("shower_pipes", 3.180, 3.830, 0.140, 1.12, 2.1); s.solid("shower_back", 2.370, 3.315, 1.76, 0.112, 1.0); s.solid("vanity", 4.250, 5.150, 0.60, 1.88, 0.780, z=0.11); s.solid("kick", 4.305, 5.150, 0.47, 1.88, 0.103)
    s.swing(2.00, 6.34, 0.86, 0, -95); s.way((1.90, 4.95), (3.60, 5.70))
    # places of small.py on this floor: stool, cream, candle, matches, glasses, slippers, hamper, shirt, bin, rolls, towels, brush
    for n, x, y, r, h in (("stool", 1.420, 4.520, 0.20, 0.21), ("cream", 1.620, 4.840, 0.08, 0.05), ("candle", 1.360, 4.080, 0.10, 0.10), ("glasses", 1.400, 4.800, 0.08, 0.05), ("slippers", 1.480, 5.170, 0.16, 0.10), ("hamper", 0.400, 3.560, 0.26, 0.52), ("bin", 1.140, 6.180, 0.14, 0.28), ("rolls", 0.590, 6.230, 0.15, 0.31), ("towels", 3.520, 6.210, 0.17, 0.10), ("brush", 3.780, 6.180, 0.13, 0.05)): s.round(n, x, y, r, h)
    s.solid("tee", 0.980, 3.560, 0.62, 0.50, 0.07)
    # ---- the long counter: 4.292 high, x 3.978..4.520, y 4.223..6.078
    c = s.plane("counter", 3.984, 4.516, 4.230, 6.070, 4.292, "E")
    for y in (5.726, 4.574): s.block(c, 4.205, y, 0.385, 0.500, 0.14, name="basin"); s.block(c, 4.400, y, 0.200, 0.370, 0.20, name="faucet")
    # the mug that Ellie threw, with both brushes, Mark's paste rolled up to the last third, the cap somewhere, foam and razor
    s.at("lw_mug", 4.425, 5.222, 145, b=c, r=0.03, id="mug"); s.at("lw_paste", 4.262, 5.298, 205, b=c, r=0.04, id="paste"); s.at("shaving_foam", 4.468, 5.414, -70, b=c, r=0.02, id="foam"); s.at("razor", 4.330, 5.424, 63, look=0, b=c, r=0.04, id="razor"); s.at("floss", 4.462, 5.318, -84, look=1, b=c, r=0.03, id="floss"); s.at("deodorant", 4.388, 5.352, -112, b=c, r=0.03, id="deo_1")
    # Jess: the lens case first, drops beside it, then everything out of the pouch on the way to the lipstick
    s.at("lens_case", 4.246, 4.884, -78, b=c, r=0.03, id="lenses"); s.at("dropper", 4.306, 4.862, b=c, r=0.03, id="drops"); s.at("glasses_folded", 4.452, 4.842, 102, look=1, b=c, r=0.03, id="glasses")
    s.at("lw_pouch", 4.402, 5.052, -62, b=c, r=0.03, id="pouch"); s.at("mascara", 4.236, 5.012, 22, look=0, b=c, r=0.04, id="mascara"); s.at("lipstick", 4.168, 5.066, -40, look=1, b=c, r=0.04, id="lipstick_1"); s.at("lw_brush", 4.118, 4.966, 71, look=0, b=c, r=0.05, id="brush_1"); s.at("lw_brush", 4.196, 5.150, 118, look=2, b=c, r=0.05, id="brush_2"); s.at("powder_brush", 4.076, 5.118, 35, b=c, r=0.05, id="powder"); s.at("blush", 4.050, 4.890, -100, look=1, b=c, r=0.03, id="blush"); s.at("lw_concealer", 4.290, 5.158, 8, look=0, b=c, r=0.05, id="concealer")
    s.at("nail_polish", 4.482, 4.936, 10, look=1, b=c, r=0.03, id="polish"); s.at("perfume", 4.476, 5.142, -84, look=1, b=c, r=0.03, id="perfume"); s.at("hairbrush", 4.066, 5.262, 84, look=0, seed=0, b=c, r=0.05, id="hairbrush"); s.at("hair_tie", 4.150, 5.336, look=0, b=c, r=0.04, id="tie_1"); s.at("hair_tie", 4.030, 5.392, look=3, b=c, r=0.04, id="tie_2"); s.at("hair_pins", 4.136, 5.426, b=c, r=0.04, id="pins"); s.at("tweezers", 4.038, 5.014, 64, look=0, b=c, r=0.04, id="tweezers")
    # the two ends, ten centimetres each: her pads and swabs, his watch and the comb that he uses once a year
    s.at("lw_swabs", 4.470, 4.290, -88, b=c, r=0.02, id="swabs"); s.at("lw_pads", 4.320, 4.272, 86, b=c, r=0.02, id="pads"); s.at("cream", 4.176, 4.282, -70, look=0, b=c, r=0.02, id="cream"); s.at("hair_tie", 4.050, 4.278, look=2, b=c, r=0.02, id="tie_3")
    s.at("lw_watch_shut", 4.468, 6.022, -50, b=c, r=0.02, id="watch"); s.at("comb", 4.300, 6.030, 84, look=0, b=c, r=0.02, id="comb"); s.at("pill_bottle", 4.140, 6.030, -96, b=c, r=0.02, id="vitamins"); s.at("lip_balm", 4.044, 6.018, 70, look=1, b=c, r=0.03, id="balm")
    # allergy tablets (May), a tissue with the print of the lipstick, the second deodorant, a cent out of his trousers
    s.at("blister", 4.046, 5.328, 4, look=0, b=c, r=0.05, id="tablets"); s.at("tissue_used", 4.178, 4.874, b=c, r=0.05, id="tissue_lips"); s.at("deodorant", 4.478, 5.028, -80, b=c, r=0.05, id="deo_2"); s.at("nail_polish", 4.330, 4.944, look=2, b=c, r=0.05, id="polish_2"); s.at("quarter", 4.270, 5.450, b=c, r=0.05, id="quarter")
    # ---- tank of the toilet: the next roll, a mug that Mark did not take down again
    t = s.plane("tank", 1.342, 1.778, 6.118, 6.317, 4.1718, "N"); s.at("loo_roll", 1.408, 6.214, 15, b=t, r=0.01, id="roll"); s.at("mug", 1.670, 6.222, -150, look=1, b=t, r=0.02, id="coffee"); s.at("room_spray", 1.520, 6.250, 30, look=1, b=t, r=0.03, id="spray"); s.at("nail_clipper", 1.545, 6.160, 74, b=t, r=0.03, id="clipper")
    # ---- niche of the shower (marble sill 1.216 above the floor, falls 2 degrees to the front): two on their heads, one still full, the razor of Jess
    n = s.plane("niche", 1.985, 2.555, 3.286, 3.368, 4.6162, "S", 0.29); s.at("lw_shampoo_up", 2.478, 3.328, 171, look=0, b=n, r=0.01, id="shampoo"); s.at("lw_shampoo_up", 2.398, 3.324, 196, look=1, b=n, r=0.01, id="conditioner"); s.at("lw_shampoo", 2.272, 3.330, 183, look=2, b=n, r=0.01, id="wash"); s.at("razor", 2.140, 3.326, 96, look=1, b=n, r=0.02, id="razor_2"); s.at("hair_tie", 2.028, 3.330, look=1, b=n, r=0.02, id="tie_4")
    # in the corner of the shower floor, under the valve, what no longer fits into the niche, and the dinosaur of Theo, who showers here when his sister is in the other bath. The mosaic falls 2 % to the drain at x 2.362: 0.57 m beside it, it is as high as its collider, 16 mm
    f = s.plane("shower_floor", 2.870, 3.080, 3.380, 3.680, F + 0.0163, "SE"); s.at("lw_shampoo", 2.930, 3.436, 152, look=1, b=f, r=0.02, id="conditioner_full"); s.at("dino_down", 2.945, 3.592, 64, look=4, b=f, r=0.03, id="rex")
    # ---- window sill beside the candle, the vase and the lotion of small.py: two candles burnt down last night, the lid of a jar for the matches, a shell, at the end the music
    w = s.plane("sill_w", 0.038, 0.142, 4.300, 5.340, 4.395, "W")
    for y, r in ((4.440, 0.050), (4.610, 0.055), (5.020, 0.035), (5.120, 0.045), (5.218, 0.012)): s.disc(w, 0.092, y, r)
    s.at("tealight", 0.104, 4.734, look=0, b=w, r=0.02, id="tea_1"); s.at("tealight", 0.078, 4.786, look=2, b=w, r=0.02, id="tea_2"); s.at("jar_lid", 0.092, 4.860, b=w, r=0.01, id="lid"); s.at("snail_shell", 0.082, 4.918, b=w, r=0.02, id="shell"); s.at("speaker", 0.090, 5.284, 97, look=1, b=w, r=0.012, id="speaker")
    # ---- damp towels: hers over the glass of the shower, his on the floor of the tub where he shook the garden out of it
    s.raw("small/lw_towel", (1.5575, 3.880, F + 2.0500), (0, 0, -90), {"kind": "over", "gap": 0.011, "front": 0.62, "back": 0.47, "w": 0.60, "askew": 0.055, "cell": "@k_terry"}, id="towel_glass", seed=4); s.raw("small/lw_towel", (0.785, 5.010, F + 0.1305), (0, 0, 97), {"kind": "heap", "cell": "@fam_terry_sand", "fall": 0}, id="towel_tub", seed=1)
    s.wall("small/wall_things", "N", 3.930, 1.660, {"kind": "hook", "n": 0}, roll=0.6, id="hook"); s.raw("small/lw_towel", (3.930, 6.340 - 0.0525, F + 1.660 + 0.0275), (0, 0, 2.5), {"kind": "robe", "slim": 0.84}, id="robe", seed=2)
    # ---- floor: the scale half under the vanity, the mat that the shower door pushes away every time, salt for the tub gone hard, a book for the second attempt
    s.at("lw_scale", 3.908, 4.420, -86, id="scale", r=0.02, way=False); s.at("lw_mat", 2.760, 4.690, 11, look=0, id="mat", r=0.05, way=False); s.at("lw_salt", 1.290, 5.420, 60, id="salt", r=0.05)
    s.at("magazine", 0.800, 5.860, 63, look=2, id="magazine", r=0.12); s.at("lw_sock", 2.960, 5.980, 30, look=1, id="sock", r=0.12, way=False); s.at("tissue_used", 1.300, 5.900, id="tissue", r=0.10)
    # the glass of last night, still a finger of water in it; his weight for ten times while the shower gets warm; a plant that likes the steam; the empty roll beside the bin, not in it
    s.at("glass", 1.250, 4.300, look=0, id="glass", r=0.05); s.at("dumbbell", 3.200, 6.215, 12, id="weight", r=0.08); s.round("plant", 0.255, 6.100, 0.115, 0.45); s.raw("green/house_plant", (0.255, 6.100, F), 40, {"kind": "snake", "size": 0.42, "pot_color": "white"}, id="plant", seed=3); s.at("tube", 0.900, 6.225, 160, id="tube", r=0.08); s.at("receipt_ball", 1.290, 6.200, id="receipt", r=0.06)
    # beside the door to the closet: clean towels that came up on Thursday and never got further, a sock of Theo on the way
    s.stack(["towel", "towel", "towel"], 4.360, 3.930, 92, looks=[1, 0, 1], ids=["clean_1", "clean_2", "clean_3"]); s.at("lw_kid_sock", 3.480, 4.640, id="kid_sock", r=0.10, way=False)
    # what the broom leaves
    s.at("thread", 3.050, 4.980, look=2, id="thread", r=0.10, way=False); s.at("button", 1.880, 4.600, id="button", r=0.10, way=False); s.at("gum_wrapper", 1.010, 5.930, id="wrapper", r=0.08); s.at("lint", 2.960, 6.290, id="lint_1", r=0.06); s.at("hair_tie", 2.240, 4.560, look=3, id="tie_5", r=0.08, way=False); s.at("snip", 1.700, 4.870, id="tag", r=0.08, way=False)
    s.done()
