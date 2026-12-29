"""The two square pillows of the big bed (bedroom/bed_pillow, euro_l and euro_r) with a plain sewn edge: the loose border round them came out of the simulation in ragged waves and looked torn. Everything else, place and colliders, is that asset."""
import hl
META = {"id": "u_euro_pillow", "size": [0.68, 0.30, 0.62], "room": "f2_primary", "prop": True}

def build(ctx, seed=0, size="king", piece="euro_l", mat=None):
    m = hl.load_asset("bedroom/bed_pillow"); old = m.PIECES[size][piece]; m.PIECES[size][piece] = (old[0], 0)
    try: return m.build(ctx, size=size, piece=piece, mat=mat)
    finally: m.PIECES[size][piece] = old
