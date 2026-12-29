# Hands: aiming, using, pulling, carrying, playing

Read `app/README.md` first (the `sys` object, the behaviour file). This file says exactly when a behaviour is asked and what it gets.

| File | Content |
|---|---|
| `index.js` | the left button, E, the right button; `sys.grab`; `use(node)`, `press(node, seconds)` for `__house` |
| `aim.js` | what is in front of the hand: middle ray plus a 2 degree cone of rays, small parts win against the panel they sit on |
| `hand.js` | the thing in the hand: a spring with the strength of an arm, put down, throw, look closely |
| `pull.js` | doors, drawers, lids, knobs, levers follow the mouse |
| `play.js` | pianos and keyboards with a free pointer (`sys.play`) |
| `switches.js` | `"light": "<group>"` on a toggle, button or dimmer drives that light group |
| `registry.js`, `prompts.js` | behaviour instances, default prompts |

## What works without any behaviour
Everything with a `joint`, `prop` or `seat` in its `hs` already works. Write a behaviour only for what happens beyond that.

| hs | click or E | hold and move |
|---|---|---|
| hinge, slide | opens to `feel.use.to` or closes | the part follows the hand, a quick pull flings it |
| lever_handle on a door | opens the door | pulls the door |
| rotary | next detent, or on and off | turns; the wheel turns too |
| rotary with a spring (toilet lever) | pushes it down and lets go | holds it |
| press | presses | stays down; slides over to the next key |
| toggle | flips, and switches the light group in `light` | |
| prop | picks it up; the next click puts it down where the person looks | carries it, letting go drops it |
| seat | sits down | |

## When a behaviour is asked
The instances on the hit node are asked first, then those on every node above it, up to the asset root. So one behaviour on the root of a range gets the events of all its parts: read `ev.part` (the `hs.part` of the part that was hit), `ev.node` or `ev.joint`.

`interact(kind, ev)` returns `true` when the behaviour did everything itself. Anything else means: go on with the normal action.

| kind | when |
|---|---|
| `press` | left button goes down. `true` = the behaviour owns the mouse until the button is up: it gets `drag` and `release`, the view stands still, and there is no `use` |
| `drag` | the mouse moved while the behaviour owns it |
| `release` | the button went up (also when the mouse was taken away) |
| `use` | a click that nobody took as `press`, or E |

For a part with a joint the easiest way is not to take the event at all, but to listen: `sys.joints.of(node).on('press' | 'change' | 'open' | 'close' | 'detent', fn)`. Then a click, a drag, a falling can and `__house.joint` all do the same.

`ev`: `point`, `normal` (world), `dx`, `dy` (METRES the hand moved to the right and up since the last event), `delta` (the same as a world vector), `hand` (world position of the hand), `wheel`, `time` (seconds since the press), `click` (on release: it was a short click), `held` (node in the hand or null), `node`, `part`, `joint`, `distance`, `tool`. The object is reused for `drag`: copy what you want to keep.

### Tools and things in the hand
With something in the hand the right button asks the behaviours of THAT thing: `press`, then `use`, with `ev.tool = true`; `ev.node`, `ev.part` and `ev.point` say what it points at. E does the same with `use` when there is nothing else to use. When nobody returns `true`, the right button throws.
- A tool must return false for events with `ev.tool === false`, otherwise it can never be picked up.
- The thing that is pointed at is asked first when something is in the hand (left button or E: `press`, then `use`) and sees `ev.held`: a key in a lock, a plate at the dishwasher. When nobody returns `true`, the thing in the hand is put down there.
- `"grip": {"rot": [x,y,z], "dist": 0.45, "right": 0.1, "up": -0.12, "upright": true}` in the `hs` of a prop says how it is held (degrees around the Blender axes at yaw 0, metres from the eye).
- `sys.grab`: `held`, `target`, `surface {point, normal, distance, rec}`, `take(node)`, `drop()`, `putDown(point, normal)`, `toss(0..1)`, `tilt(degrees)` for pouring (stays until the next call), `turn(dx, dy, roll)`.
- Events: `grab {node}`, `drop {node, thrown}`, `lost {node}`, `locked {joint, node, reason}`, `play {on, node, notes}`.

### Prompts
`prompt(ev)` returns a short line in sentence case ("Turn on burner"), `null` for the default one, or `''` for nothing at all. No key names, no full stop. It is asked every frame while the person points at the thing: build no strings with changing numbers in it.
Without a prompt a behaviour on a part without joint, prop or seat gives no hover sign (its events still arrive).
A name for the default prompts comes from `hs.name`: "top drawer" gives "Open top drawer".
`joint.lock('Locked, the key hangs in the hall')` shows that line; `lock(true)` shows "Locked".

The interface (`src/ui`) puts the key in front of the line and adds a second action. So the words decide which key is shown:

| Prompt | What the person sees |
|---|---|
| `Open top drawer` | Click **Open top drawer**, Hold **Pull it yourself** |
| `Hold for water`, `Hold to drill` | Hold **Water**, Hold **Drill**: say "Hold for" or "Hold to" when a click is not enough |
| `The kettle is empty`, `It needs a bulb`, `Open the door first`, `Locked` | the line without a key, because there is nothing to press. A line counts as such when it starts with The, It, That, Too, No, Locked or ends with "first", "is on", "is empty" and the like (`isStatement` in `ui/actions.js`) |

