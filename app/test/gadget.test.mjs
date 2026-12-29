// The small electronics: calculator, speaker, router, watch, stapler, phone, laptop. node app/test/gadget.test.mjs [part of a name]
import * as THREE from 'three';
import { house, suite } from './interact.kit.mjs';
import desk, { Sum } from '../src/behaviors/gadget_desk.js';
import screen, { outdoors } from '../src/behaviors/gadget_screen.js';
const { test, ok, near, say, run } = suite();

/** A canvas that only counts, so that every drawing function really runs. */
function fakeCanvas() { let calls = 0; const g = { addColorStop() {} }; return new Proxy({}, { get: (t, k) => (k === 'calls' ? calls : k in t ? t[k] : k === 'measureText' ? (s) => ({ width: 9 * s.length }) : /create.*Gradient|createPattern/.test(String(k)) ? () => g : () => { calls++; }), set: (t, k, v) => { t[k] = v; return true; } }); }
async function make(fill, behaviors) {
  const k = await house(behaviors); k.shown = []; k.sys.hs ??= (n) => { const h = n.userData?.hs; return h ? (typeof h === 'string' ? JSON.parse(h) : h) : {}; }; k.sys.audio.tone = (o) => { k.sounds.push(['tone', o]); return { stop() {} }; };
  k.sys.screen = (node, w, h, draw) => { const s = { node, w, h, level: 1, material: { color: new THREE.Color() }, texture: {}, ctx: fakeCanvas(), draws: 0, redraw() { s.draws++; draw(s.ctx, 0, s); }, stop() { s.stopped = true; } }; k.shown.push(s); draw(s.ctx, 0, s); return s; };
  k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); k.solid('table', [1.6, 0.06, 0.8], [0, 0.72, -0.9]); const x = fill(k); k.build(); k.frames(5); return [k, x];
}
const Y = 0.7505;
function calculator(k) {
  const n = k.node('calc', [0, Y, -0.8], k.scene, { prop: true, mass: 0.118, mat: 'plastic', collider: 'compound', name: 'calculator', behavior: 'gadget_desk', kind: 'calculator' }); k.box('body', [0.08, 0.0128, 0.15], [0, 0.0064, 0], n); k.box('col_1', [0.08, 0.0128, 0.15], [0, 0.0064, 0], n); k.box('screen', [0.061, 0.0001, 0.018], [0, 0.0134, -0.044], n, { part: 'screen' }); const keys = {};
  [['AC', 'C', '%', '÷'], ['7', '8', '9', '×'], ['4', '5', '6', '−'], ['1', '2', '3', '+'], ['0', '.', '±', '=']].forEach((r, j) => r.forEach((t, i) => { const q = keys[t] = k.node(`key_${j}_${i}`, [-0.026 + i * 0.0173, 0.0128, -0.009 + j * 0.016], n, { joint: 'press', axis: '-z', depth: 0.0012, name: t, feel: 'button', part: 'k:' + t }); k.box('m', [0.0134, 0.003, 0.0114], [0, 0.0007, 0], q); k.box('col_k', [0.0134, 0.003, 0.0114], [0, 0.0007, 0], q); })); return { n, keys };
}
const inst = (k, name, i = 0) => { const l = k.hands.byBehavior(name); if (!l[i]) throw new Error(`no ${name}: ${k.problems.join(' | ')}`); return l[i]; };

