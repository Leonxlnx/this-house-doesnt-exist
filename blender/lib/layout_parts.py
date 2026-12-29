"""Extra layout parts of any room: blender/layout/<room>_parts/<topic>.py, one file per builder topic, each with place(ctx). A broken part is reported and skipped.
Rooms whose own layout file already loads its parts (f1_kitchen, ext_yard, ext_street) are left alone, so nothing is placed twice."""
import glob, importlib.util, os, re, traceback
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "layout")

def loads_its_own(room):
    f = os.path.join(HERE, room + ".py")
    if not os.path.exists(f): return False
    with open(f, encoding="utf-8") as h: return re.search(r"glob\([^\n]*[\"']" + re.escape(room) + r"_parts[\"']", h.read()) is not None      # only a real loop over the folder counts, not a comment or a look at one file (f1_study lost all its parts that way until 25 Dec 23:00)

def place_parts(ctx, room):
    """Returns the problems as a list of texts."""
    bad = []
    if loads_its_own(room): return bad
    for f in sorted(glob.glob(os.path.join(HERE, room + "_parts", "*.py"))):
        name = os.path.basename(f)[:-3]
        if name.startswith("_"): continue
        try:
            spec = importlib.util.spec_from_file_location(f"{room}_part_{name}", f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.place(ctx)
        except Exception as e: bad.append(f"layout part {room}/{name} failed: {e!r}"); traceback.print_exc()
    return bad
