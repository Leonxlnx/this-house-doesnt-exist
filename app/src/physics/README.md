# Physics: what it offers

Rapier in steps of 1/60 s, two in one picture at most (`core/loop.js` is the only place that decides; `?no=steps60`: 1/120 s and up to eight, as until 26 Dec). When two are not enough for a slow picture and not more than 16 things are awake, they get longer, up to 1/40 s (`?no=stretch`: never). Anything that is worth a time gets `h` from `fixed(h)`; `stepCount` counts in 1/120 s, whatever the step is, so it goes up by 2 or 3: never wait for one certain number (`stepCount % n`), ask `phys.every(n)`, which is true once in n/120 s. Any call from outside that changes a body (a speed, a push, `wakeUp`) makes the next Rapier step go through all contacts of the house: 0.01 ms become 2 to 4 with a whole kitchen switched on (27 Dec). So write only when something changes. The solver gets its iterations by the time (`pace()`: 12 in 1/60 s, 6 in 1/120 s): with 6 in 1/60 s a stack of plates that hops 3 cm sinks into its table and never sleeps. Inside one step of the house Rapier takes two pieces of 1/120 s (`stepWorld`), one of 1/60 s only while a crowd is in full motion (more than 32 things awake, 20 when the pictures come slowly, one of them faster than 0.4 m/s; `?no=coarse`: never). Between the pieces the contacts are told, the speeds (`rec.lv`, `wv`) are read again and the guard of `behaviors/tumble.js` looks at them; when something broke, the second piece is left out, because broken glass only goes after the step. So a listener of `tell` may count on speeds from before the hit, but `fixed` is called once per step, not once per piece. A steady force (a weight that rests on something, a hand that pulls) goes through `phys.weigh(body, force, point)` before the step: it is spread over the pieces. The same as one push makes light things tremble and creep. `createPhysics(sys)` fills `sys.physics`, `sys.joints`, `sys.player`. Colliders, joints and props are built from the `hs` metadata (`spec/CONTRACT.md` section 3) whenever a room is loaded. The basic API is in `app/README.md`; this file has the exact shapes and the extras.

Units: metres, kilograms, newtons, seconds, radians inside, **degrees or metres in `joint.value`**. Vectors are three.js vectors in three axes (y up).

| File | Content |
|---|---|
| `index.js` | world, building from metadata, step, contacts, breaking, water, sounds, public API |
| `joints.js` | class `Joint`: one coordinate with springs, dampers, latch, detents, hand, motor |
| `image.js` | the finished physics: the whole house as one block of memory, made by `app/rest.mjs` |
| `feel.js` | table `FEEL`: how each `feel` name behaves, forces at the edge of the part |
| `materials.js` | table `MATERIALS`: friction, restitution, density, hardness, strength |
| `shapes.js`, `convex.js`, `vessel.js` | scene nodes to Rapier shapes, hulls that stand, hollow dishes |
| `store.js`, `steps.js` | shapes are worked out once per geometry and shared by all rooms; `drain(gen)` runs a generator at once |
| `pack_shapes.mjs` | for the pack step (node): puts all shapes of a room into its file as plain data |
| `units.js` | Rapier computes in decimetres, everybody keeps using metres |
| `fracture.js` | Voronoi shards, computed in slices while the thing falls |
| `player.js` | walking, stairs, crouch, lean, sitting, pushing, camera motion |
| `groups.js` | collision groups |

## The finished house (the rule since 28 Dec, `?no=image`: without)
`node app/rest.mjs --all` builds every room with this code, lets the house come to rest and writes the memory of the engine to `build/rest/house.bin.gz`, and to `house.json` which number belongs to which node. The page (`image.js`) copies it over the memory of its own engine: every body, collider, contact and joint is there, asleep, under the same number, before the first room has a node. `phys.stands(room)` says so. When a room comes, `meet()` only ties its nodes to what is there.
- To be made anew after every pack and after a change of moves.json, tidy.json or of how shapes and bodies are made here (then also count `FORMAT` in image.js up). `stampOf` only counts what the two files really do to the file of the room that is shown (`doneTo` in world/frozen.js), not the lines for the next assembly. A room that does not fit any more, or in which a thing of the block is missing (`lacks`: its file is newer than the list of the rooms), is taken out and built the old way; when more than two fifths do not fit the block is not used.
- Nodes are found by id or name in the order of the tree. A thing that behaviours build themselves (a table runner, a balloon) is not in the block.
- `wind()` in the tool and in the page has to stay the first step of the engine: it remembers under which number the page keeps its clock.
- `catchMemory()` (main.js, loadRapier) starts fetching and unpacking the block in a worker before the engine is there. `node app/rest.mjs --check` names the rooms that do not fit.
- Test: `app/test/physics.image.test.mjs`; `app/test/image.kit.mjs` with the whole house (`Q="no=image"`: the old way).

