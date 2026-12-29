# Sound of the house

`createAudio(sys)` (index.js) returns `sys.audio`. Nobody has listened to any of this: every sound was judged by numbers (length, decay, spectrum, level, clicks) and by looking at spectrograms. If something sounds wrong to a person, the person is right.

## For behaviours

```js
sys.audio.play('switch_flip', { at: node, gain: 0.6 })            // once. at: Object3D, Vector3 or [x, y, z] (three axes); left out: at the ear
const w = sys.audio.loop('water_stream', { at: node, gain: 0 })   // endless; write w.gain and w.rate every frame, w.stop(fadeSeconds) at the end
sys.audio.impact('ceramic', 'stone', impulse, point)              // physics does this for everything that collides
sys.audio.step('wood', { at, gain })                              // a footstep of somebody else; the player's come from the event `footstep`
sys.audio.known(name), sys.audio.names(), sys.audio.stats()
```

* **gain** is not a volume. Every sound has a real level in dB(A) at one metre in `catalog.js` and a usual gain `at` (most often 0.5); at that gain it has exactly this level. Twice the gain is 6 dB more, never more than 9 dB. `play(..., {db})` and `loop(..., {db})` set the level at one metre directly.
* A handle always comes back, also for unknown names (warned once in the console), before the first click and in stills. It never throws.
* A loop with gain 0, or too far away to be heard, costs nothing. Start it once in `setup` and only write `gain`.
* Rooms, distance, doors and windows are done here. Do not turn things down because they are in another room.
* `rate` shifts the pitch (1.06 = a semitone). For a vessel that fills, raise it with the level: `rate = 0.85 + 0.6 * level01` on `sink_fill`.
* Its own sound for a thing: `hs.sound: 'keys_drop'` on a loose object is played instead of the computed impact, at the level of the impact.

### Recipes

* Tap into a sink: `water_stream` at the spout, `water_pipe` at the wall (gain about half of it), `sink_fill` at the drain once water stands in it, `drain` when it runs out.
* Water coming to the boil: `kettle` from 40 C on, gain 0.1 to 0.5 and rate 0.8 to 1.1 with the temperature; at 95 C cross over to `boil` (`simmer` for a small flame).
* Gas burner: `spark` every 0.25 to 0.35 s while the knob is on LITE, `gas_ignite` at the flame, then `gas_flame` with gain 0.2 to 0.7 for the size of the flame.
* Washer: `washer_fill`, `washer_wash`, `washer_spin` with rate 0.5 to 1.15 while the drum speeds up, `washer_done`. A motor that stops: lower rate to 0.3 within a second, then `stop(0.2)`.

### Own synthesis

```js
const t = sys.audio.tone({ at, freq: 440, type: 'sine', partials: [1, 0.4], db: 56, gain: 0.5, attack: 0.004, hold: Infinity, decay: 0.06, glide: 0, cut: 0 })
t.freq = 520; t.gain = 0.3; t.stop()                              // hold: seconds, or Infinity until stop()
const n = sys.audio.noise({ at, color: 'white' | 'pink' | 'brown', db: 50, gain: 0.5, cut: 0 })   // a handle like loop's
```

### Piano

```js
const n = sys.audio.piano.note(60, 0.6, { at: node })             // MIDI 21..108, speed of the key 0..1
n.release()                                                       // key goes up: damper, unless the pedal is down (above F#6 nothing damps)
sys.audio.piano.setPedal(1)                                       // the other strings answer as long as it is down
sys.audio.piano.prepare()                                         // loads the notes; also done by itself near the study and on the event `play`
```
46 recorded notes (two forces, every four semitones), bent by at most two semitones; blows softer than the recording lose brilliance through a low-pass. `dsp/piano.js` is a string model that takes over when the recordings cannot be read.

## Names

Single sounds (`play`), R = recording, the rest is computed:

