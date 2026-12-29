"""Traces of life in the guest room, where Nora lives until somebody comes (lane D, traces). World metres, floor at 3.40. Method names: blender/assets/small/traces.py, class Sheet (z counts from the floor)."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_guest", (13.45, 7.25, 3.40))
    # glitter gel, seed beads and one craft day: in the joints of the floor (y 0.10 + 0.19 k, here k 37 and 36), and one spot beside them. One drop of teal nail polish
    s.floor("glitter", 13.42, 7.130, roll=0); s.floor("glitter", 13.58, 6.940, roll=180, s=0.7); s.floor("polish", 13.91, 7.236, roll=-35)
    for x, y, c in ((13.072, 7.1303, "sw_pink"), (13.118, 7.1297, "sw_teal"), (13.834, 6.9402, "sw_white"), (14.211, 7.1301, "sw_teal")): s.bit("bead", (x, y, 3.40), cell=c)
    # her hair iron lay on the floor beside the outlet for a minute too long
    s.floor("burn", 12.61, 7.39, roll=63, s=0.62)
    # washi tape and foam squares of changing decoration, a paper corner under its pin, a cloud of pin holes where the photos hang differently every month
    s.wall("tape_c", "S", 14.31, 1.622, roll=-9); s.wall("tape_b", "S", 14.742, 1.640, roll=14, s=0.8); s.wall("foam", "S", 14.55, 1.31, roll=-6); s.wall("masking", "S", 15.12, 1.52, roll=28, s=0.9); s.wall("rip", "S", 15.13, 1.246, roll=-15, s=0.55); s.wall("pricks", "S", 14.946, 1.842, roll=20)
    s.wall("fill_a", "S", 14.05, 1.752, roll=80); s.on_wall("pin", "S", 15.42, 1.584, cell="sw_yellowed", roll=20); s.on_wall("pin", "S", 15.455, 1.31, cell="sw_blue", roll=-50); s.on_wall("tack", "S", 15.231, 1.588, roll=8, scrap=True, paper="sw_yellowed")
    # casing of the door (13.605 to 13.694): a star, and in purple gel pen who her best friend is
    s.case("star_gold", "S", 13.652, 1.055, roll=9); s.case("gel_pn", "S", 13.6495, 0.927, roll=2)
    for x, r in ((13.47, 3), (14.02, 0), (14.71, -11)): s.on_wall("lclip", "N", x, 2.405, 0.022, r)             # string of lights, head casing 2.355 to 2.455
    s.wall("sunframe", "E", 8.05, 1.55, roll=-0.4, s=0.7); s.on_wall("nail", "E", 8.052, 1.698, L=0.010, tip=7)
    s.bit("lady", (15.907, 9.334, 4.0450), roll=120); s.bit("lady", (15.921, 9.402, 4.0450), roll=-20)
    s.wall("scuff_wall", "S", 15.21, 0.47, roll=2, s=0.8); s.caulk("S", 15.45, flip=True); s.ceil("pop", 14.12, 8.42, roll=5); s.ceil("seam", 13.32, 9.12, roll=90.5)
    s.place(ctx)
