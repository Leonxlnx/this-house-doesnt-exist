"""Queen size of the upholstered bed (guest room): bed_king.build with size="queen". Origin: floor, middle of the mattress; head end +Y."""
import hl
META = {"id": "bed_queen", "size": [1.64, 2.20, 1.42], "room": "f2_guest"}

def build(ctx, seed=0, fabric="bed_upholstery"): return hl.load_asset("bedroom/bed_king").build(ctx, size="queen", fabric=fabric, seed=seed)
