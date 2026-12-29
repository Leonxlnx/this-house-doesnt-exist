// Things nobody touches are fixed bodies until something could move them (src/physics/near.js). Nobody may notice. Run: node app/test/near.test.mjs [part of a test name]
import * as THREE from 'three';
import { drawer, floor, fmt, kit as plainKit, H, ok, run, say, test } from './physics.lib.mjs';

const kit = async (no = '') => { const k = await plainKit(); if (no) { k.sys.params = new URLSearchParams('no=' + no); k.phys.firm = k.phys.firm && new k.phys.firm.constructor(k.phys); } return k; };
{ const k = await plainKit(); if (!k.phys.firm) { console.log('SKIPPED: near.js is not plugged into index.js yet (node --import ./build/t/physics_near/hook.mjs app/test/near.test.mjs runs it with the changed copies)'); process.exit(0); } }
const thing = (k, name, size, at, mass = 0.3, more = {}) => k.box(name, size, at, k.scene, { prop: true, mass, mat: 'wood', collider: 'box', ...more });
const rec = (k, n) => k.phys.byNode.get(n), firm = (k, l) => l.filter((n) => rec(k, n)?.firm).length, at = (k, n) => rec(k, n).body.translation(), pos = (n) => n.getWorldPosition(new THREE.Vector3());
/** Everything built, settled and firm. */
const still = (k, l) => { k.build(); k.phys.playing = true; k.run(1.5); if (k.phys.firm.on) { ok(firm(k, l) === l.length, `firm at rest: ${firm(k, l)} of ${l.length}`); ok(!k.phys.awake, `${k.phys.awake} awake`); } return l; };
const fine = (k) => ok(!k.problems.length, k.problems[0]);
/** The same scene with and without firm things: how far apart it ends, mm. */
async function both(scene) { const ends = []; for (const no of ['', 'near']) { const k = await kit(no), l = await scene(k); fine(k); ends.push(l.map(pos)); } return ends[0].map((p, i) => p.distanceTo(ends[1][i]) * 1000); }

test('at rest: a fixed body without pairs that says it is a sleeping thing', async () => {
  const k = await kit(); floor(k); const l = still(k, [0, 1, 2].map((i) => thing(k, 'b' + i, [0.2, 0.05, 0.15], [0, 0.025 + i * 0.05, 0]))), b = rec(k, l[1]).body; ok(b.rawSet.rbBodyType(b.handle) === 1, 'fixed in the engine');
  ok(b.isSleeping() && b.isDynamic() && !b.isFixed() && b.bodyType() === 0, 'sleeping, dynamic for everybody else'); let n = 0; k.phys.world.colliders.forEach((c) => k.phys.world.contactPairsWith(c, () => n++)); ok(!n, `${n} pairs`);
  const h = k.phys.raycast(new THREE.Vector3(0.05, 1, 0), new THREE.Vector3(0, -1, 0)); ok(h?.node === l[2], 'the ray of the hand finds it'); ok(k.phys.near(new THREE.Vector3(0, 0.1, 0), new THREE.Vector3(0.1, 0.1, 0.1)).size >= 3, 'near() finds them'); fine(k);
});

test('a push is not lost, and it moves like before', async () => {
  const k = await kit(); floor(k); const [n] = still(k, [thing(k, 'box', [0.1, 0.1, 0.1], [0, 0.05, 0], 0.5)]); k.phys.impulse(n, { x: 0.5, y: 0.5, z: 0 }); const v = rec(k, n).body.linvel(); ok(Math.abs(v.x - 1) < 0.02 && Math.abs(v.y - 1) < 0.02, `1 m/s (${fmt(v.x)}, ${fmt(v.y)})`);
  const d = await both(async (q) => { floor(q); const l = still(q, [thing(q, 'a', [0.1, 0.1, 0.1], [0, 0.05, 0], 0.5), thing(q, 'c', [0.1, 0.1, 0.1], [1, 0.05, 0], 0.5)]); q.phys.impulse(l[0], { x: 0.6, y: 0, z: 0 }); rec(q, l[1]).body.setLinvel({ x: 0, y: 1.5, z: 0.4 }, true); q.run(3); return l; });
  say(`ends ${d.map((x) => fmt(x, 1)).join(', ')} mm from where it ended before`); ok(Math.max(...d) < 15, 'the same way'); fine(k);
});

