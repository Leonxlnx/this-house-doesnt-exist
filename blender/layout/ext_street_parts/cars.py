"""Cars of Larkspur Lane on a Saturday afternoon (topic cars of lane C). The curb place in front of the Calloways at (13.55, -16.05) stays empty: the red pickup of the family is away, only its oil spot is there.
On the right hand side one parks to the west on the north side and to the east on the south side. Every car stands on its own four wheels: height, pitch and roll come from the heights of the ground below them.
Free on purpose: our right hand lane for 30 m after our driveway (x 22.4 to 52: whoever turns out to the right met the white sedan after 8 m, playtest 28 Dec), nobody opposite of it within 21 m (two cars pass each other there, town_traffic.js, Parked); 419's driveway (basketball), the places of the balls in life_town.js DRIVES, the driveways with 60 cm on both sides, hydrant (27.4), mailboxes (7.55)."""
import math

MID, CURB_N, CURB_S = -19.1, -14.75, -23.45                              # middle of the street, faces of the curbs (site_common.py)
def road(x, y):
    """Asphalt with its crown, gutter pan outside of 3.9 m (site_common.road_z and the pan of site_street)."""
    d = abs(y - MID); t = min(d, 3.9) / 3.9; z = -0.797 - 0.0775 * (0.35 * t + 0.65 * t * t) - 0.0035 * (math.exp(-((d - 1.15) / 0.28) ** 2) + math.exp(-((d - 2.75) / 0.28) ** 2)); return z if d <= 3.9 else -0.8745 - 0.0205 * (d - 3.9) / 0.45
def drive(x, y):
    """Driveways of the others: 2 cm above the soil of homes.lot, mirrored on the south side, level up to y = -3, then down to the sidewalk."""
    y = y if y > MID else 2 * MID - y; return -0.43 - 0.305 * min(1.0, max(0.0, (-y - 3.0) / 8.1))
AXLES = {"sedan": (-1.415, 1.345, 0.75), "hatchback": (-1.265, 1.275, 0.72), "minivan": (-1.545, 1.475, 0.82), "pickup": (-1.930, 1.720, 0.84)}      # front, rear, half track (numbers of the assets)

def park(ctx, id, asset, x, y, yaw, ground, seed=0, **params):
    a0, a1, t = AXLES[asset]; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); z = lambda lx, ly: ground(x + c * lx - s * ly, y + s * lx + c * ly); f, r = (z(t, a0) + z(-t, a0)) / 2, (z(t, a1) + z(-t, a1)) / 2; k = (r - f) / (a1 - a0); q = (z(t, a0) + z(t, a1) - z(-t, a0) - z(-t, a1)) / (4 * t)
    ctx.place(f"cars/{asset}", at=(round(x, 3), round(y, 3), round(f - a0 * k + 0.004, 4)), rot=(round(math.degrees(math.atan(k)), 3), round(-math.degrees(math.atan(q)), 3), yaw), id="car_" + id, params=params, seed=seed)

def place(ctx):
    # driveways: Hendersons (422) drove in straight up to the door; Mr. Lindqvist (414) backs in and stands exactly parallel; the Parks (415) came home in a hurry
    park(ctx, "hendersons", "minivan", 44.980, -1.810, 181.6, drive, 1, paint="silver", plate="plate_van", lod=1, turn=-7)
    park(ctx, "lindqvist", "sedan", -21.180, -3.780, 0.2, drive, 0, paint="champagne", plate="plate_lind", lod=1, trim="alloy")
    park(ctx, "parks", "hatchback", -4.560, -38.080, -2.4, drive, 2, paint="red", plate="plate_parks", lod=2, trim="plain", turn=11)
    # at the curb: tyres 20 to 35 cm away from it, front wheels as they were left. Ruth (409) is 78 and stands a little far out
    park(ctx, "ruth", "sedan", -20.350, CURB_S + 0.36 + 0.92, 91.1, road, 3, paint="silver", plate="plate_ruth", lod=1, trim="plain", turn=4)
    park(ctx, "truck", "pickup", 11.350, CURB_S + 0.24 + 1.02, 89.3, road, 4, paint="graphite", plate="plate_truck", lod=1, load="ladder", turn=-5)          # roofer who looks at the gutters of 419
    park(ctx, "guest", "sedan", -9.300, CURB_N - 0.21 - 0.92, -90.6, road, 5, paint="graphite", plate="plate_n1", lod=1, trim="sport", turn=13)
    park(ctx, "small", "hatchback", 35.600, CURB_N - 0.29 - 0.88, -89.2, road, 6, paint="white", plate="plate_n2", lod=2, trim="alloy", turn=-3)
    park(ctx, "white", "sedan", 56.800, CURB_S + 0.27 + 0.92, 90.4, road, 7, paint="white", plate="plate_n3", lod=2, trim="alloy", turn=8)
