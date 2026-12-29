"""One room out of many builders: leaves out, moves and adds things of the other parts. What and why: fit.json beside this file, how: blender/lib/fit.py. Status: cook/lanes/E/dress_up.md.
evening.py of this folder says "import fit" and means blender/lib/fit.py; where Python finds this file first, it gets the same class from here."""
import importlib.util, os
_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lib", "fit.py")
_s = importlib.util.spec_from_file_location("lib_fit", _LIB); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); Fit, apply = _m.Fit, _m.apply

def place(ctx): apply(ctx, __file__)