test('waking moves nothing', async () => {
  const k = await kit(); floor(k); const l = []; for (let i = 0; i < 12; i++) l.push(thing(k, 'p' + i, [0.12, 0.03, 0.12], [(i % 3) * 0.121, 0.015 + Math.floor(i / 3) * 0.03, 0])); still(k, l); const from = l.map(pos); let most = 0, v = 0;
  for (let t = 0; t < 4; t++) { for (const n of l) rec(k, n).body.wakeUp(); ok(firm(k, l) === 0, 'loose'); k.run(1.2, () => { for (const [i, n] of l.entries()) { most = Math.max(most, pos(n).distanceTo(from[i])); const s = rec(k, n).body.linvel(); v = Math.max(v, Math.hypot(s.x, s.y, s.z)); } }); k.run(8); }
  say(`farthest ${fmt(most * 1000, 3)} mm, fastest ${fmt(v * 1000, 1)} mm/s in four times`); ok(most < 0.001, 'not a millimetre'); ok(firm(k, l) === 12, `firm again (${firm(k, l)})`); fine(k);
});

test('take the lowest one away: the others fall', async () => {
  const k = await kit(); floor(k); const l = still(k, [0, 1, 2, 3].map((i) => thing(k, 'b' + i, [0.2, 0.05, 0.15], [0, 0.025 + i * 0.05, 0]))); k.phys.place(l[0], { x: 2, y: 0.03, z: 0 }); k.run(2); for (let i = 1; i < 4; i++) ok(Math.abs(at(k, l[i]).y - (0.025 + (i - 1) * 0.05)) < 0.003, `b${i} lies one lower (${fmt(at(k, l[i]).y)})`);
  k.phys.remove(l[1]); k.run(2); ok(Math.abs(at(k, l[2]).y - 0.025) < 0.003, `removed: the next falls (${fmt(at(k, l[2]).y)})`); ok(Math.abs(at(k, l[3]).y - 0.075) < 0.003, 'and what lies on it'); fine(k);
});

test('a fixed board is taken out: what stood on it falls', async () => {
  const k = await kit(); floor(k); const b = k.box('board', [1, 0.02, 0.4], [0, 0.99, 0]); k.box('col_board', [1, 0.02, 0.4], [0, 0, 0], b); const l = still(k, [thing(k, 'cup', [0.08, 0.1, 0.08], [0.2, 1.05, 0]), thing(k, 'jar', [0.08, 0.1, 0.08], [-0.2, 1.05, 0])]);
  const cols = [...k.phys.recs.values()].find((r) => r.node === b || r.node?.parent === b)?.colliders; ok(cols?.length, 'the board is there'); for (const c of [...cols]) k.phys.world.removeCollider(c, true); k.run(2); ok(l.every((n) => at(k, n).y < 0.2), l.map((n) => fmt(at(k, n).y)).join(' ')); fine(k);
});