## Why one write is dear, and things that come back (`hush`)
Read in the sources of Rapier 0.21: any write to a body that is switched on, and any awake compound pair, makes the engine lay out its list of contacts again over ALL pairs of boxes that touch, also those of sleeping things: 33,123 pairs in the whole house, 15,686 of them in the kitchen (node, 27 Dec). In the page crowd.js has most things switched off: 2,858 pairs in the kitchen (28 Dec), and there this list is NOT what a step costs. The dear thing is the solver, and what makes it dear is a thing of many separate colliders: each has its own manifold with everything it touches, and Rapier only thins out the contacts within one compound (`contact_clustering`). Cutlery drawer, 23 things awake, node, processor time per step: 27 ms with one collider per part, 9 ms with the small ones as compounds.
- crowd.js switches things behind closed doors off and on (`setEnabled`). A thing that slept when it was switched off (`r.dozes`, units.js) comes back asleep and in its place: `hush()` in index.js, one small step and `sitOut([])`. Not used while something else moves, while a drawer or slide moves, or when anything else was written. `phys.hushed` counts them. Test: `app/test/physics.back.test.mjs`.
- The name `r.lay` on a record belongs to behaviors/tumble.js (a Vector3).
- An open part that something leans on and that does not give way for `LEAN` = 1.5 s is braced too (joints.js): the fallboard of the piano and the score on it kept each other awake for ever.
- `phys.playing` is true from the start when somebody walks already (`sys.first`): rooms join in groups, nothing settles in one piece. Hanging things and strips wait for `sys.tumble` and are nailed at once.

## What lies in a drawer goes along with it (ride.js, `?no=ride`: without)
While a drawer or pull-out moves gently, the things in it are switched off and keep their place in it (`rec.riding`); two steps after it stands they lie there again, asleep. They are bodies again at once, with the speed the drawer had, when its speed jumps by more than `JERK` (thrown, hits its stop or an obstacle), when something that moves comes into it, and when anybody writes to one of them (units.js, `touched`).
- Only for things that lay in the drawer when it was shut and have not been moved since (`knows`). What was put into an open drawer is simulated until the drawer was shut once.
- `rec.awake` stays false meanwhile, and rays do not hit the things (they are switched off).
- `wakeOn()` only wakes what has a point of contact with the moving part, not every pair whose boxes meet.
- Test: `app/test/physics.ride.test.mjs`.

## Never on a body: setAdditionalSolverIterations
One body with it makes Rapier 0.21 go through ALL contacts of the house twice in every step: 30 to 100 ms in the kitchen with everything asleep. The world has `EXTRA` more for everybody instead (index.js). With 3 instead of 4 plates in a stack break. For the same reason a moving door is written to only when its speed is wrong (joints.js, `OFF_V`, `OFF_X`, `AGAIN`): each write means that the engine looks at the body again.

## How a room is built
`phys.roomLoaded(room)` is a **generator**: the world runs it a few milliseconds per picture. Order: everything fixed, then doors and drawers, then loose things. These are made outside of the simulation and join it together in the last piece, so nothing falls before its shelf is there. `phys.addTree(root, room)` does all of it at once.

- **Unloading in the middle** ends the generator (`steps.return()`), wherever it stands. So nothing after a `yield` may count on running, and a wrapper `phys.build = function* () { yield* build(); more(); }` does not reach `more()` for a room that is gone. Clean up in `removeRoom`, or in `finally`.
- **While somebody walks around**, loose things join in groups that touch each other, nearest first (`arriving`, about 4 s for the kitchen). They can be seen, but not aimed at or hit until then.
- **In the files the contents of a drawer lie beside its node, not below it** (kitchen: 109 of 257 things). When a door or drawer begins to move while such things still wait, they join at once; when one of them is not even built, the rest of the room is finished in that step (`bringContents`). A plain door costs nothing.
- **What somebody carries, or carried to another room, stays** when its own room goes, with its joints; `rec.room` and `joint.room` say where it belongs now, and its behaviours follow that.

Shapes come from `store.js` (key: vertices and place in the frame of the part, equal when no vertex is more than 0.1 mm off, whatever unit the mesh is in). When the file of a room brings its shapes along (`userData.shapes` of the scene, made by `pack_shapes.mjs`) they are only read. **Count `VERSION` in store.js up whenever shapes.js, convex.js or vessel.js give another result**, otherwise the page goes on using the packed ones.

