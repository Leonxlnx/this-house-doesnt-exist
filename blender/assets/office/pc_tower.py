"""The computer: a plain black tower, 19 x 41 x 40 cm, that stands on the floor. Origin: floor, middle, front -Y. Behaviour computer (role "main") runs the small desktop on the screens.
screens, keys, mouse = ids of the other parts (layout). Parts: power (key on top at the front), light (ring around it), fan (turns behind the rear grille)."""
import hl
from office_common import Kit, math
META = {"id": "pc_tower", "size": [0.19, 0.41, 0.40], "room": "f2_office"}
W, D, H, Z = 0.190, 0.400, 0.400, 0.016

PORTS = ((-0.050, D / 2 + 0.0022, 0.086), (-0.020, D / 2 + 0.0022, 0.107))       # where the picture leads are plugged in (desk_office draws them)

def build(ctx, seed=0, screens=("office_monitor_1", "office_monitor_2"), keys="office_keyboard", mouse="office_mouse", wall=None):
    root = ctx.root("pc_tower"); k = Kit(ctx, seed); y0 = -D / 2
    k.box((-W / 2, y0 + 0.012, Z), (W / 2, D / 2, H), "office_plastic", 0.003); k.box((-W / 2 + 0.002, y0 - 0.004, Z + 0.004), (W / 2 - 0.002, y0 + 0.011, H - 0.003), "office_plastic", 0.007, 3)
    for sx in (-1, 1):
        for sy in (-1, 1): k.box((sx * 0.075 - 0.012, sy * 0.160 - 0.020, 0), (sx * 0.075 + 0.012, sy * 0.160 + 0.020, Z + 0.001), "rubber_black", 0.003)
    # air comes in through a row of slots beside the front, dust sits in them
    for i in range(15): z = Z + 0.030 + i * 0.0205; k.box((W / 2 - 0.0325, y0 - 0.0046, z), (W / 2 - 0.0125, y0 - 0.0036, z + 0.0085), "p_soft" if i % 4 else "p_mid", 0.0002, 1)
    for x, w in ((-0.052, 0.0130), (-0.034, 0.0130), (-0.018, 0.0090)): k.box((x - w / 2, y0 - 0.0045, H - 0.060), (x + w / 2, y0 - 0.0035, H - 0.055), "p_blue" if w > 0.012 else "p_soft", 0.0002, 1)
    k.cyl(0.0032, 0.0008, (-0.003, y0 - 0.0040, H - 0.0575), "steel", "y", 0.0002, 14); k.print("merrin", 0.030, 0.0070, (-0.030, y0 - 0.0041, Z + 0.026), "-y")
    # back: plate, sockets, grille ring, slots of the cards
    y1 = D / 2; k.box((-W / 2 + 0.006, y1 - 0.0002, Z + 0.006), (W / 2 - 0.006, y1 + 0.0010, H - 0.006), "steel", 0.0003, 1); k.box((-0.070, y1 + 0.0008, 0.205), (-0.030, y1 + 0.0050, 0.355), "p_soft", 0.0006, 1)
    for i in range(6): k.box((-0.062, y1 + 0.0048, 0.215 + i * 0.023), (-0.045, y1 + 0.0060, 0.221 + i * 0.023), "p_blue" if i % 2 else "steel", 0.0002, 1)
    for i in range(5): k.box((-0.070, y1 + 0.0008, 0.080 + i * 0.021), (0.040, y1 + 0.0022, 0.092 + i * 0.021), "steel_dark", 0.0002, 1)
    k.lathe([(0.0605, 0), (0.0605, 0.0062), (0.0585, 0.0062), (0.0585, 0), (0.0605, 0)], (0.022, y1 + 0.0010, 0.290), "p_soft", "y", 32, (0, 0, 180)); k.cyl(0.0585, 0.0002, (0.022, y1 + 0.0010, 0.290), "p_soft", "y", 0, 32, rot=(0, 0, 180))
    for a in range(4): k.box((0.022 - 0.0585, y1 + 0.0062, 0.2892), (0.022 + 0.0585, y1 + 0.0070, 0.2908), "steel", 0, 1, rot=(0, a * 45 + 10, 0))
    k.done("case", root); ctx.col(root, (W, D + 0.004, H), (0, -0.002, H / 2))
    for i in range(7):                                      # blades: plates around the hub, tilted by 8 degrees only: between the plate (+1.2 mm) and the bars (+6.2 mm) is room for no more
        a = i * 360 / 7; o = hl.box("blade", (0.040, 0.0012, 0.022), (0.036, 0, 0), None, None, 0.0004, 1, rot=(8, 0, 0)); m = hl.Matrix.Rotation(math.radians(a), 4, "Y") @ hl.world(o); o.data.transform(m); o.matrix_basis = hl.Matrix.Identity(4); o.data.update(); k.add(o, "p_dark")
    k.cyl(0.018, 0.0022, (0, 0.0011, 0), "p_dark", "y", 0.0006, 20); fan = k.done("fan", root, (0.022, y1 + 0.0037, 0.290)); ctx.hs(fan, {"part": "fan"})
    k.cyl(0.0105, 0.0022, (0, 0, -0.0010), "p_dark", bev=0.0006, n=24); b = k.done("power", root, (0, y0 + 0.040, H + 0.0004)); ctx.hs(b, {"joint": "press", "axis": "-z", "depth": 0.0010, "feel": "button", "part": "power", "name": "computer"}); ctx.col(b, (0.021, 0.021, 0.003), (0, 0, 0))
    k.lathe([(0.0112, 0), (0.0112, 0.0005), (0.0130, 0.0005), (0.0130, 0), (0.0112, 0)], (0, 0, 0), "dsk_led", n=28); l = k.done("light", root, (0, y0 + 0.040, H + 0.0001)); ctx.hs(l, {"part": "light"})
    if wall:                                                # power lead to the receptacle (the picture leads belong to the desk, which takes them along when it goes up). Points in the frame of the tower
        k.box((0.038, y1 + 0.0004, 0.050), (0.062, y1 + 0.0240, 0.0700), "p_black", 0.0035)
        x, y, z = wall; k.tube(hl.catmull([(0.05, y1 + 0.022, 0.060), (0.05, y1 + 0.048, 0.052), (0.03, y1 + 0.060, 0.012), (x - 0.02, y - 0.080, 0.010), (x, y - 0.062, 0.060), (x, y - 0.058, z - 0.060), (x, y - 0.038, z - 0.012)], 6), 0.0036, "p_black", 8); k.box((x - 0.0130, y - 0.046, z - 0.016), (x + 0.0130, y - 0.0065, z + 0.016), "p_black", 0.005); k.done("lead", root)
    return ctx.hs(root, {"behavior": "computer", "role": "main", "screens": list(screens), "keys": keys, "mouse": mouse, "name": "computer"})