### Words for the thing in the hand
The first three times a kind of thing is taken, the line says what the other buttons do with it ("Right click **Shuffle**"); holding Tab always shows all of it. Two optional functions of a behaviour give the words:
- `inHand(ev)` returns `{ right, rightHold, key, wheel, rightWheel, click }`, each a short line or missing, or `null` when it is a plain thing: `right` a short right click, `rightHold` the right button held down, `key` E, `wheel` the wheel (only when it really does something else than nearer and farther), `rightWheel` the wheel while the right button is held, `click` a left click where one points. `ev` is the same as in `prompt`, or `null` when nothing is in front of the hand. Asked about five times a second, so it may depend on the state (`this.on ? 'Switch off' : 'Switch on'`).
- `can(ev)` returns the word for the thing in front (`'Write'` over paper) or `null`. `use_target.js` uses it too.

Behaviours without `inHand` are in the table `TOOLS` of `ui/verbs.js`. New behaviours should have their own function. Say only what is true now: an empty pot has no "Pour", a tape that is out has "Let the tape in".
Which button `can(ev)` belongs to is in `BUTTON` of the same file (a short right click, unless it is listed there). What two hands can break comes from `rec.dmg.words` of `physics/damage.js`.
A thing that has to be held and pulled with the left button (a pull back car) is written in `atThing` of `ui/actions.js`, because a prompt alone would get the key "Click".

### Languages
All lines are written in English in the behaviours. `ui/lang/de.js` (whole lines and patterns such as "Open ...") and `ui/lang/de_things.js` (names of things) translate them. A new prompt, note or `hs.name` works without an entry, it is English then, or just the verb. `node app/test/ui.test.mjs German` lists the lines without German.

### Life of an instance
- `this.node`, `this.hs`, `this.room` are set before `setup(node, hs, sys)`. Optional: `update(dt)`, `fixed(h)`, `dispose()`.
- Rooms that are seen or closer than 9 m run every frame. Farther away `update` runs at a quarter of the rate with the summed `dt` (at most 0.1 s) and `fixed` rests. `always: true` on the definition keeps it at full rate.
- `fixed(h)`: only behaviours that have one are visited. While nothing in the house moves (`sys.physics.calm`) they are called in every fourth step with the time of all four in `h`: always compute with `h`, never count calls.
- A room is set up in small pieces (`hands.roomLoaded(room)` is a generator, one behaviour per piece) and **all behaviours of a room start together** at the end: `update` and `fixed` are not called before every `setup` of the room has run. Heavy work belongs into a later picture, not into `setup`.
- A thing that is broken or taken away before its behaviour was set up never gets one. After `dispose` nothing is called any more, not even in the same picture.
- When a room goes, the behaviours of things that stay (in the hand, or carried to another room) stay too, and `this.room` changes (null = in the hand). Only a light switch on such a thing loses its light group.
- Things spawned with `sys.physics.spawn` or `adopt` get their behaviours too; `remove` and breaking end them.
- An error is reported once in `__house.errors`; after 60 failures in a row a hook is switched off.
- What a behaviour saves with `sys.state.set` is forgotten when the person chooses "Put everything back" in the menu. Only the settings and what the person has learned about the keys stay (`KEEP` in `ui/settings.js`).
- Keys that are taken: W A S D, arrows, I J K L (look without a mouse), U and O (left and right mouse button without a mouse), Shift, C, Ctrl, Space, E, Q, R, F, B, Z, X, T (time), H (help), P (photo), Tab (all one can do), Esc (menu).
- A key can stay down although no finger is on it (setting "Press once instead of holding", for C, Shift and Tab) and buttons for the thumb press keys too: read `sys.input`, never key events.
- A behaviour that takes all keys with `sys.input.capture` should have `typing` and `stopTyping()` like `gadget_screen.js`: when the person presses Esc the browser takes the mouse away and the interface then ends the typing.
- Photo mode: `sys.paused` is true and every module gets updates with `dt` 0, many times. Never divide by `dt`, never count updates. Event `photo {on}`.
- `sys.calmMotion` (event `calm`) is true when the person wants less motion: no shaking or swaying of the camera then.
- Sounds that mean something (bell, alarm, something breaks) also come as words for people who cannot hear them: `SAYS` and `TONES` in `ui/hear.js`. A new sound of that kind needs a line there and in `lang/`.
- Something a visitor would like to try: one line in `IDEAS` of `ui/ideas.js` and `try.<id>` in `lang/`. It is only shown when its behaviour is in the house.
- `sys.ui.note('One short line', seconds)` shows a quiet line at the bottom, for something that cannot be seen or heard in the house.
- `sys.byBehavior(name)` lists the instances. `__house.stats()['interact.missing']` lists behaviour names in the house that have no file.

## Pianos and keyboards
Any asset with 12 or more `press` joints can be played: a click presses the key under the crosshair, E frees the pointer. Then every pointer and finger holds its own key, sliding plays a glissando, and the real keyboard works when the keys carry `"note": 60` (MIDI number) or `"code": "KeyA"` (KeyboardEvent.code). The behaviour only listens to `joint.on('press', ({velocity}) => ...)` and `release`. `"name"` on the asset root gives the prompt "Play piano". A behaviour that has its own mode (a computer with a desktop) takes `use` and calls `sys.input.capture` itself; `sys.play.enter(node)` and `exit()` can be called from code.

## Tests
`node app/test/interact.<hand|use|rooms>.test.mjs` (optional: part of a test name). `interact.kit.mjs` is a small headless house with a scripted mouse, also useful for testing a behaviour with real physics: `const k = await house({ my_behaviour })`.
