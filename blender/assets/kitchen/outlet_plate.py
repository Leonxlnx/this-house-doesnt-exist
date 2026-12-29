"""Wall outlet on the backsplash. kind: "duplex" (two grounded receptacles) | "gfci" (with test and reset buttons and a pilot lamp).
Origin: middle of the plate on the tile face, front -Y. rot (0, 90, z) lays it on its side."""
import sys, hl
from mathutils import Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_plate as sp
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "outlet_plate", "size": [0.075, 0.008, 0.119], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, kind="gfci"):
    root = ctx.root("outlet_plate"); sp.plate(ctx, root); m = ctx.mat(sp.WHITE); b, c, y = sp.device(ctx, root, kind)
    for s in (-1, 1): ctx.fx(f"socket_{s}", {"socket": "outlet"}, (0, -y, s * c), root)
    if kind == "gfci":          # two raised buttons in their well, a dark hairline around each, their names embossed
        hl.box("frame", (0.0288, 0.0004, 0.0082), (0, -(y - 0.0019), 0), ctx.mat(sp.DARK), root, 0)
        for x, name in ((-0.0070, "test"), (0.0070, "reset")):
            k = hl.box(name, (0.0131, 0.0040, 0.0064), (x, -y + 0.0010, 0), m, root, 0.0009, 2); ctx.hs(k, {"part": "btn_" + name, "joint": "press", "axis": "y", "depth": 0.0009, "name": name, "feel": "button"})
            t = sp.letters(name.upper(), 0.0019, 0.0004, m, root); t.data.transform(Matrix.Translation(t.location)); t.parent = k; t.location = (0, -0.0020, 0)
        hl.cyl("led", 0.0011, 0.0006, (0.0136, -y + 0.0001, 0.0068), ctx.mat("surfaces_gfci_led"), root, 0.0002, 10, axis="y")
    ctx.col(root, (0.033, 0.002, 0.066), (0, -y, 0)); return root
