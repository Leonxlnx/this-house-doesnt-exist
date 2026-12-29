"""Traces of life in the mudhall: the growth marks of the family above all (lane D, traces). World metres. Texts: cook/FAMILY.md part 11."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f1_mudhall", (12.30, 3.85, 0.0))
    # west jamb of the opening to the living room, 122 mm wide (y 4.739 to 4.861), looks east. Nora left, Theo right, inches over the floor
    for i, h in enumerate((45.5, 48, 50.25, 52.75, 55, 56.75)): s.height(f"hm_n{i + 1}", 4.7700 + (0, 0.0006, -0.0004, 0.0008, 0, -0.0003)[i], h)
    for i, h in enumerate((37.5, 40.25, 43, 45.5, 48, 50.5)): s.height(f"hm_t{i + 1}", 4.8300 + (0, -0.0007, 0.0006, 0, 0.0008, -0.0004)[i], h)
    s.height("hm_max", 4.7745, 43.25); s.height("hm_dog1", 4.7780, 14); s.height("hm_dog2", 4.7765, 21); s.height("hm_mom", 4.7840, 65.5); s.height("hm_dad", 4.7920, 72)
    # nothing else: mud, scuffs, old holes and stickers went on 26 Dec (STYLE.md, never in view); before: cook/snapshots/dress_ground
    s.place(ctx)
