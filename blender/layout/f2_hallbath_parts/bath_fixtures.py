"""Topic bath_fixtures: tub with shower in the north-west corner behind a curtain, blue double vanity, toilet, exhaust fan. World metres."""
F, X, Y = 3.40, 8.34, 8.40             # floor, east wall, middle of the vanity
TX, TY = 5.66, 10.938                  # west wall, middle of the tub

def place(ctx):
    ctx.place("bath/tub_alcove", at=(TX, TY, F), rot=90, id="tub_hall")
    ctx.place("bath/tub_surround", at=(TX, TY, F), rot=90, id="tub_hall_tile")
    ctx.place("bath/shower_set", at=(TX + 0.376, TY - 0.7510, F), rot=180, id="shower_hall", params={"kind": "tub", "mat": "bath_fixtures_chrome", "id": "shower_hall"})
    ctx.place("bath/shower_curtain", at=(TX + 0.790, TY, F), rot=90, id="shower_curtain_hall")
    ctx.place("bath/toilet", at=(X, 10.35, F), rot=-90, id="toilet_hall", seed=2)
    V = "vanity_hall"; ctx.place("bath/vanity_double", at=(X, Y, F), rot=-90, id=V, params={"color": "bath_fixtures_cab_blue", "stone": "surfaces_quartz", "pull": "bath_fixtures_chrome", "wood": False}, seed=4)
    for i, x in enumerate((-0.576, 0.576)):
        ctx.place("bath/sink_undermount", on=V, at=(x, -0.322, 0.892), id=f"sink_hall_{i + 1}", params={"id": f"sink_hall_{i + 1}", "mat": "bath_fixtures_chrome", "spread": 0.012})
        ctx.place("bath/faucet_bath", on=V, at=(x, -0.098, 0.892), id=f"faucet_hall_{i + 1}", params={"kind": "single", "mat": "bath_fixtures_chrome", "id": f"faucet_hall_{i + 1}"})
        ctx.place("bath/bath_traces", on=V, at=(x, -0.098, 0.8922), id=f"drops_hall_{i + 1}", params={"kind": "drops", "basin": "rect", "faucet": "single", "count": 48 if i else 22}, seed=20 + i)
        ctx.place("bath/mirror_bath", at=(X, Y - x, F), rot=-90, id=f"mirror_hall_{i + 1}", params={"w": 0.640, "h": 0.920, "z": 1.530, "r": 0.004, "frame": 0.0120, "mat": "k_black_metal"})
        ctx.place("bath/sconce_bath", at=(X, Y - x, F), rot=-90, id=f"sconce_hall_{i + 1}", params={"kind": "bar", "mat": "bath_fixtures_chrome", "z": 2.130, "w": 0.560, "group": "f2_hallbath_accent", "watts": 4.0})
    ctx.place("bath/bath_traces", on=V, at=(0.300, -0.420, 0.8922), rot=24, id="toothpaste_hall", params={"kind": "paste"}, seed=3)
    ctx.place("bath/bath_traces", on=V, at=(-0.265, -0.150, 0.8925), rot=-17, id="soap_hall", params={"kind": "soap"}, seed=4)
    ctx.place("kitchen/outlet_plate", at=(X, Y, F + 1.110), rot=-90, id="outlet_hall", params={"kind": "gfci"})
    ctx.place("bath/exhaust_fan", at=(7.00, 10.30, 6.14), id="fan_hallbath", params={"id": "fan_hallbath"})
