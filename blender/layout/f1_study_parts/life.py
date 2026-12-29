"""What people left in the study today (cook/FAMILY.md 12, f1_study; part life_study_office, lane D). Jess teaches piano here, reads here, and nobody has asked her for anything for an hour.
Only what the room itself, small.py, inside.py and traces.py do not have. Heights are computed from the furniture (cook/lanes/D/life_study_office.md); "on" gives the frame, x to its right, y to its back.
Every loose thing is a prop with its true mass. POSE holds what the physics corrected afterwards (id: at, rot in the same frame)."""
import clutter as cl
import hl

POSE = {"ls_bottle": ((1.2299, 1.5458, 0.0046), (0.01, 0.05, -149.23)), "ls_study_sock": ((1.3003, 2.5249, 0.0014), (1.36, 1.14, 118.11)),
        "ls_snail_shell": ((0.8350, -0.2817, 1.2656), (8.6, 9.38, 40.96))}

class Put:
    def __init__(s, ctx): s.ctx = ctx
    def raw(s, asset, id, at, rot=0, seed=None, open=None, on=None, scale=None, **p):
        q = POSE.get(id); at, rot = q if q else (at, rot); kw = {k: v for k, v in dict(seed=seed, open=open, on=on, scale=scale).items() if v is not None}
        return s.ctx.place(asset, at=tuple(at), rot=rot, id=id, **({"params": p} if p else {}), **kw)
    def ls(s, file, id, x, y, z, rot=0, on=None, seed=None, open=None, **p):
        """One of my own things, on something whose top is at z. They rest at 0, so they get the half millimetre of air."""
        return s.raw("small/ls_" + file, id, (x, y, z + 0.0005), rot, seed, open, on, **p)
    def kd(s, name, id, x, y, z, rot=0, look=0, on=None, seed=0):
        """A thing of blender/lib/clutter.py (KINDS), standing on z."""
        k = cl.KINDS[name]; return s.raw(k.asset, id, (x, y, z + k.lift), rot, seed % k.seeds if k.seeds > 1 else None, k.open, on, k.scale, **{**k.p, **k.var[look % len(k.var)][0]})

