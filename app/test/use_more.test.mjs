// What the review added: small things in bags and parcels, letters that fit their envelopes, note pads that get thinner. node app/test/use_more.test.mjs [part of a name]
import { suite } from './interact.kit.mjs';
import { THREE, Y, box, make, merged, real, rod, sheet, thing } from './use_lib.test.mjs';
import { KINDS, little } from '../src/behaviors/use_little.js';
import { Ink } from '../src/behaviors/use_ink.js';
import bag from '../src/behaviors/use_bag.js';
import envelope from '../src/behaviors/use_envelope.js';
import notepad from '../src/behaviors/use_notepad.js';
import paper from '../src/behaviors/use_paper.js';
import sticky from '../src/behaviors/use_sticky.js';
import target from '../src/behaviors/use_target.js';
import write from '../src/behaviors/use_write.js';
import tape from '../src/behaviors/use_tape.js';
const { test, ok, near, say, run } = suite(), V = (...a) => new THREE.Vector3(...a), B = { use_bag: bag, use_envelope: envelope, use_notepad: notepad, use_paper: paper, use_sticky: sticky, use_target: target, use_write: write, use_tape: tape };

test('little things: real sizes, they lie on the table, a crayon writes', async () => {
  const [k] = await make(() => ({}), B), l = []; KINDS.forEach((n, i) => { const r = little(k.sys, n, V(-0.62 + (i % 7) * 0.2, Y + 0.03, i < 7 ? -0.72 : -1.05), { seed: 40 + i }); ok(r, `no ${n}`); l.push([n, r]); }); k.seconds(1.5);
  for (const [n, r] of l) { const b = new THREE.Box3(), m = new THREE.Vector3(); r.node.traverse((o) => { if (o.isMesh && !/^col_/.test(o.name)) b.union(new THREE.Box3().setFromObject(o)); }); const s = b.getSize(m); say(`${n} ${s.toArray().map((v) => (v * 1000).toFixed(0)).join('x')} foot ${((b.min.y - Y) * 1000).toFixed(1)} mm`); ok(Math.max(s.x, s.y, s.z) < 0.19 && Math.max(s.x, s.y, s.z) > 0.015, `${n}: size`); ok(b.min.y > Y - 0.003 && b.min.y < Y + 0.004, `${n} floats or sinks: ${((b.min.y - Y) * 1000).toFixed(1)} mm`); } k.clean();
});
test('a school bag still has June in it', async () => {
  const [k, x] = await make((k) => ({ b: thing(k, 'tote bag', [0, 0.0005, -0.9], merged([[box(0.36, 0.34, 0.10), 0, 0.17, 0]]), { mass: 0.6, mat: 'fabric', behavior: 'use_bag', inside: ['stone', 'pencil', 'wrapper', 'paper ball'] }) }), B), b = k.inst('use_bag'), got = [];
  for (let i = 0; i < 4; i++) { const n = b.out(); ok(n, `nothing at ${i}`); got.push(k.sys.hs(n).name); k.sys.grab.drop(); k.seconds(0.2); } say(got.join(', ')); ok(got.join() === 'crumpled paper,bar wrapper,pencil,stone', got.join()); ok(b.empty, 'not empty'); k.clean();
  // a thing goes in before anybody looked into the bag
  const [k2, y] = await make((k) => ({ b: thing(k, 'tote bag', [0, 0.0005, -0.9], merged([[box(0.36, 0.34, 0.10), 0, 0.17, 0]]), { mass: 0.6, mat: 'fabric', behavior: 'use_bag', inside: [] }), s: thing(k, 'can', [0.4, Y + 0.0005, -0.8], rod(0.033, 0.11, 'y').translate(0, 0.055, 0), { mass: 0.4, mat: 'metal' }) }), B), c = k2.inst('use_bag'); c.put(y.s); near(k2.phys.recOf(y.b).mass, 1.0, 0.01, 'weight of the full bag'); k2.clean();
});
test('letters fit their envelopes', async () => {
  for (const [i, want] of [3, 4, 2, 6, 5, -1].entries()) { const f = `mail:envelope:{"n":${i}}`;
    let x = null; const [k] = await make(() => ({}), B); x = await real(k, 'flat:' + f, [0, Y + 0.0005, -0.75], { hs: { behavior: ['use_target', 'use_envelope'] } }); if (!x) { say(`skipped ${f}`); continue; } k.scene.updateMatrixWorld(true); k.phys.addTree(x, 't'); const e = k.hands.registry.add(x, 'use_envelope', 't'); k.frames(20); k.stand(0, 0, [0, Y, -0.75]); k.take(x); e.open(); k.seconds(0.8); say(`${f}: ${e.n}${e.torn ? ' was open' : ''}`); ok(e.n === want, `${f}: letter ${e.n}`); if (want < 0) { ok(e.fell.length === 7 && e.fell.every((r) => r.node.parent), 'no buttons'); } else ok(k.sys.grab.held === e.letter.node, 'letter is not in the hand'); ok(e.torn === (want === 5), 'torn'); if (e.torn) ok(x.parent, 'the open envelope must stay whole'); k.clean();
  }
});
test('note pad: the note takes its writing along, the block gets thinner and ends', async () => {
  const [k, x] = await make((k) => ({ p: thing(k, 'sticky notes', [0, Y + 0.0005, -0.7], new THREE.BoxGeometry(0.076, 0.006, 0.076).translate(0, 0.003, 0), { mass: 0.03, mat: 'paper', behavior: 'use_notepad', left: 3 }) }), B), b = k.inst('use_notepad'), ink = Ink.of(k.sys, x.p), f = ink.face(V(0, 1, 0)), s = ink.begin(f, {}); for (let i = 0; i < 10; i++) ink.add(f, s, -0.02 + i * 0.004, 0.01);
  k.stand(0, -0.2, [0, Y + 0.005, -0.7]); ok(k.hands.prompt === 'Take a note', k.hands.prompt); k.click(); k.seconds(0.5); const n = k.sys.grab.held; ok(n && n !== x.p, 'no note'); const i2 = Ink.of(k.sys, n, false); near(i2 ? [...i2.faces.values()].reduce((a, g) => a + i2.length(g), 0) : 0, 0.036, 0.002, 'writing on the note'); ok(ink.empty, 'writing stayed on the block'); near(k.phys.recOf(x.p).bh.y * 2, 0.004, 0.0006, 'height of the block'); k.sys.grab.drop(); k.phys.place(n, V(0.4, Y + 0.02, -0.8)); k.look([0, Y + 0.003, -0.7]); k.seconds(0.4); k.click(); k.seconds(0.4); const n2 = k.sys.grab.held; k.sys.grab.drop(); k.phys.place(n2, V(0.5, Y + 0.02, -0.7)); k.look([0, Y + 0.001, -0.7]); k.seconds(0.4); ok(b.left === 1, `left ${b.left}`); k.click(); k.seconds(0.4); ok(!x.p.parent, 'the empty block is still there'); ok(k.notes.some((t) => /last one/.test(t)), 'no word'); k.clean();
});
run();
