// Aiming, doors, drawers, knobs, switches, keys, behaviours. node app/test/interact.use.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';

const { test, ok, near, say, run } = suite(), f = (x, n = 3) => (+x).toFixed(n);

/** A cabinet front with a drawer and an oven knob on a panel, 1.0 to 1.2 m in front of the person. */
function cabinet(k) {
  k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); k.solid('panel', [1.2, 0.2, 0.02], [0, 0.95, -1.01], 'metal'); k.solid('back', [1.2, 0.9, 0.02], [0, 0.45, -1.6]);
  const d = k.node('drawer', [0, 0.6, -1], k.scene, { joint: 'slide', axis: '-y', min: 0, max: 0.45, name: 'Top drawer', feel: 'drawer_soft' }), part = (i, s, p) => { k.box('m' + i, s, p, d); k.box('col_' + i, s, p, d); };
  part(1, [0.6, 0.18, 0.02], [0, 0.08, 0.01]); part(2, [0.54, 0.01, 0.5], [0, 0.005, -0.25]); part(3, [0.012, 0.11, 0.5], [-0.27, 0.06, -0.25]); part(4, [0.012, 0.11, 0.5], [0.27, 0.06, -0.25]);
  const knob = k.node('knob', [0.3, 0.95, -0.99], k.scene, { joint: 'rotary', axis: '-y', min: 0, max: 270, name: 'front left burner', feel: 'knob', detents: [0, 90, 270] }); const c = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.03, 20)); c.rotation.x = Math.PI / 2; c.position.z = 0.015; knob.add(c); return { d, knob };
}
function door(k, hs = {}) {
  k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); const d = k.node('door', [-0.4, 0, -1.2], k.scene, { joint: 'hinge', axis: 'z', min: 0, max: 100, name: 'study door', feel: 'door_int', ...hs }); k.box('leaf', [0.8, 2.05, 0.04], [0.4, 1.03, 0], d); k.box('col_1', [0.8, 2.05, 0.04], [0.4, 1.03, 0], d);
  const l = k.node('lever', [0.73, 1, 0.03], d, { joint: 'rotary', axis: 'y', min: 0, max: 38, name: 'handle', feel: 'lever_handle' }); k.box('grip', [0.12, 0.02, 0.02], [-0.05, 0, 0.03], l); return { d, l };
}
async function scene(fill, behaviors) { const k = await house(behaviors), x = fill(k); k.build(); return [k, x]; }
const J = (k, n) => k.sys.joints.of(n);

test('the knob wins against its panel, a hidden one is not found', async () => {
  const [k, x] = await scene(cabinet); k.stand(0.3, 0, [0.3, 0.95, -1]); let t = k.hands.aim.target; ok(t?.kind === 'knob', `straight: ${t?.kind}`); ok(k.hands.prompt === 'Turn front left burner', k.hands.prompt);
  k.look([0.3 + 0.045, 0.95, -1]); k.frames(2); t = k.hands.aim.target; ok(t?.joint === J(k, x.knob), `beside: ${t?.kind}`); k.look([0.3 + 0.12, 0.95, -1]); k.frames(2); ok(!k.hands.aim.target && !k.hands.hover, `far beside: ${k.hands.aim.target?.kind}`);
  k.stand(0.3, -3, [0.3, 0.95, -1.6]); k.frames(2); ok(k.hands.aim.target?.kind !== 'knob', 'found through the back'); k.stand(0.3, 3, [0.3, 0.95, -1]); ok(!k.hands.aim.target, 'too far away');
});

test('a drawer follows the hand, stops at its end and closes softly', async () => {
  const [k, x] = await scene(cabinet), j = J(k, x.d); k.stand(0, 0, [0, 0.68, -1]); ok(k.hands.prompt === 'Open top drawer', k.hands.prompt); const yaw = k.sys.player.yaw;
  k.down('Mouse0'); let most = 0; k.frames(70, () => ({ dy: 9 })); const e = j.value; say('open', f(e)); ok(e > 0.4, 'does not open'); near(k.sys.player.yaw, yaw, 0.05, 'view'); k.frames(30, () => { most = Math.max(most, j.value); return { dy: 9 }; }); ok(most <= 0.45 + 1e-6, `over the limit: ${most}`); ok(k.hands.prompt === '', 'prompt while pulling');
  k.frames(20, () => ({ dy: -6 })); const mid = j.value; ok(mid < e - 0.02, 'does not follow back'); k.frames(20); const rest = j.value; k.up('Mouse0'); k.seconds(1); near(j.value, rest, 0.02, 'stays where it is'); k.click(); k.seconds(3); near(j.value, 0, 0.001, 'click closes it');
});

