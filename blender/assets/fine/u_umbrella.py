"""The market umbrella of the patio (outside/yard_umbrella, same parts, same behaviour) with a canopy of oatmeal canvas instead of brick red (STYLE.md: the red was the strongest colour in every window of the ground floor), and with a pole that stands straight."""
import hl
META = {"id": "u_umbrella", "size": [2.64, 2.64, 2.55], "room": "ext_yard"}

def build(ctx, seed=0, open=1.0, tilt=(0.4, 0.2), cloth="u_canopy"):
    root = hl.load_asset("outside/yard_umbrella").build(ctx, seed=seed, open=open, tilt=tilt); m = ctx.mat(cloth)
    for o in hl.walk(root):
        if o.type == "MESH" and o.name.startswith("yard_umbrella_canopy"):
            for s in o.material_slots:
                if s.material and s.material.name.startswith("yard_canopy"): s.material = m
    _housing(root); return root

def _housing(root, z0=0.930, dz=-0.062):
    """The housing of the crank sat 62 mm over its handle, which hung in the air (clash_out): down to it, with its collider."""
    mast = next((o for o in hl.walk(root) if o.name.startswith("yard_umbrella_mast")), None)
    if mast is None: return
    for o in mast.children:
        if o.type != "MESH": continue
        base = o.location.z; near = [v for v in o.data.vertices if abs(v.co.z + base - z0) < 0.056]
        if o.name.startswith("yard_umbrella_pole"):
            if near and max(v.co.z + base for v in near) > z0 + 0.040:          # only the old housing (up to 0.98); since 26 Dec 22:19 the asset itself has it right
                for v in near: v.co.z += dz          # the pole itself has corners only at its ends
        elif near and len(near) == len(o.data.vertices): o.location.z += dz          # its collider
