# How the parts fit together

What a model, a material, a layout and a behaviour have to look like so that the Blender side, the build and the app understand each other. The plan of the house is in `HOUSE.md` and `house.json`.

## 1. Folders
| Path | Content |
|---|---|
| `spec/` | the plan and this file |
| `blender/lib/` | shared helpers, `hl.py` (import as `import hl`) |
| `blender/assets/<pack>/<asset_id>.py` | one model per file |
| `blender/layout/<room_id>.py` | which models stand where |
| `materials/<pack>.json` | materials |
| `assets-src/<source>/<name>/` | downloaded surfaces, not in the repository (see CREDITS.md) |
| `build/` | generated: rooms, textures, baked light. Never edited by hand |
| `app/src/` | the app |
| `app/src/behaviors/<name>.js` | what an interactive thing does |

## 2. Asset module
```python
# blender/assets/kitchen/fridge_french.py
import hl
META = {"id": "fridge_french", "size": [0.91, 0.74, 1.78], "room": "f1_kitchen"}   # w (x), d (y), h (z)
def build(ctx):
    root = ctx.root("fridge_french")               # Empty at origin
    ...
    return root
```
- Origin: floor level (or mounting plane), centre of the footprint. Front faces -Y. Wall-mounted things: origin at the wall plane centre, front faces -Y. Counter-standing things: origin at their base.
- Real dimensions. Look up the real product class. Everything has bevels (no razor edges: 0.3-3 mm for metal and plastic, 1-4 mm for wood and stone), real thickness, gaps between panels, screws, seams, gaskets, hinges, feet, labels, cables where a real one has them.
- Shading: smooth with auto-smooth/weighted normals. No n-gon artefacts, no z-fighting, no floating parts, no intersecting shells that show.
- Triangle budget: hero appliance 20-60k, furniture 10-60k, small prop 0.5-6k (hero food/plants to 15k). Think of what a camera at 40 cm sees.
- UVs: `UVMap` in METRES (1 UV unit = 1 m on the surface; materials define their tile size in metres) unless the material is a unique image, then 0-1. Wood grain runs along the length of each board, per-board UV offset. Never create the lightmap UV yourself.
- Materials: only by name from `materials/*.json`, through `ctx.mat("oak_floor")`. Never build nodes in an asset file.
- Per-instance variety: `build(ctx, seed=0, **params)` where useful.
- Test: `node tools/bl.mjs blender/preview.py -- --asset kitchen/fridge_french [--view front|three|close|back|open] [--open 0..1]` writes `build/preview/<asset>_<view>.png` in a neutral daylight room set.

## 3. Interaction metadata: custom property `hs` (a JSON string) on objects
Set with `ctx.hs(obj, {...})`. Exported as glTF extras. A MOVING part is its own object whose ORIGIN is the pivot; its children move with it.

```jsonc
// joints (angles in degrees, distances in metres, axis in the object's LOCAL Blender axes)
{"joint":"hinge","axis":"z","min":0,"max":110,"name":"left door","feel":"fridge_door"}
{"joint":"slide","axis":"-y","min":0,"max":0.45,"name":"top drawer","feel":"drawer_soft"}
{"joint":"rotary","axis":"y","min":0,"max":270,"name":"front left burner","feel":"knob","detents":[0,90]}
{"joint":"press","axis":"-y","depth":0.003,"name":"start","feel":"button"}
{"joint":"toggle","axis":"x","min":-12,"max":12,"name":"light switch","feel":"switch","light":"f1_kitchen_main"}
// a loose physics object
{"prop":true,"mass":0.35,"mat":"ceramic","collider":"hull","breakable":true,"name":"dinner plate","holds":0.0}
// behaviours: free-form, handled by app/src/behaviors/<name>.js
{"behavior":"gas_burner","id":"fl"}
// points (Empties)
{"fx":"water_outlet"}   {"light":{"group":"fridge_l","type":"rect","size":[0.4,0.1],"watts":6,"kelvin":4000}}
{"seat":true}           {"socket":"key_front_door"}
```
- `feel` picks friction, damping, spring, latch and sound. Known: door_int, door_front, door_slider, fridge_door, freezer_drawer, oven_door, dishwasher_door, cabinet_soft, drawer_soft, drawer_old, window_sash, lever_handle, knob, knob_click, button, switch, faucet_lever, garage_door, lid, generic.
- `mat` (physics material) picks friction, restitution, density fallback, impact sound: wood, metal, metal_thin, glass, ceramic, plastic, rubber, fabric, paper, cardboard, stone, food_soft, food_hard, leather, foam, liquid_full.
- `collider` for props: box, sphere, cylinder, capsule, hull, compound (child objects named `col_*`).
- `hang: [x, y, z]` on a prop: it hangs on one nail or hook at this point (Blender axes of the asset, front towards -Y), swings when bumped, comes off when it is taken or hit hard. With `"tether": true` it is tied there: it swings to all sides for a long time and never comes off (a ball on a string).
- Static and jointed parts: add invisible collider children named `col_<n>` (box-shaped mesh, or convex mesh with `{"collider":"hull"}`). A drawer needs a bottom and 4 sides so things lie in it; a cupboard needs its shelves; a sink its basin; a bowl, pan or mug needs a compound so things can lie inside. `col_*` objects are not rendered or baked.
- Lights that can be switched belong to a light GROUP. One group = one lightmap contribution = one fader at runtime. Group ids: `<room>_main`, `<room>_accent`, plus appliance lights (small, realtime).

