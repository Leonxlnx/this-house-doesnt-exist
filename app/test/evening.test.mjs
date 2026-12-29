// The lamps of the house over a day (behaviors/lamp.js, dimmer.js), their switches and the list of maps for the bake. node app/test/evening.test.mjs
import fs from 'node:fs'; import path from 'node:path';
import { kitchen, suite } from './kitchen.kit.mjs';
import lampBehaviour, { PLAN, TELEVISION, MACHINES, HOUR, levelAt, minuteOf, Household } from '../src/behaviors/lamp.js'; import dimmerBehaviour from '../src/behaviors/dimmer.js';

const root = path.resolve(import.meta.dirname, '../..'), read = (p) => fs.readFileSync(path.join(root, p), 'utf8'), { test, ok, near, say, run } = suite();
/** The lights of an assembled room: they stand before the meshes, so the first megabytes are enough (a kitchen has fifty of them). */
function lightsOf(p) { const f = fs.openSync(path.join(root, p), 'r'), b = Buffer.alloc(6e6); let s; try { s = b.toString('utf8', 0, fs.readSync(f, b, 0, b.length, 0)); } finally { fs.closeSync(f); } const m = /"lights":\s*/.exec(s), j = m ? s.indexOf('"meshes"', m.index) : -1; if (j < 0) return JSON.parse(read(p)).lights ?? []; return JSON.parse(s.slice(m.index + m[0].length, s.lastIndexOf(']', j) + 1)); }
const at = (h, m = 0) => h * 60 + m, on = (minute) => Object.keys(PLAN).filter((g) => levelAt(g, minute) > 0), list = ['cook/lanes/D/evening/lamp_groups.json', 'blender/scene/lamp_groups.json'].filter((p) => fs.existsSync(path.join(root, p))).map((p) => JSON.parse(read(p)));          // the second one arrives with patch.mjs
/** Every light group of the house and where it is switched: [file, words that must stand there]. The groups of machines have their machine. */
const SWITCH = {
  f1_kitchen_main: ['blender/shell/interior.py', '"f1_kitchen", 4.528'], f1_kitchen_accent: ['blender/shell/interior.py', '"f1_kitchen_main", "f1_kitchen_accent"'], hood_l: ['app/src/behaviors/hood.js', 'btn_light'],
  f1_dining_main: ['blender/shell/interior.py', '"f1_dining_main", "f1_dining_accent"'], f1_dining_accent: ['blender/layout/f1_dining.py', '"living/dimmer"'], f1_living_main: ['blender/shell/interior.py', '"f1_living_main", "f1_mudhall_main"'],
  f1_living_accent: ['blender/layout/f1_living.py', 'f1_living_accent'], f1_living_console: ['blender/layout/f1_living.py', 'f1_living_console'], f1_living_lamp: ['blender/layout/f1_living.py', 'lamp_side_n'],
  f1_foyer_main: ['blender/shell/interior.py', '"f1_foyer_main", "f1_foyer_accent"'], f1_foyer_accent: ['blender/shell/interior.py', '"f1_foyer_accent", "f2_hall_main"'], f1_foyer_lamp: ['blender/layout/f1_foyer.py', 'lamp_foyer'],
  f1_study_main: ['blender/shell/interior.py', '"f1_study", 4.54'], f1_study_accent: ['blender/layout/f1_study.py', 'lamp_reading'], f1_mudhall_main: ['blender/shell/interior.py', '"f1_mudhall", 11.33'], f1_laundry_main: ['blender/shell/interior.py', '"f1_laundry", 12.38'],
  f1_powder_main: ['blender/shell/interior.py', '"f1_powder", 11.143'], f1_powder_accent: ['blender/shell/interior.py', '"f1_powder_main", "f1_powder_accent"'], f2_hall_main: ['blender/shell/interior.py', '"f2_hall_main", "f2_hall_accent"'], f2_hall_accent: ['blender/shell/interior.py', '"f3_loft_main", "f2_hall_accent"'],
  f2_hall_table: ['blender/layout/f2_hall.py', 'lamp_hall'], f2_primary_main: ['blender/shell/interior.py', '"f2_primary", 4.53'], f2_primary_bed_l: ['blender/layout/f2_primary.py', 'lamp_bed_{k}'], f2_primary_bed_r: ['blender/layout/f2_primary.py', 'f2_primary_bed_{k}'], f2_primary_read: ['blender/layout/f2_primary.py', 'floor_lamp_bed'],
  f2_primary_bath_main: ['blender/shell/interior.py', '"f2_primary_bath", 3.103'], f2_primary_bath_accent: ['blender/shell/interior.py', '"f2_primary_bath_accent"'], f2_closet_main: ['blender/shell/interior.py', '"f2_closet", 3.18'],
  f2_hallbath_main: ['blender/shell/interior.py', '"f2_hallbath", 7.643'], f2_hallbath_accent: ['blender/shell/interior.py', '"f2_hallbath_accent"'], f2_kid_main: ['blender/shell/interior.py', '"f2_kid", 10.02'], f2_kid_desk: ['blender/layout/f2_kid.py', 'desk_lamp'], f2_kid_night: ['blender/layout/f2_kid.py', 'night_light'],
  f2_guest_main: ['blender/shell/interior.py', '"f2_guest", 13.82'], f2_guest_bed: ['blender/layout/f2_guest.py', 'lamp_guest'], f2_office_main: ['blender/shell/interior.py', '"f2_office", 11.82'], f2_office_accent: ['blender/layout/f2_office.py', 'office/desk_lamp'],
  f3_loft_main: ['blender/shell/interior.py', '"f3_loft_main"'], f3_loft_accent: ['blender/layout/f3_loft.py', 'pool_lamp'], garage_main: ['blender/shell/interior.py', '"garage_main"'], garage_accent: ['blender/layout/garage.py', 'shop_light'], garage_opener: ['app/src/behaviors/garage_door.js', 'garage_opener'],
  ext_house_main: ['blender/shell/porch.py', '(MAIN, ACCENT)), ("porch light"'], ext_house_accent: ['blender/layout/f1_dining_parts/evening.py', '"ext_house_accent"'],
};
const NOBODY = ['ext_street_lamps', 'street_homes', 'ext_solar'], OWN = /^(dishwasher|fridge_|freezer|loft_fridge|garage_freezer|microwave|range_oven|wall_oven|f1_living_(fire|tv)|f3_loft_arcade)/;          // the town, the neighbours and lights with a sensor; machines that switch themselves

