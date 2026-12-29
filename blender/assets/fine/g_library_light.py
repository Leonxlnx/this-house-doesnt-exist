"""Brass library light: a slim half round shade on a swan neck, screwed to the frieze over a bookcase (or over a picture). It shines down along the backs of the books. No switch of its own: it belongs to the
light group of the lamps in the room. Origin: face of the wood it is screwed to, middle of its rose; front -Y. Params: w = length of the shade, reach = how far it stands out, group, watts."""
import math
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at
import lean
META = {"id": "g_library_light", "size": [0.36, 0.20, 0.12], "room": "f1_living"}

@lean.on
def build(ctx, seed=0, w=0.36, reach=0.175, group="f1_living_console", watts=3.0):
    root = ctx.root("library_light"); br = ctx.mat("liv_brass"); r, t, zs = 0.0190, 0.0016, 0.012; P = []; hx = w / 2
    P.append(hl.lathe("rose", [(0, 0), (0.0290, 0), (0.0300, 0.0012), (0.0300, 0.0040), (0.0270, 0.0062), (0.0120, 0.0078), (0.0082, 0.0100), (0, 0.0100)], mat=br, n=32, axis="y"))
    P += [hl.screw(ctx, "screw", 0.0026, (0, -0.0058, s * 0.0195), br) for s in (-1, 1)]
    P.append(hl.tube("neck", hl.catmull([(0, -0.006, 0), (0, -0.030, 0.004), (0, -0.075, 0.040), (0, -reach + 0.040, 0.066), (0, -reach + 0.008, 0.058), (0, -reach, 0.036), (0, -reach, zs + r)], 5), 0.0048, mat=br, n=12))
    P.append(hl.cyl("nut", 0.0082, 0.0085, (0, -reach, zs + r - 0.0015), br, None, 0.0012, 6))
    # half round shade: the open side looks down and a little back to the books
    a = [math.radians(-42 + 200 * i / 12) for i in range(13)]; pts = [(r * math.cos(q), r * math.sin(q)) for q in a] + [((r - t) * math.cos(q), (r - t) * math.sin(q)) for q in a[::-1]]          # plane yz: first number y, second z
    P.append(hl.extrude("shade", [(-y, z) for y, z in pts], w, (-hx, -reach, zs), br, None, 0, 1, plane="yz"))
    P += [hl.cyl("socket", 0.0075, 0.0160, (x, -reach, zs + 0.0040), br, None, 0.0004, 10, axis="x") for x in (-hx, hx - 0.0160)]          # they hold the bulb
    end = [(-(r * math.cos(q)), r * math.sin(q)) for q in a]; P += [hl.extrude("end", end, 0.0022, (x, -reach, zs), br, None, 0.0004, 1, plane="yz") for x in (-hx - 0.0010, hx - 0.0012)]
    P += [hl.sphere("knob", 0.0044, (s * (hx + 0.0030), -reach, zs), br, None, 10) for s in (-1, 1)]; join_at(P, "library_light", root)
    b = hl.cyl("bulb", 0.0062, w - 0.030, (-hx + 0.015, -reach, zs + 0.0040), ctx.mat("liv_bulb"), root, 0.0012, 10, axis="x"); b["group"] = group; b.visible_shadow = False
    ctx.fx("light", {"light": {"group": group, "type": "rect", "size": [round(w - 0.04, 3), 0.014], "watts": watts, "kelvin": 2700}}, (0, -reach, zs - 0.004), root, (24, 0, 0))
    ctx.col(root, (w, 0.044, 0.044), (0, -reach, zs)); ctx.col(root, (0.012, reach, 0.030), (0, -reach / 2, 0.036)); return root