test('a pushed stack falls, a row of books goes along', async () => {
  const k = await kit(); floor(k); const l = still(k, [0, 1, 2, 3, 4, 5].map((i) => thing(k, 's' + i, [0.1, 0.1, 0.1], [0, 0.05 + i * 0.1, 0], 0.2))); k.phys.impulse(l[2], { x: 0.5, y: 0, z: 0 }); k.run(3); ok(at(k, l[5]).y < 0.45, `the top came down (${fmt(at(k, l[5]).y)})`); ok(l.every((n) => at(k, n).y > 0.045), 'nothing in the floor');
  const row = (q) => { floor(q); return still(q, Array.from({ length: 10 }, (_, i) => thing(q, 'r' + i, [0.03, 0.2, 0.14], [i * 0.0302, 0.1, 0], 0.4))); }, push = (q, r) => q.run(1.5, (t) => { if (t < 1) { const b = rec(q, r[0]).body; b.wakeUp(); b.applyImpulse({ x: 22 * H, y: 0, z: 0 }, true); } });
  const ways = []; for (const no of ['', 'near']) { const q = await kit(no), r = row(q), x = pos(r[9]).x; push(q, r); ways.push(pos(r[9]).x - x); fine(q); } say(`the last of ten books moved ${ways.map((x) => fmt(x * 1000, 0)).join(' mm, before ')} mm`); ok(ways[1] > 0.05 ? ways[0] > ways[1] * 0.6 : true, 'it reaches the last one'); fine(k);
});

test('what one throws at a shelf knocks things off', async () => {
  const k = await kit(); floor(k); const wall = k.box('wall', [6, 3, 0.2], [0, 1.5, -1.5]); k.box('col_wall', [6, 3, 0.2], [0, 0, 0], wall); const b = k.box('board', [1, 0.02, 0.2], [0, 0.99, 0]); k.box('col_board', [1, 0.02, 0.2], [0, 0, 0], b); const l = [-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3].map((x, i) => thing(k, 'cup' + i, [0.07, 0.1, 0.07], [x, 1.05, 0], 0.2)), ball = thing(k, 'ball', [0.12, 0.12, 0.12], [0, 0.06, 1.5], 0.8); still(k, [...l, ball]);
  k.phys.place(ball, { x: 0, y: 1.1, z: 1 }); rec(k, ball).body.setLinvel({ x: 0, y: 0.6, z: -8 }, true); k.run(3); const down = l.filter((n) => at(k, n).y < 0.6).length, stay = l.filter((n) => Math.abs(at(k, n).y - 1.05) < 0.002).length; say(`${down} of 7 fell, ${stay} stand as they stood`); ok(down >= 1, 'something fell'); ok(l.every((n) => at(k, n).y > 0.02), 'none in the floor'); fine(k);
});

test('fast and small: nothing goes through a firm thing', async () => {
  const k = await kit(); floor(k); const wall = thing(k, 'crate', [0.6, 0.6, 0.02], [0, 0.3, 0], 6), l = [0, 1, 2, 3].map((i) => thing(k, 'nut' + i, [0.02, 0.02, 0.02], [1 + i * 0.1, 0.01, 1], 0.01)); still(k, [wall, ...l]);
  for (const [i, n] of l.entries()) { k.phys.place(n, { x: -0.2 + i * 0.13, y: 0.3, z: 0.8 }); rec(k, n).body.enableCcd(true); rec(k, n).body.setLinvel({ x: 0, y: 1, z: -9 }, true); } k.run(2); ok(l.every((n) => at(k, n).z > -0.02), l.map((n) => fmt(at(k, n).z)).join(' ')); fine(k);
});

for (const no of ['', 'ride']) test(`a drawer carries its things${no ? ' (without ride.js)' : ''}`, async () => {
  const k = await kit(no); floor(k); if (no && k.phys.rides) k.phys.rides.off = true; const d = drawer(k), l = []; for (let i = 0; i < 6; i++) l.push(k.box('fork' + i, [0.024, 0.006, 0.19], [-0.2 + i * 0.08, 0.7135, -0.25], k.scene, { prop: true, mass: 0.1, mat: 'metal', collider: 'box' })); still(k, l); const j = k.sys.joints.of(d), loc = () => l.map((n) => d.worldToLocal(pos(n))), from = loc(); let most = 0;
  for (let i = 0; i < 2; i++) { j.target(0.4); k.run(4); ok(j.value > 0.38, `open (${fmt(j.value)})`); j.target(0); k.run(4); ok(j.value < 0.002, `shut (${fmt(j.value)})`); most = Math.max(most, ...loc().map((p, n) => p.distanceTo(from[n]))); } k.run(4); say(`farthest from its place ${fmt(most * 1000, 1)} mm, firm at the end ${firm(k, l)} of 6`); ok(loc().every((p) => Math.abs(p.x) < 0.27 && p.z < 0 && p.z > -0.5 && p.y > 0 && p.y < 0.03), 'all inside'); ok(most < (no ? 0.06 : 0.001), 'in their place'); fine(k);
});