## 4. Layout module
```python
# blender/layout/f1_kitchen.py
def layout(ctx):
    ctx.place("kitchen/fridge_french", at=(2.175, 4.86, 0), rot=180, id="fridge")
    ctx.place("kitchen/plate_dinner", on="island", at=(...))
```
Rot is degrees about +Z. Give every instance a stable unique `id`. Place props at rest with 0.5 mm clearance, never intersecting. Think like a set dresser: groups, slight rotations, nothing aligned by accident.

## 5. Materials JSON
```jsonc
{"oak_floor": {"maps":{"col":"assets-src/polyhaven/.../col.jpg","nrm":"...","rough":"...","ao":"..."},
  "size":[1.2,1.2], "color":[1,1,1], "tint":[1,1,1], "rough":[0.35,0.6], "metal":0, "normal":1.0,
  "clearcoat":0.0, "clearcoatRough":0.1, "sheen":0, "ior":1.5, "type":"standard"}}
```
- `type`: standard | glass | mirror | emissive | fabric | water | screen | foliage | decal.
- `color` = flat base colour (sRGB 0-1) when there is no col map, else `tint` multiplies the map. `rough` = a number or [min,max] remap of the map. `normal` = strength. OpenGL normal maps (Y+).
- Real albedo values: white paint 0.80-0.85 sRGB-linear max, never 1.0. Black plastic about 0.03, never 0. Metals: measured F0.
- Surfaces are not perfect: roughness variation, faint smudges on glass and steel, soft edge wear, fabric fuzz, tiny dust. Subtle, never grunge.

## 6. Lighting model at runtime (so you know what matters)
- Static geometry: Cycles-baked lightmaps, one atlas per room: `sky` (sky light + bounced sun) and one per light group. Direct sun is a realtime shadow map with soft edges. So never bake or fake light into albedo.
- Moving parts are baked at rest (doors closed, drawers closed, interior room doors in the layout's rest angle) and blend to probe light when they move. Props are lit by probes + reflections + ambient occlusion.
- Reflections: box-projected probe per room. Mirrors: planar.

## 7. Behaviours (`app/src/behaviors/<name>.js`)
```js
export default {
  name: 'gas_burner',
  setup(node, hs, sys) { /* sys: {scene, physics, audio, fx, lights, state, input, THREE, RAPIER} */ },
  update(dt) {},
  interact(kind, ev) {}      // 'press' | 'release' | 'drag' | 'use'
}
```
The exact engine API is in `app/README.md`. No behaviour may throw when a part is missing.

## 8. Quality test before you call anything done
1. Put your render next to a real photo of the same object. Name 5 differences. Fix them. Repeat until the differences are matters of taste.
2. Close-up at 40 cm: still real? Edges, seams, thickness, materials.
3. Open every door and drawer in the preview (`--open 1`): interior modelled, nothing intersects.
