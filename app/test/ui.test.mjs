// The logic of the interface without a page: first minute, line at the crosshair, what can be done, languages, settings, morning, photo lens.
//   node app/test/ui.test.mjs [part of a name]
import { readFileSync, readdirSync } from 'node:fs';
import * as THREE from 'three';
import { Actions, isStatement } from '../src/ui/actions.js';
import { First } from '../src/ui/first.js';
import { AFTER, LEAVE, Line, STAYS } from '../src/ui/line.js';
import { LANGUAGES, language, onLanguage, setLanguage, t, tr } from '../src/ui/lang/index.js';
import { thing } from '../src/ui/lang/de_things.js';
import { Edge, HIGHEST, LOWEST } from '../src/ui/edge.js';
import { Hear } from '../src/ui/hear.js';
import { IDS, Ideas } from '../src/ui/ideas.js';
import { FAR, Film, LENS, NEAR, aperture, crop, fileName, fovToMm, lensAt, lensPlace, lensPoint, metresAt, metresPlace, mmToFov, shear } from '../src/ui/lens.js';
import { MORNING, MorningLamps, hasMorning, installMorning } from '../src/ui/morning.js';
import { Keys } from '../src/ui/keys.js';
import { FIELDS, KEEP, Settings, clean } from '../src/ui/settings.js';
import { TOOLS, breaks, toolWords } from '../src/ui/verbs.js';

// a tiny runner of its own: interact.kit.mjs would start the whole physics
const tests = [], notes = [], ok = (c, m) => { if (!c) throw new Error(m); }, same = (a, b, m) => ok(JSON.stringify(a) === JSON.stringify(b), `${m}: got ${JSON.stringify(a)}, want ${JSON.stringify(b)}`), near = (a, b, tol, m) => ok(Math.abs(a - b) <= tol, `${m}: got ${a}, want ${b} +- ${tol}`), test = (n, f) => tests.push([n, f]), say = (x) => notes.push(x);

const DT = 1 / 60, idle = { looked: 0, walked: 0, held: false, plain: false, hover: false, busy: false };
const wait = (first, seconds, s = idle) => { for (let i = 0; i < Math.round(seconds * 60); i++) first.update(DT, s); };
/** A house made of plain objects. */
function fake({ target = null, prompt = '', held = null, surface = null, chain = [], seated = null } = {}) {
  const map = new Map(), subs = new Map(), sys = {
    timeOfDay: 'afternoon', quality: 'high', frame: 0, sent: [], player: { seated, seats: { now: seated }, crouch: 0, sensitivity: 1, handheld: 1, turned: [], turn: null },
    state: { get: (k, d) => (map.has(k) ? map.get(k) : d), set: (k, v) => map.set(k, v), has: (k) => map.has(k), clear: () => map.clear(), map },
    events: { on(n, f) { (subs.get(n) ?? subs.set(n, []).get(n)).push(f); }, emit(n, d) { sys.sent.push([n, d]); subs.get(n)?.forEach((f) => f(d)); } },
    setTime(p, s) { sys.timeOfDay = p; sys.events.emit('time', { preset: p, seconds: s }); }, setQuality(q) { sys.quality = q; }, setFov(f) { sys.fov = f; }, audio: { setVolume(v) { sys.volume = v; } }, report: (w, e) => { throw new Error(`${w}: ${e.message}`); },
    interact: { prompt, aim: { target, surface }, hand: { active: !!held, node: held, rec: held ? { node: held } : null, mode: 'hold', small: true }, heldChain: () => chain, lazyEvent: () => ({ tool: false }), play: { keysOf: () => null }, torch: { on: false } },
  };
  sys.player.turn = (x, y, s) => sys.player.turned.push([x, y, s]); return sys;
}
const short = (l) => l.map((a) => `${a.input}:${a.words || a.say}`);

