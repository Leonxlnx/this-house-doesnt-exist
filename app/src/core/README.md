# Core and world: how the modules plug in

Read `app/README.md` first (the `sys` object). This file adds the exact lifecycle, who fills which part of `sys`, and the world, material and visibility API.

## 1. A module
`src/{render,physics,interact,fx,audio,ui}/index.js` exports a create function (`createRender`, `createPhysics`, `createInteract`, `createFx`, `createAudio`, `createUi`). A default export works too. It may be async.

```js
export async function createPhysics(sys) {
  // sys.RAPIER is initialised. Fill sys yourself (sys.physics = ..., sys.joints = ..., sys.player = ...) or return those keys:
  return {
    joints, player,                 // copied to sys.joints / sys.player when they are still the empty stubs
    roomLoaded(room) {},            // every room, also the ones loaded before this module existed (replayed)
    roomUnloaded(room) {},
    fixed(h) {},                    // every physics step, h = 1/120 s
    update(dt, alpha) {},           // every frame after the steps. alpha 0..1 = how far between the last two steps (interpolate with it)
    late(dt, alpha) {},             // after ALL updates and after the camera is final, matrixWorld is up to date
    resize(w, h, dpr) {},
    quality(level, settings) {},    // quality changed, see src/core/quality.js
  };
}
```
All hooks are optional, and all are called inside try/catch: a throwing hook is logged once in `__house.errors` and the rest of the frame goes on.

Order of creation: render, world (loader), physics, interact, fx, audio, ui.
Order of one frame:
```
input.begin
  0..8 x  interact.fixed, physics.fixed (steps the Rapier world), fx.fixed, audio.fixed
physics.update (interpolated transforms, player, camera), interact.update, fx.update, audio.update, ui.update
debug camera override, scene.updateMatrixWorld
world.late (visibility, light faders, probes, batches), then late() of all modules
render.render(dt, alpha)
input.end
```
`interact` drives the behaviours: their `fixed` in `interact.fixed`, their `update` in `interact.update`.

### Extra methods the core calls when a module has them
| Module | Method | Used by |
|---|---|---|
| render | sets `sys.renderer`, or returns `{ renderer }` | everything |
| render | `render(dt, alpha)` | the frame |
| render | `converge(frames)` (may be async) | `__house.converge`, stills. Without it the core renders `frames` frames with dt = 0 |
| render | `time(preset, seconds)` | `__house.time`; the event `time` is sent as well |
| interact | `use(node, {point, normal})`, `press(node, seconds)` | `__house.use`, `__house.press` |
| physics | `player.enabled` | false while the debug camera is on |
| any | `stats()` returning a flat object | merged into `__house.stats()` as `<module>.<key>` |

A missing module leaves a silent stub in `sys` (every method exists, does nothing and returns a harmless handle), so nobody has to test for undefined.

## 2. Extra parts of `sys`
```js
sys.fixedDt                       // 1/120
sys.paused                        // true in shot mode: time only moves through __house.step
sys.shot                          // page opened with ?shot=1 (stills): no loading screen, no UI, no pointer lock
sys.params                        // URLSearchParams of the page
sys.canvas, sys.uiRoot            // <canvas id="view">, <div id="ui">
sys.settings                      // numbers of the current quality level (src/core/quality.js)
sys.axes                          // axis('-y') -> Vector3 in three axes; toThree([x,y,z]); toBlender(v); src/core/axes.js
sys.hs(node)                      // parsed hs object of a node (cached, never null)
sys.input                         // src/core/input.js: down('KeyW'), pressed('KeyE'), released(..), button(0), dx, dy, wheel, move{x,y}, look{x,y}, locked, lock(), unlock(), enabled
sys.report(where, error)          // log a problem without throwing
sys.world                         // section 3
```
Events (`sys.events`): `ready`, `room` (room), `room:unload`, `quality` ({level, settings}), `time` ({preset, seconds}), `light` ({id, level}), `load` ({loaded, total}), `resize` ({w, h, dpr}), `player:room` ({room, from}).

