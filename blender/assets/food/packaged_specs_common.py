"""All packages: what they are called, how large they are, what is printed on them. make(kind, seed, **more) gives the Shape. numpy only.
Real sizes (inch codes of the can makers, measured boxes): cook/refs/B/packaged/sources.md. Brands: cook/FAMILY.md part 5.
Cans: seed 0 plain, seed 1 with a loose corner of the label, seed 2 dented."""
from packaged_fold_common import *

C15 = dict(R=0.0368, H=0.1127); SOUP = dict(R=0.0320, H=0.1016)
def can(art, R, H, mass, name, s, dent=None, turn_=0.0, **q): return food_can(art, R, H, mass, name, seed=3 if s % 3 == 1 else 0, dent=[dent] if dent and s % 3 == 2 else None, lid_turn=turn_ + 47.0 * (s % 3), **q)
RED = [(("tomatobit", "sauce", "tomatobit", "salsabase"), 26, (0.0035, 0.0080))]
def pasta(art, name, s, herbs): return jar(art, 0.0420, 0.1720, 0.0350, name, (0.0290, 0.1145), GOLDLID, "lid_morella", "sauce2", 0.93, 1.05, bits=RED, herbs=herbs, smear=0.022, waves=0.0014, emboss=6, seed=s, shoulder=0.030)
K = {
    # cans
    "tomato28": lambda s, **q: can("tomato28", 0.0499, 0.1190, 0.92, "can of crushed tomatoes", s, (38, 0.030, 0.0020, 0.014), tab=False, n=48), "blackbeans": lambda s, **q: can("blackbeans", mass=0.50, name="can of black beans", s=s, dent=(-52, 0.080, 0.0018, 0.013), turn_=25, **C15),
    "northern": lambda s, **q: can("northern", mass=0.51, name="can of white beans", s=s, tab=False, **C15), "corn": lambda s, **q: can("corn", mass=0.50, name="can of sweet corn", s=s, dent=(30, 0.024, 0.0016, 0.012), turn_=-60, **C15),
    "soup_tomato": lambda s, **q: can("soup_tomato", mass=0.36, name="can of tomato soup", s=s, dent=(-40, 0.026, 0.0015, 0.011), turn_=140, **SOUP), "soup_chicken": lambda s, **q: can("soup_chicken", mass=0.36, name="can of chicken noodle soup", s=s, turn_=-105, **SOUP),
    "tuna": lambda s, **q: can("tuna", 0.0413, 0.0360, 0.19, "can of tuna", s, turn_=70, drawn=True), "paste": lambda s, **q: can("paste", 0.0260, 0.0889, 0.22, "can of tomato paste", s, tab=False, n=32),
    # drink cans
    "lemonade": lambda s, opened=False, level=1.0, **q: drink_can("lemonade", 0.0331, 0.1222, "can of lemonade", "water", level, opened, colour={"color": [0.96, 0.90, 0.55], "opacity": 0.45}), "rootbeer": lambda s, opened=False, level=1.0, **q: drink_can("rootbeer", 0.0331, 0.1222, "can of root beer soda", "cola", level, opened),
    **{k: (lambda s, opened=False, level=1.0, k=k, **q: drink_can(k, 0.0287, 0.1560, "can of sparkling water", "water", level, opened, slim=True)) for k in ("rill_lime", "rill_orange", "rill_lemon")},
    # beer, wine, bottles
    "beer": lambda s, opened=False, **q: beer(s, opened), "wine_red": lambda s, **q: wine("red"), "wine_white": lambda s, **q: wine("white"), "carrier": lambda s, **q: carrier(),
    "olio": lambda s, level=0.7, **q: oil_bottle("olio", "olio_back", 0.2650, 0.0335, 0.0145, GREEN, "black", "oil", level, 0.50, "olive oil bottle", 0.0780, (0.0200, 0.1310), back_w=0.0620, bz=(0.0340, 0.1180), cap_h=0.0300, mass=0.42 + 0.46 * level),
    "balsamic": lambda s, level=0.8, **q: oil_bottle("balsamic", None, 0.2450, 0.0335, 0.0140, GREEN, "gold", "wine", level, 0.50, "balsamic vinegar bottle", 0.0780, (0.0220, 0.1120), cap_h=0.0260, mass=0.45 + 0.5 * level, shoulder=0.62, rs=0.024),
    "maple": lambda s, level=0.7, **q: maple(level), "soda2l": lambda s, level=0.8, **q: soda2l(level), "orange": lambda s, level=0.75, **q: carafe(level), "jug": lambda s, level=0.6, **q: milk_jug(level),
    # jars
    "marinara": lambda s, **q: pasta("marinara", "jar of marinara sauce", s, 40), "basilsauce": lambda s, **q: pasta("basilsauce", "jar of tomato basil sauce", s, 80),
    "peanut": lambda s, level=0.8, **q: jar("peanut", 0.0405, 0.1270, 0.0360, "jar of peanut butter", (0.0170, 0.0950), "red", None, "peanut", level, 0.50, plastic=True, lid_h=0.0200, shoulder=0.010, seed=s, smear=0.016, waves=0.0016), "mayo": lambda s, level=0.7, **q: jar("mayo", 0.0440, 0.1560, 0.0375, "jar of mayonnaise", (0.0320, 0.1140), "blue", None, "mayo", level, 0.35 + 0.6 * level, plastic=True, lid_h=0.0210, shoulder=0.018, seed=s, w=0.2620, smear=0.022, waves=0.0018),
    "jam_rasp": lambda s, level=0.85, **q: jar("jam_rasp", 0.0330, 0.1050, 0.0300, "jar of raspberry jam", (0.0130, 0.0790), "cream", "lid_marlow", "jamdark", level, 0.52, w=0.1980, bits=[(("jamdark", "wine", "jamred"), 16, (0.0025, 0.0045))], seed=s, shoulder=0.012, seg=40, smear=0.010, waves=0.0010), "jam_straw": lambda s, level=0.6, **q: jar("jam_straw", 0.0330, 0.1050, 0.0300, "jar of strawberry jam", (0.0130, 0.0790), "cream", "lid_marlow", "jamred", level, 0.45, w=0.1980, bits=[(("jamred", "jamdark", "tomatobit"), 14, (0.0040, 0.0080))], seed=s, shoulder=0.012, seg=40, smear=0.014, waves=0.0012),
    "pickles": lambda s, level=0.94, **q: pickles(s, level), "salsa": lambda s, level=0.9, **q: jar("salsa", 0.0425, 0.1140, 0.0370, "jar of salsa", (0.0180, 0.0760), "black", "lid_plain", "salsabase", level, 0.70, w=0.2360, bits=[(("tomatobit", "tomatobit", "onion", "salsa", "chili", "tomatobit", "onion", "chili"), 76, (0.0042, 0.0095))], herbs=30, seed=s, shoulder=0.012, smear=0.010, waves=0.0016),
    "grainmustard": lambda s, level=0.8, **q: jar("grainmustard", 0.0310, 0.0940, 0.0270, "jar of whole grain mustard", (0.0130, 0.0630), GOLDLID, "lid_plain", "mustardseed", level, 0.38, w=0.1780, bits=[(("mustard", "grainbrown", "seedbit"), 70, (0.0014, 0.0020))], seed=s, shoulder=0.012, seg=40, smear=0.010, waves=0.0010),
    # squeeze bottles
    "ketchup": lambda s, level=0.8, **q: ketchup(level), "mustard": lambda s, level=0.8, **q: mustard(level), "ranch": lambda s, level=0.8, **q: ranch(level), "honey": lambda s, level=0.8, **q: honey(level),
    # boxes
    "moons": lambda s, opened=0, **q: box("moons", 0.190, 0.062, 0.286, "box of Morning Moons cereal", 0.41, "sky", opened, "moons" if opened else None, seed=s), "raisin": lambda s, opened=0, **q: box("raisin", 0.190, 0.064, 0.286, "box of raisin bran cereal", 0.60, "purple", opened, "moons" if opened else None, seed=s),
    "crackers": lambda s, opened=0, **q: box("crackers", 0.160, 0.062, 0.235, "box of crackers", 0.46, "darkred", opened, "crackers" if opened else None, seed=s, puff=0.0024), "spaghetti": lambda s, **q: box("spaghetti", 0.083, 0.035, 0.305, "box of spaghetti", 0.48, "navy", seed=s, puff=0.0014, nx=6), "shells": lambda s, **q: box("shells", 0.125, 0.056, 0.205, "box of pasta shells", 0.49, "navy", strips=3, seed=s, puff=0.0022, nx=8, nz=9),
    "mac": lambda s, **q: box("mac", 0.090, 0.038, 0.178, "box of macaroni and cheese", 0.23, "mint", strips=3, seed=s, puff=0.0015, nx=6, nz=8), "tea": lambda s, opened=0, **q: box("tea", 0.130, 0.066, 0.074, "box of tea bags", 0.08, "sage", opened, "tea" if opened else None, strips=3, seed=s, top="tea_lid", nx=8, nz=5, puff=0.0010), "rounds": lambda s, opened=0, **q: box("rounds", 0.165, 0.052, 0.125, "box of oat cookie rounds", 0.29, "darkgreen", opened, strips=3, seed=s, nx=8, nz=6, puff=0.0016), "rillpack": lambda s, **q: box("rillpack", 0.230, 0.172, 0.156, "12 pack of sparkling water", 4.4, "white", strips=2, seed=s, puff=0.0024, nz=8, c=0.0014),
    "milk": lambda s, level=0.6, **q: gable("milk", 0.0950, 0.200, 0.0500, 0.0185, "carton of milk", 0.06 + 1.95 * level, "blue", "milk", level, 1.89, s), "halfhalf": lambda s, level=0.7, **q: gable("halfhalf", 0.0700, 0.1050, 0.0375, 0.0185, "carton of half and half cream", 0.03 + 0.5 * level, "caps", "cream", level, 0.473, s), "broth": lambda s, **q: brick("broth", 0.0940, 0.0620, 0.1980, "carton of chicken broth", 1.0),
    # sacks and bags
    "flour": lambda s, opened=False, **q: sack("flour", 0.126, 0.092, 0.205, "bag of flour", 1.4 if opened else 2.29, 130 / 225, "white", "rolled" if opened else "folded", s), "sugar": lambda s, opened=False, **q: sack("sugar", 0.112, 0.076, 0.165, "bag of sugar", 1.83, 115 / 193, "white", "rolled" if opened else "folded", s, puff=0.005, wr=0.0013),
    "chips_salt": lambda s, opened=False, **q: chips("chips_salt", "bag of sea salt potato chips", s, opened), "chips_bbq": lambda s, opened=False, **q: chips("chips_bbq", "bag of barbecue potato chips", s, opened), "pretzels": lambda s, opened=False, **q: pillow("pretzels", "pretzels", 0.185, 0.270, 0.066, "bag of pretzel twists snack", 0.47, s, nu=40, nv=42, folds=9, lean=4),
    "coffee": lambda s, opened=False, **q: coffee(s, opened), "granola": lambda s, **q: pouch("granola", 0.180, 0.245, 0.078, "bag of granola", 0.35, None, s), "popcorn": lambda s, **q: pillow("popcorn", "popcorn_back", 0.150, 0.215, 0.052, "bag of popping corn", 0.92, s, fin=0.009, nu=28, nv=32, folds=7, depth=0.0016, lean=3), "lentils": lambda s, **q: pillow("lentils", "lentils_back", 0.150, 0.215, 0.042, "bag of lentils", 0.46, s, fin=0.009, nu=28, nv=32, folds=7, depth=0.0016, lean=3),
    # yoghurt
    **{k: (lambda s, k=k, **q: cup(k, k + "_lid", 0.0275, 0.0350, 0.0680, k[4:].replace("straw", "strawberry").replace("rasp", "raspberry") + " yogurt cup", 0.165, seed=s)) for k in ("yog_straw", "yog_rasp", "yog_lemon")}, "yogtub": lambda s, **q: cup("yogtub", "yogtub_lid", 0.0480, 0.0560, 0.1270, "tub of plain yogurt", 0.75, foil=False, seed=s, plastic_lid="blue", seg=56),
    "peg": lambda s, **q: peg(),
}
def pickles(seed, level):
    """Dill spears standing in green brine: the brine is a clear body, the spears are real."""
    s = jar("pickles", 0.0420, 0.1560, 0.0365, "jar of dill pickles", (0.0240, 0.1060), "darkgreen", "lid_dorset", {"m": "packaged_brine", "c": (0, 0)}, level, 0.95, bits=None, herbs=26, seed=seed, shoulder=0.018); r = np.random.default_rng(seed + 3); h = 0.112 * min(1, level + 0.02)
    for i in range(11):
        a = i / 8 * 2 * PI if i < 8 else i / 3 * 2 * PI + 0.4; R = 0.0286 if i < 8 else 0.0110; L = h * r.uniform(0.88, 1.0); q = Geo(); n = 12; pr_ = [(0, 0.001), (0.0055, 0.004), (0.0088, 0.020), (0.0092, L * 0.6), (0.0070, L * 0.92), (0, L)]; lathe(q, pr_, wet("pickle" if i % 3 else "pickle2"), n, wob=lambda ph, z: 0.0006 * np.sin(5 * ph + z * 90)); q.move(lambda P: turn(P, rx=r.uniform(-3, 3), ry=r.uniform(-3, 3), rz=r.uniform(0, 360), at=(R * math.sin(a), -R * math.cos(a), 0.0094))); s.geo.join(q)
    return s
