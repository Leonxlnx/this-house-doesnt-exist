"""What Mark left in the office today (cook/FAMILY.md 12, f2_office; part life_study_office, lane D). The Mill Street Bridge was opened again this morning, tonight nobody works: plans, notes, taxes, cables.
Only what the room itself (blender/layout/f2_office.py, two rounds), small.py, inside.py and traces.py do not have; the room is full already, so these are few things in five groups:
the wall behind the desk, the floor behind his chair, the box of tax papers in the north west corner, the model on the window sill, the cables under the desk. World metres, F2 floor z = 3.40.
Every loose thing is a prop with its true mass. POSE holds what the physics corrected afterwards (id: at, rot in the same frame)."""
import clutter as cl

F, N, E = 3.40, 4.74, 15.90
POSE = {"lo_tax_lid": ((-0.1857, 0.0221, 0.1555), (0.0, -75.72, 1.17))}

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
    # ------------------------------------------------ notes: on the lower rim of the monitors (front plane 10.4 mm before the origin, like the two that stick there already), on the treadmill, over the printer
    s.raw("small/ls_paper", "lo_note_quarry", (-0.112, -0.0104, 0.2210), (0, -4.5, 0), 3, on="office_monitor_1", kind="note", n="quarry"); s.raw("small/ls_paper", "lo_note_bolts", (0.046, -0.0104, 0.2200), (0, 2.5, 0), 5, on="office_monitor_1", kind="note", n="bolts")
    s.raw("small/ls_paper", "lo_note_lunch", (0.176, -0.0104, 0.2205), (0, 6, 0), 2, on="office_monitor_2", kind="note", n="lunch")
    # the panel of the treadmill is a plane tilted 50 degrees through (0, -0.505, 1.150): free strip beside the print, 27 cm to the right of the runner, upper edge 78 mm up the panel
    s.raw("small/ls_paper", "lo_note_coat", (-0.2720, -0.5549, 1.2101), (-40, 0, 180), 4, on="office_treadmill", kind="note", n="coat")
    s.raw("small/ls_paper", "lo_note_printer", (14.985, N, F + 1.310), (0, 5, 0), 6, kind="note", n="pw")
    # ------------------------------------------------ north wall: where the big plan hung for two years (pin holes at 13.17 and 13.83) there is the plan of joint L6 now, his sketch beside it
    s.raw("small/ls_paper", "lo_plan_l6", (13.560, N, F + 1.835), (0, -0.9, 0), 2, kind="wall", n="plan_b", loose=1); s.raw("small/ls_paper", "lo_sketch_l6", (14.040, N, F + 1.735), (0, 2.2, 0), 5, kind="wall", n="sketch_a")
    s.raw("small/ls_paper", "lo_sketch_porch", (13.215, N, F + 1.655), (0, -2.6, 0), 7, kind="wall", n="sketch_b"); s.raw("small/ls_paper", "lo_receipt", (12.260, N, F + 1.830), (0, 1.3, 0), 1, kind="wall", n="receipt", loose=-1)       # "roads and bridges: that is me"
    # ------------------------------------------------ the big plan on the floor behind the chair: he showed it to Theo. Three corners are held down by what was at hand, the fourth curls
    f = F + 0.0; A = s.ls("paper", "lo_plan_big", 12.820, 2.600, f, 8, seed=3, kind="plan_a", free=(1, -1)); t = 0.0022
    s.kd("masking_tape", "lo_tape", -0.232, 0.158, t, 40, 0, A); s.kd("travel_mug", "lo_travel_mug", 0.238, 0.152, t, 205, 1, A); s.raw("office/office_things", "lo_bolt", (-0.236, -0.165, t + 0.0005), 64, 4, on=A, kind="bolt")
    s.kd("pencil", "lo_pencil", 0.052, -0.066, t, 24, 0, A, 1); s.kd("eraser", "lo_eraser", 0.128, 0.030, t, -31, 0, A)
    # ------------------------------------------------ tax papers in the north west corner, the label to the room, the lid leans on the box
    B = s.ls("box", "lo_tax_box", 9.800, 3.560, F, 94, seed=2, kind="box"); s.raw("small/ls_box", "lo_tax_lid", (-0.1915, 0.022, 0.1572), (0, -78, 1.2), 1, on=B, kind="lid"); s.ls("box", "lo_folder", 10.175, 3.455, F, 78, seed=5, kind="folder", n=5)
    # ------------------------------------------------ window sill 2 (4.195, 104 mm deep): the model he stopped in 2024, sticks that are left over
    s.ls("truss", "lo_truss", 14.566, 0.091, 4.195, 178.6, seed=1, kind="truss"); s.ls("truss", "lo_sticks", 14.022, 0.112, 4.195, 0, seed=2, kind="sticks")
    # ------------------------------------------------ mugs number four and five: behind the second monitor and on the other sill, both dry
    s.kd("mug", "lo_mug_desk", 0.733, 0.292, 0.7350, 128, 1, "office_desk"); s.kd("mug", "lo_mug_sill", 11.632, 0.090, 4.195, 205, 3)
    # ------------------------------------------------ the test page that jammed, pulled out and dropped; somebody's foot has pushed it on, past the bubble wrap
    s.ls("paper", "lo_testpage", 14.230, 3.530, F, 34, seed=2, kind="testpage")
    # ------------------------------------------------ under the desk at the wall: what is left of the cables that he tied up in March
    s.kd("cable_coil", "lo_coil", 13.235, 4.565, F, 65, 1); s.kd("cable_tie", "lo_tie_1", 13.060, 4.610, F, 20, 0, None, 2); s.kd("cable_tie", "lo_tie_2", 12.905, 4.545, F, 140, 0, None, 3); s.kd("twist_tie", "lo_twist", 13.120, 4.490, F, 75, 0, None, 1); s.kd("adapter", "lo_adapter", 13.395, 4.610, F, 200)
    # ================================================ second reader, 26 Dec: tools on the plan, Theo's question and its answer, what the children test on the treadmill
    s.ls("truss", "lo_scale", -0.055, 0.062, t, 14, A, seed=1, kind="scale"); s.kd("shaving", "lo_shaving_1", -0.048, -0.112, t, 20, 0, A, 2); s.kd("shaving", "lo_shaving_2", 0.092, -0.114, t, 150, 2, A, 4)
    s.raw("small/ls_paper", "lo_note_theo", (0.0950, -0.2684, 0.2350), (0, -5.5, 0), 7, on="office_pedestal", kind="note", n="theo")          # on the front of the deep drawer, as high as he could sit
    s.raw("small/ls_paper", "lo_clip", (15.235, N, F + 1.665), (0, 2.4, 0), 3, kind="wall", n="clip")                                         # the county page of June
    s.kd("toy_car", "lo_car", -0.110, 0.620, 0.1500, 163, 4, "office_treadmill"); s.kd("dino", "lo_dino", 14.302, 0.088, 4.195, 84, 2)          # the belt is a race track, and somebody has to attack the bridge
    s.kd("receipt_flat", "lo_receipt_1", 10.100, 3.165, F, 74, 0, None, 1); s.kd("receipt_flat", "lo_receipt_2", 9.925, 3.045, F, -14, 1, None, 2)      # fell out of the folder of 2024
    s.kd("sock", "lo_sock", 14.470, 2.085, F, 35, 1, None, 2); s.kd("deodorant", "lo_deodorant", 13.702, 0.090, 4.195, -14); s.kd("tennis_ball", "lo_ball", 14.815, 2.925, F, 10)
    s.kd("gum_wrapper", "lo_gum", 0.214, -0.262, 0.7350, 48, 0, "office_desk", 1); s.kd("manual", "lo_manual", 14.830, 3.860, F, -24, 1); s.kd("sticky_ball", "lo_sticky_ball", 12.205, 3.885, F, 0, 0, None, 1)