## 3. World
```js
sys.world.rooms                   // Map id -> room {id, level, aabb: Box3 (three axes), group: Object3D, entities: [...], loaded (in the scene), ready (every module knows it), exterior}
room.entities                     // [{node, id, asset, hs, room}] every node with an id or hs, including the col_* children's parents
room.colliders                    // [node] all col_* nodes (never rendered; geometry and hs {"collider":"hull"} available)
sys.world.onRoom(fn)              // fn(room) for every loaded room, now and later. Same as the roomLoaded hook. Either may be a generator (function*): every yield is a place where the rest may wait for the next picture
sys.world.roomAt(vec3)            // room id or null (outside)
sys.world.current                 // room id the camera is in, or null
sys.world.spawn(assetId, parent?) // clone of an asset already loaded (physics.spawn uses this, then adds the body)
sys.world.find(query)             // id, 'instance/part', node name, or hs.name
sys.world.adopt(node)             // give a node built by code world lighting (probes) and culling
sys.world.release(node)           // undo adopt / forget a removed node
sys.world.touch(node)             // look at this node in the next frame (room, light, batch). Rarely needed: anything whose pose changes is noticed by itself
```
- **Hide things with `node.visible`.** `mesh.intersectsFrustum` of world meshes belongs to the visibility system: it answers no for culled meshes in the camera pass and for meshes that are drawn by a batch in every pass.
- **Batches**: resting, repeated props are drawn by `BatchedMesh`. The original `Mesh` stays in the scene graph (`mesh.hsRec.batched`) and takes over by itself: in the same frame when it moves or its `visible` changes, within four frames when its `material` changes. Behaviours do not have to know.
- **Resting things cost no matrix work** (`src/world/pose.js`): a node is computed again when its position, quaternion, scale or parent changed, or something above it. Write those as usual. Whoever writes `node.matrix` itself needs `matrixAutoUpdate = false` and `matrixWorldNeedsUpdate = true`, as in plain three.js. Nodes of the build without id, hs or asset have `matrixAutoUpdate = false`: call `updateMatrix()` after moving one. `node.hsTick` goes up whenever its `matrixWorld` was computed again.
- **Rooms out of sight sleep**: their nodes are looked at in every eighth frame, all of them again as soon as something moves there, and at once when the room comes into view. `matrixWorld` read directly can be that old; `getWorldPosition`, `localToWorld` and `updateWorldMatrix(true, false)` are always right. A thing that was carried out of its room stays awake.
- **Loading in portions** (`src/world/work.js`): a room is prepared by generators that get 1.5 to 6 ms per picture while somebody walks around, and send nothing new to the card before it has taken in the last portion. Long jobs of other modules can use it too: `await sys.world.work.run(function* () { ...; yield; ... }())`. A `roomLoaded` hook runs in one piece, each module in a frame of its own: keep it short.
  `run(gen, seen)`: seen is a function or a boolean, jobs of rooms one can see go before the others, a job that has begun stays first. `work.idle(gen, seen)`: work whose result may come some seconds later (render/wear.js: the dust field of a room). It only runs when no room is on its way, at most 3 ms per picture.
- Before a room is shown, its shaders are built and everything in it is drawn once into one pixel (`src/world/warmup.js`), so opening a door costs nothing.
- **Never `Object.create(mesh)`** (or any other object that is read in every frame): the browser stores the prototype of another object in a way that makes every access to it up to 50 times slower, for the rest of the session. Take a flat copy: `Object.assign(Object.create(Object.getPrototypeOf(mesh)), mesh)`.
- Arrays of vectors in uniforms (`src/world/uniforms.js`) are only sent again when a value changed, per shader. Nothing to do for other modules: change the vectors in place or replace the array as usual.
- The production build does not read shader logs (`renderer.debug.checkShaderErrors`), so look for shader errors on the dev server.
- `sys.screen(node, w, h, draw)` gives that one object its own screen material.

### Build files: conventions the loader assumes
- Everything in JSON is in BLENDER axes and metres (aabb as `[[minx,miny,minz],[maxx,maxy,maxz]]` or 6 numbers, probe origin, spawn). GLBs are glTF as exported (Y up).
- `probes/<room>.json`: `{origin:[x,y,z], step: 0.6 | [sx,sy,sz], count:[nx,ny,nz], sh:[...], axes:"blender", kind:"radiance"}`. Flat or nested array, x fastest, then y, then z. 9 real SH coefficients in the usual order (00, 1-1, 10, 11, 2-2, 2-1, 20, 21, 22), each r g b. `kind:"radiance"` = projection of incoming radiance (the shader convolves); `"irradiance"` = already convolved and divided by pi. Optional `groups: {"<group>": [...]}` = the same grid with only that light group on; `sh` is then sky only.
- Lightmaps, two kinds: `.bc6` from `tools/lightmap_pack.mjs` = linear HDR values, 1 byte per texel, no scale (use this one); a picture (`.png`, `.webp`, `.ktx2`) = `linear = rgb^2 * lmScale`, which shows steps on walls when the scale is large. All group maps of one room must have the same kind and size, at most 4 groups. `lmScale` keys: `sky` and the group ids (or `groups: {...}`).
- A room without `lightmaps` or `probes` still loads: it gets an even dim light, and its lamps are small real lights.
- `lampScale`: scene units per electrical watt of a lamp (`hs.light.watts`), used by `sys.lights.small`.
- One id twice is an error, except for a frame and its moving leaf (`door_front`): `sys.find` then returns the part that has `hs`.
- Emissive meshes (bulbs, shades): node extras `group` or `hs.group` names the light group; otherwise the group of a `light` empty in the same asset; otherwise always on.
- Texture packing: `orm` = R ambient occlusion, G roughness, B metalness.