test('first minute: a person who just walks off never sees a line', () => {
  let saves = 0; const f = new First({}, () => saves++); wait(f, 1, { ...idle, looked: 10 }); same(f.now, '', 'while looking'); wait(f, 1.5, { ...idle, looked: 5, walked: 0.02 }); same(f.now, '', 'while walking'); f.grab(); f.drop(true); f.more(); ok(f.finished, 'all done'); ok(saves >= 5, 'saved');
});
test('first minute: every line comes when needed and goes by doing it', () => {
  const kept = {}, f = new First({}, (x) => Object.assign(kept, x)); wait(f, 2); same(f.now, 'look', 'after two seconds'); wait(f, 0.6, { ...idle, looked: 12 }); same(f.now, '', 'has looked');
  wait(f, 2.4); same(f.now, 'walk', 'next'); wait(f, 0.6, { ...idle, walked: 0.04 }); same(f.now, '', 'has walked'); wait(f, 9.2); same(f.now, 'take', 'nothing touched for nine seconds'); f.grab(); same(f.now, '', 'has taken');
  const inHand = { ...idle, held: true, plain: true }; wait(f, 1, inHand); same(f.now, 'throw', 'something in the hand'); f.drop(false); wait(f, 0.1); same(f.now, '', 'put down'); wait(f, 1, inHand); f.drop(true); wait(f, 1.6); same(f.now, 'more', 'the long list'); f.more(); ok(f.finished, 'finished');
  const again = new First(kept); ok(again.finished, 'the next visit is quiet'); wait(again, 20); same(again.now, '', 'nothing comes');
});
test('first minute: a tool is not to be thrown, a line gives up, never more than three visits', () => {
  let f = new First({ look: 9, walk: 9, take: 9 }); wait(f, 3, { ...idle, held: true, plain: false }); same(f.now, '', 'tool in the hand'); let kept = {};
  for (let visit = 0; visit < 3; visit++) { f = new First(kept, (x) => (kept = x)); wait(f, 2); same(f.now, 'look', `visit ${visit}`); wait(f, 15); ok(f.now !== 'look', 'gave up'); } f = new First(kept); wait(f, 5); ok(f.now !== 'look', 'the fourth visit does not ask any more');
  f = new First('nonsense'); wait(f, 1); f = new First(null); wait(f, 1); f = new First({ look: 'x' }); same(f.saved.look, 0, 'nonsense in the memory of the browser');
});

test('line: comes after a moment, goes after reading, comes back for the next thing', () => {
  const l = new Line(), a = [{ words: 'Open' }], b = [{ words: 'Pick up' }], run = (list, s, stay) => { let n = 0; for (let i = 0; i < Math.round(s * 60); i++) if (l.update(DT, list, stay)) n++; return n; };
  same(run(a, AFTER * 0.6), 0, 'a glance shows nothing'); same(run(a, 0.1), 1, 'drawn once'); ok(l.on && l.shown === a, 'is there'); same(run(a, STAYS + 0.2), 1, 'gone once'); ok(!l.on, 'gone'); same(run(a, 3), 0, 'stays away while the same thing is looked at');
  same(run(b, 0.2), 1, 'next thing'); same(run(null, LEAVE * 0.5), 0, 'eyes pass a gap'); ok(l.on, 'still there'); same(run(null, 0.2), 1, 'gone after leaving'); same(run(a, 0.2), 1, 'looking again shows it again'); run(a, 30, true); ok(l.on, 'stay = stays'); l.clear(); ok(!l.on && !l.shown, 'cleared');
});