/** Groups that behave like those of world/light.js: baked ones know away(). */
function lights(sys, baked = []) {
  const groups = new Map(), small = [], group = (id) => { let g = groups.get(id); if (!g) groups.set(id, (g = { id, level: 0, goal: 0, manual: false, home: 1, steps: 0, get on() { return this.goal > 0; }, away(h) { this.home = h; this.steps++; },
    set(l, s = 0, by = 'user') { if (by === 'user') this.manual = true; if (l === this.goal && l === this.level) return; this.goal = this.level = l; sys.events.emit('light', { id, level: l }); }, toggle() { this.set(this.on ? 0 : 1); } })); return g; };
  const read = new WeakMap(); sys.hs = (n) => { const x = n?.userData?.hs; if (typeof x !== 'string') return x ?? {}; if (!read.has(n)) read.set(n, JSON.parse(x)); return read.get(n); };
  sys.lights = { groups, group, rooms: new Map([['room', { groups: baked, volume: null }]]), made: small, small(node, o) { const s = { node, o, level: o.level ?? 1, gone: false, remove() { this.gone = true; } }; small.push(s); return s; } }; return sys.lights;
}
async function room(baked = ['g_lamp'], time = 'evening') {
  const k = await kitchen({ lamp: lampBehaviour, dimmer: dimmerBehaviour }); const L = lights(k.sys, baked); k.sys.timeOfDay = time;
  const n = k.node('lamp_x', [0, 0.05, -1], k.scene, { prop: true, mass: 2.6, mat: 'ceramic', behavior: 'lamp', group: 'g_lamp', name: 'table lamp' }); k.box('body', [0.2, 0.5, 0.2], [0, 0.25, 0], n); k.box('col_body', [0.2, 0.5, 0.2], [0, 0.25, 0], n);
  const key = k.node('switch', [0, 0.35, 0.11], n, { part: 'switch', joint: 'rotary', axis: 'z', min: 0, max: 90, feel: 'switch' }); k.box('key', [0.02, 0.01, 0.03], [0, 0, 0], key); k.box('col_key', [0.02, 0.01, 0.03], [0, 0, 0], key);
  for (const [id, w, y] of [['bulb', 4.8, 0.40], ['glow', 3.2, 0.45]]) k.node(id, [0, y, 0], n, { light: { group: 'g_lamp', type: 'point', watts: w, kelvin: 2700 } });
  k.build(); return [k, n, key, L];
}