### Lights
```js
sys.lights.group(id)   // {level, set(level, fadeSeconds), toggle(), on, watts, small: [...]}; unknown ids are created on first use
sys.lights.sky         // {level, tint:[r,g,b]} of the baked daylight, driven by the time preset
sys.lights.small(node, {type, watts, kelvin, size, group, range, shadow}) // {set(level), level, light, remove()}
```
Small lights share a fixed pool of real lights (no shader recompiles): the ones that matter most for the camera get a slot, with a short fade. `watts` are electrical watts of an LED (100 lm each), as in `hs.light`.
Every `light` empty of the build whose group is in no lightmap (fridge, oven, range hood) has its small light from the start and follows its group: a behaviour only calls `sys.lights.group('fridge_l').set(1)`. `sys.lights.small(node, ...)` on such an empty replaces the automatic light.

## 4. Materials (for the render and fx modules)
`sys.world.materials`:
```js
get(name, {mode, light, group})   // mode 'lm' (lightmap) | 'probe' | 'env', light: sys.lights.rooms.get(room id). Variants of one name share textures and program
def(name)                         // the resolved definition
each(fn) / onMaterial(fn)         // fn(material, {name, type, mode, room, def}); onMaterial also runs for future ones. Use it to set envMap per room
addPatch({id, order, uniforms, vertex(src, m) , fragment(src, m), defines(m)})  // compose shader changes, see below. Register in createRender, before materials exist (later works too, it recompiles)
refresh()                         // recompile all
```
Every world material is a `MeshPhysicalMaterial` or `MeshStandardMaterial` with one `onBeforeCompile` that runs all patches in `order` (world lighting = 0). Never overwrite `onBeforeCompile` of a world material, add a patch. After the world patch the fragment shader has these globals, valid from `#include <lights_fragment_maps>` on:
```glsl
vec3 hsIrr;        // incoming diffuse light / pi from lightmap or probes (sky + groups), before AO
float hsAO;        // material ambient occlusion (from orm.r)
varying vec3 vHsW; // world position
```
Useful anchors that stay in the source: `// @hs:specular` (after `radiance` has been filled, before RE_IndirectSpecular), `// @hs:ao` (multiply `hsScreenAO` here, a float that starts at 1), `// @hs:out` (just before tone mapping).
Environment maps only give specular light on 'lm' and 'probe' materials; the diffuse part comes from the bake.

## 5. Visibility
`sys.world.visibility`:
```js
apply(camera)            // portal + frustum + occlusion culling for this camera (the core calls it for sys.camera in world.late)
apply(camera, {all:true})// frustum only, no portals: use it for sun shadow passes, mirrors behind the viewer, cube captures
restore()                // back to the result for sys.camera
visibleRooms             // Set of room ids, visibleOutside: boolean
```
Mirror and probe cameras: `apply(cam)`, render, `restore()`.
Things of one room that hang in another one (the upper stairs belong to `f2_hall` and hang in the foyer) stand as boxes in `Plan.hanging` (`world/plan.js`): their room is drawn whenever the box is in view. `node cook/lanes/A/tests/strays.mjs <room>` finds such geometry, `node app/test/visibility.test.mjs` checks who sees what. An opening that leads into two rooms (foyer to dining and kitchen) becomes two portals with the same id, so never look a portal up by id alone.
A room without a bake gets an even stand-in light as strong as the baked rooms have on average (`dimVolume` in `world/index.js`). While no room of the manifest says `"ground": true` (`pack.mjs` writes it for an outdoor room with a material named *lawn* or *turf*), `world/standin.js` lays a plain lawn round the house.
During `renderer.render(sys.scene, camera)` the scene hands out a flat list of what is to be drawn instead of the tree (`scene.onBeforeRender` and `onAfterRender` belong to the visibility system). `visibility.direct = true` draws the tree as it is.

## 6. Debug and stills
`__house` as in `app/README.md`, plus: `__house.sys`, `__house.play()`, `__house.pause()`, `__house.frame()`, `__house.loadAll()`, `__house.list(filter)`, `__house.visible()`, `__house.gpu(frames)` (GPU time if the browser has timer queries), `__house.walk()` (leave the debug camera).
URL parameters: `?shot=1`, `?quality=high`, `?synthetic=1` (force the test world), `?room=f1_kitchen`, `?rooms=a,b` (load only these), `?no=audio,ui` (skip modules; `?no=damage` leaves out physics/damage.js, `?no=wear` render/wear.js), `?crowd=0` (without world/crowd.js: bundled small things, naps), `?nobatch`, `?noocc`, `?time=evening`; synthetic world: `?crowd=3000` (that many extra things), `?rays=16` (bake its light in the page, slow and noisy; the good files come from `node cook/lanes/A/tests/bake_synthetic.mjs 200`).
`__house.boot`: milliseconds since the page was opened, per step of the start.