def place(ctx):
    s = Put(ctx)
    # ------------------------------------------------ piano. Its top is 1.207; what stands there stands on the fixed rear part (y 0.131 to 0.305)
    P, top = "piano", 1.2070
    s.ls("things", "ls_study_coaster", 0.662, 0.222, top, 10, P, kind="coaster")                                        # the rule: a glass never stands on it, so the coaster is always free
    s.ls("paper", "ls_stickers", -0.335, 0.226, top, 5, P, seed=2, kind="stickers"); s.ls("things", "ls_fork_a", -0.686, 0.214, top, 17, P, kind="fork", note="A")          # A 440 is missing in the box and lies here, beside the photo
    s.kd("hair_tie", "ls_study_hair_tie", 0.118, 0.232, top, 0, 1, P); s.kd("thread", "ls_string_1", 0.090, 0.168, top, 25, 0, P)
    s.kd("pencil", "ls_pencil_piano", 0.462, 0.088, top, 4, 1, P)                                                 # on the bare lid
    s.kd("thread", "ls_string_2", 0.655, -0.176, 0.7425, 70, 1, P); s.kd("thread", "ls_string_3", -0.652, -0.150, 0.7425, -20, 2, P)              # Nora ties bracelets when she should play; key blocks
    s.ls("things", "ls_songs43", 1.118, 0.334, 0, 78, seed=1, kind="songs43"); s.kd("playing_card", "ls_card", 1.155, 0.842, 0, 37, 2)            # fell out of the bench
    # ------------------------------------------------ hi-fi and the counter of the book wall, 0.860
    L, c = "library", 0.8600
    s.ls("things", "ls_forks", -1.142, -0.312, c, 5, L, open={"lid": 0.95}, kind="forks")
    s.ls("things", "ls_songbooks", -0.876, -0.286, c, -5, L, seed=2, kind="songbooks", n=8); s.ls("paper", "ls_lesson", -0.866, -0.322, c + 0.0380, 9, L, seed=3, kind="lesson"); s.kd("pen", "ls_pen_lesson", -0.862, -0.312, c + 0.0380 + 0.0068, 63, 0, L)
    s.ls("things", "ls_snowed", 1.018, -0.262, c + 0.1285, 11, L, kind="snowed", out=0.112)                       # on the amplifier (128 mm), a Christmas record in July, half out of its sleeve
    s.ls("things", "ls_brush", 0.352, -0.372, c, 66, L, kind="brush"); s.kd("remote_old", "ls_remote", 0.330, -0.186, c, 99, 0, L); s.kd("battery", "ls_battery", 0.265, -0.240, c, 38, 0, L)
    # ledge in front of the books, 38 mm deep: what somebody had in the hand when he looked for a book
    s.kd("old_key", "ls_old_key", -1.735, -0.281, 1.268, 97, 1, L); s.kd("snail_shell", "ls_snail_shell", 0.836, -0.2815, 1.268, 40, 0, L); s.kd("eraser", "ls_eraser", 1.624, -0.2805, 1.268, 5, 0, L); s.kd("button", "ls_button", 1.040, -0.283, 1.606, 0, 0, L)
    s.ls("things", "ls_dino", -1.030, -0.2805, 1.606, 176, L, kind="dino")                                        # Theo put it between the books in May, it guards them
    s.ls("things", "ls_shells", 0.405, 0.008, 1.440, -40, "bookcase_oak", seed=1, kind="shells")
    # ------------------------------------------------ armchair, side table: tea of this morning, the novel, the throw
    A = "armchair_study"
    s.ls("over", "ls_novel", 0.347, -0.060, 0.6365, 3, A, kind="novel"); s.ls("over", "ls_throw", -0.347, -0.020, 0.6365, -90, A, seed=1, kind="throw")
    s.raw("living/pillow", "ls_cushion", (-0.0068, 0.1785, 0.6757), (62.25, -0.31, -0.73), 1, on=A, kind="herringbone", size=[0.45, 0.45])          # where the physics of the app lets it lie (4 mm above it)
    S = "side_table_study"; s.ls("tea", "ls_tea", -0.108, -0.066, 0.5277, 0, S, turn=205); s.kd("lip_balm", "ls_lip_balm", 0.056, -0.146, 0.520, 38, 0, S)
    # ================================================ second reader, 26 Dec: what a teacher brings home from Room 12, what pupils, children and the dog leave behind
    s.kd("shaving", "ls_shaving_1", 0.682, -0.118, 0.7425, 40, 0, P, 1); s.kd("shaving", "ls_shaving_2", 0.640, -0.132, 0.7425, 200, 1, P, 3)
    s.ls("paper", "ls_tuner", 1.303, -0.352, c, 81, L, seed=2, kind="tuner"); s.kd("quarter", "ls_quarter", 0.428, -0.292, c, 0, 0, L); s.kd("rubber_band", "ls_band", -1.358, -0.352, c, 25, 1, L)
    s.raw("small/card", "ls_postcard", (-1.0350, -0.2748, 1.3190), (78, 0, -2), 1, on=L, kind="postcard", n=1)                                 # foot on the ledge at y -0.287, upper edge against the backs of the books
    U = hl.load_asset("small/ls_music"); s.raw("small/ls_music", "ls_ukulele", (4.540 - U.REACH - 0.0010, 4.020, 0.0005), (-U.LEAN, 0, -88.5), 1, kind="ukulele")          # beside the door, on its pegs against the wall
    s.ls("music", "ls_recorder", 4.045, 1.215, 0, 62, seed=1, kind="recorder"); s.ls("music", "ls_egg_1", 3.620, 0.660, 0, 128, seed=1, kind="egg", n=0); s.ls("music", "ls_egg_2", 1.755, 0.091, 0.6950, 17, seed=2, kind="egg", n=1)      # out of the school bag; one rolled off, one on the window sill
    s.kd("steel_bottle", "ls_bottle", 1.235, 1.545, 0.0055, 210, 2); s.kd("tissue_used", "ls_tissue", 0.790, 2.565, 0, 15, 0, None, 1)      # Owen's bottle since Wednesday
    s.kd("kid_sock", "ls_study_sock", 1.300, 2.525, 0.0055, 118, 0, None, 2); s.kd("tennis_ball", "ls_ball", 3.262, 0.222, 0, 40, 0, None, 1)     # Biscuit brings both and then forgets them
