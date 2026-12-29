"""The towel ring of the hall bath (fine/g_towel_ring in chrome), its hand towel with one smooth piece of baked light on either side: cut along x and y the pleats gave 41 pieces, most of them 5 texels wide, and hard grey wedges on white linen.
UVs are metres along the cloth; the side one sees stays, the side that looks at the ring goes 10 m away in V (see lm_unwrap in bedroom/curtain_panel.py). Origin: wall plane, middle of the rosette; front -Y; the towel hangs 0.60 m down from there."""
import hl
META = {"id": "towel_ring", "size": [0.26, 0.085, 0.60], "room": "f2_hallbath"}

def build(ctx, seed=0, cloth="liv_linen_white", metal="chrome"):
    M = hl.load_asset("fine/g_towel_ring"); root = M.build(ctx, seed=seed, cloth=cloth, metal=metal); n = len(M._towel(seed, cloth)[1])          # n = faces of one side: solidify puts the second side behind them, then the rim
    for t in hl.walk(root):
        if t.type != "MESH" or not t.name.startswith("towel") or t.get("lm_unwrap"): continue
        u = t.data.uv_layers.active.data
        for p in list(t.data.polygons)[:n]:
            for q in p.loop_indices: u[q].uv.y -= 10.0
        t["lm_unwrap"] = 60.0
    return root