| group | names |
|---|---|
| doors | latch_door R, unlatch_door R, door_slam R, latch_door_heavy R, unlatch_door_heavy, door_slam_heavy, door_rattle, door_locked, latch_slider R, unlatch_slider, lever_down, lever_up, deadbolt, key_in, key_turn, key_out |
| cupboards, windows | cabinet_close R, cabinet_open R, drawer_close R, drawer_open, drawer_knock, lid_close, lid_open, sash_close, sash_open |
| kitchen | fridge_open R, fridge_close R, oven_open, oven_close, latch_appliance, unlatch_appliance, microwave_open R, microwave_close R, toaster_down, toaster_pop, spark R, igniter_burst, gas_ignite R, gas_whoosh, gas_off, valve_click, pump_soap, trash_lid, trash_drop, chop, slice, egg_crack, can_open, bottle_cap R, cork_pop R, ice_drop R, glug, sip, plug_pop, relay, metal_tick, lid_rattle, spray_dock, spray_undock, strainer, disposal_start, disposal_stop, disposal_grind, electric_arc, popcorn_pop, fire_crackle R |
| water | drip R, drip_hard, splash, water_spill, toilet_flush R (9 s, whole flush) |
| controls, signals | switch_flip, lamp_switch, button_down, button_up, button_big, remote_button, knob_tick, knob_click, pull_chain, mouse_click, key_press R, beep, beep_ok, beep_done, oven_ready, washer_done, smoke_beep, doorbell_press, doorbell_chime, whistle |
| garage, car, garden | garage_start, garage_stop, garage_release, garage_hit, car_door_open R, car_door_close R, car_locks, car_unlock R, car_lock R, mailbox_close, gate_latch |
| things | keys_jingle R, keys_drop, page_turn, book_close, cloth, cushion, bed_creak, wood_creak, zip, match, candle_out, spring_stop, coin_slot, ball_click, pocket_drop, ball_bounce, needle_drop, break_glass R, break_ceramic R |

Loops (`loop`):

| group | names |
|---|---|
| moving parts | hinge_creak, roll_door R, drawer_roll R, drawer_scrape R, sash_slide, window_crank, curtain_rings |
| kitchen | gas_flame R, gas_fire, fire R, fry R, boil R, simmer R, kettle R, kettle_whistle, steam, fridge_hum R, microwave_hum R, oven_fan, hood_fan R, dishwasher, coffee_brew R, coffee_grind R, espresso_pump, mixer R, blender R, disposal R |
| water | water_stream R, water_pipe, sink_fill, bath_fill, pour R, drain, shower R, sprinkler, toilet_refill R, bubbles, fizz |
| laundry, air | washer_wash R, washer_fill, washer_spin R, dryer R, bath_fan R, ceiling_fan, hvac, hair_dryer, toothbrush, vacuum R |
| garage, electronics | garage_run, car_engine R, power_tool, pc_fan, clock_tick, vinyl, static, transformer, train_set, treadmill, tv_coast, tv_match, tv_kitchen, tv_weather |
| made by the engine | slide_*, roll_*, room_tone, birds R, leaves R, street R, mower R, crickets R, wind |

Since the evening of 25 Dec (`dsp/handling.js`, `glass.js`, `body.js`, `loops_more.js`), R = recording:

