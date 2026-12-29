"""The letters and notes of this one family (texts: cook/FAMILY.md, part 6). Picture up, top of the page = +Y, the lowest point floats 0.5 mm above the origin.
How a sheet lies (folds, bow, lifted corners, what is below it) is computed by cook/lanes/D/dress_kitchen/shapes.mjs and read by Kit.shape(); it fits the place in the kitchen it was made for.
kind: tax (Tarrow County, was folded like a Z), bridge (thick cream card), vet (postcard, text up), otters (half page, teal, folded once), seeds (catalog, cover stands off), coupon (Rosalba's, expired), gutter (flyer),
colloway (letter for the wrong man), camp_env (envelope for the camp money, still empty, flap open), sticky (yellow: Mark!! THIS one first), week (Theo's "My week", one crushed corner), photo_snow and photo_beach (prints of Biscuit, 4 x 6 inches),
sitter and butter (taped to the inside of a cupboard door: origin = middle of the upper edge ON the door, front -Y; they ride on the door and come off by hand), wedge (folded menu under a chair leg, fixed, 1.4 mm)."""
import math
import numpy as np
import hl
import desk_common as dc
from kd_kit import assembler
from mathutils import Matrix
META = {"id": "kd_paper", "size": [0.216, 0.279, 0.004], "room": "f1_kitchen"}

def flat(shape, mass, name, dist, crumple=False):
    """One paper that lies on something. crumple: a loose sheet that can be crushed and written on."""
    def make(k, **_): k.shape(shape); k.done(mass, "paper", name, behavior=dc.PAPER if crumple else "use_target", **dc.reading(dist))
    return make

def sticky(k, **_): k.shape("sticky"); k.done(0.0009, "paper", "note for Mark", behavior=["use_sticky", "use_target"], **dc.reading(0.30, 64, -0.07))

def taped(shape, mass, name, strips):
    """On the inside of a door: tape above, the lower end stands off a little."""
    def make(k, **_):
        k.shape(shape)
        for x, y, a in strips: o = hl.box("tape", (0.019, 0.046, 0.0001), (0, 0, 0), k.ctx.mat("dsk_tape"), None, 0, 1); k.put(o, (x, y, 0.0010), (0, 0, a)); k.own(o, 0.0)
        k.pose(Matrix.Rotation(math.radians(90), 4, "X")); k.done(mass, "paper", name, rest=None, behavior=["gadget_stuck", "use_sticky", "use_target"], hang=[0, 0, 0], **dc.reading(0.32, -14, -0.07))
    return make

def wedge(k, **_):
    w, h = 0.066, 0.046; under = dc.limp(k.seed, 0.0002, 30)
    for i, (z, t) in enumerate(((0, 0.0004), (0.0005, 0.0004), (0.0010, 0.0004))): k.put(k.page(w - 0.002 * i, h, "kd_menu", "kd_menu", "kd_paper", t=t, fn=lambda x, y: (x, y, under(x, y) + 0.0007 * np.clip(y / h + 0.5, 0, 1) ** 3 * (i + 1) * 0.5), nx=4, ny=4), (0.0006 * i, -0.0004 * i, z), (0, 0, 1.2 * i))
    k.put(k.parts[0], (0, 0, 0.0002)); k.fixed()

build = assembler({
    "tax": flat("tax", 0.0045, "tax letter", 0.40, True), "bridge": flat("bridge", 0.011, "invitation", 0.34), "vet": flat("vet", 0.0050, "postcard from the vet", 0.30), "otters": flat("otters", 0.0024, "team letter", 0.36, True),
    "seeds": flat("seeds", 0.105, "seed catalog", 0.42), "coupon": flat("coupon", 0.0026, "pizza coupons", 0.34, True), "gutter": flat("gutter", 0.0042, "flyer", 0.30), "colloway": flat("colloway", 0.013, "letter for Raymond Colloway", 0.36),
    "camp_env": flat("camp_env", 0.0052, "envelope for the camp money", 0.32), "week": flat("week", 0.0045, "My week, by Theo", 0.40, True), "photo_snow": flat("photo_snow", 0.0035, "photo of Biscuit", 0.28), "photo_beach": flat("photo_beach", 0.0035, "photo of Biscuit", 0.28),
    "sticky": sticky, "sitter": taped("sitter", 0.0024, "list for the sitter", ((-0.050, -0.004, 7), (0.054, -0.006, -12))), "butter": taped("butter", 0.0022, "kitchen numbers", ((0.004, -0.002, -3),)), "wedge": wedge})