test('click on the lever opens the door, click closes and latches it', async () => {
  const [k, x] = await scene(door), j = J(k, x.d); k.stand(0.28, 0, [0.28, 1, -1.13]); ok(k.hands.aim.target?.joint === j, `target ${k.hands.aim.target?.joint?.name}`); ok(k.hands.prompt === 'Open study door', k.hands.prompt); ok(j.latched, 'latched at the start');
  k.click('KeyE'); k.seconds(3); say('open', f(j.value, 1)); ok(Math.abs(j.value) > 60, 'opens'); k.hands.use(x.d); k.seconds(4); near(j.value, 0, 0.05, 'closed'); ok(j.latched, 'latched again');
});

test('pulling the door open by hand, flinging it shut', async () => {
  const [k, x] = await scene(door), j = J(k, x.d); k.stand(0.28, 0, [0.28, 1, -1.13]); k.down('Mouse0'); k.frames(60, () => ({ dy: -9 })); say('opened to', f(j.value, 1)); ok(Math.abs(j.value) > 25, 'not open'); let speed = 0; j.on('close', (e) => { speed = e.speed; }); k.frames(9, () => ({ dy: 70 })); k.up('Mouse0'); k.seconds(1.5); say('slammed with', f(speed, 2), 'm/s'); ok(speed > 0.9, 'no speed'); near(j.value, 0, 0.05, 'shut');
});

test('a door that opens the other way (negative max)', async () => {
  const [k, x] = await scene((k) => door(k, { max: -100 })), j = J(k, x.d); k.stand(0.28, 0, [0.28, 1, -1.13]); ok(j.latched, 'latched at the start'); k.click(); k.seconds(3); ok(Math.abs(j.value) > 60, `opens: ${f(j.value, 1)}`); k.hands.use(x.d); k.seconds(4); near(j.value, 0, 0.05, 'closed'); ok(j.latched, 'latched again');
});

test('a locked door rattles', async () => {
  const [k, x] = await scene(door), j = J(k, x.d); let told = 0; k.sys.events.on('locked', () => told++); j.lock('Locked, the key hangs in the hall'); k.stand(0.28, 0, [0.28, 1, -1.13]); ok(k.hands.prompt === 'Locked, the key hangs in the hall', k.hands.prompt); k.click(); k.seconds(1); ok(told === 1, `told ${told} times`); near(j.value, 0, 0.01, 'stays shut');
});

test('knob: wheel, click and dragging find the stops', async () => {
  const [k, x] = await scene(cabinet), j = J(k, x.knob); k.stand(0.3, 0, [0.3, 0.95, -1]); k.frame({ wheel: 1 }); k.seconds(0.6); near(j.value, 90, 1, 'one notch'); k.frame({ wheel: 1 }); k.seconds(1.2); near(j.value, 270, 1, 'two notches'); k.click(); k.seconds(1.5); near(j.value, 0, 1, 'click goes round to off');
  k.down('Mouse0'); k.frames(30, () => ({ dx: 7 })); say('dragged to', f(j.value, 0), 'twist', k.hands.pull.twist); k.up('Mouse0'); k.seconds(0.5); ok([90, 0].includes(Math.round(j.value)) || Math.abs(j.value - 90) < 12, 'rests');
});

