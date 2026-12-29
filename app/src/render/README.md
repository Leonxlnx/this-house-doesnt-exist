# Render: what it does and how to plug into it

One `WebGLRenderer` (WebGL2), HDR half-float targets, colours linear until the last pass.
`createRender(sys)` creates `sys.renderer`, registers one material patch with `sys.world.materials.addPatch`, and draws `sys.scene` with `sys.camera`.

## Who does what
| Light | Where it comes from |
|---|---|
| Direct sun or moon | **render** (own shadow maps, soft edges). Never add a `DirectionalLight` or `SunLight` |
| Sky light + bounced sun, lamps | **world** (lightmaps, probes): `irradiance` / `hsIrr` |
| Specular reflections of the room | **render** (box-projected room probes in one texture array). Do not set `envMap`, leave `scene.environment` empty |
| Small moving lights (flashlight, fridge, range hood) | three.js point and spot lights from the fixed pool of `sys.lights.small`. No `RectAreaLight` (it costs two texture units) |
| Ambient occlusion | **render** (GTAO). It darkens only indirect light, and it does not darken baked surfaces a second time |

Texture units: WebGL2 guarantees 16 per fragment shader and this GPU has 16. The render patch uses 3 (two shadow maps, the probe array) + 1 from three.js (`dfgLUT`). World materials can use up to 12.

## API (`sys.render`, or the object returned by `createRender`)
```js
render.render(dt, alpha)          // one frame
render.resize(w, h, dpr)
await render.converge(n = 96)     // accumulate n samples for a clean still, everything frozen
render.setTime(name, seconds = 2) // 'morning' | 'afternoon' | 'evening' | 'night', cross-fades sun, sky and daylight weight
render.setExposure(ev)            // compensation in stops, 0 = automatic. {lock:true} freezes, {value:x} fixes the multiplier, null = automatic
render.addMirror(node)            // planar mirror. World materials of type 'mirror' are found automatically (the side that looks into the room)
render.addReflectionProbe(room, {box, influence, position})   // rooms are added automatically by roomLoaded
render.patchMaterial(material, opts)   // for materials that are not made by world, see below
render.invalidate(reason)         // something changed that cannot be seen from matrices (rarely needed)
render.quality(level)             // 'low' | 'medium' | 'best' (old names lead to one of them)
render.profile(true)              // CPU and GPU milliseconds per pass in stats() (gpu_*, cpu_*). parts.timer.low = lowest values seen
render.stats()                    // flat numbers: size, scale, samples, gpu ms, exposure, shadow maps, probe and mirror pictures drawn
render.sky                        // {daylight: 0..1, tint: Color} weight of the baked daylight for the current time of day
```

## Flags on objects and materials (`userData`)
| Flag | Meaning |
|---|---|
| `mesh.castShadow = false` | no sun shadow. Transparent materials never cast |
| `mesh.userData.reactive = true` | content changes without a matrix change (flames, water surface, video). Skips temporal accumulation there. Detected by itself for changed instance matrices, canvas textures and glow in the same frame, for the shape of a mesh that rests (`position.needsUpdate`) within 16 frames |
| `material.userData.render = {...}` | same options as `patchMaterial` |

## `patchMaterial(material, opts)`
Any `MeshStandardMaterial` / `MeshPhysicalMaterial`. World materials get it through `addPatch`, everything else that shows up in the scene unpatched is patched by itself with the defaults.
```js
{
  type: 'standard' | 'fabric' | 'glass' | 'water' | 'foliage' | 'mirror',
  static: false,        // true = lit by a lightmap (affects ambient occlusion only)
  thin: true,           // glass: pane (true) or solid body with refraction look (false)
  translucency: 0.35,   // foliage: light through the leaf. fabric: share of the light that goes through the cloth (0 to 0.6, 0 when missing)
  aniso: 0.7,           // metals: fine lines along V of the texture, highlights spread across them (0 to 1, 0 when missing)
  sun: true, probes: true,
  uniforms: { lightMapSky, lightMapGroups, lightMapWeights, lightMapScale, probeSH }   // optional baked light for materials outside of world, all as {value}
}
```
World materials say it in their definition (read by `clothOf`, `glowOf`, `anisoOf` in src/world/materials.js; translucency and anisotropy follow the same rules as blender/lib/mats.py, so the bake agrees):
`"translucency"` on `type: "fabric"` (missing: a name with curtain, drape, sheer or voile gets 0.30, one with shade 0.35, everything else 0; an explicit 0 wins),
`"anisotropy"` on metals (`"rotate": 90` turns the lines), `"matte": true` on `type: "screen"` (without it a screen with one plain roughness of 0.2 or less counts as glass, 0.05),
`"glow": [a, b]` on `type: "fabric"` with an even `"emissive"`: a lamp shade, brightest `a` metres above its lower rim, where the bulb is, `b` metres = how far that spreads (missing: a name with shade gets [0.085, 0.17]; `false` = shines evenly; a painted `emit` picture always wins). It only moves the light about, the mean stays; V has to run in metres from the lower rim up, as hl.lathe makes it.