| group | names |
|---|---|
| paper, tape | paper_crumple R, paper_rustle, paper_tear, envelope_tear, paper_slide, paper_roll, newspaper, tissue_pull, paper_drop, paper_bag, plastic_bag, bag_rustle, bag_drop, bag_pop, tape_tear, tape_peel, tape_press, stapler, scissors_snip, bubble_pop, clip_on, pin_in, pencil_sharpen, blade_slide |
| pens, games, coins | pen_click, pen_uncap, pen_cap, pen_tap, cards_shuffle, card_flick, dice_shake, brick_click, brick_off, brick_drop, coin_flip, coin_drop R, coin_settle R, wind_up |
| caps, small hardware | cap_turn, jar_open, pill_rattle, cereal_rattle, spray_bottle, lighter_flint, umbrella_open, umbrella_close, buckle, glasses_fold, headband, phone_buzz, battery_door, battery_in, bulb_turn, screw_turn, hammer_nail, measure_pull, measure_snap, measure_lock, squeak_toy, band_stretch, band_snap, grain_rattle, screws_rattle, wood_rattle, seeds_rattle |
| what lands | book_drop, box_drop, box_dent, cutlery_drop R, shoe_drop, beans_drop, can_drop, can_dent, soft_drop |
| what gives way | drywall_crunch, crumbs_fall, tile_crack, wood_snap, cloth_rip, spine_crack, fruit_squash, crisps_crunch |
| glass | pane_break R, pane_crack, tempered_crumble, tempered_rain, mirror_break, mirror_crack, bulb_pop, screen_crack, glass_crunch (under a shoe), glass_piece R, glass_slide, glass_sweep |
| person | land_<floor>, fall_<floor> (from 3.4 m/s on), jump_off, trousers, clothes_move, breath_out, hand_pat, hand_catch, sofa_sit, sofa_rise, bed_sit, bed_bounce, trampoline_bounce, cloth_flap, step_wet |
| loops | rub_pen, rub_pencil, rub_marker, rub_crayon, rub_eraser, rub_cloth, rub_tape, rub_scissors, rub_wind, rub_tear, rub_water, rub_blade, rub_breath, rub_wheels (gain = speed of the hand), children (far away only, 32 dB), cicada, faucet_spray |

Second reading, 22:30 the same evening (`dsp/living.js`, the ordinary noises of a lived-in house), all computed:

| group | names |
|---|---|
| what lands | plate_wobble, lid_wobble, cap_spin (these three settle by themselves, one call holds the whole landing), dishes_clink, pan_drop, tin_drop, sack_drop, jar_drop, bottle_drop, bottle_plastic, wineglass_ting, ceramic_chip, bulb_drop, gadget_drop, toy_drop, xylo_drop, beads_drop, frame_drop, cord_drop, tool_drop, hollow_drop, bin_drop, bike_drop, ladder_drop, pole_drop, umbrella_drop, tennis_bounce, ball_hard, powder_fall |
| in the hand | slosh (half full bottle, carton), clutter_shift (box of small things), wicker_creak, hanger_tick |
| the house answers | dishes_rattle, bottles_clink, cutlery_shift, tins_knock, pane_buzz (all through `engine/jolts.js`, nobody has to ask) |
| under the feet | board_creak, stair_creak, vent_step, shoe_squeak, shoe_scuff, step_paper, step_grit |
| sitting, bending | chair_sit, chair_creak, chair_wobble, office_sit, knee_crack |
| loops | drag_chair, roll_ball, roll_glass |

`catalog.js` also has 200 other names that lead here (`faucet`, `light_switch`, `dryer_run`, `microwave_beep` ...). Footsteps: wood R, stone R, concrete R, carpet R, grass R, tile R, rug R, stair, deck, soil, gravel, metal; chosen from the physics material, the name of the floor and the room (`groundOf` in `engine/body.js`).

A new sound: a line in `CATALOG` with its real level, and a maker of the same name in `dsp/mechanisms.js`, `handling.js`, `glass.js`, `body.js`, `living.js` (single) or `dsp/loops.js`, `loops_more.js` (loop), or only recordings. `node app/test/audio.test.mjs once` finds a missing maker.

## How it works