test('a knob that turns the other way: wheel up opens it', async () => {
  const [k, x] = await scene((k) => { k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); const d = k.node('valve', [0, 1.2, -1], k.scene, { joint: 'rotary', axis: '-y', min: 0, max: -160, name: 'valve', feel: 'knob' }); k.box('dm', [0.04, 0.04, 0.02], [0, 0, 0.01], d); return { d }; }), j = J(k, x.d);
  k.stand(0, 0, [0, 1.2, -1]); k.frame({ wheel: 1 }); k.frame({ wheel: 1 }); k.seconds(0.6); near(j.value, -20, 1.5, 'two notches'); k.frame({ wheel: -1 }); k.seconds(0.6); near(j.value, -10, 1.5, 'one back');
});

test('switches: one follows the light, two change it from both sides', async () => {
  const [k, x] = await scene((k) => { k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); const sw = (n, at, light) => { const s = k.node(n, at, k.scene, { joint: 'toggle', axis: 'x', min: -8, max: 8, name: 'light switch', feel: 'switch', light }); k.box(n + 'm', [0.032, 0.062, 0.01], [0, 0, 0], s); return s; }; return { a: sw('a', [0, 1.2, -1], 'one'), b: sw('b', [0.3, 1.2, -1], 'two'), c: sw('c', [0.6, 1.2, -1], 'two') }; });
  const one = k.sys.lights.group('one'), two = k.sys.lights.group('two'); k.stand(0, 0, [0, 1.2, -1]); ok(k.hands.prompt === 'Turn on the light', k.hands.prompt); k.click(); k.seconds(0.2); ok(one.on, 'on'); ok(k.hands.prompt === 'Turn off the light', k.hands.prompt); one.set(0); ok(J(k, x.a).open01 === 0, 'the rocker follows'); k.click(); k.seconds(0.2); ok(one.on, 'on again');
  k.look([0.3, 1.2, -1]); k.frames(2); k.click(); k.seconds(0.2); ok(two.on, 'b on'); k.look([0.6, 1.2, -1]); k.frames(2); k.click(); k.seconds(0.2); ok(!two.on, 'c off'); k.click(); k.seconds(0.2); ok(two.on, 'c on');
});

function piano(k, behavior) {
  k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); const root = k.node('piano', [0, 0, 0], k.scene, { name: 'Piano' }); root.userData.asset = 'study/piano'; const keys = [], BLACK = [1, 3, 6, 8, 10]; let white = 0;
  for (let n = 48; n < 73; n++) { const b = BLACK.includes(n % 12), x = (b ? white - 0.5 : white++) * 0.0235 - 0.17, key = k.node('key_' + n, [x, b ? 0.732 : 0.72, -0.7], root, { joint: 'press', axis: '-z', depth: 0.01, note: n, ...(behavior ? { behavior } : {}) }); k.box('m' + n, b ? [0.011, 0.02, 0.09] : [0.0225, 0.02, 0.14], [0, 0, b ? -0.025 : 0], key); keys.push(key); } return { root, keys };
}
test('piano: the exact key, chords, typed keys, leaving', async () => {
  const pressed = [], [k, x] = await scene((k) => piano(k)); for (const n of x.keys) J(k, n).on('press', ({ velocity }) => pressed.push([JSON.parse(n.userData.hs).note, velocity]));
  k.stand(0, -0.2, [0, 0.72, -0.65]); ok(k.hands.prompt === 'Play piano', k.hands.prompt); k.click(); ok(pressed.length === 1, `click pressed ${pressed.length} keys`); pressed.length = 0;
  k.click('KeyE'); ok(k.hands.play.active, 'play mode'); ok(!k.input.locked && !k.input.enabled, 'free pointer'); k.seconds(1.5); const play = k.hands.play, cam = k.sys.camera, at = (n, front) => { const v = k.at(x.keys[n - 48]).add(new THREE.Vector3(0, 0.01, front)).project(cam); return { clientX: ((v.x + 1) / 2) * 1600, clientY: ((1 - v.y) / 2) * 900, pointerType: 'touch', pressure: 0.5, button: 0, buttons: 1, preventDefault() {} }; };
  for (const [i, n] of [[1, 60], [2, 64], [3, 67]]) play.down({ ...at(n, 0.05), pointerId: i }); k.seconds(0.1); say('chord', pressed.map((p) => `${p[0]}@${f(p[1], 2)}`).join(' ')); ok(pressed.map((p) => p[0]).join() === '60,64,67', 'chord'); ok(J(k, x.keys[12]).isPressed, 'stays down'); play.up(2); k.seconds(0.2); ok(!J(k, x.keys[16]).isPressed && J(k, x.keys[19]).isPressed, 'one finger lifted');
  play.up(1); play.up(3); pressed.length = 0; play.down({ ...at(61, 0), pointerId: 1 }); play.move({ ...at(63, 0), pointerId: 1 }); k.seconds(0.05); play.up(1); k.seconds(0.1); ok(pressed.at(-1)[0] === 63, `black key: ${pressed.map((p) => p[0])}`);
  pressed.length = 0; ok(k.type('KeyD'), 'typed key taken'); k.seconds(0.1); k.type('KeyD', 'keyup'); ok(pressed[0]?.[0] === play.octave + 4, `typed ${pressed[0]?.[0]}, octave ${play.octave}`); ok(k.sys.view.fov < 76, 'closer'); k.type('Escape'); ok(!play.active && k.input.enabled && !k.sys.player.frozen, 'left'); k.seconds(1.5); near(k.sys.view.fov, 76, 0.01, 'lens back'); ok(!k.captures.size, 'keyboard given back');
});