Custom `ShaderMaterial`s are drawn as they are (write linear HDR radiance to `gl_FragColor`). Opaque ones must not be `transparent: true`; transparent ones are drawn after ambient occlusion and temporal effects see them.

## One frame (index.js)
| Step | File | Notes |
|---|---|---|
| what moved, which materials are new | sceneindex.js, patch.js | every material that enters the scene is patched before its first draw. A mesh with a new material object is noticed in the same frame, `visible` switched on the thing or its parent within 12 frames (matters for its shadow only), further up within 120. World nodes count their matrix updates (`hsTick`, src/world/pose.js), so resting ones cost almost nothing here |
| sun shadows | shadows.js | near map (18 m around the camera) and far map (site), drawn only when something changed. Moving casters go into a copy of the resting map |
| room reflections | probes.js | at most one cube face per frame, with pauses when the machine is slow, until every room has its picture; again after a light switch or a new time of day. Things smaller than two texels are left out |
| rooms that are not there yet | waiting.js, probes.js | see below |
| mirror | mirrors.js | the most visible one, real planar reflection of the rooms that can be seen from the glass, also for the other mirrors on the same wall; the rest show the room probe. The plane of the glass decides the direction, not its corner normals (rounded at the rim, they made waves); a cut edge of 4.5 degrees and more keeps its own, a mirror whose faces do not lie in one plane is left as it is. The picture keeps its depth, so the garden behind a window that is seen in a mirror is held back like the garden in the window itself. Only mirrors of the same room share a picture |
| opaque picture | glsl.js | 3 targets: 0 = sun, small lights, glow and the reflection of the room (a: brightness of that reflection alone; negative = brushed metal or a screen: no rays and no search for things that touch it, their own reflection stays, without grain), 1 = baked and ambient light, which occlusion darkens (a: view depth in metres), 2 = view normal (octahedral), roughness, flag + reflectance |
| motion of moved things | taa.js | only when something moved |
| occlusion | ao.js, lightfield.js | GTAO at half size. It knows where the light comes from (the linear terms of the world's probe volumes, as one small 3D texture for the open space around the camera), so the shadow of a mug lies on the side away from the window. Baked surfaces hide each other only 30 percent, because the lightmap has the rest. The eight nearest drinking glasses (any round vessel of a glass material) count as thin capsules. In the same pass `contactShade`: one short ray (16 cm, `contactReach`) towards the side the light comes from, which ties mugs, pens and crumbs to what they stand on. No draw call and no flag per thing, so thousands of them cost nothing extra. Two things at rest do not shade each other this way, the lightmap has it |
| soft shadow of furniture that can be carried | groundshade.js | chairs, stools, side tables on the floor of the storey the camera is in. One picture per kind of thing (128 directions, spread over 16 frames, made when it is needed for the first time), laid into a map of the floor around the camera when something moved. Things from 3 kg are in the lightmap where they stood during the bake (`HEAVY` in blender/scene/assemble.py): once they are moved, the map takes the old shadow away and puts a new one down. No flags needed: it reads `hs.prop` and `hs.mass` |
| touching things in reflections | ao.js `touching` | in the same pass that puts the light together: a short ray per pixel (30 cm), so the foot of a mug or a panel above a ledge hides the room probe. Also while the camera moves |
| reflections on the screen | ssr.js | the long rays: stills only. A ray that finds nothing reads the room probe in its own direction, so a window is not mirrored twice. A ray that disappears behind something counts as something about as bright as the floor there |
| view through a window | outside.js, in the composite pass of ao.js | indoors every pixel whose world position lies in none of the room boxes of `sys.world.plan` is made darker, as a phone's HDR does it: `holdBack`, `holdFrom`, `holdMost` in `LOOK`, from the sky light, the sun and the light of the room (probe volumes); the brightest parts (a patio in the sun) bend a little more, `outSoft`, `outFrom`. It also keeps its own colour while the room is white balanced. Reflections that read the picture undo it, planar mirrors do the same as the window (mirrors.js `pictureAt`), room probes show the outdoors as bright as it is. A stored HDR picture (`build/_r20.mjs`) therefore holds the darker garden |
| glass, water, decals, smoke | index.js | own flat list, same depth buffer, single HDR target. `sys.renderer.getRenderTarget()` is that half-float target, so a blit of it is the opaque picture |
| temporal resolve | taa.js | upsampling + anti-aliasing; plain average of up to 256 frames while everything rests |
| exposure, white balance, glare, local tone mapping, curve, dithering | post.js | numbers in config.js `LOOK` |

## The camera (post.js, all numbers in `LOOK`)
- Exposure: log average of the picture, the middle counts more. Indoors it aims at `key`; brighter places (garden) come out a little darker, dark ones stay a little darker.
- White balance: like a phone. It looks at the pale surfaces of the picture for the warmth; a green or magenta cast it takes from the light itself (constant term of the world's probe volumes around the camera), so a green wall does not turn white paint pink. It takes out most of the warm light and most of a green or magenta cast (sun bounced off the lawn), and leaves `whiteKeep` (day) or `whiteKeepDim` (evening, night) of the warmth. Goal by day: white walls at Lab C* 1 to 7 (cook/SHOTS.md). Tuned on Cycles stills, not on our own light: `node build/_cyc.mjs S05,S06,S11 looks.json` develops `build/stills/Sxx.exr` and measures it, `node build/_truth.mjs <pic>` compares the light of a stored picture with Cycles, point by point. Outdoors an evening stays golden and a lawn green. White walls end a touch towards magenta (`whitePink`, hue 55 to 90 as in phone photos), white paint in open shade loses half of its blue (`shadeBlue`). Lamp shades burn out to nearly white. It works on cone signals (CAT16), so wood does not turn yellow.
- Local tone mapping: exposure fusion of three exposures (`highlights` stops down, normal, `shadows` stops up) at quarter size gives a local change of exposure, which follows strong edges only. Surfaces keep their detail, no halos. The pyramid overshoots in very bright places, `knee` squeezes that softly.
- A bright patch on a wall that should not be there, or blotches along trim: compare with `sys.render.parts.ao.on = false` and `sys.render.parts.post.fusion = false`. If the picture stays the same, it is in the lightmap.

## Stand-ins for meshes
Shadows, velocity, glass and floor shadows draw flat copies (`proxyOf` in shadows.js), never `Object.create(mesh)`: that would make the mesh a prototype, which V8 keeps in a slow form (scene index 9.9 -> 1.6 ms, measured by world). What can be replaced on a mesh (geometry, world record, instance count and colours, hooks) is handed over by `followMesh` before each use.

## Rooms that are not there yet (waiting.js)
`sys.world.loadStart` is wrapped: after the first rooms it looks into eight directions from the start position and loads every room that can be seen there, not those behind a shut door, and looks again when they are there (up to four rounds, at most 20 seconds together), with `load` events for the loading picture. Later on a room in view that is not loaded is asked for first, and drawn as a plain empty room (floor, white walls, light of the room the camera is in) instead of the open sky. `sys.render.missing` = ids of the rooms in view that are not there, event `waiting` {rooms} whenever that list changes. Not in stills (`sys.shot`).

## Switches (address, or `without(sys)` in config.js)
`?no=` with a list of these words leaves a part out, for comparing and in case a graphics card does not like it: `cloth` (light through cloth, threads against the light), `glow` (lamp shades brighter where the bulb is), `panes` (window panes slightly bowed), `mirrorout` (garden in a mirror held back), `brushed` (long highlights on brushed metal), `flatmirror` (plane of a mirror instead of corner normals), `screenglass` (sharp dark screens, a running one darker from the side), `outcurve` (soft highlights outside and the balance of blue shade), `contact` (contact shadow), `wait` (rooms in view), `wear` (dust and smudges).
`cloth`, `glow`, `brushed`, `panes`, `screenglass` and `mirrorout` exist only in the shader text of materials that use them. guard.js asks once per such program whether it was linked; if not, it leaves that part out by itself and reports `render.<word>`.

| | low | medium | best | still |
|---|---|---|---|---|
| `brushed`: looks into the room per pixel | 3 | 4 | 5 | 7 |
| `contact`: steps of the contact ray | 0 (off) | 3 | 4 | 6 |

## Checks without a browser (check/)
- `node app/src/render/check/halves.mjs`: the parts that are not made in every picture (post.js, shadows.js).
- `node app/src/render/check/glslcheck.mjs [--level low|medium|best|still] [--no cloth,brushed] [--dump word] [--broken]`: about 5 seconds. three.js itself puts every shader together (world, wear and render patches, batches, own materials, mirrors, all full-screen passes) with a stand-in for WebGL, and glsl_types.mjs reads the texts like a compiler: undeclared or doubly declared names, types, arguments, brackets, varyings of both stages, uniforms without a value, two texts under one program key. Run it after every change to a shader. It does not know the limits of a driver.
- `node app/src/render/check/logic.mjs`: under a second. Is a thing found in the mirrored picture where the glass shows it, does its depth lead back to its place, which rooms does the first picture wait for.

## Quality levels (`QUALITY` in config.js)
low, medium, best; `still` for pictures that may take their time (`?shot=1`; a photo out of the running house borrows its looks, `BORROW`). Best is what everybody gets who has not chosen. Old names (high, ultra) in addresses and saved settings lead to best, in stills to `still` (core/quality.js). The levels differ in shadow map size and taps, occlusion rays, probe size and canvas limit; no shader is built for a change.
The picture is drawn at 0.67 of the canvas per axis and put together by taa.js. pace.js looks at the card's time for whole pictures and goes up (to 1) or down (to 0.6, below that only when 30 a second are not held, at the very end without contact shadows and glare). `?no=pace` keeps the start value.
Made less often than every picture: glare, metering and local exposure every second one, every fourth at rest, laid where the camera looks in between (post.js, `?no=halfpost`); the picture behind drinking glasses every second, at rest every eighth (index.js); the shadow of small moving things every second (shadows.js). Stills make everything every time.

## Darkroom
`/test/render.html?pic=<name>&look={"key":0.42}` develops a stored HDR picture with other numbers of `LOOK`, without the house. `build/_r20.mjs` stores pictures, `build/_r21.mjs` develops several looks and measures them with tools/colorcheck.mjs.

## Rules that follow from this
- A custom opaque `ShaderMaterial` gets two extra outputs added by itself (view depth, neutral normal). A `RawShaderMaterial` in GLSL 1 cannot be patched: do not use it for opaque things.
- Anything that adds light without a matrix, texture version, light or emissive change must call `sys.render.invalidate()` or set `userData.reactive`, otherwise a resting picture keeps the old average.
- `sys.render.parts` exposes the inner objects for tests, nothing else may use it.
- Reflections on rough floors come from the room probe while the camera moves and from the screen as well while it rests. A surface needs `rough` below about 0.6 for that.
- `sys.world.visibility.restore()` goes back to the last camera that was applied, which can be a probe camera. After drawing from another place call `visibility.apply(sys.camera)`.
- Sky: `manifest.sky` = {hdr, gain, turn (degrees), sunColor, sunIntensity}; without `hdr` the computed sky is used for the afternoon too. Evening and night are always computed.
- A shader that does not compile gives a black or empty picture without an error in the log of tools/shot.mjs. After a change to any shader look at `sys.renderer.info.programs.filter((p) => p.diagnostics && !p.diagnostics.runnable)`. `cast`, `sample`, `filter`, `input`, `output` and `common` are reserved words in GLSL ES 3.00.
- Stills: `converge(n)` refreshes shadows and the reflections of the three nearest rooms first, then averages n frames.
