// Sleep and rest: every loose thing of every built room is woken once and watched for 60 seconds. Nothing may move by more than 2 mm.
// node app/test/tumble.rest.test.mjs [room]    SECONDS=20 for a short run. "settle" is the way from the pose in the file: work for the owner of the room, not a failure.
import { ROOMS, fmt as f, kit, ok, room, run, say, test } from './tumble.lib.mjs';

const SECONDS = +(process.env.SECONDS ?? 60), LIMIT = 0.002, TURN = 1, deg = (a, b) => (2 * Math.acos(Math.min(1, Math.abs(a.dot(b)))) * 180) / Math.PI;
for (const id of ROOMS) test(id, async () => {
  const k = await kit(); k.hooks.length = 0; const g = await room(id); k.scene.add(g); k.scene.updateMatrixWorld(true); k.phys.addTree(g, id); const all = [...k.phys.props], home = all.map((r) => [r.home.p.clone(), r.home.q.clone()]); if (!all.length) { say('nothing loose'); return; } k.phys.settle(); for (let i = 0; i < 40; i++) k.T.update(1 / 60);
  const P = all.filter((r) => r.body); for (const r of P) k.phys.read(r); const s = P.map((r) => [r.p1.clone(), r.q1.clone()]), far = P.map(() => 0), h = 1 / 120; for (const r of P) r.body.wakeUp(); let calm = 0;
  for (let i = 0; i < SECONDS * 120; i++) { k.T.fixed(h); k.phys.fixed(h); if (i % 2) k.T.update(2 * h); if (!k.phys.awake) continue; calm = i * h; P.forEach((r, n) => { if (r.body && r.awake) far[n] = Math.max(far[n], r.p1.distanceTo(s[n][0])); }); }
  const name = (r) => r.node.userData?.id ?? r.node.name, bad = [], start = []; P.forEach((r, n) => { const a = s[n][0].distanceTo(home[all.indexOf(r)][0]), t = deg(s[n][1], home[all.indexOf(r)][1]), u = deg(r.q1, s[n][1]); if (far[n] > LIMIT || u > TURN || (r.body && !r.body.isSleeping())) bad.push(`${name(r)} ${f(far[n] * 1000, 1)} mm ${f(u, 1)} deg${r.body && !r.body.isSleeping() ? ' awake' : ''}`); if (a > 0.004 || t > 1.5) start.push(`${name(r)} ${f(a * 1000, 0)} mm ${f(t, 1)} deg`); });
  say(`${P.length} loose, calm after ${f(calm, 1)} s${k.T.lamps.size ? `, lamps ${k.T.lamps.size} (cords ${k.T.cords.size})` : ''}${k.T.hung.size ? `, hung ${k.T.hung.size}` : ''}${k.T.strips.size ? `, strips ${k.T.strips.size}` : ''}`); if (start.length) say('settles from its place in the file:', start.join(', ')); if (k.problems.length) say('problems:', k.problems.slice(0, 5).join(' | ')); ok(!bad.length, `moves later: ${bad.join(', ')}`);
});
// Somebody bumps into everything at once: it wobbles, some of it falls, and then it is quiet again.
for (const id of ROOMS) test(id + ' bumped', async () => {
  const k = await kit(); k.hooks.length = 0; const g = await room(id); k.scene.add(g); k.scene.updateMatrixWorld(true); k.phys.addTree(g, id); const all = [...k.phys.props]; if (!all.length) { say('nothing loose'); return; } k.phys.settle(); for (let i = 0; i < 40; i++) k.T.update(1 / 60);
  let q = 7, h = 1 / 120, top = 0, calm = 0; const rnd = () => ((q = (q * 16807) % 2147483647) / 2147483647) * 2 - 1; for (const r of all) if (r.body) k.phys.impulse(r.node, { x: rnd() * 0.3 * r.mass, y: 0.1 * r.mass, z: rnd() * 0.3 * r.mass });
  for (let i = 0; i < 25 * 120; i++) { k.T.fixed(h); k.phys.fixed(h); if (i % 2) k.T.update(2 * h); if (!k.phys.awake) continue; calm = i * h; for (const r of all) if (r.body && r.awake && r.p1.y > -0.5) top = Math.max(top, r.lv.length()); }
  const name = (r) => r.node.userData?.id ?? r.node.name, left = [...k.phys.props].filter((r) => r.body && !r.body.isSleeping()).map((r) => `${name(r)} ${f(r.lv.length(), 3)} m/s`), away = [...k.phys.props].filter((r) => r.body && r.p1.y < -0.3).map(name);
  say(`${all.length} loose, quiet after ${f(calm, 1)} s, fastest ${f(top, 1)} m/s, braked ${k.T.kicks} times`); if (away.length) say('below the floor:', away.join(', ')); if (k.problems.length) say('problems:', k.problems.slice(0, 4).join(' | ')); ok(top < 7.5, 'something shot away'); ok(left.length <= (k.phys.stepped.length ? 40 : 0), `still moving: ${left.join(', ')}`);
});
run();