* `dsp/` holds pure functions that fill Float32Arrays, the same in Node, in the worker and on the page. `render.js` is the door to all of them.
* `engine/bank.js` keeps the buffers. A sound that is not there yet is put in front of the queue; `worker.js` computes, recordings are fetched and decoded. A single sound that would come more than 0.25 s late is left out.
* `dsp/impact.js`: which modes ring is given by material and size, how bright by the time of contact (Hertz, from stiffness, mass and speed), how loud by the energy lost and how well the thing radiates. `engine/contacts.js` adds sliding and rolling from the real speed of the contact point.
* `engine/things.js`: what a loose thing is. First its label (`hs.name`), then node id and asset path: about 60 rows, first match wins. A row says what it sounds like when it lands (`to`), when it is lifted (`hand`), carried (`walk`), stepped on (`step`), dragged (`drag`), rolling (`roll`), how much of the plain material hit stays (`with`), above which level (`over`), for how long one call holds (`once`) and what follows (`then`). `hs.sound` in the metadata goes first. A new kind of thing needs a row only when its material alone does not say enough: `node app/src/audio/tools/things.mjs` lists every loose thing of the project and the sound it gets (`python app/src/audio/tools/props.py` collects them again).
* `engine/jolts.js`: a jolt travels. Doors, drawers, slams and hard landings make what really stands near them answer: `physics.near` is asked, the two largest groups play, an empty drawer stays silent. One number per cause (`less`, dB below the cause).
* `engine/body.js`: footsteps, jump, landing (level from the speed: 11 dB over a step at 1.6 m/s, 6 dB per doubling), trouser legs, a hand that catches. The one or two footsteps that player.js sends in the moment of a landing are taken back. Boards creak at the same places every time (`creakAt`: one cell of 40 cm in thirty downstairs, one in seventeen upstairs, a quarter of the treads), floor registers clank (`REGISTERS`, copied from blender/shell/interior.py), soles stick after sugar and squeak on sharp turns, paper, bags and bricks sound under a shoe, wooden chairs and the desk chair answer when somebody sits (events `seat`, `stand`), one chair in six wobbles.
* `engine/recast.js`: calls from before these sounds existed, which bent the pitch of something else (`break_glass` at rate 1.9 for a crack), get the real sound. Ask for the new names directly and delete the row. The kinds of rubbing of `use_common.js` are recognised by colour and cut-off of the noise.
* `engine/ambience.js`: every space has its own quiet (`dsp/tone.js`: standing waves of the box, air from the register, mains hum), birds, leaves, street and a mower that works and rests. Through shut windows the birds are thin, through walls they are gone.
* Physical hits have two takes per thing (another place of the same body), every named sound has several; the last take is never repeated.
* Sounds with `pr: 3` have one take made ahead, the others when the sound is used for the first time.
* `engine/space.js`: rooms joined by openings over 5 m2 are one space with one reverberation (`dsp/rooms.js`, Sabine/Eyring, softness per room). Between spaces the energy goes through the best chain of openings: open doors let everything pass, closed ones take 17 to 24 dB and the treble, walls 30 dB and more. Around a corner a sound comes from the doorway.
* `engine/voices.js`: real dB(A) are squeezed to 65 % and placed so that a voice (60 dB) sits at -27 dBFS. HRTF within 7 m. At most 44 single sounds and 20 loops, the quietest go first; a limiter at the end.
* In stills (`?shot=1`) there is no sound unless the address has `sound=1`.

## Recordings

All CC0, credited in `assets-src/CREDITS_A.md`. Masters and tools: `assets-src/audio/` (`tools/picks.mjs` says which second of which clip; `cut.mjs`, `sheet.mjs`, `encode.mjs`). They ship from `samples/` as Opus because the dev server does not serve `/assets-src/`. `samples.json`: `"once/<name>/<n>" | "loop/<name>" | "step/<floor>/<n>" | "piano/<midi>/<n>": {f: file, laf: loudness dBFS(A), xf: seconds of crossfade (loops), force (piano)}`. A key that is listed wins over synthesis; delete the line to get the synthesis back.

Second set: `samples2.json` and `samples/more/` (credits in `samples/more/CREDITS.md`), cut by `node app/src/audio/tools/cut2.mjs` from clips that were already on disk. Kept apart because `encode.mjs` deletes what is not in its own list.

## Tests

`node app/test/audio2_names.test.mjs [-v]`: collects every sound name the app asks for and fails on a missing one; run it after writing a behaviour (2 s). `audio2_sounds.test.mjs [-t]`: numbers of the new sounds (15 s), `-t` prints the table. `audio2_engine.test.mjs`: recasts, landings, things, jolts, creaks, chairs, ambience (10 s). `node app/src/audio/tools/listen.mjs [names]` writes WAV files to `build/listen/` at the level of the app.

`node app/test/audio.test.mjs [once|loops|physics|rooms|piano|samples|engine|house|contacts]`, each part under 80 s, best side by side. In the browser: `node tools/shot.mjs --synthetic --params "sound=1" --no-image --script app/test/audio.browser.mjs`.
