"""Topic fridge: the refrigerator in its niche (x 1.70-2.65, wall face y 4.86). 50 mm free behind it for the water line and the plug,
the case front ends at y 5.525 (fronts of the tall run: 5.52), the doors stand in front of the cabinets so they open past 90 degrees.
What is in it: blender/assets/kitchen/fridge_stock.py, loose things in the frame of the fridge."""
import importlib.util, os

def place(ctx):
    ctx.place("kitchen/fridge_french", at=(2.175, 5.26, 0), rot=180, id="fridge", params={"decor": False})          # no drawings, notes and magnets: nine crooked papers were the loudest thing in the kitchen (STYLE.md)
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/kitchen/fridge_stock.py"); s = importlib.util.spec_from_file_location("fridge_stock_list", f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.layout(ctx)
