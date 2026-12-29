"""Topic bath_fixtures: toilet, walnut vanity with sink and faucet, pill mirror, two lamps, exhaust fan. World metres, plan in cook/lanes/B/bath_fixtures.md."""
Y, X = 1.12, 11.54             # middle of the vanity, east wall

def place(ctx):
    ctx.place("bath/toilet", at=(9.46, 0.86, 0), rot=90, id="toilet_powder")
    V = "vanity_powder"; ctx.place("bath/vanity_powder", at=(X, Y, 0), rot=-90, id=V)
    ctx.place("bath/sink_undermount", on=V, at=(0, -0.322, 0.892), id="sink_powder", params={"kind": "oval", "id": "sink_powder", "valves": -0.420})
    ctx.place("bath/faucet_bath", on=V, at=(0, -0.098, 0.892), id="faucet_powder", params={"kind": "widespread", "mat": "k_brass", "handle": "lever", "id": "faucet_powder"})
    ctx.place("fine/g_soap_set", on=V, at=(-0.342, -0.110, 0.8922), rot=0, id="soap_powder")          # soap and lotion right of the basin, spouts to the room (STYLE.md, powder 3)
    ctx.place("bath/mirror_bath", at=(X, Y, 0), rot=-90, id="mirror_powder", params={"shape": "pill", "w": 0.560, "h": 0.880, "z": 1.590})
    for i, s in enumerate((-1, 1)): ctx.place("bath/sconce_bath", at=(X, Y - s * 0.405, 0), rot=-90, id=f"sconce_powder_{i + 1}", params={"kind": "tube", "z": 1.580, "group": "f1_powder_accent", "watts": 5.0})
    ctx.place("kitchen/outlet_plate", at=(X, Y - 0.405, 1.110), rot=-90, id="outlet_powder", params={"kind": "gfci"})
    ctx.place("mud/gd_hall", at=(9.548, 0.350, 0.0005), rot=0, id="brush_powder", params={"kind": "brush"})
    ctx.place("bath/exhaust_fan", at=(10.50, 0.90, 3.05), id="fan_powder", params={"id": "fan_powder"})
