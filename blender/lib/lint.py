"""Checks one built asset against spec/CONTRACT.md. Returns a list of plain sentences (empty = fine)."""
import json, math
import hl

JOINTS = {"hinge", "slide", "rotary", "press", "toggle"}
FEELS = {"door_int", "door_front", "door_slider", "fridge_door", "freezer_drawer", "oven_door", "dishwasher_door", "cabinet_soft", "drawer_soft", "drawer_old", "window_sash", "lever_handle", "knob", "knob_click", "button", "switch", "faucet_lever", "garage_door", "lid", "generic"}
PHYS = {"wood", "metal", "metal_thin", "glass", "ceramic", "plastic", "rubber", "fabric", "paper", "cardboard", "stone", "food_soft", "food_hard", "leather", "foam", "liquid_full"}
COLLIDERS = {"box", "sphere", "cylinder", "capsule", "hull", "compound"}

def check(root, defs=None):
    out = []
    for o in hl.walk(root):
        n = o.name
        if "hs" in o:
            try: h = json.loads(o["hs"])
            except Exception as e: out.append(f"{n}: hs is not valid JSON ({e})"); continue
            if not isinstance(h, dict): out.append(f"{n}: hs must be a JSON object"); continue
            j = h.get("joint")
            if j is not None:
                if j not in JOINTS: out.append(f"{n}: unknown joint {j!r}")
                if h.get("axis", "z") not in hl.AX: out.append(f"{n}: unknown axis {h.get('axis')!r}")
                if j in ("hinge", "slide", "rotary", "toggle") and not h.get("max", 0) > h.get("min", 0): out.append(f"{n}: joint range is empty")
                if j == "slide" and h.get("max", 0) > 6: out.append(f"{n}: slide range {h['max']} m, metres expected")
                if h.get("feel", "generic") not in FEELS: out.append(f"{n}: unknown feel {h.get('feel')!r}")
            if h.get("prop"):
                if h.get("mat") not in PHYS: out.append(f"{n}: physics material {h.get('mat')!r} is not in the contract")
                if h.get("collider", "hull") not in COLLIDERS: out.append(f"{n}: unknown collider {h.get('collider')!r}")
                if not 0 < h.get("mass", 0) < 500: out.append(f"{n}: mass {h.get('mass')!r}")
                if h.get("collider") == "compound" and not any(c.name.startswith("col_") for c in hl.walk(o)): out.append(f"{n}: compound collider without col_ children")
        if n.startswith("col_"): continue
        if o.type not in ("MESH", "EMPTY"): out.append(f"{n}: type {o.type} is not exported, convert it to a mesh"); continue
        if o.type != "MESH": continue
        if len(o.modifiers): out.append(f"{n}: modifiers left, use hl.apply_mods")
        if not len(o.data.polygons): out.append(f"{n}: empty mesh"); continue
        if not o.data.materials or any(m is None for m in o.data.materials): out.append(f"{n}: no material")
        elif defs is not None:
            bad = [m.name for m in o.data.materials if m.name not in defs]
            if bad: out.append(f"{n}: unknown material {bad}")
        if "UVMap" not in o.data.uv_layers: out.append(f"{n}: no UVMap")
        s = o.scale
        if min(s) <= 0: out.append(f"{n}: negative or zero scale {tuple(s)}")
        elif max(s) / min(s) > 1.001 and len(o.children): out.append(f"{n}: non-uniform scale on a parent, apply it to the mesh")
    return out
