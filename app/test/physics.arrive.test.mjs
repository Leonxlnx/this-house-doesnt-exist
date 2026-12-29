// A machine with moving parts of its own (toaster: lever, crumb tray) comes with a room that is loaded in pieces while the house runs. It must stand where it was put.
// Before 26 Dec its parts were in the simulation a second or two before the machine: then it was thrown through the kitchen. Run: node app/test/physics.arrive.test.mjs
import { fmt, kit, ok, run, say, test, floor } from './physics.lib.mjs';

/** Counter, toaster with a lever and a tray that overlap its body, a tin beside it, and enough other things that they wait for their turn. */
function corner(k) {
  const g = k.node('corner', [0, 0, 0]), K = { ...k, scene: g }; floor(K, 'wood'); k.box('col_top', [1.4, 0.04, 0.6], [0, 0.9, 0], k.node('counter', [0, 0, 0], g, { mat: 'stone' })); const out = [];
  for (const [i, x] of [-0.4, 0.15].entries()) {
    const m = k.node(`machine${i}`, [x, 0.9205, 0], g, { prop: true, mass: 1.9, mat: 'metal_thin', collider: 'compound' }); k.box('col_a', [0.26, 0.17, 0.05], [0, 0.085, -0.05], m); k.box('col_b', [0.26, 0.17, 0.05], [0, 0.085, 0.05], m); k.box('col_c', [0.26, 0.02, 0.15], [0, 0.03, 0], m);
    const lever = k.node(`lever${i}`, [0.125, 0.12, 0], m, { joint: 'linear', axis: 'y', min: -0.07, max: 0, name: 'lever', mass: 0.03 }); k.box('knob', [0.03, 0.015, 0.03], [0.01, 0, 0], lever);
    const tray = k.node(`tray${i}`, [0, 0.012, 0], m, { joint: 'linear', axis: 'x', min: 0, max: 0.2, name: 'crumb tray', mass: 0.08 }); k.box('sheet', [0.24, 0.012, 0.13], [0, 0, 0], tray);
    const tin = k.node(`tin${i}`, [x + 0.19, 0.9205, 0.02], g, { prop: true, mass: 0.085, mat: 'plastic', collider: 'box' }); k.box('body', [0.05, 0.1, 0.05], [0, 0.05, 0], tin); out.push(m, tin);
  }
  for (let i = 0; i < 70; i++) { const c = k.node(`cup${i}`, [((i % 10) - 5) * 0.3 + 0.1, 0.0005, 1 + Math.floor(i / 10) * 0.3], g, { prop: true, mass: 0.2, mat: 'wood', collider: 'box' }); k.box('body', [0.08, 0.1, 0.08], [0, 0.05, 0], c); out.push(c); }
  k.scene.updateMatrixWorld(true); return { g, out };
}

for (const every of [1, 3, 1e9]) test(`machines stay where they are, ${every > 1e6 ? 'loaded at once' : `a step of the world after every ${every}. piece`}`, async () => {
  const k = await kit(); k.phys.playing = true; const { g, out } = corner(k), rec = (n) => k.phys.byNode.get(n), s = k.phys.roomLoaded({ id: 'corner', group: g }); let n = 0; for (; !s.next().done; n++) if (n % every === every - 1) k.run(1 / 60);
  const at = new Map(out.map((x) => [x, { ...rec(x).body.translation() }])); let fast = 0, far = 0, who = ''; for (let i = 0; i < 300; i++) { k.run(1 / 60); for (const x of out) { const b = rec(x).body, v = b.linvel(), t = b.translation(), a = at.get(x), d = Math.hypot(t.x - a.x, t.y - a.y, t.z - a.z), q = Math.hypot(v.x, v.y, v.z); if (q > fast) { fast = q; who = x.name; } if (d > far) far = d; } }
  say(`${n} pieces, fastest ${who} ${fmt(fast)} m/s, farthest ${fmt(far * 1000)} mm`); ok(out.every((x) => rec(x).body.isEnabled()), 'somebody is still waiting'); ok([...k.phys.list].every((j) => !j.body || j.body.isEnabled()), 'a lever is still waiting');
  ok(fast < 0.35, `${who} was thrown: ${fmt(fast)} m/s`); ok(far < 0.01, `moved ${fmt(far * 1000)} mm`); ok(!k.problems.length, k.problems[0]);
});
// Until 27 Dec the sprung lever and the tray of the real toaster were pushed back by a hundredth of a millimetre in every step, and the physics of the whole house never slept.
test('a machine with a sprung lever and a tray falls asleep, also after a push', async () => {
  const k = await kit(), g = k.node('corner', [0, 0, 0]); k.box('col_top', [1.4, 0.04, 0.6], [0, 0.9, 0], k.node('counter', [0, 0, 0], g, { mat: 'stone' }));
  const m = k.node('toaster', [0, 0.9205, 0], g, { prop: true, mass: 1.9, mat: 'metal_thin', collider: 'compound' }); k.box('col_a', [0.26, 0.17, 0.05], [0, 0.085, -0.05], m); k.box('col_b', [0.26, 0.17, 0.05], [0, 0.085, 0.05], m); k.box('col_c', [0.26, 0.02, 0.15], [0, 0.03, 0], m);
  // up to 6.6 mm the friction of the lever (1.5 N) holds it against its spring (14 N at 62 mm)
  const lever = k.node('lever', [0.135, 0.12, 0], m, { joint: 'slide', axis: '-z', min: 0, max: 0.062, name: 'toaster lever', feel: 'generic', latch: false, mass: 0.12, friction: 1.5, spring: 14 }); k.box('knob', [0.03, 0.015, 0.2], [0.03, 0, 0], lever);
  const tray = k.node('tray', [0, 0.012, 0], m, { joint: 'slide', axis: '-y', min: 0, max: 0.16, name: 'crumb tray', feel: 'generic', mass: 0.1, friction: 1.2 }); k.box('sheet', [0.24, 0.012, 0.13], [0, 0, 0], tray);
  k.build(); k.phys.playing = true; const J = k.phys.jointOf(lever), T = k.phys.jointOf(tray), r = k.phys.byNode.get(m), rests = (what) => { let i = 0; for (; i < 300; i++) { k.run(1 / 60); if (!k.phys.awake) break; } say(`${what}: asleep after ${fmt(i / 60, 2)} s, lever ${fmt(J.value * 1000, 3)} mm, tray ${fmt(T.value * 1000, 3)} mm`); ok(i < 240, `${what}: still awake after ${fmt(i / 60, 1)} s`); ok(Math.abs(J.value) < 0.0072 && Math.abs(T.value) < 0.005, 'lever and tray are at home'); };
  ok(J.mode === 'linked' && T.mode === 'linked', `${J.mode} ${T.mode}`); r.body.wakeUp(); rests('woken'); r.body.applyImpulse({ x: 0.5 * r.mass, y: 0.6 * r.mass, z: 0.2 * r.mass }, true); rests('pushed');
  J.target(0.062, { hold: true }); k.run(0.8); ok(J.value > 0.05, `the lever goes down: ${fmt(J.value * 1000, 1)} mm`); J.target(0); k.run(1.2); rests('lever used'); ok(!k.problems.length, k.problems[0]);
});
await run();
