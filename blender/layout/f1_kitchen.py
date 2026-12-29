"""Kitchen layout. The base cabinets stand here. Everything else comes from blender/layout/f1_kitchen_parts/<topic>.py,
one file per builder topic, each with place(ctx), so parallel builders never edit the same file. A broken part is reported and skipped.
World metres, rot about +Z; assets face -Y at rot 0. West run rot 90 (faces +X), south run rot 180 (faces +Y).
Base cabinets: origin in the footprint centre, back at local y=+0.31.
"""
import glob, importlib.util, os, traceback
W_X = 0.10 + 0.31      # west run: footprint centre
N_Y = 11.70 - 0.31     # north run
S_Y = 4.86 + 0.31      # south run

def west(ctx, y0, y1, kind, id, **p):
    ctx.place("kitchen/base_cabinet", at=(W_X, (y0 + y1) / 2, 0), rot=90, id=id, params={"w": round(y1 - y0, 4), "kind": kind, **p})
def north(ctx, x0, x1, kind, id, **p):
    ctx.place("kitchen/base_cabinet", at=((x0 + x1) / 2, N_Y, 0), rot=0, id=id, params={"w": round(x1 - x0, 4), "kind": kind, **p})

def architecture(ctx):
    # rot 90 maps local +X to world +Y, so the south end of a west cabinet is its local left end
    west(ctx, 6.52, 6.95, "drawers3", "cab_w1", left_end=True, label="baking")
    west(ctx, 7.55, 8.45, "sink", "cab_w_sink", label="sink")
    west(ctx, 8.90, 9.65, "drawers3", "cab_w3", label="cutlery")
    west(ctx, 9.65, 10.40, "drawers3", "cab_w4", label="utensils")
    west(ctx, 10.40, 11.025, "drawer_door", "cab_w5", label="linen")          # 35 mm narrower: its drawer clears the pull of cab_n1, cab_corner fills the rest
    north(ctx, 0.74, 0.80, "filler", "cab_n0")
    north(ctx, 0.80, 1.60, "drawer_doors2", "cab_n1", label="baking dishes", deg={"left": 95})
    north(ctx, 1.60, 2.44, "drawers3", "cab_n2", label="pots")
    north(ctx, 3.36, 3.80, "drawer_door", "cab_n3", label="oils", hinge="right")
    north(ctx, 3.80, 4.58, "drawers3", "cab_n4", right_end=True, label="plates")

def layout(ctx):
    architecture(ctx)
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "f1_kitchen_parts", "*.py"))):
        name = os.path.basename(f)[:-3]
        if name.startswith("_"): continue
        try:
            spec = importlib.util.spec_from_file_location("f1_kitchen_part_" + name, f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.place(ctx)
        except Exception as e:
            print(f"kitchen part {name} failed: {e!r}"); traceback.print_exc()