def chips(art, name, seed, opened):
    if not opened: return pillow(art, "chips_back", 0.230, 0.330, 0.076, name, 0.24, seed)
    at = 0.262; s = pillow(art, "chips_back", 0.230, 0.330, 0.070, name, 0.15, seed, roll=at, lean=2.0); z = s.top(at); y = -0.0056 + math.tan(math.radians(2.0)) * max(z - 0.010, 0) * (0.55 + 0.45 * z / 0.330); pinch(s.geo, 0.018, y, z, 0.30); s.geo.join(clip_peg(0.0050, (0.018, y, z - 0.0120), rx=2.0)); A = np.array(s.geo.P); s.size = tuple(float(v) for v in A.max(0) - A.min(0)); return s
def coffee(seed, opened):
    """Bag with side folds, one way valve and a tin tie folded over twice."""
    s = pouch("coffee", 0.090, 0.235, 0.062, "bag of coffee beans", 0.30 if opened else 0.36, None, seed, plain="capsule", kind="side", puff=0.8, nu=30, nv=44); g = s.geo; q = Geo(); lathe(q, [(0, 0.0002), (0.0088, 0.0002), (0.0092, 0.0008), (0.0080, 0.0014), (0.0070, 0.0010), (0, 0.0010)], soft("capsule"), 28); q.move(lambda P: turn(P, rx=90, at=(0, -0.0312, 0.1830))); g.join(q); fold_top(s, 0.205, 0.0050, 0.9); t = pal("gold", "packaged_lacquer"); tube(g, [(-0.0530, -0.0140, 0.2065), (-0.0500, -0.0135, 0.2060), (0, -0.0130, 0.2055), (0.0500, -0.0135, 0.2060), (0.0530, -0.0130, 0.2070)], 0.0022, t, 6, sy=0.35); s.size = (0.106, 0.066, 0.217); return s
def peg():
    """Lies flat on its side."""
    s = Shape((0.0720, 0.0170, 0.0124), 0.007, "wood", "clothes peg", "box"); q = clip_peg(); q.move(lambda P: turn(P, ry=90, at=(-0.0360, 0, 0.0062))); z = min(p[2] for p in q.P); q.move(lambda P: P - (0, 0, z)); s.geo.join(q); return s
def make(kind, seed=0, **more):
    s = K[kind](int(seed), **{k: v for k, v in more.items() if v is not None}); s.kind = kind; return s