A prop with several `col_` parts has **one collider per part**: always go through all of `rec.colliders`. As one compound Rapier 0.21 keeps the outermost contact points, also open ones, and drops touching ones: chairs with raked legs walked through the room. Hollow dishes (vessel.js) are one compound, and so is every small thing (half its diagonal under `SMALL` = 0.25 m) of metal, glass, ceramic or wood with `MERGE` = 6 parts or more (shapes.js): forks, jars, small pans. Not the others: a straw hat and a plastic bucket never stopped rolling as compounds.

## Records
Everything that can be touched has a record. `raycast().rec`, `phys.recOf(node)` (nearest part above a node) and `phys.byNode.get(node)` give it:
```js
{ kind: 'static' | 'joint' | 'prop' | 'shard' | 'pick', node, mat, body, room, joint /* kind joint */, mass, hs, held /* kind prop */ }
```
`pick` = an invisible sensor around a mesh that has a `behavior` but no joint, prop or collider of its own, so that it can be aimed at (`raycast(..., {sensors: true})`).

## sys.physics
```js
raycast(origin, dir, max = 10, {exclude, sensors, filter}) // {node, point, normal, distance, body, rec, collider} | null. exclude: node(s), filter: (rec) => boolean
near(center, half)              // Set of records whose colliders touch a world box
inside(center, half, fn)        // fn(rec) for every prop near a box
body(node)  recOf(node)  jointOf(node)
spawn(assetId, position, quaternion?, parent?)   // new prop of an asset that is already in the house -> node | null
adopt(node)                     // a node built by code (userData.hs = {prop:true, mass, mat, collider}) becomes a loose thing -> its record | null
remove(node, {keepNode})        // out of the world
place(node, position, quaternion?)               // move without speed
impulse(node, vec, point?)      // N s
breakNode(node, point?, impulse?)                // break it now (egg, vase)
contacts(node, fn)              // fn({other, impulse, speed, point, normal}); when it breaks: fn({broken: true, shards, ...}). Returns unsubscribe
addWater({contains(x, z), level(), bottom, density})  // buoyancy and drag for everything inside. Returns remove()
wakeAround(body, margin)        // call before you take something away that others lean on
settle()                        // lets rooms that were just loaded come to rest; runs by itself
stats()                         // {bodies, colliders, awake, joints, props, shards}
```
Event `break` on `sys.events`: `{node, id, mat, point, impulse, speed, shards: [nodes]}`. Impacts call `sys.audio.impact(matA, matB, impulse, point)` by themselves.

**Rest.** Loaded rooms settle all at once behind the loading screen (on `ready`, or before the first step or ray). A resting thing is only redrawn once it moved more than 1.5 mm or 0.3 degrees, so the node keeps the pose from the file. While nothing is awake no step is computed at all (when only a collider was moved by hand, a knob, every fourth one, so that rays find it at its new place); any call that changes a body or a joint (`setLinvel`, `wakeUp`, `applyImpulse`, ...) brings the full rate back at once, only moving a collider by hand does not. `phys.calm` says so. Never create a body asleep and never call `body.sleep()`: in Rapier 0.21 such bodies fall through their neighbours.

**Doors that something leans on.** A closed or locked part that is pressed for a quarter of a second (bottles in the fridge door) and a part that creeps against an obstacle for a second is held like a wall (`joint.braced`), otherwise it would keep itself, its contents and so the whole physics awake. `wake()`, `target()`, `grab()`, `set()`, a hit faster than 0.25 m/s, or taking the obstacle away (`wakeAround`) release it. A door that stopped half way also tries again when something wakes it, for example because the obstacle was pushed aside.

**What sleeps costs nothing, what is awake costs everything** (a world step with 6659 colliders at rest: 0.005 ms, one toaster that trembles: 0.7 ms). So nothing may push or write a body in every step while it stands: a force of a behaviour must stop, or go in with `wake = false`. Trays and levers on a thing (`mode linked`) are at rest below 2 mm/s and 0.05 mm (`NUDGE`, `HAIR` in joints.js, test/physics.arrive.test.mjs). To find who is awake: `sys.physics.world.forEachActiveRigidBody((b) => console.log(b.userData.node.name))`.

**Panes are looked for after the rooms are there**, in the pauses between two pictures (`Panes.between`): until that is done for a room its windows do not break.

**A joint that is gone** (`dropJoint`, unloaded room) takes along what hangs on it, and its `body` is null. Asking a removed Rapier body anything ends the whole physics ("unreachable"), so keep the joint, not the body.

**Unloading.** `removeRoom(id)` takes everything of a room out. A prop that was carried into another room stays and belongs there from then on.

