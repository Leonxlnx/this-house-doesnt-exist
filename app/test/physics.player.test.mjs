// The walking person. Run: node app/test/physics.player.test.mjs [part of a test name]
import * as THREE from 'three';
import { PER, door, floor, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';

const at = (x, y, z) => new THREE.Vector3(x, y, z), RISE = 0.179, GO = 0.267;
/** Ten risers going towards -z from z = -1, then a landing. */
function stairs(k) {
  const st = k.node('stairs', [0, 0, 0]);
  for (let i = 0; i < 10; i++) k.box('col_s' + i, [1.1, RISE * (i + 1), GO + 0.02], [0, (RISE * (i + 1)) / 2, -1 - GO * i + 0.01], st);
  k.box('col_land', [1.1, RISE * 10, 4], [0, RISE * 5, -1 - GO * 9 - GO / 2 - 2], st);
  k.box('col_wall', [0.1, 4, 8], [-0.6, 2, -3], st); k.box('col_wall2', [0.1, 4, 8], [0.6, 2, -3], st);
}
/** Vertical motion of the eye, sampled at 60 Hz: fastest, largest step backwards, and how uneven the speed is. */
function smoothness(ys, dir) {
  const v = []; for (let i = 1; i < ys.length; i++) v.push((ys[i] - ys[i - 1]) * 60 * dir); let back = 0, top = -Infinity; for (const y of ys) { top = Math.max(top, y * dir); back = Math.max(back, top - y * dir); }
  const mid = v.slice(Math.floor(v.length * 0.3), Math.floor(v.length * 0.7)), mean = mid.reduce((s, x) => s + x, 0) / mid.length; return { fastest: Math.max(...v), back, mean, ripple: Math.sqrt(mid.reduce((s, x) => s + (x - mean) ** 2, 0) / mid.length) };
}

test('walks at 1.4 m/s, starts and stops softly', async () => {
  const k = await kit(); floor(k, 'wood'); k.build(); const p = k.sys.player, inp = k.sys.input; p.teleport(at(0, 0, 3), 0, 0); inp.move.y = 1; let t90 = 0; k.run(1.5, (t) => { if (!t90 && p.speed > 1.26) t90 = t; });
  near(p.speed, 1.4, 0.03, 'walking speed'); near(p.eye.y, 1.68, 0.002, 'eye height'); const z = p.position.z; inp.move.y = 0; k.run(1); say(`90 % of the speed after ${fmt(t90, 2)} s, stops within ${fmt(z - p.position.z, 2)} m`); ok(t90 > 0.1 && t90 < 0.4, 'start'); ok(z - p.position.z < 0.35, 'stop');
  inp.keys.add('ShiftLeft'); inp.move.y = -1; k.run(1); ok(p.speed > 1.5 && p.speed < 2.4, `walks backwards (${fmt(p.speed, 2)})`); let steps = 0; k.sys.events.on('footstep', () => steps++); inp.keys.clear(); inp.move.y = 1; k.run(3); say(`${steps} steps in 3 s`); ok(steps >= 4 && steps <= 7, 'step rate');
});

test('stairs up and down without jitter', async () => {
  const k = await kit(); floor(k, 'wood'); stairs(k); k.build(); const p = k.sys.player, inp = k.sys.input; p.teleport(at(0, 0.02, 0.6), 0, 0); inp.move.y = 1; let ys = []; const rec = () => ys.push(p.eye.y); let n = 0; const track = () => { if (n++ % PER === 0) rec(); };
  k.run(7, track); near(p.position.y, RISE * 10, 0.03, 'reached the landing'); const on = (l) => { const i = l.findIndex((y) => Math.abs(y - l[0]) > 0.02), j = l.findLastIndex((y) => Math.abs(y - l.at(-1)) > 0.02); return l.slice(i, j); };
  const up = smoothness(on(ys), 1); say(`up: ${fmt(up.mean, 2)} m/s on average, fastest ${fmt(up.fastest, 2)}, ripple ${fmt(up.ripple, 2)} m/s, dip ${fmt(up.back * 1000, 1)} mm`); ok(up.fastest < 1.2, 'no jumps up'); ok(up.back < 0.002, 'never dips'); ok(up.ripple < 0.12, 'an even climb');
  inp.move.y = 0; k.run(0.6); near(p.eye.y, RISE * 10 + 1.68, 0.004, 'eye settles'); ys = []; n = 0; p.teleport(p.position.clone(), Math.PI, 0); inp.move.y = 1; let air = 0; k.run(8, () => { if (p.position.z > 2) inp.move.y = 0; track(); if (!p.grounded) air++; }); near(p.position.y, 0, 0.03, 'back on the floor');
  const down = smoothness(on(ys), -1); say(`down: ${fmt(down.mean, 2)} m/s on average, fastest ${fmt(down.fastest, 2)}, ripple ${fmt(down.ripple, 2)} m/s, bump ${fmt(down.back * 1000, 1)} mm, steps in the air ${air}`); ok(down.fastest < 1.3, 'no drops'); ok(down.back < 0.002, 'never bounces'); ok(down.ripple < 0.12, 'an even way down'); ok(air === 0, 'feet stay on the stairs');
  inp.move.y = 0; k.run(0.5); inp.move.y = 1; p.teleport(at(0, 0, -0.3), 0.6, 0); k.run(3); inp.move.y = 0; k.run(0.5); say(`diagonal along the wall: y ${fmt(p.position.y, 2)}`); ok(p.position.y > 0.5, 'climbs while sliding along the wall');
});

test('goes through a doorway, over a sill, not through walls, falls off a ledge', async () => {
  const k = await kit(); floor(k, 'wood'); const w = k.node('wall', [0, 0, 0]); k.box('col_a', [2, 2.6, 0.12], [-1.38, 1.3, 0], w); k.box('col_b', [2, 2.6, 0.12], [1.38, 1.3, 0], w); k.box('col_head', [0.8, 0.5, 0.12], [0, 2.3, 0], w); k.box('col_sill', [0.76, 0.03, 0.12], [0, 0.015, 0], w); k.box('col_step', [1, 0.4, 1], [0, 0.2, -3], w); k.build();
  const p = k.sys.player, inp = k.sys.input; p.teleport(at(0.05, 0, 1), 0, 0); inp.move.y = 1; k.run(1.6); say(`through the door to z ${fmt(p.position.z, 2)}`); ok(p.position.z < -0.6, 'passes 0.76 m'); k.run(2); say(`stops at z ${fmt(p.position.z, 2)} in front of a 40 cm box`); ok(p.position.z > -2.6 && p.position.y < 0.01, 'does not climb 40 cm');
  p.teleport(at(1.2, 0, 1), 0.3, 0); k.run(2); ok(p.position.z > 0.25, `wall holds (z ${fmt(p.position.z, 2)})`); ok(p.position.x < 1.2, 'slides along it'); inp.move.y = 0; p.teleport(at(0, 0.4, -3), 0, 0); k.run(0.3); near(p.position.y, 0.4, 0.01, 'stands on the box'); inp.move.y = -1; let lowest = 9; k.run(1.5, () => { lowest = Math.min(lowest, p.position.y); }); near(p.position.y, 0, 0.01, 'falls to the floor'); ok(lowest > -0.01, 'not through it');
});

test('crouches under a table, cannot stand up there, sits down and gets up', async () => {
  const k = await kit(); floor(k, 'wood'); k.box('col_top', [1.6, 0.05, 1.6], [0, 1.25, -1.5], k.node('table', [0, 0, 0])); const seat = k.node('chair_seat', [2, 0.45, 0], k.scene, { seat: true }); k.build(); const p = k.sys.player, inp = k.sys.input; p.teleport(at(0, 0, 0.5), 0, 0); inp.move.y = 1; k.run(1.5); ok(p.position.z > -0.6, `stands in front of the table (z ${fmt(p.position.z, 2)})`);
  inp.keys.add('ControlLeft'); k.run(1.8); say(`crouched at z ${fmt(p.position.z, 2)}, eye ${fmt(p.eye.y, 2)}`); ok(p.position.z < -0.9, 'fits under it'); inp.keys.clear(); inp.move.y = 0; k.run(0.6); ok(p.crouch > 0.9, 'stays down under the table'); inp.move.y = -1; k.run(2.5); inp.move.y = 0; k.run(0.6); near(p.eye.y, 1.68, 0.01, 'stands up again');
  p.teleport(at(2, 0, 0.8), 0, 0); p.seat(seat); k.run(1.2); say(`seated eye ${fmt(p.eye.y, 2)}, looks along ${fmt(-Math.sin(p.yaw), 1)} ${fmt(-Math.cos(p.yaw), 1)}`); near(p.eye.y, 0.45 + 0.74, 0.02, 'seated eye'); ok(p.seated === seat && -Math.cos(p.yaw) > 0.9, 'looks to the front of the seat'); inp.move.y = 1; k.run(0.3); inp.move.y = 0; k.run(1); ok(!p.seated, 'got up'); near(p.eye.y, 1.68, 0.02, 'standing');
});

test('pushes a chair and a door, wades through small things', async () => {
  const k = await kit(); floor(k, 'wood'); const chair = k.box('chair', [0.45, 0.8, 0.45], [0, 0.401, -1.2], k.scene, { prop: true, mass: 6, mat: 'wood', collider: 'box' }), ball = k.ball('ball', 0.11, [-2, 0.1105, -1], { prop: true, mass: 0.4, mat: 'rubber', collider: 'sphere' }), d = door(k); d.position.set(2, 0, 0); k.build();
  const j = k.sys.joints.of(d), p = k.sys.player, inp = k.sys.input; j.set(20); p.teleport(at(0, 0.02, 0), 0, 0); near(p.position.y, 0.02, 0.01, 'start'); inp.move.y = 1; k.run(2.5); say(`chair pushed to z ${fmt(chair.position.z, 2)}, tilt y ${fmt(chair.position.y)}`); ok(chair.position.z < -1.35, 'chair moves'); near(chair.position.y, 0.4, 0.02, 'chair stays upright'); ok(p.position.z > chair.position.z + 0.3, 'player stays behind it');
  p.teleport(at(2.55, 0.02, 0.9), 0, 0); k.run(2); say(`door pushed to ${fmt(j.value, 0)} deg, player z ${fmt(p.position.z, 2)}`); ok(j.value > 60, 'door gives way'); ok(p.position.z < 0, 'player walks through');
  p.teleport(at(-2, 0, 0.3), 0, 0); k.run(1.5); say(`ball kicked to z ${fmt(ball.position.z, 2)}`); ok(ball.position.z < -1.4, 'ball rolls away'); ok(!k.problems.length, k.problems[0]);
});

test('standing still leaves things at the feet alone, but stops a rolling ball', async () => {
  const k = await kit(); floor(k, 'wood'); const cushion = k.box('cushion', [0.45, 0.14, 0.45], [0.2, 0.0705, 0], k.scene, { prop: true, mass: 0.5, mat: 'fabric', collider: 'box' }), ball = k.ball('ball', 0.11, [0, 0.1105, -1.5], { prop: true, mass: 0.4, mat: 'rubber', collider: 'sphere' }); k.build(); const p = k.sys.player; p.teleport(at(0, 0, 0), 0, 0);
  k.run(2); near(cushion.position.x, 0.2, 0.002, 'cushion stays'); ok(k.phys.body(cushion).isSleeping(), 'and sleeps'); k.phys.body(cushion).setTranslation(at(3, 0.08, 3), true); k.phys.body(ball).setLinvel({ x: 0, y: 0, z: 1.5 }, true); k.run(2.5); say(`ball stops at z ${fmt(ball.position.z, 2)}`); ok(ball.position.z < 0 && ball.position.z > -1.2, 'ball does not roll through the person');
});

await run();
