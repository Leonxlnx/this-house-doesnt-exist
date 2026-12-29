"""Parametric base cabinet, frameless full overlay, shaker fronts. Top at z=0.88, stone sits on it.
Footprint: depth 0.62 (carcase 0.60 + front 0.02), origin centre of the footprint on the floor, front faces -Y, back at y=+0.31.
deg: opening limit per door, {"left": 98}, where something stands next to the open door.
kind: drawers3 | drawers4 | drawer_door | drawer_doors2 | doors2 | sink | filler
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "base_cabinet", "size": [0.75, 0.62, 0.88], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.75, kind="drawers3", color="k_cab_white", left_end=False, right_end=False, hinge="left", label="", shelf=0.40, kick=True, sink_apron=0.26, deg=None):
    root = ctx.root("base_cabinet"); color = cc.ALIAS.get(color, color); H = kc.BASE_H; z0 = kc.KICK_H; h = H - z0; yf = -0.29        # yf: plane of the carcase front edge
    if kick:
        hl.box("kick", (w, 0.016, z0 - 0.002), (0, yf + kc.KICK_IN, (z0 - 0.002) / 2), ctx.mat(color), root, 0.001, grain="x"); ctx.col(root, (w, 0.5, z0), (0, 0.05, z0 / 2))
    if kind == "filler":
        hl.box("filler", (w, 0.02, h), (0, yf - 0.01, z0 + h / 2), ctx.mat(color), root, 0.0015, grain="z"); ctx.col(root, (w, 0.62, h), (0, 0, z0 + h / 2)); return root
    b = hl.empty("body", (0, 0.01, 0), root); G = kc.GAP; fw = w - G; n = label or "cabinet"
    doors = kind in ("drawer_door", "drawer_doors2", "doors2", "sink")
    sh = () if not doors or kind == "sink" else (z0 + shelf * (0.75 if kind != "doors2" else 1),)
    kc.carcase(ctx, w, h, 0.60, z0, b, cc.WOOD, shelves=sh, left_end=color if left_end else None, right_end=color if right_end else None, top=kind != "sink")
    y0 = yf + kc.KICK_IN + 0.009                          # the side panels stand on the floor, notched for the kick
    if kick:
        for s, end in ((-1, left_end), (1, right_end)):
            hl.box("foot", (kc.STUD, 0.31 - y0, z0 - 0.0005), (s * (w / 2 - kc.STUD / 2), (0.31 + y0) / 2, (z0 - 0.0005) / 2), ctx.mat(cc.WOOD), root, 0.0006, grain="z", seed=11 + s)
            if end: hl.box("foot_end", (0.019, 0.31 - y0 + 0.017, z0 - 0.0005), (s * (w / 2 + 0.0095), (0.31 + y0 - 0.017) / 2, (z0 - 0.0005) / 2), ctx.mat(color), root, 0.0015, grain="z")
    def drawers(hs, top):
        z = top
        for i, dh in enumerate(hs):
            f = cc.drawer(ctx, f"drawer{i}", w, dh - G, color, (0, yf, z - dh / 2), root, label=f"{n} drawer {i + 1}", box_h=None if dh > 0.2 else 0.085); z -= dh
        return z
    if kind == "drawers3": drawers((0.155, 0.31, 0.31), H)
    elif kind == "drawers4": drawers((0.155, 0.20, 0.21, 0.21), H)
    else:
        top = H
        if kind in ("drawer_door", "drawer_doors2"): top = drawers((0.155,), H)
        if kind == "sink": top = H - sink_apron
        dh = top - z0 - G; zc = z0 + dh / 2 + G / 2
        if kind == "drawer_door": cc.door(ctx, "door", fw, dh, color, ((-fw / 2) if hinge == "left" else fw / 2, yf, zc), root, hinge, "top", f"{n} door", (deg or {}).get(hinge, 105))
        else:
            for s in ("left", "right"): cc.door(ctx, "door_" + s, fw / 2 - G / 2, dh, color, ((-1 if s == "left" else 1) * fw / 2, yf, zc), root, s, "top", f"{n} {s} door", (deg or {}).get(s, 105))
    return root