## Joints (`sys.joints.of(node)`, `.byName(nameOrId)`, `.all`)
```js
value, min, max, open01, velocity      // degrees or metres (per second)
edgeSpeed                              // m/s at the outer edge
turned, farValue                       // 0..1 away from rest, value at full travel (levers that turn either way)
target(v, {speed, force, hold, done})  // motor: value units per second, newtons at the edge
set(v)                                 // jump
lock(reason) / unlock() / locked / lockReason
flip()                                 // toggles
finger(on, velocity 0..1)              // buttons and keys: press as long as it is on
grab(radius) -> hand; handTo(q); letGo()  // the hand on a door or drawer, see below
tangentAt(point, out)                  // direction a world point of the part moves in; returns metres per unit of q
feel, latched, released                // feel row; released = true keeps the latch open (electric strike, handle held down)
on(event, fn)                          // change(value), open({speed}), close({speed}), opened({speed}), press({velocity}), release, detent({index, value}). fn(arg, joint)
```
Toggles start at `min` (off) unless `hs.start` is given; `open` = max side, `close` = min side.

**Dragging with the hand.** `const r = joint.tangentAt(hitPoint, dir)` when you take it, `joint.grab(r)`, then every frame turn the movement of the pointer along `dir` (metres) into `q` and call `joint.handTo(q)`, with `q` in radians or metres (`joint.q` is the current one). A spring-damper with limited strength pulls the part there, so a thrown door keeps its speed when you call `letGo()`, a heavy door lags, and a latched door first pushes its lever down. Slam and latch sounds follow the real closing speed.

## Metadata that is understood beyond the contract
Joints: `mass`, `friction`, `damping`, `spring`, `hand`, `stop`, `gravity`, `curve` override the feel row; `soft: false|true`, `latch: false`, `hold` (N to break the latch); `rest` (value of the exported pose, default 0), `start` (value at load), `endless: true` (rotary without stops).
Props: `friction`, `restitution` (literal), `strength` (impact speed in m/s on stone that breaks it), `com` (centre of mass, Blender axes), `rolls: true` (less rolling resistance).
Colliders of the house: `{"mat": "stone"}` on the col_ node or on the part above it; otherwise guessed from names.

Without `col_*` children: plates, bowls, glasses, mugs and pans (round and hollow) get a hollow compound automatically, boxes a cuboid, cans a cylinder, everything else a hull; drawers a bottom, three sides and a front.

Hulls: Rapier only uses four corners of a face for a flat contact. `convex.js` prepares every hull so that its flat faces have exactly four that span it. Always build hulls with `hullPart` / `standingHull`, never with `ColliderDesc.convexHull` directly, or bottles and bevelled boxes tip over.

## sys.player
```js
position (feet), eye, yaw, pitch, velocity, speed, grounded, crouch 0..1, crawl 0..1, lean, seated
teleport(pos, yaw, pitch), look(point), forward(out), spawn()
jump()                                 // 0.42 m of the feet; with a direction also climbs edges up to 1.1 m
seat(node), stand()                    // node with {"seat": true}: origin on the seat surface, front = local -Y (Blender), hs.eye = eye height above it (0.74)
sitAt(point)                           // on an edge, a step or the floor, without a seat node
lieDown()                              // where the seat has a node with {"lie": true}
seats                                  // now (the seat), active, settled
turn(dx, dy)                           // look around by pixels
handheld 0..1                          // natural camera motion, 0 = tripod
sensitivity, enabled
lookLocked                             // looking around is off (rotating a thing, dragging)
frozen                                 // walking and looking are off (a sheet is open)
handling 0..1                          // hands are busy: walks slower
still                                  // true when the picture stands still: the renderer may refine it
```
Events: `footstep` `{foot, mat, hard, gain, speed, position, node}`, `jump` `{speed, soft}`, `land` `{speed, mat, node, position, soft}`, `climb` `{rise, node}`, `seat` `{node, lie}` when the body touches it, `stand` `{node}` when it begins to get up, `dent` `{node, point, depth, shape, dir}` (one object, used again and again).
`player_way.js`: `wayTo(me, from, to, {low, own, rim, most})` gives `{long, at(t, out)}` or null: the way of the body on the floor around furniture.
Metadata: `{"seat": true, "eye"}`, `{"seat": true, "lie": true}`, `"soft"`: sofa, chair, bed, pillow, beanbag, trampoline or false, `"casters": true`, `"behavior": "seat"`.

Cylinders thinner than 1.2 cm (radius) become the hull of their mesh: pens and batteries lie still.

## Tests
`node app/test/physics.test.mjs [names]` runs the files side by side, `node app/test/physics.<units|world|joints|contents|props|player|load|rooms|kitchen_late>.test.mjs [part of a test name]` runs one. `physics.lib.mjs` has the runner and the test furniture. `load` builds a whole house (20 rooms, 2900 colliders, 740 props) and prints what a step costs. `rooms`: unloaded after every single piece, used before they are finished, two at once, carried things. `kitchen_late`: the real kitchen arrives while its drawers are pulled.
