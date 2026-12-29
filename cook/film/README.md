# The film (one minute, 3840 wide, 2.35:1, 60 pictures a second)

Recorder: `tools/film.mjs` (orders), `tools/film_page.js` (in the page). One page stays open on port 5291; everybody sends it shots, they wait in line.

    node tools/film.mjs check   cook/film/shots.mjs s05        does the camera hit something, how fast is it
    node tools/film.mjs sheet   cook/film/shots.mjs s05 --n 6 --w 960 --soft 8 --out build/t/film/<key>/
    node tools/film.mjs preview cook/film/shots.mjs s05 --w 960 --fps 30 --out build/t/film/<key>/
    node tools/film.mjs look "house.list('tap')"               ids of things, at once

A shot: `{ id, name, seconds, N, ev, shake, ease, warp, keys, joints, groups, before, events, after }`
- keys: `{ t, pos, look, fov, roll, focus }`, Blender axes in metres (x east, y north, z up), t in seconds (even without t). The camera runs on a smooth curve through them. fov = angle of the long side.
- focus: distance in metres or the place `[x, y, z]` that is sharp. N = f-stop (1.4 to 2.8 close, 4 to 8 for wide views); leave N out for no blur at all.
- ev: brighter or darker in stops (-0.4 where windows and white walls look washed out).
- ease: linear (default: the cut falls into the movement), inout, sine, in, out, soft. shake 0.1 to 0.4 = tenths of a degree. warp 0.3 = the world runs slower than the camera.
- events: `[[seconds, "js"], ...]` in the page (`house`, `sys`, `THREE`): `house.joint('id', 1, {move: true})`, `await house.use('id')`, `house.group('lamp group', 1, 0.8)`.
- joints: `{ id: 0..1 }` before the first picture. after: puts back what the shot has changed (doors, taps): the next shot sees the same house.
- `scene.mjs`: its `before`/`after` run around EVERY shot (now: insect screen of the patio door away). `--scene none` leaves them out.