test('a door takes what stands in its rack and pushes what stands in its way', async () => {
  const k = await kit(); floor(k); const d = k.node('fridge', [0, 0, 0], k.scene, { joint: 'hinge', axis: 'z', min: 0, max: 100, name: 'cold door', feel: 'door_int' }); const part = (i, size, p) => { k.box('leaf' + i, size, p, d); k.box('col_' + i, size, p, d); };
  part(1, [0.8, 1.6, 0.04], [0.4, 0.85, 0]); part(2, [0.6, 0.015, 0.12], [0.4, 0.8, -0.08]); part(3, [0.6, 0.15, 0.01], [0.4, 0.88, -0.145]); part(4, [0.01, 0.15, 0.12], [0.1, 0.88, -0.08]); part(5, [0.01, 0.15, 0.12], [0.7, 0.88, -0.08]);      // a high rim: over a low one a bottle also falls without near.js, by chance
 
  const l = [0.25, 0.4, 0.55].map((x, i) => thing(k, 'bottle' + i, [0.06, 0.2, 0.06], [x, 0.9085, -0.08], 0.4)), box = thing(k, 'carton', [0.2, 0.3, 0.2], [0.55, 0.15, 0.55], 0.5), same = thing(k, 'far', [0.1, 0.1, 0.1], [-0.6, 0.05, -0.6], 0.5); still(k, [...l, box, same]); const x0 = pos(box), j = k.sys.joints.of(d), into = () => l.map((n) => d.worldToLocal(pos(n)));
  j.target(-1); j.target(80); k.run(4); const v = into(), way = pos(box).distanceTo(x0); say(`door ${fmt(j.value, 0)} degrees, carton pushed ${fmt(way * 1000, 0)} mm, bottles ${v.map((p) => fmt(p.y, 2)).join(' ')} m high in the rack`); ok(j.value > 45, 'it opens'); ok(v.filter((p) => p.y > 0.85).length === 3, 'the bottles are in the rack'); ok(firm(k, [same]) === 1, 'what stands away stays firm');
  j.target(0); k.run(4); ok(j.value < 1, `shut (${fmt(j.value)})`); ok(into().every((p) => p.y > 0.85), 'still in the rack'); fine(k);
});

test('something heavy set on a firm pile tips it', async () => {
  const k = await kit(); floor(k); const post = thing(k, 'post', [0.1, 0.3, 0.1], [0, 0.15, 0], 2), plank = thing(k, 'plank', [0.6, 0.02, 0.1], [0, 0.31, 0], 0.4), w = thing(k, 'weight', [0.1, 0.1, 0.1], [1.5, 0.05, 0], 3); still(k, [post, plank, w]); k.phys.place(w, { x: 0.25, y: 0.375, z: 0 }); k.run(2); ok(at(k, w).y < 0.2, `the plank tips (${fmt(at(k, w).y)})`); fine(k);
});

