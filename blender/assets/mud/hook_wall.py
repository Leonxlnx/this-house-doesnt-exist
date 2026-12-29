"""Boarded wall between bench and cubbies: tongue-and-groove boards from the seat to the cubbies, edge strips, a rail with double hooks across it, two adjusting screws in every hook.
Origin: wall plane, middle, lower edge; front -Y. w wide, h high; rail: height of its middle over the lower edge; xs: hooks. hook(x, rail) -> where a loop comes to rest (local); FRONT = face of the boards."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
META = {"id": "hook_wall", "size": [1.400, 0.092, 1.158], "room": "f1_mudhall"}
T, RT, RH, HZ = 0.0110, 0.0180, 0.1000, 0.0020; FRONT = T; PLATE = T + RT
def hook(x, rail, low=False): y, z = mk.LOW if low else mk.UP; return (x, y - PLATE, rail + z + HZ)

def build(ctx, seed=0, w=1.400, h=1.158, rail=0.900, xs=(-0.525, -0.175, 0.175, 0.525)):
    root = ctx.root("hook_wall"); m = ctx.mat(mk.PAINT); mk.vgroove(ctx, "boards", w - 0.036, h - 0.0010, T - 0.0006, (0, -0.0004, 0.0005), root, pitch=0.0890)
    P = [hl.box("strip", (0.0300, T + 0.0045, h - 0.0010), (s * (w / 2 - 0.0150), -(T + 0.0045) / 2 - 0.0002, h / 2), m, None, 0.0014, 2, grain="z", seed=3 + s) for s in (-1, 1)]; mk.ac.one(P, "strips", root)
    k = RH / 2; b = 0.0028; e = [(-RT + 0.0040, k), (-RT + 0.0012, k - 0.0010), (-RT, k - 0.0040), (-RT + 0.0004, k - 0.0065), (-RT + b, k - 0.0085), (-RT, k - 0.0105)]; pts = [(0.0, -k), *[(y, -z) for y, z in e], *e[::-1], (0.0, k)]
    hl.extrude("rail", [(y - T + 0.0004, z) for y, z in pts[::-1]], w - 0.0604, (-(w - 0.0604) / 2, 0, rail), m, root, 0.0004, 1, plane="yz", grain="x", seed=9)
    for i, x in enumerate(xs): mk.double_hook(ctx, root, (x, -PLATE, rail + HZ), turn=(0.3, -0.2, 0.1, -0.4, 0.2)[i % 5])
    ctx.col(root, (w, T, h), (0, -T / 2, h / 2)); ctx.col(root, (w - 0.06, RT, RH), (0, -T - RT / 2, rail)); ctx.hs(root, {"name": "coat hooks", "body": "static", "mat": "wood"}); return root
