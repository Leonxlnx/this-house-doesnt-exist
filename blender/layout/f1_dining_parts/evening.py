"""A switch for the patio lamps where one goes out to the patio (lane D, evening). The lanterns and the string over the table had their only switch in the foyer, 11 m away. One paddle on the
free piece of the back wall between the pilaster (x to 5.935) and the casing of the sliding door (from x 6.11): plate 70 mm wide, x 5.987 to 6.057. Middle 1.20 m high like all the others."""

def place(ctx): ctx.place("kitchen/switch_plate", at=(6.022, 11.70, 1.20), rot=0, id="switch_patio", params={"lights": ["ext_house_accent"]})
