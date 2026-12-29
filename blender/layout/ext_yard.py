"""The lot: lawn, beds, trees, patio, fences. Everything comes from blender/layout/ext_yard_parts/<topic>.py, one file per builder topic, each with place(ctx),
so parallel builders never edit the same file. A broken part is reported and skipped. World metres, rot about +Z; assets face -Y at rot 0."""
import glob, importlib.util, os, traceback

def layout(ctx):
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ext_yard_parts", "*.py"))):
        name = os.path.basename(f)[:-3]
        if name.startswith("_"): continue
        try:
            spec = importlib.util.spec_from_file_location("ext_yard_part_" + name, f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.place(ctx)
        except Exception as e:
            print(f"ext_yard part {name} failed: {e!r}"); traceback.print_exc()
