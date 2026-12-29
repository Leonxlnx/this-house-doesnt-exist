"""Rail with brass coat hooks: painted board with a bead along both edges, double hooks at xs. Origin: wall plane, middle; front -Y.
hook(x, low=False) -> where the loop of a coat rests (local), for the layout; WALL_ROOM = how far the wall is behind it."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
META = {"id": "coat_rail", "size": [0.560, 0.094, 0.110], "room": "f1_mudhall"}
T, H = 0.0190, 0.1100; HZ = 0.0020; WALL_ROOM = T - mk.UP[0]
def hook(x, low=False): y, z = mk.LOW if low else mk.UP; return (x, y - T, z + HZ)

def build(ctx, seed=0, w=0.560, xs=(-0.200, 0.0, 0.200)):
    root = ctx.root("coat_rail"); h = H / 2; b = 0.0028
    # section across the board: quirk and bead at both edges, eased corners; extruded along x
    e = [(-T + 0.0040, h), (-T + 0.0012, h - 0.0010), (-T, h - 0.0040), (-T + 0.0004, h - 0.0065), (-T + b, h - 0.0085), (-T, h - 0.0105)]; pts = [(-0.0004, -h), *[(y, -z) for y, z in e], *e[::-1], (-0.0004, h)]
    hl.extrude("rail", pts[::-1], w, (-w / 2, 0, 0), ctx.mat(mk.PAINT), root, 0.0004, 1, plane="yz", grain="x", seed=3)
    for i, x in enumerate(xs): mk.double_hook(ctx, root, (x, -T, HZ), turn=(0.4, -0.3, 0.2, -0.5)[i % 4])
    ctx.col(root, (w, T, H), (0, -T / 2, 0)); ctx.hs(root, {"name": "coat hooks", "body": "static", "mat": "wood"}); return root
