// Black stripes and dark spots without a reason, on every floor, ceiling and wall of the finished rooms: reads build/scene and build/lm, needs no browser.
//   node app/test/floors.test.mjs [f3_loft,f2_hall] [--list]      without names all rooms inside. --list: every single place with size, not only the largest ones. --cm 2: finer than 3 cm
// 1 light maps: a place narrower than 25 cm, darker than half of what lies around it, nothing in front of it and nothing beside it. 2 joints of boards and tiles that read the dark spot of the light map (the pack
// takes them out, one looks through a hole). 4 the treads of a flight of stairs that hop from dark to light. 5 floors and treads that got only 16 texels a metre (needs no light, only the assembly). 3 walls and ceilings that lie in no box of the plan: by day the app holds them back like the garden behind a window (render/outside.js), a dark band with a hard edge.
import fs from 'node:fs'; import * as F from './floors.lib.mjs'; import { housePlan } from '../src/world/plan.js'; import * as OUT from '../src/render/outside.js';
const args = process.argv.slice(2), list = args.includes('--list'), cm = +(args[args.indexOf('--cm') + 1] || 0) && args.includes('--cm') ? +args[args.indexOf('--cm') + 1] : 3, named = args.find((a) => /^(f\d_|garage)/.test(a));
let bad = 0; const ok = (n, v, more = '') => { if (!v) bad++; console.log(`${v ? 'ok  ' : 'FAIL'} ${n}${more ? ` (${more})` : ''}`); }, t0 = Date.now();

// What is known and not repaired yet, state of the light of 27 Dec 07:00. Whoever repairs one takes its number down; the check fails as soon as there is MORE.
const KNOWN = {
  places: { f1_foyer: 21, garage: 18, f2_hall: 5, f1_dining: 2, f1_mudhall: 2, f1_living: 1, f2_primary_bath: 1 },       // cupboard under the stairs (closed) and the hollow under the landings | above the lamps and behind the shelves | foot of the newel at the loft stairs, threshold of the hall bath
  treads: {},          // largest step of light from tread to tread, 1.5 for everybody. The flight to the loft had 2.64 to 2.78 until 28 Dec: 15 texels a metre (seen.py had no eye there) and one pass of samples. Judged as soon as the new light is in
  coarse: { f1_kitchen: 0.6, f1_living: 0.35, f1_laundry: 0.3, f2_primary_bath: 0.25, f2_primary: 0.2 },          // m2 of floor and treads in the open with a thin light map, 0.15 for everybody else (build/t/loft_floor/patch_eyes.py)
  share: 0.006,          // of the metres of joint that anybody sees (27 Dec: 23 of 5168 m). After the first assembly with edges() in blender/scene/seen.py: 0.001
};

