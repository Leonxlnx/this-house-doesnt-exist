# From sources to the app

```
spec/house.json ──┐
blender/shell/*   ├─ assemble.py ─ build/scene/<room>.{blend,json,bin,bake.npz} ─┬─ pack.mjs ─ build/rooms/<room>.glb, build/manifest.json
blender/layout/*  │                                                              ├─ bake.py  ─ build/lm/raw/<room>_<group>.npy, build/probes/<room>.json
blender/assets/*  ┘                                                              └─ still.py ─ build/stills/*.png (Cycles reference)
```

One command does all of it and skips what has not changed:

```
node tools/build.mjs --rooms f1_kitchen,f1_foyer            64 samples per light map
node tools/build.mjs --rooms f1_kitchen --no-bake           geometry only (minutes, not hours)
node tools/build.mjs --final                                128 samples (they are added to the 64 that are there)
```

It can be stopped at any time. Every finished map and room is on disk at once, the next run goes on from there.

A Blender start takes 2 to 5 minutes on this machine. Keep one open while you work, `build.mjs` uses it too:

```
node tools/bl.mjs --long --timeout 7000 blender/scene/worker.py -- --idle 40      (leaves by itself after 40 idle minutes)
node tools/job.mjs blender/scene/assemble.py -- --rooms f1_kitchen                any script of this folder, edits are picked up
node tools/again.mjs blender/scene/bake.py -- --rooms f1_kitchen                  the same for hours: starts a worker when none is open and goes on after its time limit
node tools/job.mjs stop                                                           ends the job that is running, after its bake pass
node tools/job.mjs quit                                                           ends the worker
```

## Stages by hand
| Stage | Command | Writes |
|---|---|---|
| assemble | `node tools/bl.mjs --timeout 1800 blender/scene/assemble.py -- --rooms a,b --lm 1024` | `build/scene/*`, `build/scene/<room>.report.json` (missing assets, unknown materials, broken modules). |
| textures | `node tools/textures.mjs` | `build/materials.json`, `build/tex/` (see the head of the tool) |
| pack | `node blender/scene/pack.mjs` | `build/rooms/*.glb`, `build/manifest.json`. No Blender needed. `--rooms none`: light maps and manifest only |
| bake | `node tools/again.mjs blender/scene/bake.py -- --rooms a,b --spp 128` | `build/lm/`, `build/probes/`. `--groups sky` daylight only, `main` also the main lamps of the room, `auto` (default) all, at most 4 lamp groups. `--clean`: no new samples, only the clean-up again |
| check | `node tools/job.mjs blender/scene/check_light.py -- --rooms a` | prints seams, bad values, overlaps, probe levels |
| still | `node tools/bl.mjs --timeout 1800 blender/scene/still.py -- --shot S01` or `--pos x,y,z --target x,y,z` (fov = angle of the longer side, as in tools/shot.mjs) | `build/stills/` |
| logic test | `"C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -B blender/scene/test_logic.py` | borders, carried samples, window views, clean-up on made-up rooms. No Blender, a few seconds |

`--fresh` rebuilds all assets (needed after a change in `lib/hl.py`, which is not part of the cache key), `--force` ignores the hashes of a stage.

## Layouts
`blender/layout/<room>.py` with `layout(ctx)`. `ctx.place(asset, at, rot, id, on=None, scale=None, open=None, params={}, seed=None)`:
- `at` in world metres, `rot` in degrees about +Z or `(x, y, z)`. With `on="<id>"` both are relative to that instance.
- `open`: 0..1 or `{"left door": 0.6}` sets the rest pose. The joint limits in the export move along, so joint value 0 stays the pose in the file and `open01` still means closed at 0.
- An asset that is missing or throws is listed in the report and left out.

## What becomes what
- Root of an instance: a node with `extras {id, asset, hs}`.
- Everything with `hs` or `id` stays a node of its own (joints, props, tagged parts, empties). Plain children move into it.
- All other meshes are merged into one static mesh per material and light group (outdoors also per 9 m cell).
- `col_*` objects: nodes without material, position only.
- Shell objects carry `obj["room"]`. An opening gets its id from `spec/house.json`.
- Emissive meshes follow `obj["group"]` / `hs.group`, else the group of a light in the same asset.
- `visible_shadow = False` becomes `castShadow: false` on the mesh.

## Lightmaps
`lightmap.py` explains the charts. Texels per metre: walls, floors and furniture 80 to 120, ceilings 48, house front 30, roof 16, site 14, scaled down together when they do not fit (see `scale` in the report). Glass, mirrors, screens, lamps, leaves and props have no lightmap, the app lights them with the probes. `obj["lm_planar"] = 1` projects an object from above as one sheet (shingles).

