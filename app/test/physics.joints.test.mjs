// Doors, drawers, latches, controls. Run: node app/test/physics.joints.test.mjs [part of a test name]
import * as THREE from 'three';
import { H, BOWL, PLATE, TUMBLER, door, drawer, floor, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';

test('door closes and latches', async () => {
  const k = await kit(), d = door(k); k.build(); const j = k.sys.joints.of(d); ok(j, 'joint exists'); ok(j.mode === 'body', 'door has a body');
  say(`door mass ${fmt(j.mass, 1)} kg, arm ${fmt(j.arm, 2)} m`); near(j.mass, 18, 3, 'mass of an interior door');
  j.set(60); let closed = null, lo = 0; j.on('close', (e) => { closed = e; }); j.wake(); j.v = -2.2;
  k.run(3, () => { lo = Math.min(lo, j.value); }); ok(closed, `close event (value ${fmt(j.value)})`); ok(j.latched, 'latched'); near(j.value, 0, 1e-6, 'closed'); ok(lo >= 0, 'never past the stop');
  k.log.length = 0; const F = 20; for (let i = 0; i < 0.5 / H; i++) { j.wake(); k.phys.impulse(d, { x: 0, y: 0, z: -F * H }, { x: 0.75, y: 1, z: 0 }); k.phys.fixed(H); } near(j.value, 0, 1e-6, 'latch holds 20 N');
  j.target(80); k.run(2.5); near(j.value, 80, 2, 'opens to a target'); j.target(0); k.run(3); ok(j.latched && j.value === 0, 'closes to a target and latches'); k.run(3); ok(j.idle, 'goes to sleep'); ok(!k.problems.length, k.problems[0]);
});

test('a gentle push does not latch the door, a slam is loud', async () => {
  const k = await kit(), d = door(k); k.build(); const j = k.sys.joints.of(d); j.set(12); j.wake(); j.v = -0.22; k.run(4); say(`gentle push rests at ${fmt(j.value)} deg`); ok(!j.latched, 'not latched'); ok(j.value < 12, 'moved');
  j.set(70); j.wake(); j.v = -4.5; k.log.length = 0; k.run(1.5); const i = k.log.find((l) => l[0] === 'impact'), s = k.log.find((l) => l[1] === 'door_slam'); ok(i && s, 'slam sound'); say(`slam impulse ${fmt(i[3], 2)} N s, gain ${fmt(s[2].gain, 2)}`); ok(j.latched, 'latched');
});

test('hand pulls a door open through its lever', async () => {
  const k = await kit(), d = door(k), l = k.node('lever', [0.73, 1, 0.05], d, { joint: 'rotary', axis: 'y', min: 0, max: 45, feel: 'lever_handle' }); k.box('grip', [0.11, 0.02, 0.02], [-0.05, 0, 0.02], l); k.build();
  const j = k.sys.joints.of(d), lv = k.sys.joints.of(l); ok(j.lever === lv, 'lever is linked'); const h = j.grab(0.73); let first = 0;
  k.run(0.9, (t) => { j.handTo(Math.min(0.9, t * 1.6)); if (!first && j.value > 0.5) first = t; }); say(`opens after ${fmt(first, 2)} s, lever ${fmt(lv.value, 0)} deg, door ${fmt(j.value, 1)} deg`); ok(first > 0.03, 'lever first'); ok(j.value > 35, 'follows the hand'); ok(h, 'hand'); j.letGo(); k.run(0.5); near(lv.value, 0, 1, 'lever springs back');
});

test('buttons, switches, knobs, lids, fridge gasket', async () => {
  const k = await kit(); const btn = k.box('start', [0.02, 0.02, 0.006], [0, 1, 0], k.scene, { joint: 'press', axis: 'y', depth: 0.003, feel: 'button' }), sw = k.box('sw', [0.02, 0.05, 0.01], [0.5, 1, 0], k.scene, { joint: 'toggle', axis: 'x', min: -12, max: 12, feel: 'switch' }), knob = k.box('knob', [0.04, 0.04, 0.03], [1, 1, 0], k.scene, { joint: 'rotary', axis: 'y', min: 0, max: 270, feel: 'knob_click', detents: [0, 90, 180, 270] });
  const lid = k.node('lid', [2, 0.5, 0], k.scene, { joint: 'hinge', axis: 'x', min: 0, max: 100, feel: 'lid', mass: 0.5 }); k.box('lidm', [0.3, 0.02, 0.3], [0, 0.01, -0.15], lid); const fr = k.node('fridge', [4, 0, 0], k.scene, { joint: 'hinge', axis: 'z', min: 0, max: 110, feel: 'fridge_door' }); k.box('frm', [0.45, 1.1, 0.07], [0.225, 1.1, 0], fr); k.build();
  const J = (n) => k.sys.joints.of(n), ev = []; for (const e of ['press', 'release']) J(btn).on(e, () => ev.push(e)); J(btn).finger(true); k.run(0.15); near(J(btn).value, 0.003, 1e-5, 'pressed'); J(btn).finger(false); k.run(0.3); near(J(btn).value, 0, 1e-6, 'springs back'); ok(ev.join() === 'press,release', ev.join());
  near(J(sw).value, -12, 1e-6, 'switch starts off'); J(sw).flip(); k.run(0.3); near(J(sw).value, 12, 0.01, 'switch flips'); const det = []; J(knob).on('detent', (e) => det.push(e.index)); J(knob).target(100); k.run(1); say(`knob asked for 100, rests at ${fmt(J(knob).value, 1)}`); near(J(knob).value, 90, 1.5, 'knob falls into the detent'); ok(det.includes(1), 'detent event');
  ok(J(lid).mode === 'body', 'lid body'); J(lid).set(60); k.run(2.5); say(`lid falls to ${fmt(J(lid).value, 2)}`); near(J(lid).value, 0, 0.5, 'lid falls shut'); J(lid).set(99); k.run(1); say(`lid at 99 goes to ${fmt(J(lid).value, 1)}`); ok(J(lid).value > 95, 'lid leans open');
  const g = J(fr); ok(g.latched, 'fridge starts closed'); const pull = (N, s) => { const h = g.grab(g.arm); void h; k.run(s, () => { g.handTo(g.q + N / (g.m * 289) / g.arm); }); g.letGo(); }; pull(20, 0.4); ok(g.value < 0.01, `20 N does not open it (${fmt(g.value)})`); pull(45, 0.5); say(`fridge at 45 N opens to ${fmt(g.value, 1)} deg`); ok(g.value > 5, '45 N opens it'); g.set(3); g.wake(); k.run(3); ok(g.latched, 'gasket pulls it shut from 3 deg');
});

test('tray in a drawer, props modelled inside a drawer', async () => {
  const k = await kit(), d = drawer(k); const tray = k.node('tray', [0, 0.08, -0.02], d, { joint: 'slide', axis: 'y', min: 0, max: 0.2, feel: 'drawer_old', mass: 0.6 }); k.box('trayb', [0.5, 0.008, 0.2], [0, 0, -0.12], tray); k.box('col_t', [0.5, 0.008, 0.2], [0, 0, -0.12], tray); const cup = k.box('cup', [0.05, 0.05, 0.05], [0.1, 0.0105 + 0.025, -0.4], d, { prop: true, mass: 0.1, mat: 'plastic', collider: 'box' });
  k.build(); const j = k.sys.joints.of(d), t = k.sys.joints.of(tray); ok(t.mode === 'linked', t.mode); ok(cup.parent === k.scene, 'cup is free of the drawer node'); j.target(0.4); k.run(2); near(j.value, 0.4, 0.01, 'drawer opens'); near(t.value, 0, 0.004, 'tray comes along'); const w = tray.getWorldPosition(new THREE.Vector3()); near(w.z, -0.02 + 0.4, 0.01, 'tray moved in the world'); ok(cup.position.z > -0.1, `cup is carried (${fmt(cup.position.z)})`);
  t.target(0.15); k.run(1.5); say(`tray ${fmt(t.value)}, drawer ${fmt(j.value)}`); near(t.value, 0.15, 0.01, 'tray slides'); ok(!k.problems.length, k.problems[0]);
});

test('a door that opens to the negative side, a control on the wall can be touched', async () => {
  const k = await kit(), d = door(k, { min: 0, max: -105 }), kn = k.box('knob', [0.04, 0.04, 0.03], [1.5, 1.2, 0], k.scene, { joint: 'rotary', axis: 'y', min: 0, max: -270, feel: 'knob_click', detents: [0, -90, -180, -270] }), panel = k.node('panel', [3, 1, 0], k.scene, { behavior: 'panel' }), part = k.node('part', [0, 0.2, 0], panel, { part: 'door_btn' }); k.box('col_btn', [0.1, 0.1, 0.02], [0, 0, 0], part, { collider: 'hull' }); k.build();
  const j = k.sys.joints.of(d); ok(j.latched && j.open01 === 0, 'starts closed'); near(j.min, -105, 0, 'min'); j.target(-80); k.run(2.5); near(j.value, -80, 2, 'opens'); ok(j.open01 > 0.7, 'open01'); const tip = d.localToWorld(new THREE.Vector3(0.8, 1, 0)); ok(tip.z > 0.6, 'to the other side'); let closed = false; j.on('close', () => { closed = true; }); j.wake(); j.v = -2; k.run(2); ok(closed && j.latched && j.value === 0, 'falls shut and latches');
  const kj = k.sys.joints.of(kn), det = []; kj.on('detent', (e) => det.push(e.value)); kj.target(-95); k.run(1); near(kj.value, -90, 1.5, 'knob falls into the detent'); ok(det.includes(-90), 'detent event');
  const hit = k.phys.raycast(new THREE.Vector3(1.5, 1.2, 1), new THREE.Vector3(0, 0, -1), 3); ok(hit?.node === kn, 'the ray finds the knob where it is'); const b = k.phys.raycast(new THREE.Vector3(3, 1.2, 1), new THREE.Vector3(0, 0, -1), 3); ok(b?.node === part, 'a collider belongs to the nearest part with metadata');
});

await run();