test('behaviours: order of events, errors stay inside, missing files are listed', async () => {
  const log = [], defs = {
    lamp: { name: 'lamp', setup(node, hs, sys) { this.id = hs.id; log.push('setup ' + node.name); }, interact(kind, ev) { log.push(`${kind} ${ev.part}`); return kind === 'press' || kind === 'use'; }, prompt() { return 'Touch the lamp'; }, update() { this.n = (this.n ?? 0) + 1; }, dispose() { log.push('dispose'); } },
    broken: { name: 'broken', setup() {}, update() { throw new Error('oops'); }, prompt() { throw new Error('no words'); }, interact() { throw new Error('bad'); } }, dead: { name: 'dead', setup() { throw new Error('dead on arrival'); } },
  };
  const [k] = await scene((k) => { k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); const l = k.node('lamp', [0, 1.2, -1], k.scene, { behavior: 'lamp' }), s = k.node('shade', [0, 0, 0], l, { part: 'shade' }); k.box('shade_m', [0.2, 0.2, 0.2], [0, 0, 0], s); k.box('col_1', [0.2, 0.2, 0.2], [0, 0, 0], s); k.box('b', [0.2, 0.2, 0.2], [1, 1.2, -1], k.scene, { behavior: 'broken' }); k.box('c', [0.1, 0.1, 0.1], [2, 1, -1], k.scene, { behavior: 'dead' }); k.box('d', [0.1, 0.1, 0.1], [-2, 1, -1], k.scene, { behavior: 'nobody' }); }, defs);
  k.stand(0, 0, [0, 1.2, -1]); ok(k.hands.prompt === 'Touch the lamp', k.hands.prompt); k.down('Mouse0'); k.frames(3); k.frame({ dx: 20, dy: -10 }); k.up('Mouse0'); k.frame(); k.click('KeyE'); say(log.join(' | ')); ok(log.join() === 'setup lamp,press shade,drag shade,release shade,use shade', 'order'); ok(k.hands.byBehavior('lamp')[0].n > 5, 'update runs');
  k.look([1, 1.2, -1]); k.seconds(2); k.click(); ok(k.problems.some((p) => p.includes('oops')) && k.problems.some((p) => p.includes('dead on arrival')), 'reported'); const n = k.problems.length; k.seconds(1); ok(k.problems.filter((p) => p.includes('oops')).length <= 60, 'switched off'); ok(k.hands.stats().missing === 'nobody x1', k.hands.stats().missing); say('problems', n); k.hands.roomUnloaded({ id: 'test' }); ok(log.at(-1) === 'dispose', 'dispose');
});

