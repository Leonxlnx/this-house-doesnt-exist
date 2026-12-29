# App: engine structure and API

three.js (WebGL2, `WebGLRenderer`) + Rapier (`@dimforge/rapier3d-compat`) + Vite. No framework. ES modules, plain JavaScript with JSDoc. Dev server: http://localhost:5190 (`npm run dev` in `app/`).
Target machine: Radeon 780M (integrated), 1080p at 60 fps on "high", a still camera refines to reference quality by accumulation.

## Coordinates
three.js Y up. Blender (x, y, z) = three (x, z, -y). The glTF exporter converts geometry and node transforms. `hs` metadata keeps BLENDER local axes; `src/core/axes.js` converts: x→(1,0,0), y→(0,0,-1), z→(0,1,0), and negatives. Never convert by hand anywhere else.

## Files
| Folder | Content |
|---|---|
| `src/main.js`, `src/core/` | boot, fixed-step loop, `sys`, state, events, axes, quality levels, debug API |
| `src/render/` | renderer, sun + soft shadows, sky, exposure, tone mapping, AO, TAA/accumulation, reflections, planar mirrors |
| `src/world/` | manifest loader, materials from `build/materials.json`, lightmap mixing, light probes, room visibility |
| `src/physics/` | Rapier world, colliders, joints and `feel` table, props, breakage, player controller |
| `src/interact/` | aiming, prompts, use/drag/grab/throw/inspect, behaviour registry |
| `src/fx/` | running water, filling liquids, flames, steam, smoke, sparks, bubbles, cloth |
| `src/audio/` | impact synthesis, loops, samples, room acoustics |
| `src/ui/` | crosshair dot, prompt, settings sheet, help |
| `src/behaviors/` | one file per behaviour, owned by the lane that owns the asset; auto-registered with `import.meta.glob` |

## Build output the app loads (`build/`, served as `/build/`)
```
build/manifest.json   { rooms: [{ id, level, aabb, glb, lightmaps: { sky: "lm/<room>_sky.ktx2", groups: { "<group>": "lm/..." } }, lmScale: { sky: 8, ... }, probes: "probes/<room>.json", portals: ["<room>", ...] }],
                        materials: "materials.json", sky: { hdr, sunColor, sunIntensity, toSun }, spawn: {...} }
build/rooms/<room>.glb   static geometry merged per material (second UV set = lightmap), jointed parts, props as instances. Material NAMES only.
build/materials.json     { "<name>": { type, col, nrm, orm, emit, size, tint, color, rough, metal, normal, clearcoat, sheen, ... } } with texture paths to KTX2
```
Node `extras`: `{ id, asset, hs }`, where `hs` is the JSON string from CONTRACT.md section 3. Collider nodes are named `col_*` (never rendered).
Lightmap encoding: 8-bit, `linear = (rgb^2) * lmScale`. Physical units: irradiance / pi, so `diffuse = albedo * lm`.

