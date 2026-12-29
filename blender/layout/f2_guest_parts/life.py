"""The guest room, lived in (lane D, part life_bedrooms; cook/lanes/D/life_bedrooms.md). World metres. f2_guest.py, small.py and inside.py have filled this room with Nora's things already: here is only what the grown-ups carried in for tomorrow and what lies between.
The visit (cook/FAMILY.md): Linda and Bob come for Sunday lunch, nobody sleeps here. So the suitcase is Linda's own, borrowed for the trip last July: it stands ready beside the chest to go home with her. And fresh sheets lie on the foot of the bed since Thursday, because Jess wanted to make it properly."""
import importlib.util, os, sys
import hl
def _kit():
    if "lb_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "lb_kit.py"); s = importlib.util.spec_from_file_location("lb_kit", f); m = importlib.util.module_from_spec(s); sys.modules["lb_kit"] = m; s.loader.exec_module(m)
    return sys.modules["lb_kit"]
K = _kit(); F2, A = 3.40, 0.0005

def bed(s):
    """Frame of the bed: head +y, foot -y, +x is north. Heights: the colliders of the duvet, strips along y; a thing rests on the highest strip below it."""
    H = hl.load_asset("bedroom/bed_made").heights("queen", True); T = s.top("bed", (13.385, 10.150), 90, 1.52, 2.03, F2); top = lambda y, r: max(z for a, b, z in H if b > y - r and a < y + r)
    T.raw("closet/hall_linen", -0.330, -0.565, top(-0.565, 0.17) + A, -5, "sheets", params={"kind": "sheets", "n": 2})

def place(ctx):
    s = K.Life(ctx, "f2_guest", seed=47, known=("bedroom/curtain_panel", "bedroom/bed_queen", "bedroom/bedding", "bedroom/bed_made", "bedroom/bedding_queen", "decor/rug"))
    s.raw("closet/hall_case", (15.725, 8.760, F2), -90 + 4, {"kind": "shell", "size": "m", "look": "sand", "tag": "name"}, id="case_linda")          # at the east wall beside the chest, its front to the room: x 15.59 to 15.87 (shoe moulding at 15.873), y 8.55 to 8.99; the chest ends at 8.40
    bed(s); s.done()