test('actions: words and keys of the thing, two at most make sense, statements have no key', () => {
  const of = (o, all) => short(new Actions(fake(o)).get(1, all)), node = {}, drawer = { kind: 'pull', key: 1, node, joint: {} };
  same(of({ target: drawer, prompt: 'Open top drawer' }), ['use:Open top drawer', 'hold:do.pull'], 'drawer'); same(of({ target: { ...drawer, joint: { locked: true, lockReason: 'Locked, the key hangs in the hall' } }, prompt: 'Locked, the key hangs in the hall' }), [':Locked, the key hangs in the hall'], 'locked');
  same(of({ target: { kind: 'press', key: 2, node }, prompt: 'Hold for water' }), ['hold:Water'], 'hold for'); same(of({ target: { kind: 'lever', key: 2, node }, prompt: 'Hold the bar down' })[0], 'hold:Press the bar down', 'hold down'); same(of({ target: { kind: 'press', key: 2, node }, prompt: 'The kettle is empty' }), [':The kettle is empty'], 'statement'); same(of({ target: { kind: 'knob', key: 3, node }, prompt: 'Turn dial' }), ['use:Turn dial', 'wheel:do.turnBit'], 'knob');
  same(of({}), [], 'nothing in front, nothing to say'); same(of({ target: { kind: 'prop', key: 4, node, chain: [] }, prompt: '' }), [], 'a behaviour that wants silence');
  const chair = { kind: 'prop', key: 5, node, seat: {}, rec: { mass: 6, hs: { name: 'chair' } }, chain: [] }; same(of({ target: chair, prompt: 'Sit down' }), ['use:Sit down', 'hold:do.chair'], 'chair');
  const mug = { kind: 'prop', key: 6, node, rec: { mass: 0.3, hs: { name: 'candle' } }, chain: [{ interact() {} }] }; same(of({ target: mug, prompt: 'Blow out candle' }), ['use:Blow out candle', 'hold:Pick up candle'], 'a thing that is used by a click is taken by holding');
  ok(of({}, true).length >= 6, 'the long list tells what the body can do'); same(of({ seated: { lie: false } }, true), ['jump:do.up', 'crouch:do.lie', 'fast:do.forward'], 'sitting');
  for (const s of ['The jug is missing', 'It needs a bulb', 'Too hot to hold', 'Open the door first', 'Defrost is on', 'Lamp has no power', 'Locked']) ok(isStatement(s), `statement: ${s}`); for (const s of ['Open top drawer', 'Turn on the light', 'Pick up the piece', 'Italian cookbook']) ok(!isStatement(s), `no statement: ${s}`);
});
test('actions: things in the hand', () => {
  const held = {}, floor = { rec: {}, normal: { y: 1 }, distance: 1 }, wall = { rec: {}, normal: { y: 0 }, distance: 1 }, of = (o, all) => short(new Actions(fake({ held, ...o })).get(1, all));
  same(of({ surface: floor }).slice(0, 2), ['put:do.put', 'right:do.throw'], 'mug over a table'); same(of({ surface: wall }).slice(0, 2), ['put:do.drop', 'right:do.throw'], 'mug at a wall'); same(of({}).slice(0, 1), ['put:do.drop'], 'mug in the air');
  same(of({ surface: floor, chain: [{ behavior: 'pour', litres: 0.5 }] }).slice(0, 2), ['put:do.put', 'rightHold:Pour'], 'milk'); same(of({ surface: floor, chain: [{ behavior: 'pour', litres: 0 }] }).slice(0, 2), ['put:do.put', 'right:do.throw'], 'empty milk');
  same(of({ surface: floor, target: { kind: 'prop', key: 1, chain: [] }, chain: [{ behavior: 'use_write', can: () => 'Write' }] }).slice(0, 2), ['put:do.put', 'rightHold:Write'], 'pen over paper'); const a = new Actions(fake({ held, surface: floor })), l = a.get(1); ok(a.get(1) === l && a.get(1) === l, 'the same list while nothing changes');
  const own = toolWords({}, [{ behavior: 'x', inHand: () => ({ right: 'Ring it' }) }], null, null); same([own.right, own.by], ['Ring it', 'x'], 'inHand of a new behaviour'); let told = 0; const bad = { behavior: 'y', inHand() { throw new Error('no'); } }, sys = { report: () => told++ }; toolWords(sys, [bad], null, null); toolWords(sys, [bad], null, null); same(told, 1, 'a mistake is told once');
  for (const k in TOOLS) { const w = TOOLS[k]({ behavior: k, kind: '', hs: {}, node: {} }, null, []); if (w) for (const x in w) ok(['right', 'rightHold', 'key', 'wheel', 'rightWheel', 'click'].includes(x) && /^[A-Z]/.test(w[x]), `${k}: ${x}`); } same([breaks({ dmg: { kind: 'egg', words: 'crack it' } }), breaks({ dmg: { kind: 'can', words: '' } }), breaks({ dmg: { kind: 'egg', words: 'crack it', gone: true } }), breaks({ dmg: { kind: 'egg' } }), breaks(null)], ['Crack it', '', '', '', ''], 'break: only what damage.js says two hands can do');
});
test('actions: the words follow the state of the tool', () => {
  const w = (b, k) => TOOLS[k ?? b.behavior](b, null, [])?.[Object.keys(TOOLS[k ?? b.behavior](b, null, []) ?? {})[0]] ?? null, m = (o) => TOOLS.use_measure({ state: 'in', lock: false, ...o });
  same([m({}).right, m({}).key, m({ state: 'hooked' }).right, m({ state: 'hooked' }).key, m({ state: 'hooked', lock: true }).key, m({ state: 'free' }).key, m({ state: 'back' })], ['Hook it on', 'Pull the tape out', 'Read it off', 'Lock the tape', 'Let the tape in', 'Let the tape in', null], 'tape measure');
  same([w({ label: 'marker', hood: [1] }, 'use_write'), w({ label: 'pencil', hood: [] }, 'use_write'), w({ label: 'pen', hood: [] }, 'use_write'), w({ label: 'crayon', hood: [] }, 'use_write')], ['Cap on or off', 'Turn it around', 'Click the pen', null], 'pens'); same([w({ liquid: { level: 0 }, hs: {} }, 'cookpot'), w({ liquid: { level: 0.4 }, hs: {} }, 'cookpot'), w({ hs: {} }, 'cookpot')], [null, 'Pour it out', null], 'an empty pot has nothing to pour'); same([w({ litres: 0 }, 'use_watering'), w({ litres: 1 }, 'use_watering')], [null, 'Pour'], 'watering can');
  const held = {}, of = (chain, all) => { const s = fake({ held, surface: { rec: {}, normal: { y: 1 }, distance: 1 }, chain }); s.interact.hand.rec.mat = 'paper'; return short(new Actions(s).get(1, all)); }; same(of([]).slice(0, 3), ['put:do.put', 'close:do.close', 'right:do.throw'], 'a letter is there to be read'); same(of([{ behavior: 'use_coin' }]).slice(0, 2), ['put:do.put', 'key:Flip it'], 'what a thing is good for comes before throwing it'); ok(of([], true).includes('rightHold:do.throwFar'), 'the long list tells how to throw farther');
  same(of([{ behavior: 'use_notepad', left: 3 }]).filter((x) => x.startsWith('right')), ['right:Take a note'], 'the right button does not throw a block of paper'); const book = of([{ behavior: 'book', reading: true }]); ok(book.includes('wheel:do.wheel') && book.includes('rightWheel:Leaf through'), 'the wheel alone only brings the book nearer');
  const car = { kind: 'prop', key: 1, node: {}, rec: { mass: 0.05, hs: { name: 'toy car' } }, chain: [{ behavior: 'use_pullback', interact() {} }] }; same(short(new Actions(fake({ target: car, prompt: 'Pull back' })).get(1)), ['hold:Pull back', 'use:Pick up toy car'], 'pull back: the button stays down');
});
test('edge: only something a person can climb, and only after a moment in front of it', () => {
  // a house of boxes: [x0, x1, y0, y1, z0, z1, kind, mass]; rays as physics/index.js answers them, 0 when they begin inside
  const world = (boxes) => ({ raycast(o, d, max) { let best = null; for (const [x0, x1, y0, y1, z0, z1, kind = 'static', mass = 0] of boxes) { const lo = [x0, y0, z0], hi = [x1, y1, z1], p = [o.x, o.y, o.z], v = [d.x, d.y, d.z]; let a = 0, b = max, n = -1; for (let i = 0; i < 3; i++) { if (Math.abs(v[i]) < 1e-9) { if (p[i] < lo[i] || p[i] > hi[i]) { b = -1; break; } continue; } let t0 = (lo[i] - p[i]) / v[i], t1 = (hi[i] - p[i]) / v[i]; if (t0 > t1) [t0, t1] = [t1, t0]; if (t0 > a) { a = t0; n = i; } b = Math.min(b, t1); } if (b < a) continue; if (!best || a < best.distance) best = { distance: a, normal: new THREE.Vector3(...[0, 1, 2].map((i) => (i === n ? -Math.sign(v[i]) : 0))), rec: { kind, mass } }; } return best; } });
  const at = (boxes, yaw = 0) => { const s = { player: { position: new THREE.Vector3(0, 0, 0), yaw, grounded: true, speed: 0, crouch: 0, legs: {} }, input: { move: { x: 0, y: 1 } }, physics: world(boxes), interact: {} }; return [new Edge(s), s]; }, counter = [-1, 1, 0, 0.91, -0.9, -0.3];
  near(at([counter])[0].top(), 0.91, 1e-6, 'a counter'); near(at([[-0.9, -0.3, 0, 0.45, -1, 1]], Math.PI / 2)[0].top(), 0.45, 1e-6, 'a chair on the left, looking left'); same(at([[-1, 1, 0, 2.4, -0.9, -0.3]])[0].top(), 0, 'a wall'); same(at([[-1, 1, 0, 0.18, -0.9, -0.3]])[0].top(), 0, 'a stair is walked'); same(at([[-1, 1, 0, 1.3, -0.9, -0.3]])[0].top(), 0, 'too high'); same(at([counter, [-1, 1, 1.45, 2.2, -0.9, -0.3]])[0].top(), 0, 'cabinets above it'); same(at([[-1, 1, 0, 0.91, -0.9, -0.3, 'joint']])[0].top(), 0, 'a door or drawer'); same(at([[-1, 1, 0, 0.4, -0.9, -0.3, 'prop', 1]])[0].top(), 0, 'a cardboard box'); ok(LOWEST < 0.45 && HIGHEST === 1.12, 'as in player.js');
  const [e, s] = at([counter]); let n = 0; for (let i = 0; i < 40; i++) if (e.update(DT)) n++; same(n, 0, 'not at once'); for (let i = 0; i < 20; i++) if (e.update(DT)) n++; same(n, 1, 'then once'); for (let i = 0; i < 40; i++) if (e.update(DT)) n++; same(n, 1, 'and not every picture'); s.player.speed = 1; for (let i = 0; i < 120; i++) if (e.update(DT)) n++; same(n, 1, 'walking is not standing in front of it');
});
test('sounds in words: only when wanted, only what one would turn round for, and from where', () => {
  let on = true; const said = [], played = [], dog = { at: new THREE.Vector3(0, 0, 3) }, clock = { node: Object.assign(new THREE.Object3D(), {}) }, sys = { player: { position: new THREE.Vector3(), yaw: 0 }, byBehavior: (n) => (n === 'life_dog' ? [dog] : n === 'alarm_clock' ? [clock] : []), audio: { play(n, o) { played.push(n); return 7; }, tone() { played.push('tone'); return 8; } } }; new Hear(sys, () => on, (k, s) => said.push(`${k} ${s}`)); new Hear(sys, () => on, () => said.push('twice')); const v = (x, z) => new THREE.Vector3(x, 1, z);
  same(sys.audio.play('doorbell_chime', { at: v(0, -5) }), 7, 'the sound comes as before'); sys.audio.play('toaster_pop', { at: v(4, 0) }); sys.audio.play('door_slam', { at: v(-4, 1) }); sys.audio.play('break_glass', { at: v(0, 5) }); sys.audio.play('drawer_close', { at: v(0, 5) }); sys.audio.play('break_ceramic', { at: v(0, 5), gain: 0.05 }); sys.audio.play('car_door_close', { at: v(0, -60) }); same(said, ['hear.bell ', 'hear.toast right', 'hear.slam left', 'hear.glass behind'], 'words'); sys.audio.play('doorbell_chime'); same(said.length, 4, 'not twice in a row');
  said.length = 0; same(sys.audio.tone({ at: v(0.1, 3.1).setY(0.45), db: 82 }), 8, 'tone'); clock.node.position.set(2, 0, 0); clock.node.updateMatrixWorld(); sys.audio.tone({ at: clock.node, gain: 0.02 }); sys.audio.tone({ at: clock.node, gain: 0.2 }); sys.audio.tone({ at: v(9, 9), db: 82 }); same(said, ['hear.dog behind', 'hear.alarm right'], 'the dog and the alarm clock, not its ticking'); sys.player.yaw = Math.PI / 2; same(new Hear({ player: sys.player }, () => on, () => {}).side(v(-4, 0)), '', 'looking left, what is left is in front'); on = false; sys.audio.play('kettle_whistle'); same(said.length, 2, 'off'); for (const k of ['bell', 'dog', 'behind', 'left', 'right']) ok(`hear.${k}` in LANGUAGES.en.text, k); new Hear({}, () => true, () => {});
});
test('something to try: what is in the house, never what was done, others every time', () => {
  const here = new Set(['piano', 'candle', 'use_deck', 'toaster', 'globe']), kept = {}, sys = { byBehavior: (n) => (here.has(n) ? [{}] : []) }, i = new Ideas(sys, null, (x) => Object.assign(kept, x)); const a = i.next(), b = i.next(); same([a.length, b.length], [3, 3], 'three'); ok(a.join() !== b.join(), 'others the next time'); const all = new Set([...a, ...b, ...i.next(), ...i.next()]); ok(!all.has('candle') && !all.has('record') && all.has('piano'), 'a candle needs a match, no record player no record'); here.add('use_match'); ok([...i.next(), ...i.next(), ...i.next(), ...i.next()].includes('candle'), 'now it is there');
  i.used([{ behavior: 'use_deck' }], null); i.used(null, [{ behavior: 'use_brick' }, { behavior: 'piano' }]); i.used(null, [{ behavior: 'candle' }]); same(Object.keys(kept), ['cards', 'piano'], 'done'); i.used(null, [{ behavior: 'candle' }], true); ok(kept.candle, 'lit with a match in the hand'); const again = new Ideas(sys, kept); ok(![...again.next(), ...again.next()].some((x) => kept[x]), 'does not come back'); for (const id of IDS) i.mark(id); same(i.next(), [], 'all done'); for (const id of IDS) ok(`try.${id}` in LANGUAGES.en.text, id); new Ideas(sys, 'nonsense').next();
});
test('photo: shapes of the saved picture', () => {
  same([crop(1600, 900, 'whole'), crop(1600, 900, '32'), crop(1600, 900, '11'), crop(1600, 900, '45'), crop(900, 1600, '32'), crop(900, 1600, 'x')], [{ x: 0, y: 0, w: 1600, h: 900 }, { x: 125, y: 0, w: 1350, h: 900 }, { x: 350, y: 0, w: 900, h: 900 }, { x: 440, y: 0, w: 720, h: 900 }, { x: 0, y: 125, w: 900, h: 1350 }, { x: 0, y: 0, w: 900, h: 1600 }], 'crop');
});
test('keys: the word of the device', () => {
  const k = new Keys(); same([k.label('use'), k.label('key'), k.label('more'), k.labels('walk').join('')], ['Click', 'E', 'Tab', 'WASD'], 'desk'); ok(k.use('pad', 'Wireless Controller (Vendor: 054c)'), 'changed'); ok(!k.use('pad', 'Wireless Controller (Vendor: 054c)'), 'not changed'); ok(k.label('use') && k.label('menu'), 'pad'); same([k.labels('palms'), k.label('rightWheel')], [[], ''], 'only with a keyboard'); k.use('touch'); same(k.label('right'), '', 'fingers have no right button'); ok(k.label('hold'), 'fingers can hold');
});