test('a car, and a leaf that is moved by hand, hit what stands in their way', async () => {
  const k = await kit(); floor(k); const car = thing(k, 'car', [1.2, 0.8, 1], [-2.6, 0.4, 0], 1400), bin = thing(k, 'bin', [0.4, 0.8, 0.4], [0.3, 0.4, 0], 6), box = thing(k, 'box', [0.3, 0.3, 0.3], [2, 0.15, 2.5], 2), aside = thing(k, 'aside', [0.3, 0.3, 0.3], [0, 0.15, -2.5], 2); still(k, [car, bin, box, aside]);
  k.run(0.8, () => rec(k, car).body.setLinvel({ x: 4, y: 0, z: 0 }, true)); ok(at(k, bin).x > 0.7, `the bin is pushed on (${fmt(at(k, bin).x)})`); ok(at(k, bin).x > at(k, car).x + 0.75, 'and not inside the car'); ok(firm(k, [aside, box]) === 2, 'what is not in the way stays firm');
  const R = k.RAPIER, b = k.phys.world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased().setTranslation(2, 0.3, 3.4)); k.phys.world.createCollider(R.ColliderDesc.cuboid(0.4, 0.3, 0.05), b); let z = 3.4; k.run(1, () => b.setNextKinematicTranslation({ x: 2, y: 0.3, z: (z = Math.max(1.8, z - 1.2 * H)) })); ok(at(k, box).z < z - 0.15, `the leaf pushes the box (${fmt(at(k, box).z)}, leaf at ${fmt(z)})`); fine(k);
});

test('a ball falls into an open drawer: only what it hits moves, and the drawer sleeps', async () => {
  const k = await kit(); floor(k); const d = drawer(k), l = []; for (let i = 0; i < 5; i++) l.push(k.box('spoon' + i, [0.02, 0.008, 0.16], [-0.22 + i * 0.09, 0.71398, -0.36], k.scene, { prop: true, mass: 0.05, mat: 'metal', collider: 'box' })); for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.033, 0.033, 0.09, 24, 1)); m.name = 'tin' + i; m.position.set(-0.2 + i * 0.1, 0.75499, -0.15); m.userData = { id: m.name, hs: JSON.stringify({ prop: true, mass: 0.05, mat: 'metal' }) }; k.scene.add(m); l.push(m); }
  const ball = k.ball('ball', 0.03, [1, 0.03, 1.5], { prop: true, mass: 0.1, mat: 'rubber', collider: 'ball' }); still(k, [...l, ball]); const j = k.sys.joints.of(d); j.target(0.4); k.run(3); ok(!k.phys.awake, `${k.phys.awake} awake in the open drawer`); const from = l.map(pos); k.phys.place(ball, { x: 0, y: 0.85, z: pos(l[2]).z }); k.run(4); const way = l.map((n, i) => pos(n).distanceTo(from[i]) * 1000);
  let J = 0; for (let i = 0; i < j.body.numColliders(); i++) { const c = j.body.collider(i); k.phys.world.contactPairsWith(c, (o) => k.phys.world.contactPair(c, o, (m) => { for (let n = m.numContacts() - 1; n >= 0; n--) J = Math.max(J, Math.abs(m.contactImpulse(n))); })); } say(`moved ${way.map((x) => fmt(x, 1)).join(' ')} mm, largest push on the drawer ${fmt(J, 4)} N s`); ok(J < 1, `the drawer is pushed with ${J} N s`); ok(way.filter((x) => x > 20).length <= 3, 'the others stay'); ok(l.every((n) => pos(n).y > 0.7), 'all in the drawer');
  j.target(0); k.run(4); ok(j.value < 0.002, `shut (${fmt(j.value)})`); ok(l.every((n) => { const p = d.worldToLocal(pos(n)); return p.y > 0 && p.y < 0.12 && Math.abs(p.x) < 0.27 && p.z < 0 && p.z > -0.5; }), 'all inside'); fine(k);
});

test('?no=near: as before', async () => {
  const k = await kit('near'); floor(k); const l = [0, 1].map((i) => thing(k, 'b' + i, [0.2, 0.05, 0.15], [0, 0.025 + i * 0.05, 0])); k.build(); k.phys.playing = true; k.run(2); ok(!firm(k, l), 'none is firm'); ok(rec(k, l[0]).body.rawSet.rbBodyType(rec(k, l[0]).body.handle) === 0, 'dynamic'); ok(!k.phys.awake, 'asleep'); fine(k);
});

await run();
