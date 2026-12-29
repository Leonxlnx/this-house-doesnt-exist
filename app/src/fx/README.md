# Effects (`sys.fx`)

Water, liquids, fire, steam, heat, small loose bits, cloth. SI units everywhere, except volumes at the API: litres, and litres per second for a flow. Points are three.js axes (`Vector3`, `[x, y, z]`) or an `Object3D` that is followed every frame. Directions as text (`'-y'`) are Blender axes of the node, like in `hs`.
Every call returns a handle with a number to animate (`level`, `flow`, `rate`, `open`) and `dispose()`. Create a handle once in `setup`, change the number, never create in `update`. An effect at 0 costs nothing. Effects of a room that is unloaded go away by themselves, and a mug that is hidden takes its coffee with it. `dispose()` may be called twice.

## What a behaviour writes
```js
// tap over a sink
this.sink = sys.fx.basin(sinkNode, { shape: { type: 'rect', size: [0.72, 0.42], depth: 0.22, corner: 0.03 }, max: 45, drain: { rate: 0.45, at: [0, 0.05] } });
this.tap = sys.fx.water({ from: outletNode, radius: 0.009, air: 0.6 });
update() { this.tap.flow = this.lever.open01 * 0.12; this.sink.open = !this.plug.on; }      // 0.12 l/s = 7 l/min
// gas ring
this.fire = sys.fx.flame({ at: burnerNode, ring: 0.045, count: 30, height: 0.024 });
this.fire.level = knob.value > 5 ? 0.15 + 0.85 * knob.open01 : 0;                              // lights itself, starting at the igniter; fire.spark() = one click
this.fire.pan = potAbove ? 0.03 : 0;                                                           // metres to the bottom of the pan: the flames spread
// mug
this.coffee = sys.fx.liquid(mugNode, { profile: [[0.030, 0.006], [0.040, 0.03], [0.040, 0.092]], level: 0.8, color: 'coffee' });
this.steam = sys.fx.steam({ at: mugNode, offset: [0, 0.08, 0], size: 0.035, rate: 0.8 });
```

## Calls
| Call | Options (defaults) | Handle |
|---|---|---|
| `water({from})` | `dir` (straight down), `radius` 0.006, `flow` 0, `until` `'sink'` \| `'floor'` \| world height, `air` 0..1 (0 = clear glass, 0.6 = aerator of a kitchen tap), `rough`, `liquid`, `hot` 0..1, `onHit({point, node, receiver, speed, litres})` | `flow` l/s, `running`, `stop()`, `hot`, `air`, `setLiquid()` |
| `basin(node)` | `shape` `'rect'` \| `'ellipse'` \| `'bowl'` or `{type, size: [x, y], depth, corner, taper, floor, center}` (Blender axes, node = lowest point), `max` litres, `drain` l/s or `{rate, at, radius}`, `level`, `soap` 0..1, `onOverflow(litres)` | `level` 0..1, `litres`, `height` m, `surfaceY`, `open` (plug), `soap`, `add(l)`, `disturb(point, speed, radius)` |
| `toilet(node)` | `shape` like a basin of type bowl, `max`, `rest` | `flush()`, `busy`, `level` |
| `liquid(node)` | `profile` `[[r, y], ...]` of the INSIDE, bottom to top, node axes y up, or `shape {r, h, r2, floor}`, or nothing (size of the node); `capacity` l, `level`, `color` (name below or CSS colour with `opacity`), `spout {dir, length, drop}`, `lid`, `bubbles`, `onPour(l)`, `onFill(level)`, `onEmpty()` | `level`, `litres`, `lid`, `pouring`, `color =`, `add(l, liquid)`, `pourInto(target, l)`, `shake(v)` |
| `flame({at, ring})` | `count`, `height` 0.022, `igniter` (radians), `watts` | `level`, `pan`, `spark()`, `light(level, angle)` |
| `candle({at})` = `flame` without ring | `height` 0.03, `watts` 0.13; `at` = middle of the wick; `wax`: the mesh of the candle, its upper 2 cm glow from the inside | `level`, `light()`, `out()` (with a wisp of smoke) |
| `fire({at})` | `width`, `depth`, `height`, `kind` `'wood'` \| `'gas'`, `coals`: meshes that glow, `watts` | `level` |
| `heat(meshes)` | `max` K (toaster 1150, oven 950, grill 1100), `rise` s, `watts`, `mode` `'coal'`, `band {center, inner, outer}` for a cooktop zone | `level` = power, `temperature` |
| `steam({at})`, `smoke({at})` | `size` radius of the source, `rate`, `height`, `dir` + `jet` m/s (kettle spout), `wisps`, `density`, `curl` m (how far a thin thread is thrown about at its end) | `rate` |
| `shower({from})` | `dir`, `radius` of the head, `jets` 64, `spread`, `speed` 3.6 m/s, `max` 0.13 l/s, `until`, `hot` | `level`, `flow` |
| `sprinkler({at or from})` | `kind` `'spin'` \| `'swing'`, `reach` m, `until` | `level` |
| `cloth({at, kind})` | `kind` `'towel'` \| `'hook'` \| `'curtain'` \| `'flag'` \| `'hang'` \| `'net'`, `size [w, h]`, `fabric`, `material`, `folds`, `fullness`, `front`, `rail`, `ring`, `skin`: a modelled mesh that follows | `open` (curtain), `push(point, v)`, `grab(point)` → `{to(p), drop()}` |
| `splash`, `crumbs`, `glassDust`, `sparks`, `puff`, `spill` | `at`, `count`, `size`, `speed`, `color` / `litres`, `liquid` | none |
| `soap()` | soap bubbles, `soap().blow({at, dir, speed, radius, life})`; at most 40, one mesh, made at the first call | none |
| `wipe(point, radius)` | takes crumbs, drops and part of a puddle away | returns `{bits, litres}` |
| `draft({at, dir, speed, radius})` | moving air: open window, fan. Curtains, flames and steam feel it | `level` |

