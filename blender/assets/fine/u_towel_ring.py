"""The towel ring with its linen hand towel (fine/g_towel_ring), in the metal of an upstairs bath: chrome in the hall bath (STYLE.md, one metal per room). Origin: wall plane, middle of the rosette; front -Y; the towel hangs 0.60 m down from there."""
import hl
META = {"id": "u_towel_ring", "size": [0.26, 0.085, 0.60], "room": "f2_hallbath"}

def build(ctx, seed=0, cloth="liv_linen_white", metal="chrome"): return hl.load_asset("fine/g_towel_ring").build(ctx, seed=seed, cloth=cloth, metal=metal)