test('a room in pieces: its behaviours start together, unloading in the middle leaves nothing', async () => {
  const log = [], defs = { pair: { name: 'pair', setup(node) { log.push('+' + node.name); this.runs = 0; this.met = 0; this.steps = 0; }, update() { this.runs++; this.met = this.met || this.sys_().length; }, fixed(h) { this.steps += h; }, interact: () => true, dispose() { log.push('-' + this.node.name); }, sys_() { return k.hands.byBehavior('pair'); } } };
  const [k] = await scene((k) => { k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); }, defs), more = (id) => { const g = k.node(id, [0, 0, 0]); for (let i = 0; i < 4; i++) k.box(id + i, [0.1, 0.1, 0.1], [i, 1, -2], g, { behavior: 'pair' }); return { id, group: g }; };
  const a = more('a'), g = k.hands.roomLoaded(a); let n = 0; while (!g.next().done) { n++; k.frame(); const l = k.hands.byBehavior('pair'); ok(l.every((b) => b.runs === 0) || l.length === 4, 'one of them ran before all were there'); } say(n, 'pieces'); ok(n > 6, 'not in pieces'); k.frames(5); const l = k.hands.byBehavior('pair'); ok(l.length === 4 && l.every((b) => b.runs >= 5 && b.met === 4), 'they start together');
  const was = l[0].steps; k.seconds(1); near(l[0].steps - was, 1, 0.04, 'fixed gets all of the time, also at rest'); say('calm', k.phys.calm);
  log.length = 0; const b = more('b'), h = k.hands.roomLoaded(b); for (let i = 0; i < 7; i++) h.next(); ok(log.length > 0 && log.length < 4, `${log.length} set up`); k.hands.roomUnloaded(b); ok(h.next().done, 'goes on after unloading'); ok(log.filter((x) => x[0] === '-').length === log.filter((x) => x[0] === '+').length, log.join()); ok(k.hands.byBehavior('pair').length === 4, 'leftovers'); ok(!k.problems.length, k.problems[0]);
});

test('a dimmer shows how bright the light is and sets it', async () => {
  const [k, x] = await scene((k) => { k.sys.lights.group('dim').level = 0.5; k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); const d = k.node('dim', [0, 1.2, -1], k.scene, { joint: 'rotary', axis: '-y', min: 0, max: 270, name: 'dimmer', feel: 'knob', light: 'dim' }); k.box('dm', [0.04, 0.04, 0.02], [0, 0, 0.01], d); return { d }; });
  const g = k.sys.lights.group('dim'), j = J(k, x.d); near(j.value, 135, 1, 'at the start'); near(g.level, 0.5, 0.001, 'light untouched'); g.set(0.2); near(j.value, 54, 1, 'follows'); k.stand(0, 0, [0, 1.2, -1]); ok(k.hands.aim.target?.kind === 'knob', k.hands.aim.target?.kind); for (let i = 0; i < 3; i++) { k.frame({ wheel: 1 }); k.seconds(0.4); } say('level', f(g.level, 2)); ok(g.level > 0.3 && g.level < 0.5, `brighter: ${g.level}`); near(j.turned, g.level, 0.01, 'same');
});

test('with something in the hand the thing in front is asked first', async () => {
  const asked = [], defs = { rack: { name: 'rack', interact(kind, ev) { asked.push(`${kind} ${ev.held?.name}`); return kind === 'use' && this.want; } } };
  const [k, x] = await scene((k) => { k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); k.solid('table', [1.4, 0.04, 0.7], [0, 0.72, -1.1], 'wood', { behavior: 'rack' }); return { b: k.ball('ball', 0.04, [-0.3, 0.78, -1], { prop: true, mass: 0.2, name: 'ball' }) }; }, defs);
  const rack = k.hands.byBehavior('rack')[0]; k.stand(0, -0.1, [-0.3, 0.78, -1]); k.click(); ok(k.sys.grab.held === x.b, 'taken'); k.seconds(1); asked.length = 0; k.look([0.3, 0.74, -1]); k.frames(3); rack.want = true; k.click(); ok(asked.join() === 'press ball,use ball', asked.join()); ok(k.sys.grab.held === x.b, 'the rack took the event');
  rack.want = false; k.click(); k.seconds(1.5); ok(!k.sys.grab.held, 'put down'); const p = k.at(x.b); near(p.x, 0.3, 0.12, 'x'); near(p.y, 0.78, 0.03, 'on the table');
  k.look([p.x, p.y, p.z]); k.frames(3); k.click(); k.seconds(0.5); ok(k.sys.grab.held === x.b, 'taken again'); k.phys.removeRoom('test'); k.hands.roomUnloaded({ id: 'test' }); k.seconds(0.3); ok(k.sys.grab.held === x.b && x.b.parent === k.scene, 'what is carried stays when its room goes');
});

