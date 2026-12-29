"""What lies in the family car (topic cars of lane C). All places are in the frame of the car (on="car_suv": front -Y, driver +X, ground 0), so they stay right wherever the car is parked.
Heights are the tops of the car's own colliders: seats 0.665, cargo floor 0.735, floor mats 0.3445, cup holder 0.538, tray in front of the selector 0.560, bin under the arm rest 0.450. Seat backs lean 22 to 24 degrees, so nothing lies further back than 0.20 behind the middle of a cushion.
The oil spot of the pickup and the cardboard under it belong to blender/layout/garage.py. Mark drove last (Cardinal Coffee with Nora at 8:34), Theo sits behind the passenger."""
E = 0.0005

def place(ctx):
    if ctx.where("car_suv") is None: return                               # no car, nothing in it
    def P(asset, id, x, y, z, rot=0.0, seed=0, **p): ctx.place(asset, at=(x, y, z + E), rot=rot, id="car_" + id, on="car_suv", params=p, seed=seed)
    T = "outside/car_things"
    P(T, "booster_seat", -0.386, 0.800, 0.665, 2, kind="booster"); P(T, "stickers", 0.035, 0.790, 0.665, -28, kind="stickers"); P("small/toys", "toy_racer", 0.215, 0.905, 0.6459, 118, seed=3, kind="car", model=3, color=2)
    P(T, "sun_shade", -0.400, -0.075, 0.665, 38, kind="shade")          # on the seat beside the driver, twisted into its ring: in the garage nobody needs it
    P(T, "cold_brew", 0.047, -0.108, 0.538, 152, kind="cup"); P(T, "hair_band", -0.018, -0.502, 0.560, 24, kind="hair_band"); P("small/coins", "coin_quarter", 0.055, -0.478, 0.560, 200, kind="quarter"); P("small/coins", "coin_penny", 0.031, -0.531, 0.560, 75, kind="penny", n=1)
    P("small/pen", "bank_pen", 0.050, 0.120, 0.450, 82, seed=2, kind="click", n=1); P("small/coins", "bin_coins", -0.035, 0.170, 0.450, 0, seed=2, kind="few", n=1)          # under the arm rest
    P("small/receipt", "coffee_receipt", -0.345, -0.430, 0.3445, 15, seed=4, n=2, state="ball"); P("small/drink_bottles", "water_bottle", -0.470, -0.600, 0.3445, 67, seed=1, kind="water", level=0.2, lying=True)          # rolled under the dash board
    P(T, "wipes", 0.455, 0.365, 0.3445, 12, kind="wipes")
    # behind the back seat: for the lake, and what always drives along
    P("small/blanket", "picnic_blanket", -0.300, 1.880, 0.735, 9, seed=6, kind="folded", color=0); P("small/umbrella", "umbrella", 0.170, 1.430, 0.735, 67, seed=1, kind="folded", color=0); P("small/bags", "market_bag", 0.330, 1.960, 0.735, -17, seed=2, kind="shopper_flat", art=1)
