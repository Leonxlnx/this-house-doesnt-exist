"""The room of the children as one room: moves, turns or leaves out things of the other parts and adds what was missing. What and why: fit.json beside this file, how: blender/lib/fit.py. Status: cook/lanes/D/fix_assets.md."""
import importlib.util, os
_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lib", "fit.py")        # by its path: a plain "import fit" would find this file here first

def place(ctx):
    s = importlib.util.spec_from_file_location("lib_fit", _LIB); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.apply(ctx, __file__)
