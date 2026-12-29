// No behaviour of the kitchen may leave garbage behind in every frame. Counts the bytes per update() of each one, idle and at work.
// node app/test/kitchen.alloc.test.mjs (starts itself again with --expose-gc and without compiling on other threads, or the numbers depend on the load of the machine)
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
if (!globalThis.gc || !process.execArgv.includes('--no-concurrent-recompilation')) { const r = spawnSync(process.execPath, ['--expose-gc', '--no-concurrent-recompilation', fileURLToPath(import.meta.url), ...process.argv.slice(2)], { stdio: 'inherit' }); process.exit(r.status ?? 1); }
const { kitchen, suite } = await import('./kitchen.kit.mjs'), B = {};
for (const n of ['range', 'wall_oven', 'microwave', 'fridge', 'dishwasher', 'faucet', 'sink_basin', 'soap_pump', 'disposal_switch', 'trash_pullout', 'hood', 'cookpot']) B[n] = (await import(`../src/behaviors/${n}.js`)).default;
const { test, ok, say, run } = suite(), LIMIT = 120;
/** Bytes per call, the best of three rounds. The long run-up matters: until the engine has compiled a function, every number in between counts as 16 bytes. */
function bytes(fn, n = 4000) { for (let i = 0; i < 25000; i++) fn(); let best = Infinity; for (let r = 0; r < 3; r++) { gc(); const a = process.memoryUsage().heapUsed; for (let i = 0; i < n; i++) fn(); best = Math.min(best, (process.memoryUsage().heapUsed - a) / n); } return Math.max(0, best); }
const measure = (k, b) => bytes(() => { k.sys.time += 1 / 60; b.update(1 / 60); });

test('idle', async () => {
  const k = await kitchen(B), out = [], bad = []; Object.keys(B).forEach((n, i) => { k.node(n, [i * 2, 0, 0], k.scene, { behavior: n, name: n }); }); k.build(); k.frames(5);
  for (const n of Object.keys(B)) { const b = k.one(n); if (!b?.update) continue; const v = measure(k, b); out.push(`${n} ${v.toFixed(0)}`); if (v > LIMIT) bad.push(`${n} ${v.toFixed(0)}`); } say(out.join(', '), 'bytes'); ok(!bad.length, bad.join(', ')); k.clean();
});
test('at work', async () => {
  const k = await kitchen(B), bad = [], out = [], see = (n, b) => { const v = measure(k, b); out.push(`${n} ${v.toFixed(0)}`); if (v > LIMIT) bad.push(`${n} ${v.toFixed(0)}`); };
  const R = k.node('range', [0, 0, 0], k.scene, { behavior: 'range', fuel: 'gas' }); k.box('col_top', [0.9, 0.9, 0.6], [0, 0.45, 0], R); k.part(R, 'burner_fl', [0, 0.913, 0], { fx: 'flame', ring: 0.0475, kw: 4, ports: 40 }); k.box('col_grate', [0.26, 0.02, 0.2], [0, 0.937, 0], R); const knob = k.part(R, 'knob_fl', [-0.2, 0.82, 0.31], { joint: 'rotary', axis: '-y', min: 0, max: 270, detents: [0, 90], name: 'burner', feel: 'knob' }, [0.05, 0.05, 0.03]); k.prop('pan', [0.26, 0.05, 0.26], [0, 0.9475, 0], { mat: 'metal', mass: 1.2 }); k.prop('egg', [0.08, 0.012, 0.08], [0, 0.9985, 0], { mat: 'food_soft', mass: 0.05 });
  const D = k.node('dw', [3, 0, 0], k.scene, { behavior: 'dishwasher' }), H = k.node('fridge', [6, 0, 0], k.scene, { behavior: 'fridge' }), M = k.node('microwave', [9, 1, 0], k.scene, { behavior: 'microwave' }), W = k.node('wall', [12, 0, 0], k.scene, { behavior: 'wall_oven' }); void H; void M; void W; k.part(D, 'door', [0, 0.13, 0.29], { joint: 'hinge', axis: 'x', min: 0, max: 88, name: 'dishwasher', feel: 'dishwasher_door' }, [0.59, 0.70, 0.05], [0, 0.35, 0.025]);
  k.build(); k.frames(5); k.joint(knob).set(90); k.seconds(0.5);
  // the box query of the physics leaves 1.7 kB behind each time. That is not the behaviour's garbage: here a stand-in finds the same things without any
  const loose = [...k.phys.byNode.values()].filter((r) => r.kind === 'prop'), q = k.one('range').burners[0]; k.phys.inside = (c, h, fn) => { for (let i = 0; i < loose.length; i++) { const p = loose[i].node.position; if (Math.abs(p.x - c.x) < h.x + 0.05 && Math.abs(p.z - c.z) < h.z + 0.05) fn(loose[i]); } };
  see('range with an egg in the pan', k.one('range')); ok(q.pan && q.food === 1, 'the egg is found'); k.one('dishwasher').start(); see('dishwasher', k.one('dishwasher')); see('fridge', k.one('fridge')); const m = k.one('microwave'); m.digits = '9900'; m.start?.(); see(`microwave ${m.state}`, m); see('wall oven', k.one('wall_oven')); say(out.join(', '), 'bytes'); ok(!bad.length, bad.join(', ')); k.clean();
});
run();