Liquids: water, soapy, coffee, espresso, latte, tea, milk, cream, juice (orange), apple_juice, wine, white_wine, beer, cola, oil, honey, dish_soap, detergent, soup. Two of them mix by volume, the colour follows from absorption and scattering (Kubelka-Munk): a little milk turns coffee brown, a lot of it beige.
Streams, drops and showers find basins and liquids below them without help, and physics colliders otherwise. Water that lands on a table makes a puddle.
Sounds asked for (all optional, silent when the audio module does not know them): loops `water_stream`, `water_pipe`, `pour`, `drain`, `shower`, `sprinkler`, `gas_flame`, `fire`, `gas_fire`; single sounds `drip`, `drip_hard`, `igniter`, `toilet_flush`, `fire_crackle`.

## What makes each thing look real, and how it is done
Photos looked at: `assets-src/fx-refs/SOURCES.md`.

- **Stream.** Water falls faster, so it gets thinner: `r = r0 sqrt(v0 / v)`. It clings to the rim of the outlet, then narrows. Clear water is a cylinder lens: the background is upside down in it, with dark edges and one bright line per lamp. Surface tension cuts it: waves grow with the Rayleigh-Plateau rate `0.34 sqrt(sigma / rho r^3)` until it breaks into drops with small satellites between them, sooner when the flow is low. A phone exposes about 1/220 s indoors, so drops are short streaks. A kitchen tap has an aerator, then the stream is white and soft (`air`). Two draw calls, the shape is computed in the vertex shader (stream.js).
- **No transmission pass.** The first water of a frame copies the finished opaque picture once (one blit, `SceneGrab`), refracted rays read it, and the room probe fills in what is outside of the picture.
- **Landing.** On a flat dry bottom the water spreads as a mirror-smooth film and jumps up in a ring some centimetres away (hydraulic jump), wrinkled outside. In deep water: rings, trembling, air bubbles under the stream. Few splash drops, small ones.
- **Basin.** Height field with the real wave speed, waves reflect at the walls, water climbs 2 mm up the wall. Draining follows Torricelli, the funnel only forms when the water gets shallow and a stream breaks it. Foam is made of two sizes of bubbles: single ones are clear with bright walls, heaps are white with soft shadows, and they drift away from the stream and into the drain.
- **Liquid in a glass.** The surface is a plane that swings like a pendulum (first mode of a round tank, `w2 = 1.84 g / R tanh(1.84 h / R)`), so a mug sloshes about 3.5 times a second and a pot slowly. The volume is exact at every tilt. Colour is absorption per metre: wine is dark in the middle and pink at the rim, thin coffee is brown. Oil hardly swings.
- **Gas.** Each port has a sharp cyan inner cone whose edge is brighter than its middle, and a dim violet mantle. Flames leave the port sideways and bend up. Every flame is a small closed body (cone inside, mantle outside), so front and back add up and the ring looks solid from above, too. Now and then one flickers orange (dust). In daylight they are faint.
- **Candle.** Dark around the wick, blue cup below, drawn by adding up eight steps through a body of revolution; the yellow body is brightest in the middle, pointed tip, almost no movement in still air. It leans against the motion when carried.
- **Fire.** Not noise but separate, smooth tongues that stand on certain places of the wood, change slowly there, accelerate upwards, curl, and lose pieces at the top. Nearly white low in the middle, orange above, darker and torn at the tips, with streaks where the thin burning skin is seen edge-on. Clear just above the wood. In a photo the hue of all of it lies between 16 and 38 degrees, never yellow-green. Drawn as five sheets at different depths between the logs. Embers follow a black body with cracks and ash.
- **Brightness of glowing things** is in cd/m2 and goes through the lamp scale of the house, colours are black-body colours. A flame in a sunny kitchen is therefore weak and strong at night, like in a photo. In a dark room it would burn out to a white hole: a phone exposes that spot less, so a glow rolls off with the exposure of the picture (`uKnee`, `uPeak` in shading.js). The white balance follows a fire that lights the room alone and would turn it lemon yellow, `uWarm` takes that back.
- **Steam.** Folded veils, not balls: thin where flat, bright where seen edge-on. The pattern belongs to the moment at which it left the cup (`time - age`), so it is carried along and stretches. It dissolves into holes. It scatters forward: bright against a window, almost invisible in front of a white wall. Sun shadows fall into it.
- **Shower.** Threads for some centimetres, then drops of 2 mm, visible as streaks of 1 to 3 cm, each with a bright and a dark side.
- **Heating wire.** Dull red below 800 K is nearly black, orange at 1150 K. It heats fast and cools fast at first (radiation goes with T^4).
- **Cloth.** Weight and bending per fabric, pleats keep their length, wind pushes on every cell. Heavy cloth does not stretch (each point is tied to its nearest fixed point). Folds of a curtain are uneven, a towel is pushed together a little on its rail. Close up it has loops (terry) or threads (weave), one generated normal map each.