Who gets texels (`seen.py`): surfaces that a person in the room can see with all doors closed get the full density. Surfaces that only show when something is open (cupboards, behind the sofa) get 16 texels per metre. What nobody ever sees (cabinet backs, sides that touch) points to one dark spot in the lower left corner of the atlas.

The map holds irradiance / pi. `bake.py` keeps it as half floats (`build/lm/raw/*.npy`), `pack.mjs` turns it into BC6H (`build/lm/*.bc6`, `tools/lightmap_pack.mjs`). The PNGs in `build/lm/` are only for looking (`rgb = sqrt(value / scale)`). The sun itself is not in it, only its bounce.

**Bakes add up.** Every pass of 32 samples is stored at once in `build/lm/raw/<room>_<group>_noisy.npz`. A run with a larger `--spp` goes on where the last one stopped, a power cut costs one pass. After 64, 128, 256 ... samples the map is cleaned, written and packed for the app. A changed material does not start a new bake; use `--force` when a large surface got another colour.

**A room that changes keeps its light** (`carry.py`). When `assemble.py` writes a new atlas (`bake_id` in `scenelib.py`), the old maps move over, triangle by triangle; new surfaces take the light around them. Such maps carry `"moved": true` in `build/lm/<room>.json` and `moved: ["sky"]` in the manifest: fine to walk through, not to be judged. The samples move as well, except within about 0.6 m of anything that is new or gone, and count three quarters. `bake.py` counts `--spp` from zero again, but the untouched parts start with what they had.

**Samples belong to a garden.** The samples of a room know what its windows showed when they were taken (`view`). After a visible change outdoors `bake.py` throws them away instead of mixing two gardens, and names the open rooms that still have the light of the old one: bake rooms that are open to each other in one go.

**Borders** (`borders.py`): kitchen, dining and living share walls, floor and ceiling. `bake.py` keeps every cleaned map as `raw/<room>_<group>_clean.npy`; the map for the app is that one, drawn over 40 cm to the common middle with the neighbour (floor only through a cased opening). Steps of more than 60 % are left alone: then something else is wrong.

**Mouldings** (`lightmap.py`, `_strips`): crown, casings and rails are one chart along their length, seen from their middle direction. As single facets they would be one or two texels wide, and every facet would keep its own noise.

**Daylight** (`daylight.py`): rooms are not lit by the sky itself, because hardly any ray finds the windows. Every window cell gets a glowing sheet just outside the glass that shows the measured view (a small panorama, kept in `build/lm/raw/view_*.npz` until more than 0.05 sr of it is new, gone or has another colour), and the patches of sun on floors and counters glow with what they throw back. Compared with real sky and sun in the dining room: within 10 % everywhere. Outdoors sky and sun shine directly.

`bake.py` works on a white copy of the surfaces that floats 0.2 mm above them and that no ray can see, so varnish and metal do not disturb the result while the real materials do the bouncing. What it does with moving things:
- Doors and drawers are baked at rest. Surfaces that only show behind them are baked without them, otherwise every cupboard would be black inside. The hidden sides of the doors themselves need no light: the app fades moved parts to the probes.
- Glossy and varnished materials bounce light as plain matt ones with their mean colour (`flat_material`), which halves the noise and the time to load.
- Texels that lie inside of a solid (wall behind a casing, floor under a cabinet) are found with rays along the normal (`inside.py`) and filled from their neighbours, else every casing gets a dirty rim. That needs closed solids with outward normals. An open sheet is fine as long as nothing lies flush on it from behind.
- Props below 3 kg are left out: they get carried around, and no shadow of them may stay behind. Heavier ones (chairs, floor lamps) cast their soft shadow.
- Probes: `probes.py`, a grid of 0.8 m, baked in the same run. Those inside furniture come out dark and are repaired by the app.

**Cleaning** (`clean.py`): the samples are kept as two halves, their difference measures the noise. The denoiser keeps edges and contact shadows, a wide filter along the charts takes the soft blotches out of walls and does less by itself when there is less noise. Two numbers per map in the log and in `build/lm/<room>.json`: `noise` (what is left, relative to the light) and `blotches` (0.05 to 0.4 m large, on the largest empty walls; below 0.015 is good). After a change in `clean.py` raise `FINISH` in `bake.py` and run it with `--clean`: takes a minute per map.

## Light units
- Sun and sky come from `spec/sky.json` (made by `tools/sky_make.mjs`): sun 4.2 on a facing surface, open sky about 1.45 on level ground. The manifest repeats them under `sky`. Without that file `scenelib.sky_facts()` measures the Poly Haven photo itself.
- Lamps: `hs.light.watts` are electrical watts of an LED (100 lm each). In the bake 1 W = 0.04 Blender watts (`LAMP` in `scenelib.py`, `lampScale` in the manifest). That is several times too bright against the sun, on purpose: a phone's night mode does the same, and the picture stays within the exposure range of the app.
- Rect lights shine along local -Z.
