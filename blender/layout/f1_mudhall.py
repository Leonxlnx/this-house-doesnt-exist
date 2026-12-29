"""Mud hall layout (lane B, topic laundry_mud). World metres. South wall between laundry and garage door: bench for four under the hooks that lane D has filled, cubbies above, coats beside the garage door.
North wall: low rail for the children, key ledge. The walk from the opening to the garage door (y 3.28 to 4.20) and the swing of that door stay free.
Small things come from the parts folder of this room (lane D): its Room() sees the bench and puts its shoes and bags in front of it. The bench: seat z 0.460, shelves z 0.200, bays 0.302 wide."""
import hl
S, N = 2.66, 4.74                               # south wall, north wall
BENCH = 14.430; CUBBY = 1.620                   # middle of bench and cubbies: over the floor register at 14.60; lower edge of the cubbies
COATS, CZ = 15.500, 1.660                       # rail beside the garage door, middle of the board
KIDS, KZ = 13.900, 1.260                        # rail for the children
KEYS, KH = 14.720, 1.460
O = 0.0005

def layout(ctx):
    put = lambda a, x, y, z, r, id, seed=None, **p: ctx.place(a, at=(round(x, 4), round(y, 4), round(z, 5)), rot=r, id=id, **({"params": p} if p else {}), **({"seed": seed} if seed is not None else {}))
    kit = hl.load_asset("mud/bench"); B = [BENCH - x for x in kit.BAY]                                # bays from east to west: Nora, Mark (register below), Theo, Jess
    put("mud/bench", BENCH, S, 0, 180, "mud_bench"); put("mud/wall_cubby", BENCH, S, CUBBY, 180, "mud_cubbies")
    put("mud/hook_wall", BENCH, S, kit.SEAT + 0.0010, 180, "mud_hook_wall")          # boards from the seat to the cubbies, a rail with four double hooks across them; what hangs there: f1_mudhall_parts/small.py
    pad = hl.load_asset("mud/gd_hall").TOP; put("mud/gd_hall", BENCH, S + 0.2035, kit.SEAT, 180, "mud_cushion", kind="cushion")          # what lies on the bench lies on it
    # four equal baskets, straight, one in every cubby (STYLE.md, mudhall 3)
    z = CUBBY + hl.load_asset("mud/wall_cubby").FLOOR + O; y = S + 0.1420
    for i in range(4): put("mud/cubby_basket", B[i], y, z, 180, f"mud_basket_{i + 1}", seed=0)
    # shoes: toes to the wall, in parallel pairs
    z = kit.SHELF + O; y = S + 0.0275 + 0.160
    for n, x, zz, kind, a, b in (("jess", B[3], z, "loafer", 0, 0), ("mark", B[1], z, "runner", 0, 0), ("chelsea", B[0], O, "chelsea", 0, 0)):
        for s, t in ((1, a), (-1, b)): put("closet/shoe", x + s * 0.0610, y, zz, t, f"mud_{n}_{'l' if s > 0 else 'r'}", kind=kind, side=s)
    put("small/shoes", B[2], S + 0.180, z, 0, "mud_sneakers_theo", seed=3, kind="sneakers", size=0.62, color=1)
    put("closet/things", 13.955, S + 0.205, kit.SEAT + pad + O, 152, "mud_straw_hat", seed=1, kind="hat", n=1)
    # coats beside the garage door: Mark's rain jacket, Jess's denim jacket, the hook between them is free
    rail = hl.load_asset("mud/coat_rail"); put("mud/coat_rail", COATS, S, CZ, 180, "mud_coat_rail")
    def coat(kind, wall, mid, zz, x, id, turn=0.0): hx, hy, hz = rail.hook(x); s = 1 if wall == N else -1; put("mud/coat", mid + s * hx, wall + s * hy, zz + hz + O, (0 if wall == N else 180) + turn, id, kind=kind)
    coat("rain", S, COATS, CZ, 0.200, "mud_coat_mark"); coat("jean", S, COATS, CZ, -0.200, "mud_coat_jess")
    put("mud/coat_rail", KIDS, N, KZ, 0, "mud_kids_rail", w=0.500, xs=(-0.170, 0.0, 0.170)); coat("kidrain", N, KIDS, KZ, -0.170, "mud_coat_theo"); coat("hoodie", N, KIDS, KZ, 0.170, "mud_coat_nora")
    # tray for wet boots under the coats; on the north wall the month and the letters of the family, over the dock of the vacuum robot (until 28 Dec two small photographs)
    put("mud/gd_hall", 15.320, S + 0.236, 0, 180, "mud_boot_tray", kind="tray", d=0.420); put("small/shoes", 15.320, S + 0.236, 0.0068 + O, 0, "mud_boots", seed=3, kind="boots")          # seed 2, 5, 8: one of them has fallen over
    put("mud/gd_hall", 12.225, N, 1.500, 0, "mud_family_board", kind="board")
    # keys: the house on the second hook, the garage on the third, the car on the fifth
    r = hl.load_asset("mud/key_rack"); put("mud/key_rack", KEYS, N, KH, 0, "mud_key_rack")
    for i, kind, turn in ((1, "house", -24), (2, "second", -31), (4, "car", -18)): hx, hy, hz = r.HOOKS[i]; put("mud/keys", KEYS + hx, N + hy, KH + hz + O, turn, "mud_keys_" + kind, kind=kind)
    put("small/glasses", KEYS + 0.060, N - 0.049, KH + r.LEDGE + O, 184, "mud_sunglasses", kind="sun", state="folded", n=0)