## Cost and rules
- Drawing, measured on 2026-12-25 at 1920 x 1080 on a Radeon 780M (quality high, camera 25 to 50 cm away, so the effect fills much of the picture; lowest GPU time of the pass "glass", which is empty without the effect): tap over a sink 3.7 ms, the same with foam 6.5, toilet 6.1, coffee with steam 2.1, shower 1.2, fire 0.9, gas ring below 0.1. Water costs about as much as another lit layer over the same pixels, further away it is cheap. Cloth is drawn with the room, its share was lost in the noise. Again: `cook/lanes/A/tests/fx_cost.mjs`.
- Computing, ms per frame on one core: sink with foam 1.1, toilet flush 1.6, tap 0.5, curtain that moves (1200 points) 2.5, towel 1.8, flag 1.0, net 0.3, shower 0.1, burner and fire below 0.1. Everything sleeps when it is at rest (cloth, water surface, liquids). When more than two curtains blow at once, those further away than 3 m are computed every fourth frame.
- The driver needs seconds to build the water shaders for the first time. `fx.warm()` does that in the pauses after loading, by itself, when nothing was loading for two seconds (not for stills): 1 to 5 s of work in slices, afterwards a tap, shower, toilet or towel needs no new program.
- Water needs three texture units, floating and glowing things one or two. No effect adds a light except flames and heat, which ask `sys.lights.small`.
- `physical()` in util.js makes a lit material with inserts, `floating()` in shading.js a short shader with sun, probes and lamps, `glowMaterial()` one that adds light. Use these three, do not write a fourth kind.
- Stand with one effect at a time: http://localhost:5190/test/fx.html . Pictures: `node tools/shot.mjs --synthetic --script cook/lanes/A/tests/fx_view.mjs --scenes tap,gas`. Numbers: `node app/test/fx.test.mjs`.