// ---------------------------------------------------------------- does the finder find? A floor of 2 x 2 m with a light map made up here
{
  const make = (paint, above = null) => { const n = 256, L = new Float32Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) L[j * n + i] = paint((i + 0.5) / n * 2, (j + 0.5) / n * 2); const quad = (x0, y0, x1, y1, z) => ({ mat: 'floor_oak', shell: 2, prop: 0, clear: false, P: Float32Array.from([x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z]), idx: Uint32Array.from([0, 1, 2, 0, 2, 3]), lm: Float32Array.from([0, 0, 1, 0, 1, 1, 0, 1]), N: null, from: [['shell', 2]] });
    const R = { parts: [quad(0, 0, 2, 2, 0)] }; if (above) R.parts.push({ ...quad(...above), shell: 0, from: [] }); const [p] = F.planes(R), fl = F.flat(R, p, [{ w: n, h: n, L }], { cm: 2 }); return F.dark(fl, 0, { r: 8, least: 6 }).filter((d) => d.reason < 0.3); };
  const even = (x, y) => 0.1 + 0.02 * Math.sin(x * 3) + 0.03 * y, stripe = (x, y) => (Math.abs(y - 1) < 0.03 && x > 0.4 && x < 1.6 ? 0.004 : even(x, y)), found = make(stripe);
  ok('an even floor is clean', make(even).length === 0); ok('a black stripe of 1.2 m is found', found.length === 1 && Math.abs(Math.max(...found[0].size) - 1.2) < 0.08 && found[0].share < 0.1, JSON.stringify(found[0]?.size)); ok('and at its place', Math.hypot(found[0].at[0] - 1, found[0].at[1] - 1) < 0.05, `${found[0].at}`);
  ok('a stripe under a shelf has a reason', make(stripe, [0.3, 0.9, 1.7, 1.1, 0.06]).length === 0); ok('a broad shadow is no stripe', make((x, y) => even(x, y) * (x < 1 ? 0.3 : 1)).length === 0); ok('a light spot is no dark one', make((x, y) => even(x, y) * (Math.hypot(x - 1, y - 1) < 0.1 ? 3 : 1)).length === 0);
  const strip = (dark) => ({ mat: 'floor_oak', shell: 2, clear: false, P: Float32Array.from([0, 0, 0, 1, 0, 0, 1, 0.002, 0, 0, 0.002, 0]), idx: Uint32Array.from([0, 1, 2, 0, 2, 3]), N: Float32Array.from([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), lm: Float32Array.from(dark ? [1, 1023, 1, 1023, 1, 1023, 1, 1023].map((v) => v / 1024) : [0.2, 0.2, 0.3, 0.2, 0.3, 0.201, 0.2, 0.201]) });
  const j = F.joints({ parts: [strip(true), strip(false)] }, 1024); ok('one of two joints is dark', Math.abs(j.all - 2) < 0.02 && Math.abs(j.dark - 1) < 0.02 && Math.abs(j.open - 1) < 0.02, `${j.dark.toFixed(2)} of ${j.all.toFixed(2)} m`);
  const board = (k) => ({ mat: 'floor_oak', shell: 2, clear: false, P: Float32Array.from([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0]), idx: Uint32Array.from([0, 1, 2, 0, 2, 3]), N: Float32Array.from([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), lm: Float32Array.from([0, 0, k, 0, k, k, 0, k]) }), lid = { mat: 'wood', shell: 0, P: Float32Array.from([-1, -1, 0.3, 2, -1, 0.3, 2, 2, 0.3, -1, 2, 0.3]), idx: Uint32Array.from([0, 1, 2, 0, 2, 3]) };
  ok('a floor with 15 texels a metre is found, one with 66 is not, under a cupboard nobody minds', Math.abs(F.coarse({ parts: [board(15 / 1024)] }, 1024).m2 - 1) < 0.01 && F.coarse({ parts: [board(66 / 1024)] }, 1024).m2 === 0 && F.coarse({ parts: [board(15 / 1024), lid] }, 1024).m2 === 0);
  const rug = { mat: 'rug', shell: 0, P: Float32Array.from([-1, -1, 0.01, 2, -1, 0.01, 2, 2, 0.01, -1, 2, 0.01]), idx: Uint32Array.from([0, 1, 2, 0, 2, 3]) }; ok('under a rug nobody sees it', F.joints({ parts: [strip(true), rug] }, 1024).open === 0);
}

// ---------------------------------------------------------------- the house
const GROW = 0.1, plan = housePlan(JSON.parse(fs.readFileSync(new URL('../../spec/house.json', import.meta.url), 'utf8'))), boxes = [];
for (const r of plan.rooms.values()) for (const b of r.boxes) boxes.push([b.min.x - GROW, -b.max.z - GROW, b.min.y - GROW, b.max.x + GROW, -b.min.z + GROW, b.max.y + GROW]);
for (const [, x0, y0, z0, x1, y1, z1] of OUT.ALSO ?? []) boxes.push([x0 - GROW, y0 - GROW, z0 - GROW, x1 + GROW, y1 + GROW, z1 + GROW]);        // corners of rooms that the plan does not know: the dormer, the slope over the stairs
const ids = named ? named.split(',') : F.ROOMS.filter((r) => !/^ext/.test(r)); let all = 0, dark = 0, seen = 0; const places = [], open = [], waits = [];
for (const id of ids) {
  if (!fs.existsSync(`${F.B}scene/${id}.bin`) || !fs.existsSync(`${F.B}lm/${id}.json`)) { console.log('     ', id, 'is not there yet'); continue; }
  const t = Date.now(), R = F.room(id), D = F.lightDoc(id), m = await F.lightOf(id, D), rows = [];
  for (const p of F.planes(R)) for (const d of F.dark(F.flat(R, p, [m], { cm, deep: 0.35 }), 0, { r: Math.round(16 / cm), least: Math.max(3, Math.round(24 / cm / cm)), floor: 0.0004 })) if (d.reason < 0.3) rows.push({ id, on: F.what(p.n), ...d });
  const old = D.maps.sky.moved === true || D.maps.sky.spp === 0; if (old) { waits.push(id); }          // assembled since: the light of before was only laid over it, what is dark there says nothing about the next light
  const j = F.joints(R, D.size), l = F.lost(R, boxes); all += j.all; dark += j.dark; seen += j.open; places.push(...rows); for (const q of l) open.push({ id, ...q }); rows.sort((a, b) => b.px - a.px);
  ok(`${id}: dark places without a reason`, old || rows.length <= (KNOWN.places[id] ?? 0), `${rows.length}, known ${KNOWN.places[id] ?? 0}; joints without light ${j.open.toFixed(1)} m in sight, ${j.dark.toFixed(1)} of ${j.all.toFixed(0)} m in all; ${Date.now() - t} ms`);
  const c = F.coarse(R, D.size); ok(`${id}: floors and treads have a fine light map`, c.m2 <= (KNOWN.coarse[id] ?? 0.15), `${c.m2.toFixed(2)} m2 in the open with less than 30 texels a metre${c.rows.length ? ': ' + c.rows.slice(0, list ? 40 : 5).map((r) => `${r.m2} m2 at ${r.at}, ${r.dens}`).join(' | ') : ''}`);
  for (const f of F.treads(R, m)) ok(`${id}: stairs from ${f.at[0]} to ${f.at[1]} are evenly lit`, old || f.step <= (KNOWN.treads[id] ?? 1.5), `largest step ${f.step}, allowed ${KNOWN.treads[id] ?? 1.5}: ${f.light.join(' ')}`);
  for (const r of rows.slice(0, list ? 99 : 3)) console.log(`        ${r.on} at ${r.at.join(' ')}, ${r.size.join(' x ')} m, light ${r.share} of beside`); if (list) for (const r of j.rows.filter((q) => q.free > 0.3).slice(0, 12)) console.log(`        joint ${r.mat} at ${r.at.join(' ')}, ${r.m.toFixed(2)} m`);
}
ok('joints of boards and tiles have light', seen <= KNOWN.share * all * (named ? 3 : 1), `${seen.toFixed(1)} m in sight of ${all.toFixed(0)} m, ${dark.toFixed(1)} m with those under rugs and furniture; allowed until the next light ${(KNOWN.share * 100).toFixed(2)} %`);
const inside = open.filter((o) => /^(f3|f2)/.test(o.id) && o.m2 > 0.02);        // below: outer faces of window frames, right as they are
ok('no wall or ceiling upstairs counts as outdoors', inside.length === 0, inside.length ? `${inside.reduce((s, o) => s + o.m2, 0).toFixed(2)} m2: ${inside.slice(0, 8).map((o) => `${o.id} ${o.at}`).join(', ')}` : '');
if (waits.length) console.log(`NOT JUDGED, these rooms wait for new light: ${waits.join(', ')}`);
console.log(`${bad ? `${bad} FAILED` : 'all good'}, ${places.length} places in ${ids.length} rooms, ${((Date.now() - t0) / 1000).toFixed(0)} s, of these ${((process.cpuUsage().user + process.cpuUsage().system) / 1e6).toFixed(0)} s of work`); process.exit(bad ? 1 : 0);
