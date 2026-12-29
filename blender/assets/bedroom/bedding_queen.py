"""Duvet of the queen bed (guest room), same origin as bed_queen. Its pillows: bedroom/bed_pillow with size="queen", piece "sleep_l", "sleep_r", "square", placed at bed_pillow.pose("queen", piece)."""
import hl
META = {"id": "bedding_queen", "size": [2.20, 1.85, 0.8], "room": "f2_guest"}

def build(ctx, seed=0, mat="bed_linen_white", lining="bed_linen_oat"): return hl.load_asset("bedroom/bedding").build(ctx, size="queen", mat=mat, lining=lining, throw=False)
