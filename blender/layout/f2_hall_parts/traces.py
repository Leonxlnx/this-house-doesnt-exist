"""Traces of life in the upper hall (lane D, traces). World metres, floor at 3.40. Method names: blender/assets/small/traces.py, class Sheet (z of its wall methods counts from the floor)."""
import hl
GAP = (13.22, 1.56)          # middle of the empty place in the row of family photos on the south wall (x, height over the floor); it needs about 0.40 x 0.48 m free

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_hall", (11.60, 5.55, 3.40)); x, z = GAP
    # the frame fell on Tuesday: two nail holes, one tore the paper, between them Mark's cross and its height (67 1/4 in = 1.708 m), and the wall behind it stayed cleaner
    s.wall("sunframe", "S", x, z, roll=0.5, s=0.78); s.wall("hole", "S", x + 0.052, z + 0.151); s.wall("hole_chip", "S", x - 0.057, z + 0.146, roll=10); s.wall("pc_plus", "S", x - 0.012, z + 0.148, roll=-1)
    # the old thermostat was bigger (new one: x 8.45, 1.50 high, 116 mm); touched up with the rest of another can
    s.wall("patch_sage", "N", 8.437, 1.478, roll=-1.2, s=0.95)
    s.wall("crack", "N", 7.602, 2.274); s.wall("crack", "N", 12.694 - 0.082, 2.263, flip=True, s=0.85)      # out of the casings of hall bath (7.506) and guest room (12.694)
    # Theo's door (opening ends at x 9.80, casing 9.805 to 9.894). It was Nora's until March, one can read it
    s.case("nt_door", "N", 9.8495, 1.262, roll=1); s.case("st_dino", "N", 9.8505, 1.035, roll=6); s.case("star_gold", "N", 9.838, 1.118, roll=-13); s.case("star_gold", "N", 9.868, 0.948, roll=31, s=0.85); s.case("st_rest", "N", 9.846, 0.905, roll=-40, s=0.75); s.case("tape_a", "N", 9.856, 1.402, roll=4, s=0.8)
    # and Nora's now (12.706 to 12.795)
    s.case("st_ball", "N", 12.748, 1.302, roll=11); s.case("star_gold", "N", 12.764, 1.241, roll=-28, s=0.9)
    # guard rail along y 4.65 (centre line z 4.325): everybody leans there and calls down
    s.rail("worn", (5.61, 4.65, 4.325), (1, 0, 0)); s.rail("worn", (6.42, 4.65, 4.325), (1, 0, 0), half=0.15, flip=True)
    # over the return grille (x 14.745 to 15.355, up to 0.54): when its filter was changed
    s.wall("pc_filter", "S", 14.93, 0.605, roll=1)
    # laundry baskets; dirt of the staircase in the corner
    s.wall("scuff_wall", "N", 11.36, 0.79, roll=1.5); s.wall("scuff_chair", "S", 12.76, 0.58, roll=-4, s=0.8, flip=True); s.base("base_a", "N", 11.72, 0.060)
    s.caulk("N", 11.05); s.plug("N", 14.626, low=True, roll=6); s.floor("lint", 15.83, 4.93, roll=70, s=0.75, lift=0.0010)
    s.ceil("pop", 8.06, 5.93, roll=30); s.ceil("pop", 13.43, 5.19, roll=180, s=0.9); s.ceil("seam", 6.62, 5.27, roll=89.2); s.ceil("seam", 11.72, 5.86, roll=0.7, flip=True)
    s.place(ctx)
    # night light between bath and Theo's room in the upper receptacle, its body leaves the lower one free; plate face 5.6 mm in front of the wall
    ctx.place("small/wall_things", at=(8.123, 6.34 - 0.0058, 3.40 + 0.40 + 0.0268), rot=0, id="night_light_hall", params={"kind": "night_light"})
