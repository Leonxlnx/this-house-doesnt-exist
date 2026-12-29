"""Topic bath_fixtures: freestanding tub and filler under the west window, walk-in shower, double vanity with mirrors and lamps, toilet, exhaust fan. World metres."""
F, X, Y = 3.40, 4.54, 5.15             # floor, east wall, middle of the vanity

def place(ctx):
    ctx.place("bath/tub_freestanding", at=(0.775, 4.80, F), rot=90, id="tub_primary")
    ctx.place("bath/tub_filler", at=(0.290, 4.80, F), rot=90, id="tub_primary_filler")
    ctx.place("bath/toilet", at=(1.56, 6.34, F), rot=0, id="toilet_primary", seed=1)
    ctx.place("bath/shower_walkin", at=(2.37, 3.26, F), rot=180, id="shower_primary")
    ctx.place("bath/shower_set", at=(3.109, 3.82, F), rot=-90, id="shower_primary_set", params={"kind": "thermostat", "mat": "k_brass", "id": "shower_primary_set"})
    V = "vanity_primary"; ctx.place("bath/vanity_double", at=(X, Y, F), rot=-90, id=V, params={"color": "bath_fixtures_oak", "stone": "surfaces_quartz", "pull": "k_brass", "wood": True})
    for i, x in enumerate((-0.576, 0.576)):
        ctx.place("bath/sink_undermount", on=V, at=(x, -0.322, 0.892), id=f"sink_primary_{i + 1}", params={"id": f"sink_primary_{i + 1}"})
        ctx.place("bath/faucet_bath", on=V, at=(x, -0.098, 0.892), id=f"faucet_primary_{i + 1}", params={"kind": "widespread", "mat": "k_brass", "handle": "cross", "id": f"faucet_primary_{i + 1}"}, seed=i)
        ctx.place("bath/bath_traces", on=V, at=(x, -0.098, 0.8922), id=f"drops_primary_{i + 1}", params={"kind": "drops", "basin": "rect", "faucet": "widespread", "count": 34 if i else 12}, seed=10 + i)
        ctx.place("bath/mirror_bath", at=(X, Y - x, F), rot=-90, id=f"mirror_primary_{i + 1}", params={"w": 0.620, "h": 0.960, "z": 1.580})
    for i, x in enumerate((-0.985, 0, 0.985)): ctx.place("bath/sconce_bath", at=(X, Y - x, F), rot=-90, id=f"sconce_primary_{i + 1}", params={"kind": "globe", "z": 1.640, "group": "f2_primary_bath_accent", "watts": 6.0})
    ctx.place("kitchen/outlet_plate", at=(X, Y, F + 1.110), rot=-90, id="outlet_bath_primary", params={"kind": "gfci"})
    ctx.place("bath/exhaust_fan", at=(1.75, 4.80, 6.14), id="fan_primary_bath", params={"id": "fan_primary_bath"})
