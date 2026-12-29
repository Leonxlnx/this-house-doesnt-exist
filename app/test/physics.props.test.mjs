// Loose things: stacking, bouncing, breaking. Run: node app/test/physics.props.test.mjs [part of a test name]
import * as THREE from 'three';
import { BOWL, PLATE, TUMBLER, door, drawer, floor, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';

test('10 plates stay stacked for 10 s', async () => {
  const k = await kit(); floor(k, 'stone'); const step = 0.0092 + 0.0005, plates = []; for (let i = 0; i < 10; i++) { const p = k.lathe('plate' + i, PLATE, [0.001 * Math.sin(i * 2.4), 0.0005 + i * step, 0.001 * Math.cos(i * 1.7)], { prop: true, mass: 0.45, mat: 'ceramic', collider: 'hull', breakable: true, name: 'dinner plate' }); p.rotation.y = i * 1.3; plates.push(p); }
  k.build(); const r = k.phys.byNode.get(plates[0]); say(`plate has ${r.hollow ? 'a hollow shape' : 'a hull'}, volume ${fmt(r.vol * 1e6, 0)} cm3`); ok(r.hollow, 'plates are hollow so they nest');
  const p0 = plates.map((p) => p.position.clone()); k.phys.wakeAround(k.phys.body(plates[5]), 0.05); k.phys.body(plates[9]).wakeUp(); let top = 0, ms = process.cpuUsage().user; k.run(10, () => { for (const p of plates) { const v = k.phys.body(p).linvel(); top = Math.max(top, Math.hypot(v.x, v.y, v.z)); } }); ms = (process.cpuUsage().user - ms) / 1000;
  const drift = Math.max(...plates.map((p, i) => Math.hypot(p.position.x - p0[i].x, p.position.z - p0[i].z))), sink = Math.max(...plates.map((p, i) => Math.abs(p.position.y - p0[i].y))), tilt = Math.max(...plates.map((p) => new THREE.Vector3(0, 1, 0).applyQuaternion(p.quaternion).angleTo(new THREE.Vector3(0, 1, 0))));
  say(`drift ${fmt(drift * 1000, 2)} mm, height ${fmt(sink * 1000, 2)} mm, tilt ${fmt((tilt * 180) / Math.PI, 2)} deg, fastest ${fmt(top, 3)} m/s, asleep ${plates.filter((p) => k.phys.body(p).isSleeping()).length}/10, ${fmt(ms / 1200, 2)} ms CPU per step, ${r.parts} parts per plate`);
  ok(drift < 0.004, 'no drift'); ok(sink < 0.008, 'heights stay'); ok(tilt < 0.03, 'level'); ok(top < 0.3, 'calm');
});

test('chairs with raked legs stand still and fall asleep', async () => {
  // each back foot stands on its front edge, the back edge is 2 or 2.8 mm open. On a large floor they used to walk 4 to 7 cm and never slept
  const k = await kit(), all = [], up = new THREE.Vector3(0, 1, 0); k.box('col_floor', [30, 0.3, 14], [0, -0.15, 0], k.node('floor', [0, 0, 0]));
  for (let i = 0; i < 12; i++) { const c = k.node('chair' + i, [(i - 6) * 1.3, 0, i % 2]), a = Math.asin((i < 6 ? 2 : 2.8) / 30); c.rotation.y = i * 1.1; c.userData = { id: 'chair' + i, hs: JSON.stringify({ prop: true, mass: 5.2, mat: 'wood', collider: 'compound' }) };
    const leg = (x, z, r) => { const m = k.box('col_leg', [0.026, 0.46, 0.03], [x, 0.23 * Math.cos(r) + 0.015 * Math.sin(r), z - 0.23 * Math.sin(r)], c); m.rotation.x = r; }; leg(-0.22, 0.22, 0); leg(0.22, 0.22, 0); leg(-0.19, -0.24, a); leg(0.19, -0.24, a); k.box('col_seat', [0.44, 0.04, 0.44], [0, 0.45, 0], c); k.box('col_back', [0.44, 0.1, 0.02], [0, 0.73, -0.28], c); k.box('seat', [0.44, 0.04, 0.44], [0, 0.45, 0], c); all.push([c, c.position.clone()]); }
  k.scene.updateMatrixWorld(true); k.build(); const r = k.phys.byNode.get(all[0][0]); k.run(3); const far = Math.max(...all.map(([c, p]) => c.position.distanceTo(p))), tilt = Math.max(...all.map(([c]) => up.clone().applyQuaternion(c.quaternion).angleTo(up))); say(`moved ${fmt(far * 1000, 2)} mm, tilt ${fmt((tilt * 180) / Math.PI, 3)} deg, awake ${k.phys.awake}, mass ${fmt(r.body.mass(), 2)}`);
  ok(far < 0.002, 'walked'); ok(tilt < 0.0015, 'leans'); ok(k.phys.awake === 0, 'asleep'); near(r.body.mass(), 5.2, 0.01, 'mass'); ok(!k.problems.length, k.problems[0]);
});

test('a 60 g ball bounces to the height of its restitution', async () => {
  for (const [mat, e] of [['stone', 0.8], ['wood', 0.6]]) {
    const k = await kit(); floor(k, mat); const r = 0.033, b = k.ball('ball', r, [0, 1 + r, 0], { prop: true, mass: 0.06, mat: 'rubber', collider: 'sphere', restitution: e }); k.start(); let down = false, top = 0; k.run(1.35, () => { const v = k.phys.body(b).linvel().y; if (v > 0.2) down = true; if (down) top = Math.max(top, k.phys.body(b).translation().y - r); });
    say(`e ${e} on ${mat}: ${fmt(top)} m, theory ${fmt(e * e)}`); near(top, e * e, 0.05 * e * e + 0.005, 'rebound'); near(k.phys.body(b).mass(), 0.06, 1e-4, 'mass');
  }
});

test('a glass breaks from 2 m on stone and survives 5 cm on wood', async () => {
  const hs = { prop: true, mass: 0.28, mat: 'glass', collider: 'hull', breakable: true, name: 'tumbler' };
  let k = await kit(); floor(k, 'wood'); let g = k.lathe('glass', TUMBLER, [0, 0.05, 0], hs); k.start(); k.run(1.5); ok(g.parent && k.phys.shards.size === 0, 'whole after 5 cm on wood'); ok(k.phys.body(g).isSleeping() || Math.abs(g.position.y) < 0.002, 'stands');
  k = await kit(); floor(k, 'stone'); g = k.lathe('glass', TUMBLER, [0, 2, 0], hs); k.start(); let t = 0; k.run(0.8, (x) => { if (!k.phys.shards.size) t = x; }); ok(!g.parent, 'the glass is gone'); const n = k.phys.shards.size; ok(n >= 6, `shards: ${n}`);
  const m = [...k.phys.shards].reduce((s, x) => s + x.mass, 0); say(`${n} shards at ${fmt(t, 2)} s, together ${fmt(m * 1000, 0)} g`); near(m, 0.28, 0.03, 'mass is kept'); k.run(6); const lows = [...k.phys.shards].map((s) => s.p1.y), far = Math.max(...[...k.phys.shards].map((s) => Math.hypot(s.p1.x, s.p1.z))); say(`shards rest between ${fmt(Math.min(...lows))} and ${fmt(Math.max(...lows))} m, spread ${fmt(far, 2)} m, awake ${[...k.phys.shards].filter((s) => s.awake).length}`); ok(Math.min(...lows) > -0.01, 'none fell through the floor'); ok(Math.max(...lows) < 0.1, 'all lie down'); ok(k.log.some((l) => l[1] === 'break'), 'break event');
  k = await kit(); floor(k, 'fabric'); g = k.lathe('glass', TUMBLER, [0, 0.9, 0], hs); k.start(); k.run(1.5); ok(g.parent, 'survives 0.9 m on a rug');
});

test('fruit lies inside a bowl', async () => {
  const k = await kit(); floor(k, 'wood'); const b = k.lathe('bowl', BOWL, [0, 0.0005, 0], { prop: true, mass: 0.6, mat: 'ceramic', collider: 'hull' }), fruit = [[0, 0.09, 0], [0.05, 0.12, 0.02], [-0.04, 0.13, -0.03]].map((p, i) => k.ball('fruit' + i, 0.034, p, { prop: true, mass: 0.15, mat: 'food_hard', collider: 'sphere' })); k.build(); for (const x of fruit) k.phys.body(x).wakeUp(); k.run(3);
  say('fruit at ' + fruit.map((x) => x.position.toArray().map((v) => fmt(v, 2)).join(' ')).join(' | ')); for (const x of fruit) ok(Math.hypot(x.position.x - b.position.x, x.position.z - b.position.z) < 0.1 && x.position.y > 0.03, 'inside the bowl');
});

await run();