## `sys`: what every module and behaviour gets
```js
sys.THREE, sys.RAPIER, sys.scene, sys.camera, sys.renderer
sys.time                    // seconds of simulation, sys.dt, sys.frame
sys.quality                 // 'low' | 'medium' | 'high' | 'ultra'
sys.find(id)                // Object3D by instance id
sys.byBehavior(name)        // array of behaviour instances
sys.state.get(key, def) / set(key, value)      // saved in localStorage
sys.events.on(name, fn) / emit(name, data)     // returns an unsubscribe function

sys.joints.of(node)         // Joint or null
  joint.value, joint.min, joint.max, joint.open01          // degrees or metres
  joint.target(v, {speed})   joint.set(v)                  // drive with a motor / jump
  joint.lock(reason)  joint.unlock()  joint.locked
  joint.on('change'|'open'|'close'|'press'|'release'|'detent', fn)

sys.physics.world
sys.physics.body(node)      // RigidBody of a prop or jointed part
sys.physics.raycast(origin, dir, max, {exclude}) // {node, point, normal, distance, body} or null
sys.physics.spawn(assetId, position, quaternion) // new prop at runtime (from an asset already loaded)
sys.physics.remove(node)
sys.physics.contacts(node, fn)   // fn({other, impulse, point, normal})
sys.grab.held               // node in hand or null

sys.lights.group(id)        // {level, set(level, fadeSeconds), toggle(), on}   -> drives a lightmap group + emissive materials + probes
sys.lights.small(node, {type:'rect'|'point'|'spot', watts, kelvin, size, group})  // small realtime light, returns {set(level)}

sys.fx.water({from: node, radius, flow, until: 'sink'|'floor'|y, onHit})  -> handle {flow, stop()}
sys.fx.basin(node, {shape, max, drain})      // rising water level, {level, open, add(litres)}
sys.fx.liquid(node, {capacity, level, color, opacity, viscosity})   // liquid inside a container: tilts, sloshes, pours when tilted; {level, pourInto}
sys.fx.flame({at: node, ring: r, count, height})   -> {level}
sys.fx.steam({at: node, rate, size})               -> {rate}
sys.fx.sparks, sys.fx.splash, sys.fx.crumbs

sys.audio.play(name, {at: node|Vector3, gain, rate})
sys.audio.loop(name, {at, gain, rate}) -> {gain, rate, stop()}
sys.audio.impact(matA, matB, impulse, position)    // called by physics automatically
sys.audio.tone / sys.audio.noise                   // building blocks for custom synthesis, see src/audio/README.md

sys.player.position, sys.player.teleport(pos, yaw, pitch), sys.player.seat(node) / stand()
sys.screen(node, w, h, draw)   // canvas texture on a 'screen' material; draw(ctx2d, t) at up to 30 Hz, only while visible
```

## Behaviour file
```js
export default {
  name: 'gas_burner',
  setup(node, hs, sys) { this.node = node; ... },   // `this` is a fresh object per node
  update(dt) {},                                     // every frame while the room is active
  fixed(dt) {},                                      // optional, every physics step (1/120 s)
  interact(kind, ev) { return true },                // 'use' | 'press' | 'release' | 'drag'; ev = {point, normal, dx, dy, held}
  prompt() { return 'Turn on burner' }               // short, sentence case, or null
}
```
Rules: never throw when a part is missing, never allocate per frame, no global state, all numbers in SI units.

## Controls
| | mouse and keyboard | gamepad |
|---|---|---|
| look, walk | mouse (or I J K L), W A S D, Shift faster | right stick, left stick, L3 faster |
| use, open, take | click or E | A |
| pull, slide, turn by hand | hold the left button (or U) and move: doors and drawers follow the hand | hold RT |
| put down | click; on a drawer, tray or slide too | RT |
| throw, or use the tool in the hand | right button (or O), hold to throw farther | B |
| nearer and farther | wheel | D-pad up, down |
| turn what is held | hold R and move | LT |
| look at it closely | Q | R3 |
| break, tear or pop it | hold B | D-pad left |
| jump and climb, crouch, lean | Space, C or Ctrl, Z and X | X, LB, D-pad |
| flashlight | F | Y |
| all that can be done now | hold Tab | View |
| time of day, photo, help, menu | T, P, H, Esc | menu |

The words for keys live in `src/ui/keys.js`, the help page in `src/ui/sheets.js`. Touch: buttons with their own words. A behaviour that needs a letter for itself (calculator, office computer) takes it with `sys.input.capture`.

## Debug API (used by tests and stills)
```js
await window.__house.ready
__house.view({pos:[x,y,z], target:[x,y,z], fov, room})      // BLENDER coordinates, metres
__house.converge(frames)                                    // accumulate for a clean still
__house.step(seconds)                                       // deterministic simulation without wall clock
__house.use(id | {ray}) ; __house.joint(id|name, value01) ; __house.press(id, seconds)
__house.group(id, level) ; __house.time('morning'|'afternoon'|'evening'|'night')
__house.stats()                                             // fps, ms, draw calls, triangles, textures MB, bodies
__house.errors                                              // collected runtime errors
```
Stills: `node tools/shot.mjs --shot S01 --out cook/stills/r01/S01.png` (presets in `cook/shots.json`) or `--pos x,y,z --target x,y,z --fov 65 --res 1600x900`.