test('the calculator counts like a real one', () => {
  const run1 = (s) => { const c = new Sum(); for (const q of s.split(' ')) c.key(q); return c.text; };
  for (const [s, want] of [['1 2 + 3 =', '15'], ['1 0 ÷ 4 =', '2.5'], ['7 × 6 − 2 =', '40'], ['2 + 3 × 4 =', '20'], ['5 + 1 = = =', '8'], ['. 1 + . 2 =', '0.3'], ['2 0 0 + 1 0 % =', '220'], ['9 ±', '-9'], ['8 ÷ 0 =', 'E'], ['8 ÷ 0 = 5', 'E'], ['8 ÷ 0 = AC 5', '5'], ['1 ÷ 3 =', '0.333333333'], ['5 × × 2 =', '10'], ['1 2 C 7', '7'], ['0 0 7', '7']]) ok(run1(s) === want, `${s} -> ${run1(s)}, not ${want}`);
  const c = new Sum(); for (let i = 0; i < 14; i++) c.key('9'); ok(c.text.length === 10, c.text); c.key('×'); c.key('9'); c.key('='); ok(c.error, 'overflow');
});
test('keys of the calculator are pressed one by one, the display follows', async () => {
  const [k, x] = await make(calculator, { gadget_desk: desk }), b = inst(k, 'gadget_desk'); ok(k.shown.length === 1, 'display'); for (const t of ['AC', '1', '2', '×', '3', '=']) { k.hands.press ? k.hands.press(x.keys[t], 0.08) : k.sys.joints.of(x.keys[t]).finger(true, 0.6); k.seconds(0.3); } say('shows', b.sum.text); ok(b.sum.text === '36', `shows ${b.sum.text}`); ok(k.shown[0].draws >= 6, 'draws'); ok(!k.problems.length, k.problems[0]);
});
test('in the hand the number keys of the keyboard count', async () => {
  const [k, x] = await make(calculator, { gadget_desk: desk }), b = inst(k, 'gadget_desk'); k.stand(0, 0, [0, Y, -0.8]); k.sys.grab.take(x.n); k.seconds(0.6); ok(k.sys.grab.held === x.n, 'held'); for (const c of ['KeyC', 'Digit4', 'Digit2', 'NumpadAdd', 'Digit8', 'Enter']) { k.down(c); k.frames(4); k.up(c); k.seconds(0.2); } say('shows', b.sum.text); ok(b.sum.text === '50', b.sum.text);
});
test('phone: wakes in the hand, turns pages, sleeps, gets a message', async () => {
  const [k, n] = await make((k) => { const n = k.node('phone', [0, Y, -0.8], k.scene, { prop: true, mass: 0.2, mat: 'plastic', collider: 'compound', name: 'phone', behavior: 'gadget_screen', kind: 'phone', look: 1 }); k.box('m', [0.075, 0.01, 0.15], [0, 0.005, 0], n); k.box('col_1', [0.075, 0.01, 0.15], [0, 0.005, 0], n); k.box('screen', [0.069, 0.0005, 0.144], [0, 0.0102, 0], n, { part: 'screen' }); return n; }, { gadget_screen: screen }), b = inst(k, 'gadget_screen');
  ok(b.goal === 0 && !k.shown.length, 'dark at the start'); k.stand(0, 0, [0, Y, -0.8]); ok(k.hands.prompt === 'Pick up phone', k.hands.prompt); k.click(); k.seconds(0.6); ok(k.sys.grab.held === n, 'picked up'); ok(b.goal === 1 && k.shown[0].level === 1, 'lit'); for (const p of [1, 2, 3, 0]) { k.click('Mouse2'); k.seconds(0.15); ok(b.page === p, `page ${b.page}, not ${p}`); } ok(k.sys.grab.held === n, 'not thrown'); k.sys.grab.drop(); k.phys.place(n, new THREE.Vector3(0, Y + 0.001, -0.8), new THREE.Quaternion()); k.seconds(18); ok(b.goal === 0 && k.shown[0].level === 0, 'sleeps'); b.next = 0; k.frames(20); ok(b.goal === 1, 'message'); ok(k.shown[0].ctx.calls > 100, 'draws'); ok(!k.problems.length, k.problems[0]);
});
test('the weather follows the hour: cool at breakfast, 84 in the afternoon, a clear night', () => {
  for (const [h, lo, hi] of [[5.5, 64, 64], [8.4, 66, 69], [12, 74, 80], [16.12, 83, 84], [16.6, 84, 84], [20.4, 75, 80], [22.6, 69, 74], [29.4, 64, 65], [-1, 66, 72]]) ok(outdoors(h) >= lo && outdoors(h) <= hi, `${h}: ${outdoors(h)}`); for (let h = 0; h < 24; h += 0.1) ok(Math.abs(outdoors(h + 0.1) - outdoors(h)) <= 1, `no jump at ${h}`);
  const said = (kind, page, h, m = 0) => { const t = [], b = Object.create(screen), c = new Proxy({}, { get: (o, q) => (q in o ? o[q] : q === 'fillText' ? (s) => t.push(s) : /Gradient/.test(String(q)) ? () => ({ addColorStop() {} }) : q === 'measureText' ? (s) => ({ width: s.length * 9 }) : () => {}), set: (o, q, v) => { o[q] = v; return true; } }); Object.assign(b, { kind, page, size: [384, 802], look: 0, notes: [0], now: () => new Date(2026, 6, 11, h, m) }); b.draw(c); return t; };
  const day = said('phone', 3, 16, 7); say(day.slice(0, 16).join(' ')); ok(day.includes('84°') && day.includes('Mostly sunny') && day.includes('Today'), 'day'); const dawn = said('phone', 3, 8, 24); ok(dawn.includes('67°') && dawn.includes('84°'), `morning ${dawn}`); ok(said('phone', 3, 22, 38).includes('Clear'), 'night'); ok(said('smartwatch', 0, 8, 24).includes('67°  sunny'), 'watch');
});
test('laptop: opens, wakes, takes text, sleeps when it is shut', async () => {
  const [k, x] = await make((k) => {
    const n = k.node('laptop', [0, Y, -0.78], k.scene, { prop: true, mass: 1.38, mat: 'metal_thin', collider: 'compound', name: 'laptop', behavior: 'gadget_screen', kind: 'laptop' }); k.box('m', [0.304, 0.0098, 0.215], [0, 0.0063, 0], n); k.box('col_1', [0.304, 0.0098, 0.215], [0, 0.0063, 0], n);
    const lid = k.node('lid', [0, 0.0124, -0.1023], n, { joint: 'hinge', axis: '-x', min: 0, max: 130, name: 'laptop', feel: 'lid', part: 'lid' }); k.box('lm', [0.304, 0.0044, 0.213], [0, 0.0022, 0.1023], lid); k.box('col_2', [0.304, 0.0044, 0.213], [0, 0.0022, 0.1023], lid); k.box('screen', [0.29, 0.0002, 0.1815], [0, -0.0002, 0.11], lid, { part: 'screen' }); return { n, lid };
  }, { gadget_screen: screen }), b = inst(k, 'gadget_screen'), j = k.sys.joints.of(x.lid); ok(j, 'no joint'); ok(b.goal === 0, 'dark'); j.target(110, { speed: 200 }); k.seconds(2.5); say('open', j.value.toFixed(0)); ok(j.value > 80, 'does not open'); ok(b.goal === 1, 'awake');
  const inner = x.lid.localToWorld(new THREE.Vector3(0, 0, 0.11)); k.stand(0, 0, [inner.x, inner.y, inner.z]); say('prompt', k.hands.prompt); ok(k.hands.prompt === 'Type', `prompt ${k.hands.prompt}`); k.click(); ok(b.typing, 'typing'); const before = b.note.length; for (const c of 'hi you') k.type('Key', 'keydown', { key: c }); k.type('Backspace', 'keydown', { key: 'Backspace' }); ok(b.note.endsWith('hi yo') && b.note.length === before + 5, JSON.stringify(b.note.slice(-8))); k.type('Escape', 'keydown', { key: 'Escape' }); ok(!b.typing, 'Esc ends it');
  j.target(0, { speed: 200 }); k.seconds(2.5); say('shut', j.value.toFixed(0)); ok(b.goal === 0, 'sleeps'); ok(!k.problems.length, k.problems[0]);
});
test('speaker, router, watch, stapler', async () => {
  const [k, x] = await make((k) => {
    const s = k.node('speaker', [-0.4, Y, -0.8], k.scene, { prop: true, mass: 0.42, mat: 'plastic', collider: 'compound', name: 'speaker', behavior: 'gadget_desk', kind: 'speaker' }); k.box('m', [0.07, 0.096, 0.07], [0, 0.048, 0], s); k.box('col_1', [0.07, 0.096, 0.07], [0, 0.048, 0], s); const keys = {}; ['down', 'play', 'up'].forEach((p, i) => { const q = keys[p] = k.node('key_' + p, [(i - 1) * 0.017, 0.096, 0], s, { joint: 'press', axis: '-z', depth: 0.001, name: p, feel: 'button', part: p }); k.box('q', [0.011, 0.003, 0.011], [0, 0.0007, 0], q); k.box('col_q', [0.011, 0.003, 0.011], [0, 0.0007, 0], q); });
    const r = k.node('router', [0, Y, -1], k.scene, { mat: 'plastic', name: 'router', behavior: 'gadget_desk', kind: 'router' }); k.box('m', [0.2, 0.03, 0.14], [0, 0.015, 0], r); const led = ['led_a', 'led_b'].map((p, i) => k.box(p, [0.002, 0.001, 0.002], [i * 0.01, 0.031, 0], r, { part: p }));
    const w = k.node('watch', [0.4, Y, -0.8], k.scene, { prop: true, mass: 0.05, mat: 'metal', collider: 'compound', name: 'watch', behavior: 'gadget_desk', kind: 'watch' }); k.box('m', [0.04, 0.01, 0.04], [0, 0.005, 0], w); k.box('col_1', [0.04, 0.01, 0.04], [0, 0.005, 0], w); const hands = Object.fromEntries(['hour', 'minute', 'second'].map((p) => [p, k.node(p, [0, 0.011, 0], w, { part: p })])); return { s, keys, led, hands };
  }, { gadget_desk: desk }); let flips = 0, was = x.led.map((l) => l.visible); k.sounds.length = 0; k.hands.press ? k.hands.press(x.keys.play, 0.08) : k.sys.joints.of(x.keys.play).finger(true, 0.6); k.seconds(4, () => { x.led.forEach((l, i) => { if (l.visible !== was[i]) { flips++; was[i] = l.visible; } }); return null; }); const tones = k.sounds.filter(([n]) => n === 'tone').length; say('blinks', flips, 'tones', tones); ok(flips > 6 && flips < 200, 'blinks'); ok(tones > 10, 'music'); const b = [0, 1, 2].map((i) => inst(k, 'gadget_desk', i)).find((q) => q.kind === 'watch'); b.now = () => new Date(2026, 6, 11, 3, 0, 15); k.frames(3); near(x.hands.hour.rotation.y, -Math.PI / 2, 0.01, 'hour'); near(x.hands.second.rotation.y, -Math.PI / 2, 0.01, 'second'); const tip = x.hands.second.localToWorld(new THREE.Vector3(0, 0, -0.01)).sub(k.at(x.hands.second)); ok(tip.x > 0.009, 'the second hand points to the right at 15 s'); k.hands.press ? k.hands.press(x.keys.play, 0.08) : 0; k.seconds(0.6); ok(!inst(k, 'gadget_desk', 0).on, 'stops'); ok(!k.problems.length, k.problems[0]);
});
run();