test('the plan: whole minutes, levels of a fader, nothing that begins after it ends', () => {
  for (const [g, spans] of Object.entries(PLAN)) for (const [a, b, l] of spans) ok(Number.isInteger(a) && Number.isInteger(b) && a >= 0 && a < 1440 && b > a && b - a <= 1440 && l > 0 && l <= 1, `${g}: ${a} ${b} ${l}`);
  ok(levelAt('fridge_l', 1200) === null, 'unknown group'); ok(levelAt('f1_foyer_lamp', at(3)) === 1 && levelAt('f1_foyer_lamp', at(9, 45)) === 0, 'across midnight');
});
test('what is on at 4 pm, 7:30, 8:24, 10:38, 3 am, 7 am and 8:24 am', () => {
  const rooms = (m) => on(m).filter((g) => !/^(ext_|street_|f2_kid_night)/.test(g)), show = (m) => say(`${String(Math.floor(m / 60)).padStart(2)}:${String(m % 60).padStart(2, '0')} ${rooms(m).join(' ') || 'nothing'}${on(m).some((g) => /^ext_house/.test(g)) ? ' + outside' : ''}`);
  for (const m of [HOUR.afternoon, at(19, 30), HOUR.evening, HOUR.night, HOUR.late, HOUR.dawn, HOUR.morning]) show(m);
  ok(rooms(HOUR.afternoon).join() === 'garage_accent', 'afternoon: only the tube over the bench'); ok(rooms(HOUR.evening).length >= 14 && rooms(HOUR.evening).length <= 22, `evening ${rooms(HOUR.evening).length}`); ok(rooms(HOUR.late).join() === 'hood_l,f1_foyer_lamp', `3 am: ${rooms(HOUR.late)}`);
  ok(rooms(HOUR.morning).join() === 'f1_foyer_lamp', `breakfast: ${rooms(HOUR.morning)}`); ok(rooms(HOUR.night).length < rooms(HOUR.evening).length, 'fewer at bedtime'); ok(!on(HOUR.dawn).some((g) => /^(ext_|street_)/.test(g)), 'dawn: nothing outside');
  ok(['f1_living_main', 'f1_dining_main', 'f1_study_main', 'f2_primary_main'].every((g) => PLAN[g].length === 0), 'no ceiling lights in the rooms where one sits');
});
test('every room that is lit in the evening has three or fewer lamps on, and never all', () => {
  const by = {}; for (const g of Object.keys(PLAN)) { const r = g.match(/^(f\d_[a-z]+(?:_bath)?|garage)/)?.[1]; if (r) (by[r] ??= []).push(g); }
  for (const [r, gs] of Object.entries(by)) { const lit = gs.filter((g) => levelAt(g, HOUR.evening) > 0); ok(lit.length <= 3 && (gs.length < 3 || lit.length < gs.length), `${r}: ${lit}`); }
});
test('every lamp is known: planned or a machine, with a switch where one looks for it', () => {
  for (const g of Object.keys(PLAN)) ok(SWITCH[g] || NOBODY.includes(g), `${g}: no switch`); for (const [g, [f, w]] of Object.entries(SWITCH)) { ok(Object.hasOwn(PLAN, g), `${g} is not planned`); ok(fs.existsSync(path.join(root, f)) && read(f).includes(w), `${g}: ${w} not in ${f}`); }
  const built = new Map(); for (const f of fs.existsSync(path.join(root, 'build/scene')) ? fs.readdirSync(path.join(root, 'build/scene')) : []) if (/^[a-z]+\d?_?[a-z_0-9]*\.json$/.test(f)) try { for (const l of lightsOf(`build/scene/${f}`)) built.set(l.group, f); } catch { /* being written */ }
  for (const [g, f] of built) ok(Object.hasOwn(PLAN, g) || OWN.test(g), `${g} (${f}) is neither planned nor a machine`); say(`${built.size} groups in the assembled house`);
});
test('the list for the bake: at most twelve, nothing twice, the evening complete', () => {
  if (list[1]) ok(JSON.stringify(list[0]) === JSON.stringify(list[1]), 'blender/scene/lamp_groups.json and the one of the lane are the same'); else say('patch.mjs not applied yet'); const all = new Set(), maps = [0, 0, 0], outside = ['f1_living', 'f1_dining', 'f1_foyer', 'f1_study', 'f1_powder', 'f1_laundry'];
  for (const [r, t] of Object.entries(list[0])) { if (!r) continue; ok(Object.keys(t).join() === 'evening,rest,doors', `${r}: stages`); const l = [...t.evening, ...t.rest, ...t.doors]; [t.evening, t.rest, t.doors].forEach((x, i) => { maps[i] += x.length; }); ok(l.length <= 12 && new Set(l).size === l.length, `${r}: ${l}`); for (const g of l) { all.add(g); ok(Object.hasOwn(PLAN, g), `${r}: ${g}`); } for (const g of t.evening) ok(PLAN[g].length, `${r}: ${g} is never on in the evening`); }
  for (const g of Object.keys(PLAN)) if (PLAN[g].length && !['hood_l', 'street_homes', 'f2_kid_night', 'ext_solar'].includes(g)) ok(all.has(g), `${g} burns and nobody bakes it`); for (const r of outside) ok(list[0][r].evening.some((g) => /^ext_house_/.test(g)), `${r}: porch and patio lamps shine through its windows`);
  for (const f of ['app/src/world/shader.js', 'blender/scene/bake.py']) { const n = +(read(f).match(/(?:MAX|MOST)_GROUPS = (\d+)/)?.[1] ?? 0); ok(n === 12 || n === 4, `${f}: ${n} groups`); if (n === 4) say(`patch.mjs not applied yet: ${f} knows 4 maps`); } say(`${maps[0]} maps for the evening, ${maps[1]} for the other switches, ${maps[2]} through doors`);
});
test('television: on after the film, off at night, never the one somebody switched', () => {
  const h = new Household({ timeOfDay: 'night', events: { on() {} }, lights: { groups: new Map() }, interact: { registry: { named: (n) => (n === 'tv' ? [tv] : []) } } }), tv = { on: false, volume: 9, power(x) { this.on = x; } }; h.sweep(); ok(tv.on && tv.volume === 4 && TELEVISION.length === 1, 'on, low');
  h.sys.timeOfDay = 'late'; h.seen.clear(); h.sweep(); ok(!tv.on, 'off at three'); tv.power(true); h.seen.clear(); h.sweep(); ok(tv.on, 'somebody watches');
  const two = { on: false, power(x) { this.on = x; } }, h2 = new Household({ timeOfDay: 'night', events: { on() {} }, lights: { groups: new Map() }, interact: { registry: { named: (n) => (n === 'tv' ? [two] : []) } } }); h2.sweep(); ok(two.on, 'on'); two.power(false); h2.seen.clear(); h2.sweep(); ok(!two.on, 'somebody switched it off: it stays off'); ok(minuteOf({ timeOfDay: 'evening' }) === at(20, 24), 'clock of the picture');
});
test('the machines of the plan exist, with hours like those of the lamps', () => {
  for (const m of MACHINES) { ok(fs.existsSync(path.join(root, `app/src/behaviors/${m.name}.js`)), `${m.name}: no such behaviour`); for (const [a, b, l] of m.at) ok(Number.isInteger(a) && Number.isInteger(b) && a >= 0 && a < 1440 && b > a && b - a <= 1440 && l > 0, `${m.name}: ${a} ${b} ${l}`); }
  const active = (minute) => MACHINES.filter((m) => m.at.some(([a, b]) => (minute >= a && minute < b) || minute + 1440 < b)).map((m) => m.name), show = (h) => active(h).join(' ') || 'nothing'; say(`20:24 ${show(HOUR.evening)}`); say(`22:38 ${show(HOUR.night)}`);
  ok(active(HOUR.morning).length === 0, `breakfast: ${show(HOUR.morning)}, everything is drawn up as the light was baked`); ok(active(HOUR.afternoon).join() === 'garage_radio', `afternoon: ${show(HOUR.afternoon)}`); ok(active(HOUR.evening).includes('projector') && active(HOUR.night).includes('tv') && !active(HOUR.night).includes('projector'), 'film first, television after it');
});
test('what somebody left on: projector, candle, flashlight, a shade; nobody hears it, and a hand has the last word', async () => {
  const B = { lamp: lampBehaviour }; for (const n of ['projector', 'projector_screen', 'candle', 'flashlight', 'roller_shade']) B[n] = (await import(`../src/behaviors/${n}.js`)).default; const k = await kitchen(B), { sys, scene } = k; lights(sys); sys.timeOfDay = 'evening';
  const s = k.node('screen', [0, 2.6, -4], scene, { behavior: 'projector_screen', travel: 1.2 }), sheet = k.part(s, 'sheet', [0, 0, 0], { joint: 'slide', axis: 'y', min: 0, max: 1.2 }, [2, 0.02, 0.02], [0, -1.2, 0]); k.box('picture', [2, 1.1, 0.01], [0, -0.6, 0], k.part(sheet, 'picture', [0, 0, 0])); k.part(s, 'glow', [0, -0.6, 0.3]);
  const p = k.node('projector', [0, 2.5, 0], scene, { behavior: 'projector' }); for (const n of ['lens', 'led']) k.box(n, [0.02, 0.02, 0.02], [0, 0, 0], k.part(p, n, [0, 0, 0])); k.part(p, 'power', [0.1, 0, 0], { joint: 'press', axis: 'y', depth: 0.003 }, [0.02, 0.01, 0.02]);
  const c = k.prop('os_y_candle', [0.08, 0.05, 0.08], [1, 0, 1], { behavior: 'candle' }); c.userData.id = 'os_y_candle'; k.node('wick', [0, 0.05, 0], c, { fx: 'flame' }); const f = k.prop('flashlight', [0.04, 0.04, 0.17], [-1, 0, 1], { behavior: 'flashlight' }); k.node('lens_f', [0, 0.02, 0.09], f, { fx: 'beam' });
  const d = k.node('shade_kid_n_1', [2, 1.6, -3], scene, { joint: 'slide', axis: '-y', min: -0.4, max: 0.9, behavior: 'roller_shade', drop: 0.4 }); d.userData.id = 'shade_kid_n_1'; k.box('cloth', [0.7, 0.4, 0.002], [0, 0.2, 0], d); k.box('col_hem', [0.7, 0.03, 0.01], [0, 0, 0], d);
  k.build(); const one = (n) => k.hands.byBehavior(n)[0], [pr, ca, fl, sh] = ['projector', 'candle', 'flashlight', 'roller_shade'].map(one); ca.room = 'ext_yard'; fl.room = 'f2_kid'; sh.room = 'f2_kid'; k.frames(3); const h = new Household(sys), heard = k.sounds.length, go = (time) => { sys.timeOfDay = time; sys.events.emit('time', { preset: time, seconds: 0 }); for (let i = 0; i < 5; i++) { h.sweep(); k.frames(1); } };
  for (let i = 0; i < 5; i++) { h.sweep(); k.frames(1); } ok(pr.on && pr.film === 'menu' && pr.bright === 1, `20:24: the menu, bright at once (${pr.on} ${pr.film} ${pr.bright})`); ok(ca.lit && ca.flame.level === 1, 'the candle burns'); ok(!fl.on, 'no flashlight yet'); near(sh.joint.open01, 0.93, 0.01, 'the shade is down'); near(sh.shown, sh.joint.value, 1e-6, 'its cloth too');
  const loud = k.sounds.slice(heard).map(([n]) => n).filter((n) => !/fan|hum/.test(n)); ok(!loud.length, `heard: ${loud}`); go('night'); ok(!pr.on && !ca.lit && fl.on && sh.joint.open01 > 0.9, `22:38: ${pr.on} ${ca.lit} ${fl.on}`);
  fl.set(false); sh.joint.set(0.3); go('late'); go('night'); ok(!fl.on, 'somebody put the flashlight out: it stays out'); go('afternoon'); near(sh.joint.value, 0.3, 1e-6, 'the shade somebody moved stays'); go('evening'); near(sh.joint.value, 0.3, 1e-6, 'also in the evening'); ok(pr.on && ca.lit, 'the others as before'); ca.light(false); go('night'); go('evening'); ok(!ca.lit, 'blown out by hand');
  go('afternoon'); ok(!pr.on && !ca.lit && !fl.on, 'by day nothing'); ok(!k.problems.length, k.problems.join(' | '));
});
test('fans and the second screen: on or off without a sound, and whoever touches them decides', async () => {
  const B = { lamp: lampBehaviour }; for (const n of ['exhaust_fan', 'ceiling_fan']) B[n] = (await import(`../src/behaviors/${n}.js`)).default; const k = await kitchen(B), { sys, scene } = k; lights(sys); sys.timeOfDay = 'afternoon'; k.THREE ??= sys.THREE;
  const e = k.node('fan_hallbath', [0, 2.6, 0], scene, { behavior: 'exhaust_fan' }); k.box('grille', [0.3, 0.02, 0.3], [0, 0, 0], e); const c = k.node('fan_guest', [2, 2.6, 0], scene, { behavior: 'ceiling_fan', speed: 1 }), ro = k.node('rotor', [0, -0.2, 0], c, { part: 'rotor' }); k.box('blade', [1.2, 0.01, 0.12], [0, 0, 0], ro);
  k.build(); const one = (n) => k.hands.byBehavior(n)[0], ex = one('exhaust_fan'), ce = one('ceiling_fan'); ex.room = 'f2_hallbath'; ce.room = 'f2_guest'; const screen = { role: 'screen', n: 1, on: true, room: 'f2_office' }, main = { role: 'main', live: true, room: 'f2_office' }, reg = sys.interact.registry, named = reg.named.bind(reg); reg.named = (n) => (n === 'computer' ? [main, screen] : named(n));
  const h = new Household(sys), go = (time) => { sys.timeOfDay = time; sys.events.emit('time', { preset: time, seconds: 0 }); for (let i = 0; i < 4; i++) { h.sweep(); k.frames(1); } }; go('afternoon'); ok(!ex.on && ce.speed === 1 && screen.on, 'by day: fan of the bathroom off, the one over the bed on low, both screens on');
  const heard = k.sounds.length; go('evening'); ok(ex.on && ex.k > 0.9 && !screen.on && main.live && ce.speed === 1, `20:24: ${ex.on} ${ex.k} ${screen.on} ${ce.speed}`); const loud = k.sounds.slice(heard).map(([n]) => n).filter((n) => !/fan|hum/.test(n)); ok(!loud.length, `heard: ${loud}`);
  go('night'); ok(!ex.on && ce.speed === 2, `22:38: ${ex.on} ${ce.speed}`); k.frames(620); ok(ex.k === 0, `it ran down: ${ex.k}`); ce.set(3); screen.on = true; go('evening'); go('night'); ok(ce.speed === 3 && screen.on, 'somebody pulled the chain and pressed the button: it stays so'); ok(!k.problems.length, k.problems.join(' | '));
});
test('key and light follow each other; the plan does not touch what somebody switched', async () => {
  const [k, n, key, L] = await room(); PLAN.g_lamp = [[at(20), at(23), 1]]; try {
    k.frames(20); const j = k.sys.joints.of(key), g = L.group('g_lamp'); ok(g.on && !g.manual && j.open01 > 0.9, `evening: on, key turned (${g.level}, ${j.open01})`); k.sys.timeOfDay = 'afternoon'; k.sys.events.emit('time', { preset: 'afternoon', seconds: 0 }); k.frames(3); ok(!g.on && j.open01 < 0.1, 'afternoon: off, key back');
    const b = k.hands.byBehavior('lamp')[0]; ok(b.prompt({}) === 'Turn on lamp', b.prompt({})); b.interact('use', {}); k.frames(40); ok(g.on && g.manual && j.open01 > 0.9, 'a click turns key and light'); k.sys.events.emit('time', { preset: 'afternoon', seconds: 0 }); k.frames(3); ok(g.on, 'what somebody switched stays'); g.set(0); k.frames(2); ok(j.open01 < 0.1, 'wall switch moves the key');
    ok(!k.problems.length, k.problems.join(' | '));
  } finally { delete PLAN.g_lamp; }
});
test('a lamp that is carried away takes its light along and brings it back', async () => {
  for (const baked of [true, false]) {
    const [k, n, key, L] = await room(baked ? ['g_lamp'] : []); k.frames(20); const g = L.group('g_lamp'); g.set(1); const from = n.getWorldPosition(new k.THREE.Vector3()); ok(g.home === 1 && !L.made.length, 'at its place'); k.phys.place(n, from.clone().add(new k.THREE.Vector3(1.2, 0, 0))); k.frames(20);
    if (!baked) { ok(g.home === 1 && !L.made.length, 'without a map it had a small light all along'); continue; }
    ok(g.home === 0, `the map is dark: ${g.home}`); near(L.made[0]?.o.watts ?? 0, 8, 1e-6, 'watts'); ok(L.made.length === 1 && L.made[0].level === 1 && L.made[0].o.group === 'g_lamp', 'one small light with all the watts'); ok(g.steps === 4, `${g.steps} steps`);
    k.phys.place(n, from); k.frames(20); ok(g.home === 1 && L.made[0].gone && L.made.length === 1, 'back at its place'); ok(!k.problems.length, k.problems.join(' | '));
  }
});
test('dimmer: a click brings back the brightness somebody left', async () => {
  const k = await kitchen({ lamp: lampBehaviour, dimmer: dimmerBehaviour }), L = lights(k.sys); const n = k.node('dimmer_x', [0, 1.2, -1], k.scene, { behavior: 'dimmer', group: 'f1_dining_accent' }), s = k.node('knob', [0, 0, 0.02], n, { part: 'knob', joint: 'rotary', axis: 'z', min: 0, max: 270 });
  k.box('knob_m', [0.04, 0.04, 0.02], [0, 0, 0], s); k.box('col_knob', [0.04, 0.04, 0.02], [0, 0, 0], s); k.build(); k.frames(5); const j = k.sys.joints.of(s), g = L.group('f1_dining_accent'), b = k.hands.byBehavior('dimmer')[0]; g.set(0.7, 0, 'plan'); k.frames(3); near(j.open01, 0.7, 0.03, 'the knob stands where the light is');
  b.interact('use', {}); k.frames(80); ok(g.goal === 0, `off: ${g.goal}`); b.interact('use', {}); k.frames(80); near(g.goal, 0.7, 0.03, 'as bright as before'); ok(!k.problems.length, k.problems.join(' | '));
});
test('with the real lights of the house (world/light.js)', async () => {
  const { createLights } = await import('../src/world/light.js'), k = await kitchen({}), { sys, THREE } = k, state = new Map(), hs = new Map(), mats = { emitters: new Set(), addPatch() {}, forget() {}, setSky() {} };
  Object.assign(sys, { hs: (n) => hs.get(n) ?? {}, settings: { smallLights: 4, smallSpots: 2 }, timeOfDay: 'evening', world: { lampScale: 0.04, visibility: { visibleRooms: new Set() } } }); sys.interact = null; const L = createLights(sys, mats), house = new Household(sys);
  const sky = new THREE.Texture(), tex = new THREE.Texture(), c = L.addRoom('f1_living', { lm: { sky, groups: ['f1_living_accent', 'f1_living_main', 'f1_dining_accent'], groupTex: tex, scales: [1, 1, 1] } }); house.sweep(); L.update(1); L.update(1);
  const lv = () => c.lm.uLmLv.value.toArray().map((x) => +x.toFixed(3)).join(); ok(lv() === '1,0,0.49,0', `evening: ${lv()}`);
  const lamp = new THREE.Group(), bulb = new THREE.Group(), glow = new THREE.Group(); lamp.add(bulb, glow); glow.position.y = 0.05; sys.scene.add(lamp); hs.set(bulb, { light: { group: 'f1_living_accent', type: 'point', watts: 5.4, kelvin: 2700 } }); hs.set(glow, { light: { group: 'f1_living_accent', type: 'point', watts: 3.6, kelvin: 2600 } });
  const at = new THREE.Vector3(), rec = { home: { p: at.clone(), q: new THREE.Quaternion() }, p1: at.clone(), q1: new THREE.Quaternion() }; sys.physics = { recOf: () => rec }; rec.p1.x = 1; for (let i = 0; i < 6; i++) house.takeAlong('f1_living_accent', lamp); L.update(0.2); L.update(0.2); L.update(0.2);
  const lit = sys.scene.children.filter((x) => x.isPointLight && x.intensity > 0); if (L.group('f1_living_accent').away) { ok(lv() === '0,0,0.49,0', `carried away: ${lv()}`); ok(lit.length === 1, `${lit.length} small lights`); near(lit[0].intensity, 0.04 * 9 / 4 / Math.PI, 1e-4, 'all its watts in one light'); rec.p1.x = 0; for (let i = 0; i < 6; i++) house.takeAlong('f1_living_accent', lamp); L.update(0.2); ok(lv() === '1,0,0.49,0', `back: ${lv()}`); } else { ok(lv() === '1,0,0.49,0' && !lit.length, 'light.js has no away() yet: the light stays where it was baked'); say('patch.mjs not applied yet: carried lamps leave their light behind'); }
  sys.timeOfDay = 'night'; sys.events.emit('time', { preset: 'night', seconds: 0 }); L.update(1); ok(lv() === '0,0,0,0', `night: ${lv()}`); ok(!k.problems.length, k.problems.join(' | '));
});
test('lamps nobody can see do not take the small lights away from the one beside the sofa', async () => {
  const { createLights } = await import('../src/world/light.js'), k = await kitchen({}), { sys, THREE } = k, mats = { emitters: new Set(), addPatch() {}, forget() {}, setSky() {} }, V = { visibleRooms: new Set(['f1_living', 'f1_dining']), cameraRoom: 'f1_living' };
  Object.assign(sys, { hs: () => ({}), settings: { smallLights: 4, smallSpots: 0 }, timeOfDay: 'night', world: { lampScale: 0.04, visibility: V, roomAt: (p) => (p.z < 0 ? 'f1_living' : null) } }); const L = createLights(sys, mats), at = (x, z) => { const n = new THREE.Group(); n.position.set(x, 1, z); sys.scene.add(n); n.updateMatrixWorld(true); return n; };
  sys.camera.position.set(0, 1.5, -6); const porch = [0, 1, 2, 3, 4].map((i) => L.small(at(i * 0.6 - 1.2, 0.5), { type: 'rect', watts: 9 })), sofa = L.small(at(4, -9), { type: 'point', watts: 5.4 }); for (let i = 0; i < 4; i++) L.update(0.1);
  if (!L.group('x').away) { say('patch.mjs not applied yet'); return; } ok(sofa.light, 'the lamp in the room has a light'); ok(porch.filter((p) => p.light).length === 3, 'the others share the rest'); V.cameraRoom = null; V.visibleRooms.clear(); sys.camera.position.set(0, 1.5, 4); for (let i = 0; i < 40; i++) L.update(0.1); ok(porch.filter((p) => p.light).length === 4 && !sofa.light, 'in front of the house the porch');
});
test('windows of the neighbours: colours, a television, somebody walks past', async () => {
  const windows = (await import('../src/behaviors/life_windows.js')).default; if (!windows.move) return say('patch.mjs not applied yet: all in one colour');
  const k = await kitchen({}), { sys, THREE } = k, N = 60, pos = new Float32Array(N * 12), idx = []; lights(sys).group('street_homes').set(0.13, 0, 'plan'); sys.timeOfDay = 'evening';
  for (let i = 0; i < N; i++) { pos.set([i * 2, 0, 0, i * 2 + 1, 0, 0, i * 2 + 1, 1, 0, i * 2, 1, 0], i * 12); idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx); const plain = new THREE.MeshStandardMaterial(), m = new THREE.Mesh(g, plain); m.name = 'house_a_rooms'; m.userData = { hs: { group: 'street_homes' } }; sys.scene.add(m);
  const w = Object.create(windows); w.setup(null, {}, sys); w.update(0.1); const h = w.homes[0]; ok(h?.units.length === N, `${h?.units.length} windows`); ok(m.material !== plain && m.material.vertexColors, 'own colours'); near(m.material.color.r, 1.6 * 0.13 ** 2, 1e-6, 'strength follows the group');
  const kinds = new Set(h.units.map((u) => u.color.join())), tv = h.units.filter((u) => u.tv).length; ok(kinds.size >= 4, `${kinds.size} colours`); ok(tv >= 1 && tv <= 14, `${tv} televisions`); say(`${kinds.size} colours, ${tv} televisions in ${N} windows`);
  let cuts = 0, passes = 0, last = null, low = 1; const one = h.units.find((u) => u.tv); let was = one.light; for (const u of h.units) u.on = true; for (let i = 0; i < 6000; i++) { w.move(h, 0.1); if (one.light !== was) { cuts++; was = one.light; } if (h.passing) { low = Math.min(low, h.tint.array[h.passing.at[0] * 3] / (h.passing.color[0] * h.passing.light)); if (h.passing !== last) passes++; } last = h.passing; }
  ok(cuts > 300 && cuts < 1500, `${cuts} cuts in ten minutes`); ok(passes >= 2 && passes <= 20 && low < 0.6 && low > 0.5, `${passes} people, down to ${low.toFixed(2)}`); for (const u of h.units) if (!u.tv && u !== h.passing) near(h.tint.array[u.at[0] * 3], u.color[0] * u.light, 1e-5, 'as before when nobody passes');
  sys.timeOfDay = 'afternoon'; w.update(0.1); ok(m.material === plain, 'by day as it was'); w.dispose(); ok(m.geometry === g, 'put back');
});
await run();