test('languages: the same texts in all of them, with the same places for names', () => {
  const en = LANGUAGES.en.text, places = (s) => (s.match(/\{\w+\}/g) ?? []).sort().join(); for (const id in LANGUAGES) { const x = LANGUAGES[id].text, less = Object.keys(en).filter((k) => !(k in x)), more = Object.keys(x).filter((k) => !(k in en)); same([less, more], [[], []], id); for (const k in en) { same(places(x[k]), places(en[k]), `${id} ${k}`); ok(!/[\u{1F300}-\u{1FAFF}\u2014]/u.test(x[k]), `${id} ${k}: sign`); } }
  // every key that the code asks for exists
  const src = readdirSync(new URL('../src/ui/', import.meta.url)).filter((f) => f.endsWith('.js')).map((f) => readFileSync(new URL(`../src/ui/${f}`, import.meta.url), 'utf8')).join('\n'); const miss = new Set(); for (const m of src.matchAll(/'((?:k|do|first|help|menu|sheet|set|back|photo|start|play|time|unit|hear|shape)\.[a-zA-Z.]+)'/g)) if (!(m[1] in en)) miss.add(m[1]); miss.delete('photo.js'); same([...miss], [], 'missing texts');
  for (const n in FIELDS) for (const v of FIELDS[n].list ?? []) if (n !== 'lang') ok(`${n}.${v}` in en, `${n}.${v}`);
});
test('languages: German for the lines of the house', () => {
  let heard = ''; const off = onLanguage((id) => (heard = id)); setLanguage('de'); try {
    same([language(), heard], ['de', 'de'], 'changed'); same(t('menu.settings'), 'Einstellungen', 'text'); same(tr('Turn on the light'), 'Licht einschalten', 'phrase'); say(['Open top drawer', 'Pick up mug', 'Close fridge door', 'Turn on burner', 'Pick up jar of buttons', 'Turn on tV'].map((x) => `${x} = ${tr(x)}`).join('; '));
    ok(tr('Open top drawer') !== 'Open top drawer', 'pattern'); same(tr('Something nobody ever wrote'), 'Something nobody ever wrote', 'unknown stays English'); ok(!thing('flibbertigibbet'), 'unknown name'); same(tr(''), '', 'empty'); same(tr(null), '', 'null');
    // which lines of the behaviours have no German yet: information for the next round, not an error
    const dir = new URL('../src/behaviors/', import.meta.url), open = new Set(); let all = 0; for (const f of readdirSync(dir).filter((x) => x.endsWith('.js'))) for (const line of readFileSync(new URL(f, dir), 'utf8').split('\n')) if (/\bprompt\b|\bnote\(|\bcan\(|\binHand\(/.test(line)) for (const m of line.matchAll(/'([A-Z][a-z]+(?: [^'\\]{1,60})?)'/g)) { all++; if (tr(m[1]) === m[1]) open.add(m[1]); }
    say(`${all} lines in the behaviours, without German: ${[...open].join(' | ')}`);
  } finally { setLanguage('en'); off(); } same(tr('Turn on tV'), 'Turn on TV', 'mended');
});

test('settings: whatever is in the memory of the browser, the values are allowed ones', () => {
  same([clean('fov', 200), clean('fov', '70'), clean('fov', NaN), clean('fov', ''), clean('volume', -1), clean('quality', 'x'), clean('handheld', true), clean('handheld', '0.45'), clean('calm', 1), clean('text', null), clean('lang', 'fr')], [95, 70, 76, 76, 0, 'best', 1, 0.45, false, 'normal', 'en'], 'clean');
  const sys = fake(); sys.state.set('volume', 0.3); sys.state.set('ui.fov', 60); sys.state.set('ui.invert', true); const s = new Settings(sys), again = new Settings(sys); s.start(); same([sys.volume, sys.fov], [0.3, 60], 'sent to where they work'); sys.player.turn(3, 4); same(sys.player.turned.at(-1), [3, -4, undefined], 'swapped once, not twice'); again.set('invert', false); s.set('invert', false); sys.player.turn(3, 4); same(sys.player.turned.at(-1).slice(0, 2), [3, 4], 'not swapped');
  s.set('handheld', 0.45); same(sys.player.handheld, 0.45, 'a little'); s.set('calm', true); same([sys.player.handheld, sys.calmMotion], [0, true], 'less motion wins'); s.set('calm', false); same(sys.player.handheld, 0.45, 'and gives back'); s.set('time', 'evening'); same([sys.timeOfDay, s.v.time], ['evening', 'evening'], 'time'); s.set('nothing', 1); ok(KEEP.includes('ui.first') && KEEP.includes('volume') && !KEEP.includes('lock.x'), 'keep'); setLanguage('en');
});
test('morning: added once, only before the first picture, lamps off', () => {
  const sys = fake(), presets = { afternoon: {}, evening: {}, night: {} }; ok(!installMorning(sys) && !hasMorning(sys), 'no renderer'); sys.render = { parts: { presets } }; sys.frame = 5; ok(!installMorning(sys), 'too late'); same(new Settings(sys).times.length, 3, 'three times without it'); sys.frame = 0; ok(installMorning(sys) && hasMorning(sys), 'there'); const p = presets.morning; p.ev = 1; installMorning(sys); ok(presets.morning === p && MORNING.ev === 0, 'not twice, not the original'); same(new Settings(sys).times.length, 4, 'four times');
  // sun as render/sky.js would see it: 0.055, 0.13, 0.30 per air mass, from the light of the afternoon
  const mass = (d) => 1 / Math.sin((d * Math.PI) / 180), k = [0.055, 0.13, 0.3], noon = [4.1, 3.75, 3.25]; for (let i = 0; i < 3; i++) near(MORNING.sun[i], noon[i] * Math.exp(-k[i] * (mass(24) - mass(38))), 0.03, `colour ${i}`);
  const lamp = (manual) => ({ goal: 1, manual, out: [], set(l) { this.goal = l; this.out.push(l); } }), a = lamp(false), b = lamp(true); sys.lights = { groups: new Map([['a', a], ['b', b]]) }; const m = new MorningLamps(sys); m.update(1); same(a.out, [], 'afternoon: nothing'); sys.setTime('morning', 0); same([a.out, b.out], [[0], []], 'off, but not the one somebody switched on'); a.goal = 1; m.update(1); same(a.out, [0], 'switched on later stays on');
});

test('photo: lens and distances', () => {
  near(mmToFov(23), 76, 0.3, 'a phone sees 76 degrees'); for (const x of [0, 0.3, 1]) { near(lensPlace(lensAt(x)), x, 1e-9, 'lens'); near(metresPlace(metresAt(x)), x, 1e-9, 'metres'); } near(fovToMm(mmToFov(50)), 50, 1e-9, 'there and back'); same([Math.round(lensAt(0)), Math.round(lensAt(1)), metresAt(0), Math.round(metresAt(1))], [LENS.min, LENS.max, NEAR, FAR], 'ends');
  near(aperture(50, 1) * 2, 0.0357, 0.0002, '50 mm f/1.4'); same(aperture(50, 0), 0, 'closed'); let x = 0, y = 0, r = 0; for (let i = 0; i < 72; i++) { const p = lensPoint(i, 72); x += p.x; y += p.y; r = Math.max(r, Math.hypot(p.x, p.y)); } near(x / 72, 0, 0.03, 'centred'); near(y / 72, 0, 0.03, 'centred'); ok(r <= 1, 'inside'); ok(/^house-2026-07-11-\d{6}\.jpg$/.test(fileName(new Date(2026, 6, 11, 16, 7, 12))), 'name');
});
test('photo: what is in the sharp plane stands still, the rest moves by the right amount', () => {
  const cam = new THREE.PerspectiveCamera(52, 16 / 9, 0.02, 500), see = (p) => p.clone().applyMatrix4(cam.matrixWorldInverse).applyMatrix4(cam.projectionMatrix), put = (dx, dy, focus) => { cam.position.set(1, 1.6, 2); cam.quaternion.setFromEuler(new THREE.Euler(-0.2, 0.7, 0, 'YXZ')); cam.updateProjectionMatrix(); cam.translateX(dx); cam.translateY(dy); if (dx || dy) shear(cam.projectionMatrix, dx, dy, focus); cam.updateMatrixWorld(true); };
  put(0, 0, 2); const at = (x, y, d) => new THREE.Vector3(x, y, -d).applyMatrix4(cam.matrixWorld), sharp = at(0.3, -0.2, 2), far = at(0.3, -0.2, 6), a = see(sharp), b = see(far); put(0.012, -0.007, 2); near(see(sharp).x, a.x, 1e-6, 'sharp x'); near(see(sharp).y, a.y, 1e-6, 'sharp y');
  const f = cam.projectionMatrix.elements[0]; near(see(far).x - b.x, f * 0.012 * (1 / 2 - 1 / 6), 1e-6, 'behind it'); put(0, 0, 2); near(see(sharp).x, a.x, 1e-9, 'back again');
});
test('photo: adding pictures', () => {
  const w = 16, h = 16, one = new Uint8ClampedArray(w * h * 4); for (let i = 0; i < w * h; i++) { one[i * 4] = i; one[i * 4 + 1] = 255 - i; one[i * 4 + 2] = i ^ 85; one[i * 4 + 3] = 255; } const film = new Film(w, h); for (let k = 0; k < 24; k++) film.add(one); const out = film.read(new Uint8ClampedArray(w * h * 4)); let worst = 0; for (let i = 0; i < out.length; i++) worst = Math.max(worst, Math.abs(out[i] - one[i])); ok(worst <= 1, `the same picture 24 times is that picture (off by ${worst})`);
  const f = new Film(1, 1); f.add([255, 0, 0, 255]); f.add([0, 0, 0, 255]); const px = f.read(new Uint8ClampedArray(4)); ok(px[0] > 188 && px[0] < 255 && px[1] === 0, `half a lamp stays bright (${px[0]})`); f.clear(); same([...f.read(new Uint8ClampedArray(4))], [0, 0, 0, 255], 'empty');
});

const only = process.argv[2]; let bad = 0; for (const [name, fn] of tests) { if (only && !name.includes(only)) continue; notes.length = 0; try { await fn(); console.log(`ok    ${name}`); } catch (e) { bad++; console.log(`FAIL  ${name}: ${e.message}\n${String(e.stack).split('\n').slice(1, 4).join('\n')}`); } for (const n of notes) console.log(`      ${n}`); }
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0);
