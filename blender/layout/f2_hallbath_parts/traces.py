"""Traces of life in the bath of the children (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_hallbath", (7.05, 8.10, 3.40))
    # rust trace, 3 mm wide, from the overflow of the dripping tub to its drain. Tub at (5.66, 10.938) turned by 90 degrees; the numbers are the drain end of blender/assets/bath/tub_alcove.py:
    # (height, distance of the skin from the middle) at 0.376 from the wall; world x = 5.66 + 0.376, y = 10.938 - distance, 0.9 mm in front of the enamel
    way = [(0.3000, 0.6528), (0.2400, 0.6460), (0.1700, 0.6370), (0.1200, 0.6270), (0.0950, 0.6165), (0.0790, 0.6015)]
    s.grid("rust", len(way), 2, [(6.036 - q, 10.938 - d + 0.0009, 3.40 + z) for q in (-0.0055, 0.0055) for z, d in way])
    s.caulk("S", 6.10, s=0.9); s.caulk("E", 9.62, flip=True)
    s.wall("crack", "S", 6.496 - 0.096, 2.274)                                                              # upper corner of the door casing (6.496, 2.205), seen from the room it runs up to the right
    # casing 7.405 to 7.494: from the dentist, and what Nora stuck there when she was four
    s.case("st_tooth", "S", 7.449, 1.188, roll=-9); s.case("star_gold", "S", 7.448, 0.905, roll=17); s.case("star_gold", "S", 7.461, 0.871, roll=-24, s=0.8); s.case("st_rest", "S", 7.452, 1.012, roll=50, s=0.7)
    s.wall("tape_b", "S", 8.05, 1.383, roll=-11); s.floor("lint", 8.27, 6.53, roll=40, s=0.55, lift=0.0010)
    s.on_wall("anchor", "E", 9.724, 1.312); s.on_wall("anchor", "E", 9.798, 1.315, roll=40); s.wall("foam", "S", 8.17, 1.71, roll=8, s=0.9); s.wall("foam", "S", 8.171, 1.655, roll=-5, s=0.8, flip=True)          # rail for small towels, a hook that fell
    s.bit("lady", (7.214, 11.712, 4.6450), roll=10); s.ceil("pop", 7.76, 9.62, roll=15)                       # north sill, top at 4.60 + 0.045
    s.place(ctx)
