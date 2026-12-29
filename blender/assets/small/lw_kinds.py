"""No asset: the sizes of the lw_* things and the Room of the four life.py of the part life_baths (cook/lanes/D/life_baths.md). Sizes are measured on the meshes (cook/lanes/D/tools_dress/one.py, 25 Dec).
Things of others whose numbers in clutter.py do not fit the mesh have a second entry here ("lw_swabs" is inside_bath swabs with its real box); the entry in clutter.py stays as it is.

    from lw_kinds import Life, B
    s = Life(ctx, "f1_powder", seed=3, known=(...)); s.solid(...); b = s.plane(...); s.keep(b, x0, x1, y0, y1); s.at("lw_quill", x, y, yaw, b=b); s.done()"""
import math
import clutter as cl
import dress_rest as dr
from clutter import B, C
S, IB, IM, MK = "small/", "small/inside_bath", "small/inside_medicine", "small/inside_makeup"
def _k(name, *a, **q):
    """Registered only beside clutter.KINDS, so nobody else's recipe picks it by chance."""
    cl.thing(name, *a, **q); dr.MINE[name] = cl.KINDS.pop(name)
_n = lambda key, *n: [({key: i}, None) for i in n]
# ---- my own
_k("lw_shampoo_up", S + "lw_bottles", (0.066, 0.042, 0.1825), 0.085, look=_n("n", 0, 1, 2), foot=(0.045, 0.032), com=0.34, spread=26, p={"kind": "saltmeadow", "up": True}); _k("lw_shampoo", S + "lw_bottles", (0.066, 0.042, 0.1825), 0.300, look=_n("n", 0, 1, 2), foot=(0.058, 0.035), com=0.38, spread=26, p={"kind": "saltmeadow"})
_k("lw_quill", S + "lw_bottles", (0.070, 0.1770), 0.305, foot=0.033, com=0.28, seeds=3, p={"kind": "quill"}, parts=[C(0.0355, 0, 0.128), B(0.036, 0.066, 0.128, 0.1770, 0, -0.012)]); _k("lw_detangler", S + "lw_bottles", (0.068, 0.046, 0.1975), 0.205, parts=[B(0.068, 0.046, 0, 0.142), B(0.040, 0.080, 0.142, 0.1975, -0.006, -0.008)], foot=(0.060, 0.040), com=0.32, p={"kind": "detangler"})
_k("lw_gel", S + "lw_bottles", (0.063, 0.063, 0.0525), 0.141, parts=[C(0.0316, 0, 0.0525), C(0.0330, 0, 0.0155, 0.070, 0.018)], foot=(0.05, 0.05), aim="any", p={"kind": "gel"}); _k("lw_salt", S + "lw_bottles", (0.093, 0.131), 0.560, foot=0.043, com=0.27, p={"kind": "salt"})
_k("lw_mug", S + "lw_cup", (0.088, 0.180), 0.40, parts=[C(0.0440, 0, 0.0995), B(0.034, 0.017, 0.018, 0.088, 0.0640, 0.001), C(0.0600, 0.0995, 0.180)], foot=0.035, com=0.24, aim="any", p={"kind": "mug"}); _k("lw_tumbler", S + "lw_cup", (0.076, 0.163), 0.071, parts=[C(0.0380, 0, 0.0985), C(0.0510, 0.0985, 0.163)], foot=0.030, com=0.32, aim="any", p={"kind": "tumbler"})
_k("lw_paste", S + "lw_sink", (0.139, 0.048, 0.036), 0.055, parts=[B(0.139, 0.048, 0, 0.036, -0.0068, 0), C(0.0146, 0, 0.0205, -0.062, 0.050)], foot=(0.10, 0.03), aim="any", p={"kind": "paste"}); _k("lw_fox", S + "lw_sink", (0.156, 0.049, 0.036), 0.077, parts=[B(0.156, 0.049, 0, 0.036), C(0.0136, 0, 0.0185, -0.040, -0.052)], foot=(0.11, 0.03), aim="any", p={"kind": "fox"})
_k("lw_goggles", S + "lw_sink", (0.199, 0.114, 0.030), 0.048, foot=(0.12, 0.08), aim="any", p={"kind": "goggles", "hang": False}); _k("lw_letter", S + "lw_sink", (0.048, 0.063, 0.0086), 0.003, look=[({"ch": c, "n": n}, None) for c, n in (("T", 2), ("H", 0), ("E", 3), ("N", 1), ("O", 4))], foot=(0.03, 0.05), aim="any", tilt=5, p={"kind": "letter", "stuck": False})
_k("lw_heap", S + "lw_towel", (0.726, 0.452, 0.103), 0.85, look=[({"cell": "@lw_terry_teal"}, None), ({"cell": "@fam_terry_sand"}, None), ({"cell": "@k_terry"}, None)], foot=(0.40, 0.24), aim="any", p={"kind": "heap"}); _k("lw_heap_small", S + "lw_towel", (0.498, 0.469, 0.072), 0.54, look=[({"cell": "@fam_terry_blue"}, None), ({"cell": "@k_terry"}, None), ({"cell": "@lw_terry_teal", "size": 0.7}, (0.436, 0.411, 0.063))], foot=(0.26, 0.24), aim="any", p={"kind": "heap", "fall": 1, "size": 0.8}); _k("lw_cloth_wet", S + "lw_towel", (0.262, 0.246, 0.038), 0.15, look=[({"cell": "@fam_terry_blue"}, None), ({"cell": "@k_terry"}, None)], foot=(0.14, 0.12), aim="any", p={"kind": "heap", "fall": 1, "size": 0.42})
_k("lw_mat", S + "lw_towel", (0.800, 0.508, 0.0145), 0.95, look=[({"cell": "@k_terry"}, None), ({"cell": "@fam_terry_blue"}, None)], parts=[B(0.800, 0.508, 0, 0.0145, -0.008, 0), B(0.17, 0.500, 0.0145, 0.051, 0.135, 0)], foot=(0.70, 0.42), aim="any", p={"kind": "mat"}); _k("lw_scale", S + "lw_scale", (0.301, 0.301, 0.0247), 1.60, foot=(0.26, 0.26), aim="any", p={"kind": "scale"})
_k("lw_tug", S + "lw_tub", (0.076, 0.163, 0.090), 0.078, foot=(0.040, 0.100), com=0.36, aim="any", p={"kind": "tug"}); _k("lw_fisher", S + "lw_tub", (0.062, 0.151, 0.093), 0.056, foot=(0.034, 0.090), com=0.34, aim="any", p={"kind": "fisher"}); _k("lw_rowboat", S + "lw_tub", (0.063, 0.133, 0.040), 0.038, foot=(0.034, 0.090), com=0.35, aim="any", p={"kind": "rowboat"})
_k("lw_pirate", S + "lw_tub", (0.045, 0.032, 0.0785), 0.016, foot=(0.025, 0.016), com=0.45, aim="any", p={"kind": "pirate"}); _k("lw_pirate_down", S + "lw_tub", (0.045, 0.079, 0.031), 0.016, foot=(0.026, 0.060), aim="any", p={"kind": "pirate", "lying": True}); _k("lw_rag", S + "lw_line", (0.247, 0.190, 0.020), 0.062, foot=(0.18, 0.13), aim="any", tilt=4, bears=True, seeds=2, p={"kind": "rag"})
# ---- of others, with the box they really have
_k("lw_tube", IB, (0.176, 0.050, 0.037), 0.090, foot=(0.12, 0.03), aim="any", p={"kind": "toothpaste"}); _k("lw_swabs", IB, (0.087, 0.045, 0.069), 0.055, aim="any", p={"kind": "swabs"}); _k("lw_pads", IB, (0.062, 0.161, 0.061), 0.045, foot=(0.03, 0.12), aim="any", seeds=2, p={"kind": "pads"}); _k("lw_dryer", IB, (0.226, 0.212, 0.083), 0.52, foot=(0.12, 0.12), aim="any", p={"kind": "dryer"})
_k("lw_pouch", MK, (0.216, 0.118, 0.083), 0.14, foot=(0.16, 0.07), aim="any", p={"kind": "pouch"}); _k("lw_shadows", MK, (0.132, 0.121, 0.012), 0.080, aim="any", p={"kind": "shadows"}); _k("lw_concealer", MK, (0.016, 0.107, 0.016), 0.015, look=_n("n", 0, 1), aim="any", p={"kind": "concealer"}); _k("lw_brush", MK, (0.025, 0.176, 0.010), 0.008, look=_n("n", 0, 1, 2), aim="any", tilt=5, p={"kind": "brush"})
_k("lw_plasters", IM, (0.101, 0.039, 0.068), 0.040, p={"kind": "plasters"}, spread=30); _k("lw_plasters_flat", IM, (0.101, 0.068, 0.035), 0.040, aim="any", p={"kind": "plasters_flat"}, bears=True); _k("lw_syrup", IM, (0.062, 0.038, 0.147), 0.210, foot=(0.050, 0.030), spread=40, p={"kind": "syrup"}); _k("lw_ointment", IM, (0.131, 0.043, 0.025), 0.025, foot=(0.09, 0.02), aim="any", p={"kind": "ointment"})
_k("lw_sock", S + "shoes", (0.103, 0.267, 0.026), 0.030, look=_n("color", 0, 1, 2, 3), at=(0.0, -0.017), foot=(0.07, 0.20), aim="any", tilt=5, seeds=2, p={"kind": "socks", "single": True}); _k("lw_coins", S + "coins", (0.086, 0.064, 0.0025), 0.012, aim="any", look=_n("n", 0, 1, 2), p=dict(cl.KINDS["coins"].p)); _k("lw_watch_shut", S + "watch", (0.067, 0.064, 0.045), 0.075, foot=(0.05, 0.04), aim="any", look=[(cl.KINDS["watch_shut"].var[0][0], None)])
_k("lw_roller", S + "laundry_bits", (0.234, 0.057, 0.047), 0.115, at=(0.116, 0.005), foot=(0.20, 0.03), aim="any", p={"kind": "lint_roller"}); _k("lw_kid_sock", S + "family_soft", (0.187, 0.187, 0.034), 0.020, foot=(0.12, 0.12), aim="any", tilt=5, seeds=3, p=dict(cl.KINDS["kid_sock"].p))

class Life(dr.Room):
    """Room with ids of its own (sm_life_...). It knows nothing of small.py, which is placed after it: spots of small.py come in with solid() or stay away by hand."""
    def __init__(s, ctx, room, seed=1, known=(), **q): super().__init__(ctx, room, seed=seed, known=known, key="life_" + room.split("_", 1)[1], **q)
    def block(s, b, x, y, w, d, h=0.30, rot=0.0, name="taken"):
        """Something that stands on the board b already, or air that has to stay free above it (world metres, w along x)."""
        s._block(cl.block(x, y, w, d, h, rot, 0.0, name), b=b)
    def disc(s, b, x, y, r, h=0.30, name="taken"): s._block(cl.disc(x, y, r, h, 0.0, name), b=b)