test('something in the hand goes into an open drawer, on its front the click still closes it', async () => {
  const [k, x] = await scene((k) => ({ ...cabinet(k), b: k.ball('ball', 0.03, [0.25, 1.25, 0], { prop: true, mass: 0.1, name: 'ball' }) })), j = J(k, x.d); j.set(0.45); k.stand(0, 0.35, [0, 0.61, -0.85]); k.sys.grab.take(x.b); k.seconds(0.8); ok(k.sys.grab.held === x.b, 'in the hand');
  const T = k.hands.aim.target; ok(T?.joint === j, `aims at ${T?.kind}`); ok(k.hands.shelf(T), 'the bottom of the drawer is a place'); ok(k.hands.prompt === '', `no word of closing: ${k.hands.prompt}`); k.click(); k.seconds(1.6); const p = k.at(x.b); say('ball at', f(p.x), f(p.y), f(p.z)); ok(!k.sys.grab.held, 'let go'); near(j.value, 0.45, 0.01, 'still open'); near(p.y, 0.64, 0.03, 'lies in it');
  k.sys.grab.take(x.b); k.seconds(0.4); k.look([0, 0.69, -0.55]); k.frames(3); const t = k.hands.aim.target; if (t?.joint === j) ok(!k.hands.shelf(t), 'the edge of the front is no place');
});

test('a wall offers itself to the tool in the hand', async () => {
  const defs = { nail: { name: 'nail', can: (ev) => (ev.distance < 1.7 && !ev.node ? 'Set it here' : null), interact(kind, ev) { this.got ??= []; this.got.push([kind, ev.tool, ev.click]); return ev.tool; } } };
  const [k, x] = await scene((k) => { k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); k.solid('wall', [4, 2.5, 0.1], [0, 1.25, -1.2]); return { b: k.ball('nail', 0.01, [0, 1.2, -0.6], { prop: true, mass: 0.01, name: 'nail', behavior: 'nail' }) }; }, defs);
  k.stand(0, 0, [0.4, 1.5, -1.15]); k.sys.grab.take(x.b); k.seconds(0.4); ok(k.sys.grab.held === x.b, 'in the hand'); ok(!k.hands.aim.target, 'nothing to use'); const e = k.hands.surfaceEvent(); ok(e && e.node === null && e.distance < 1.7 && e.normal.z > 0.9, 'event of the wall'); const b = k.hands.byBehavior('nail')[0]; ok(b.can(e) === 'Set it here', 'word'); k.down('Mouse2'); k.frames(3); k.up('Mouse2'); k.frame(); say(JSON.stringify(b.got)); ok(b.got.at(-1)[0] === 'release' && b.got.at(-1)[2] === true, 'a short right click is a click');
  k.look([0.4, 1.5, 3]); k.frames(3); ok(k.hands.surfaceEvent() === null, 'nothing behind the person');
});

test('calls from tests and stills', async () => {
  const [k, x] = await scene((k) => ({ ...cabinet(k), ...piano2(k) })); ok(k.hands.use(x.d) === true, 'use drawer'); k.seconds(2); near(J(k, x.d).value, 0.45, 0.01, 'opened'); let n = 0; J(k, x.b).on('press', () => n++); k.hands.press(x.b, 0.2); k.seconds(0.1); ok(J(k, x.b).isPressed, 'down'); k.seconds(0.4); ok(!J(k, x.b).isPressed && n === 1, 'up again');
});
const piano2 = (k) => { const b = k.node('btn', [0.5, 1.4, -1], k.scene, { joint: 'press', axis: 'y', depth: 0.003, name: 'start', feel: 'button' }); k.box('bm', [0.02, 0.02, 0.01], [0, 0, 0], b); return { b }; };
run();
