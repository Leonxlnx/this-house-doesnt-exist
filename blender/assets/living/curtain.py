"""Linen drapes of the living room: twice the width in soft folds, lined, on an iron rod with rings just below the crown, hem on the floor. Origin: wall plane, middle of the window, at the floor; front faces -Y.
Same builder and same behaviour (`drape`) as the drapes upstairs: bedroom/curtain_panel.py. Params: span = width covered when closed, height = z of the rod, stack = width of one open panel, proj = distance rod to wall, n = pleats per panel."""
import hl
META = {"id": "curtain", "size": [5.2, 0.18, 2.90], "room": "f1_living"}

def build(ctx, seed=0, span=5.00, height=2.88, stack=0.75, proj=0.132, n=12, fullness=2.0, cloth="liv_linen_curtain"):
    return hl.load_asset("bedroom/curtain_panel").build(ctx, seed=seed, span=span, height=height, stack=stack, proj=proj, n=n, fullness=fullness, cloth=cloth, hems=(0.66, 0.60), deep=0.046, name="curtain")