### tools/shot.mjs
Stills, measurements and scripted tests on the real GPU, one browser at a time. `node tools/shot.mjs --help` lists everything. A start costs 15 to 60 s, so put many pictures into one call (`--shot a,b,c`) or write a script:
```js
// node tools/shot.mjs --synthetic --script mytest.mjs
export default async ({ still, house, evaluate, log, sleep, page, args }) => {
  await still('build/shots/open.png', { pos: [2.7, 2, 1.6], target: [2.9, 3.9, 0.7], fov: 69.4, joints: { 'cabinet_test/top drawer': 0.8 }, converge: 32 });
  log(await evaluate("house.list('mug')"));          // house = __house, sys, THREE and await are in scope
};
```
Tests of this part: `cook/lanes/A/tests/world_*.mjs`.

### Nothing new in every frame
At 60 pictures a second everything that is made per picture has to be thrown away again, and the browser stops for that. Aim: under 20 kB per picture while nothing happens. What costs, measured with V8 (node 22 and Chrome use the same):
- `{...}`, `[...]`, `.clone()`, closures, template strings and `(...args)` in anything that runs per picture or per step. Make scratch objects once at the top of the file. A hook that is called with a fixed number of values takes `(a, b, c)`.
- Rapier getters take a target: `b.translation(_v)`, `b.rotation(_q)`, `b.linvel(_v)`. Shapes for `castShape` and `intersectionsWithShape` are packed into wasm objects per call: `keepShape(shape)` (physics/units.js) keeps the packed one. `castShape` takes a result object as its 13th argument.
- **Give an object all its fields in one place**, in the literal or the constructor, also those that are filled later (`null`, `NaN`, 0). When things of one list got their fields in different orders, reading a number from them makes a new number object each time: 60 kB per picture for the sorted list of drawn things.
- Numbers that change in every picture and live in a closure (`let last = 0` next to a function) are number objects too. A `Float64Array` or a field of an object that always held numbers is free.
- `list.length = 0` and `set.clear()` throw the memory away that is needed again in the next picture. Keep a counter, or clear only what is not empty. `for (const [k, v] of map)` makes an array per entry, `map.forEach` with a function made once does not.
- Do nothing when nothing changed: `phys.calm` (nothing awake), `phys.changes.n` (something was added, moved or removed), `registry.version`, the camera.
Measure: `node ... app/test/join/boot.mjs "rooms=..." --script app/test/quiet.run.test.mjs --part NAME`, then `node app/test/quiet.run.test.mjs build/t/quiet/NAME.rest.json --of <function>` says from where. The whole command and the table of 25 December are in `cook/lanes/D/quiet_frame.md`.

### Without a browser: app/test/join
Everything except the picture and the frame time can be checked in node, at any time, without the graphics card. From the root of the repository:
- `node app/test/join/static.mjs [part of a file name]` (15 s): names nobody declared, imports and exports that do not exist, writes to constants, sounds that no file has. `--events`: events that are sent and never heard, or the other way round.
- `node app/test/join/boot.mjs "rooms=f1_foyer,f1_kitchen&room=f1_kitchen"` (1 to 2 min per call): the real `main.js` with all modules and the packed rooms; page, canvas and WebGL2 are stand-ins. Reports errors of the app, files that are missing, uniforms without a value or with NaN, every shader through a GLSL ES 3.00 reader (names, types, varyings, more than 16 textures), and draws a driver refuses (texture kind against sampler kind, a texture read while it is drawn into, an active target nobody writes).
- `... --script app/test/join/play.mjs --part hands,walk,light,rooms,all`: opens a door and a drawer, takes and throws a thing, walks, sits, all times of day, lamp groups, quality levels, unloads and reloads a room, uses every joint and every behaviour once.
- `... --script app/test/join/leak.mjs --of f1_dining`: does a room take everything along when it is unloaded.
- `... --alloc --warm 400`: which function asks for how much memory in every picture. `--api`: parts of `sys` that are used and that nobody provides.
The same play-through in the browser: `node tools/shot.mjs --script app/test/join/browser.mjs --part look|hands,walk,light|cost`.
A clean result here does not say that a picture is right: the reader knows the language, not the driver, and nobody has looked.
