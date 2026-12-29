"""Kitchen part of topic range: gas range in the north run, wall oven and microwave in the south tower (openings: blender/assets/kitchen/tower_oven.py)."""

def place(ctx):
    ctx.place("kitchen/range_36", at=(2.90, 11.33, 0), rot=0, id="range")                # back guard 15 mm in front of the wall, room for the tile
    ctx.place("kitchen/pot_filler", at=(2.90, 11.70, 1.360), rot=0, id="pot_filler")     # behind the back burners, 38 cm over the grates, folded against the tile
    ctx.place("kitchen/wall_oven", at=(1.30, 5.52, 0.430), rot=180, id="wall_oven")      # origin = cabinet front plane, lower edge of the face plate
    ctx.place("kitchen/microwave", at=(1.30, 5.52, 1.200), rot=180, id="microwave")
