// Rooms that come in pieces, go again half built, overlap, and are used before they are finished. Run: node app/test/physics.rooms.test.mjs [part of a test name]
import * as THREE from 'three';
import { H, door, drawer, floor, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';

const at = (x, y, z) => new THREE.Vector3(x, y, z), WOOD = { prop: true, mass: 0.2, mat: 'wood', collider: 'box' }, count = (k) => { const s = k.phys.stats(); return `${s.bodies} bodies, ${s.colliders} colliders, ${s.joints} joints, ${s.props} props, ${k.phys.recs.size} records, ${k.phys.seats.length} seats, ${k.phys.byNode.size} nodes`; };
/** A round body with enough corners that its hull takes several pieces. Never the same size twice, or the store has it already. */
let made = 0; const dome = (name, r, pos, parent) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r * (1 + 1e-3 * ++made), 14, 10)); m.name = name; m.position.set(...pos); parent.add(m); return m; };
/** Everything that takes several pieces: a hull of the house, a drawer with a thing on it that can only be aimed at, a door with a lever, a loose thing of two hulls, a window. */
function mixed(k, id, x = 0) {
  const g = k.node(id, [x, 0, 0]), K = { ...k, scene: g }; floor(K, 'wood'); dome('col_rock', 0.4, [2, 0.4, 2], k.node('rock', [0, 0, 0], g, { mat: 'stone' })); const d = drawer(K, {}, [0, 0.7, 0], id + '_drawer'); dome('badge', 0.03, [0, 0.08, 0.04], k.node('sign', [0, 0, 0], d, { behavior: 'sign' }));
  const leaf = door(K, { name: id + '_door' }); leaf.position.set(-3, 0, 0); const l = k.node('lever', [0.73, 1, 0.03], leaf, { joint: 'rotary', axis: 'y', min: 0, max: 38, name: 'handle', feel: 'lever_handle' }); dome('col_grip', 0.02, [0, 0, 0.03], l); k.box('grip', [0.12, 0.02, 0.02], [-0.05, 0, 0.03], l);
  const duck = k.node('duck', [1, 0.05, 0], g, { prop: true, mass: 0.3, mat: 'wood', collider: 'compound' }); dome('col_a', 0.05, [0, 0, 0], duck); dome('col_b', 0.03, [0, 0.06, 0.03], duck); dome('body', 0.05, [0, 0, 0], duck);
  const w = k.box('pane', [0.6, 0.6, 0.004], [3, 1.2, 0], k.node('window', [0, 0, 0], g)); w.material.name = 'window_glass'; k.node('stool', [1, 0.5, 1], g, { seat: true }); k.scene.updateMatrixWorld(true); return { g, d, leaf, l, duck };
}
const finish = (g) => { let n = 0; while (!g.next().done) n++; return n; };

test('a room unloaded after any of its pieces leaves nothing', async () => {
  const k = await kit(); floor(k, 'wood'); k.build(); k.phys.panes.finish(); k.phys.playing = true; const had = count(k), units = k.phys.panes.units.size; let n = 1, whole = false;          // the world always runs the first piece at once
  for (; !whole; n++) {
    const { g } = mixed(k, 'late'), steps = k.phys.roomLoaded({ id: 'late', group: g }); for (let i = 0; i < n && !whole; i++) whole = steps.next().done; if (!whole || n % 2) k.run(1 / 60);
    k.phys.roomUnloaded({ id: 'late' }); g.removeFromParent(); finish(steps); k.phys.panes.finish(); k.run(1 / 60); const now = count(k); ok(now === had, `after piece ${n}: ${now}, before ${had}`); ok(k.phys.panes.units.size === units, `after piece ${n} ${k.phys.panes.units.size} panes are left`); ok(!k.phys.builds.size, 'a build goes on');
  }
  say(`${n} moments, ${had}`); ok(n > 25, 'hardly any pieces'); ok(!k.problems.length, k.problems[0]);
});

test('gone and back again while the first try is still half done', async () => {
  const k = await kit(); k.phys.playing = true; const a = mixed(k, 'hall'), first = k.phys.roomLoaded({ id: 'hall', group: a.g }); for (let i = 0; i < 12; i++) first.next(); k.phys.roomUnloaded({ id: 'hall' }); a.g.removeFromParent();
  const b = mixed(k, 'hall'), second = k.phys.roomLoaded({ id: 'hall', group: b.g }); for (let i = 0; i < 12; i++) { second.next(); first.next(); k.run(H); } finish(first); finish(second); k.run(2);
  ok(!k.phys.byNode.has(a.d) && !k.phys.byNode.has(a.duck), 'the first one is gone'); for (const n of [b.d, b.leaf, b.l, b.duck]) ok(k.phys.byNode.has(n), `${n.name} is missing`); ok(k.phys.list.length === 3 && k.phys.props.size === 1, count(k)); ok(!k.problems.length, k.problems[0]);
});

test('two rooms at once, in turns, with the same shapes in different sizes', async () => {
  const k = await kit(); k.phys.playing = true; floor(k, 'wood'); k.phys.addTree(k.scene, 'house'); const rooms = ['a', 'b'].map((id, i) => k.node(id, [i * 3 - 2, 0, 0])), all = [];
  // one geometry, the way it may come out of a file: in metres, and in thousandths with a small scale on the node. A sphere stands as high as it is scaled
  const metre = new THREE.SphereGeometry(0.05, 14, 10), milli = metre.clone().scale(1000, 1000, 1000), ball = (g, geo, s, x, z) => { const m = new THREE.Mesh(geo); m.name = `s${s}`; m.position.set(x, 0.05 * s[0] * (geo === milli ? 1000 : 1) + 0.0003, z); m.scale.set(...s); m.userData.hs = JSON.stringify({ prop: true, mass: 0.1, mat: 'wood', collider: 'hull' }); g.add(m); all.push([m, 0.05 * s[1] * (geo === milli ? 1000 : 1)]); };
  for (const g of rooms) { [1, 1.04, 1.5, 0.6].forEach((s, i) => { ball(g, metre, [s, s, s], i * 0.3, 0); ball(g, milli, [s / 1000, s / 1000, s / 1000], i * 0.3, 0.5); }); ball(g, metre, [1, 1, 2], 0, 1); ball(g, metre, [-1, 1, 1], 0.4, 1); }
  k.scene.updateMatrixWorld(true); const steps = rooms.map((g) => k.phys.roomLoaded({ id: g.name, group: g })); let open = 2, n = 0; while (open) { open = 0; for (const s of steps) if (!s.next().done) open++; if (++n % 3 === 0) k.run(H); }
  let worst = 0; for (const [m, h] of all) { const r = k.phys.byNode.get(m), v = r.colliders[0].shape.vertices; let top = 0; for (let i = 1; i < v.length; i += 3) top = Math.max(top, v[i]); worst = Math.max(worst, Math.abs(top - h)); ok(Math.abs(top - h) < 0.0006, `${m.parent.name} ${m.name} ${m.scale.x}: the shape is ${fmt(top * 1000, 1)} mm high, the thing ${fmt(h * 1000, 1)}`); }
  say(`${all.length} things, worst difference ${fmt(worst * 1000, 2)} mm`); ok(k.phys.byNode.get(all[0][0]).colliders[0].shape.vertices.length > 60, 'a real hull'); k.run(2.5); ok(all.every(([m, h]) => k.phys.byNode.get(m).p1.y < h + 0.02 && k.phys.byNode.get(m).p1.y > 0.01), 'all lie on the floor'); ok(!k.problems.length, k.problems[0]);
});

test('a drawer opened while its contents still wait for their turn takes them along', async () => {
  const k = await kit(), g = k.node('late', [0, 0, 0]), K = { ...k, scene: g }; k.phys.playing = true; floor(K, 'wood'); const d = drawer(K, {}, [0, 0.7, -3]), things = []; k.box('col_under', [0.6, 0.02, 0.5], [0, 0.4, -3.25], g);
  for (let i = 0; i < 6; i++) things.push(k.box('spoon' + i, [0.02, 0.008, 0.16], [-0.2 + i * 0.08, 0.7145, -3.2], g, { ...WOOD, mat: 'metal', mass: 0.05 })); for (let i = 0; i < 60; i++) k.box('c' + i, [0.06, 0.06, 0.06], [(i % 10) * 0.2 - 1, 0.0302, Math.floor(i / 10) * 0.2], g, WOOD);
  k.scene.updateMatrixWorld(true); k.phys.addTree(g, 'late'); const j = k.phys.byNode.get(d).joint, body = (n) => k.phys.byNode.get(n).body; k.run(0.1); ok(things.every((n) => !body(n).isEnabled()), 'the spoons still wait'); j.target(0.4); k.run(2); near(j.value, 0.4, 0.01, 'open');
  const p = things.map((n) => d.worldToLocal(n.getWorldPosition(at(0, 0, 0)))); say(`spoons ${p.map((v) => fmt(v.z, 2)).join(' ')} behind the front, ${p.map((v) => fmt(v.y * 1000, 0)).join(' ')} mm high`); ok(p.every((v) => v.y > 0.01 && v.y < 0.03 && v.z < 0 && v.z > -0.5), 'they stayed behind'); k.run(8); ok(!k.phys.arriving.length && k.phys.awake === 0, 'everything came and sleeps');
});

test('a drawer opened before the things in it are there takes them along too, a plain door costs nothing', async () => {
  const k = await kit(), g = k.node('late', [0, 0, 0]), K = { ...k, scene: g }; k.phys.playing = true; floor(K, 'wood'); const leaf = door(K); leaf.position.set(3, 0, 0); const d = drawer(K, {}, [0, 0.7, -3]); k.box('col_under', [0.6, 0.02, 0.5], [0, 0.4, -3.25], g);
  for (let i = 0; i < 40; i++) k.box('c' + i, [0.06, 0.06, 0.06], [(i % 10) * 0.2 - 1, 0.0302, Math.floor(i / 10) * 0.2], g, WOOD); const spoon = k.box('spoon', [0.02, 0.008, 0.16], [0, 0.7145, -3.2], g, { ...WOOD, mat: 'metal', mass: 0.05 }); k.scene.updateMatrixWorld(true);
  const steps = k.phys.roomLoaded({ id: 'late', group: g }); while (!k.phys.byNode.has(d)) ok(!steps.next().done, 'the drawer is there first'); for (let i = 0; i < 5; i++) steps.next(); ok(!k.phys.byNode.has(spoon), 'the spoon is not');
  k.phys.byNode.get(leaf).joint.target(80); k.run(0.2); ok(!k.phys.byNode.has(spoon) && k.phys.builds.size === 1, 'the door does not hurry the room'); const j = k.phys.byNode.get(d).joint; j.target(0.4); for (let i = 0; i < 120; i++) { k.run(H); steps.next(); } finish(steps); k.run(1.5);
  const p = d.worldToLocal(spoon.getWorldPosition(at(0, 0, 0))); say(`drawer at ${fmt(j.value)}, spoon ${fmt(p.z)} behind its front, ${fmt(p.y * 1000, 0)} mm high; door at ${fmt(k.phys.byNode.get(leaf).joint.value, 0)} deg`); near(j.value, 0.4, 0.01, 'open'); ok(p.y > 0.01 && p.y < 0.03 && p.z < 0 && p.z > -0.5, 'the spoon stayed behind'); ok(!k.problems.length, k.problems[0]);
});

test('controls on the house can be touched as soon as they are there, a part on a moving door sits right', async () => {
  const k = await kit(), g = k.node('late', [2, 0, 1]), K = { ...k, scene: g }; k.phys.playing = true; floor(K, 'wood'); const sw = k.node('rocker', [0.5, 1.2, -1], g, { joint: 'toggle', axis: 'x', min: -8, max: 8, feel: 'switch' }); k.box('m', [0.03, 0.06, 0.01], [0, 0, 0], sw); const leaf = door(K, { feel: 'cabinet_soft' });
  const knob = k.node('dial', [0.6, 1, 0.03], leaf, { joint: 'rotary', axis: '-y', min: 0, max: 270, feel: 'knob' }); k.box('m', [0.05, 0.05, 0.05], [0, 0, 0], knob); dome('col_1', 0.02, [0, 0.03, 0.03], knob); dome('col_2', 0.02, [0, -0.03, 0.03], knob); k.scene.updateMatrixWorld(true);
  const steps = k.phys.roomLoaded({ id: 'late', group: g }), has = (n) => k.phys.byNode.has(n); while (!has(sw)) steps.next(); k.run(H); let h = k.phys.raycast(at(2.5, 1.2, 1), at(0, 0, -1), 2); ok(h?.node === sw, `ray finds ${h?.node?.name}`); near(h.distance, 0.995, 0.002, 'place');
  while (!has(leaf)) steps.next(); const j = k.phys.byNode.get(leaf).joint; j.target(70); for (let i = 0; i < 25; i++) { steps.next(); k.run(1 / 20); } finish(steps); k.run(1); const c = k.phys.byNode.get(knob).colliders; ok(c.length === 2, 'two hulls');
  for (const [i, y] of [[0, 0.03], [1, -0.03]]) { const v = c[i].shape.vertices; let x = 0; const t = c[i].translation(), r = c[i].rotation(), m = at(0, 0, 0), p = at(0, 0, 0); for (; x < v.length; x += 3) m.add(p.set(v[x], v[x + 1], v[x + 2]).applyQuaternion(r)); m.multiplyScalar(3 / v.length).add(t); const want = knob.localToWorld(at(0, y, 0.03)); ok(m.distanceTo(want) < 0.004, `hull ${i} is ${fmt(m.distanceTo(want) * 1000, 0)} mm off, door at ${fmt(j.value, 0)} deg`); }
});

test('what was carried to another room keeps its lid and its buttons', async () => {
  const k = await kit(); floor(k, 'wood'); k.phys.addTree(k.scene, 'house'); const g = k.node('kitchen', [0, 0, 0]), jars = ['stays', 'moved', 'held'].map((n, i) => { const jar = k.box(n, [0.1, 0.14, 0.1], [i * 0.5, 0.0705, 0], g, { prop: true, mass: 0.6, mat: 'wood', collider: 'box' }), lid = k.node('lid', [0, 0.07, 0], jar, { joint: 'rotary', axis: 'z', min: 0, max: 180, feel: 'knob' }); k.box('m', [0.09, 0.02, 0.09], [0, 0.01, 0], lid); return { jar, lid }; });
  k.phys.addTree(g, 'kitchen'); k.sys.world = { roomAt: (p) => (p.z > 2 ? 'hall' : 'kitchen') }; k.run(0.1); k.phys.place(jars[1].jar, at(0.5, 0.075, 3)); k.phys.byNode.get(jars[2].jar).held = true; k.run(0.5); k.phys.removeRoom('kitchen'); g.removeFromParent(); k.run(0.2);
  ok(!k.phys.byNode.has(jars[0].jar) && !k.phys.byNode.has(jars[0].lid), 'the first is gone'); for (const [i, room] of [[1, 'hall'], [2, null]]) { const { jar, lid } = jars[i], j = k.phys.byNode.get(lid)?.joint; ok(k.phys.byNode.get(jar)?.room === room, `${jar.name} belongs to ${k.phys.byNode.get(jar)?.room}`); ok(j && j.room === room, `the lid of what was ${jar.name} is dead`); j.target(90); k.run(1.3); near(j.value, 90, 1, 'lid turns'); }
  k.phys.removeRoom('hall'); ok(!k.phys.byNode.has(jars[1].lid) && k.phys.byNode.has(jars[2].lid), 'and goes with its new room'); ok(!k.problems.length, k.problems[0]);
});

test('a door that stopped against something closes when that is pushed away', async () => {
  const k = await kit(); floor(k); const d = door(k, { feel: 'cabinet_soft', max: 98 }), block = k.box('block', [0.2, 0.2, 0.2], [0.7, 0.1002, 0.03], k.scene, { prop: true, mass: 20, mat: 'wood', collider: 'box' }), j = (k.phys.addTree(k.scene, 'test'), k.phys.byNode.get(d).joint); j.set(11); k.phys.settle(); j.wake(); k.run(6); const was = j.value; ok(was > 2 && k.phys.awake === 0, `stands at ${fmt(was, 1)}`);
  k.phys.body(block).applyImpulse({ x: 0, y: 0, z: 60 }, true); k.run(6); say(`stood at ${fmt(was, 1)} deg, block pushed to z ${fmt(block.position.z, 2)}, door at ${fmt(j.value, 2)}`); near(j.value, 0, 0.05, 'closes'); ok(k.phys.awake === 0, 'asleep');
});

test('a jointed part that is taken away takes what hangs on it along', async () => {
  const k = await kit(), { g, leaf, l } = mixed(k, 'hall'); k.phys.addTree(g, 'hall'); k.phys.settle(); const j = k.phys.byNode.get(leaf).joint, lever = k.phys.byNode.get(l).joint; ok(j.lever === lever, 'the door knows its lever'); k.phys.remove(leaf); ok(!k.phys.byNode.has(l), 'the lever is left'); lever.target(30); j.target(50); j.wake(); lever.wake(); k.run(0.5); ok(!k.problems.length, k.problems[0]);
});

test('a door off its hinges and back on them, also while its room is still being built', async () => {
  // what damage_house.js does with a door that is kicked in: its joint goes, it becomes a loose thing with its lever on it, and later the joint comes back
  for (const early of [false, true]) {
    const k = await kit(); k.phys.playing = true; const { g, leaf, l } = mixed(k, 'hall'), phys = k.phys, steps = phys.roomLoaded({ id: 'hall', group: g }); if (early) while (!phys.byNode.has(leaf)) steps.next(); else finish(steps); k.run(0.1);
    const j = phys.byNode.get(leaf).joint; phys.dropJoint(j); k.scene.attach(leaf); leaf.updateWorldMatrix(true, true); const made = phys.addProp(leaf, { prop: true, collider: 'compound', mass: 14, mat: 'wood' }, 'hall'); made.prop.placed = true; phys.cacheParent(made.prop); for (const c of leaf.children) phys.addUnder(c, made); finish(steps); k.run(0.3);
    const own = phys.list.filter((x) => x.node === l); ok(own.length === 1 && own[0].owner.body === made.body, `${own.length} levers on the loose door`); phys.dropProp(made.prop); ok(!phys.byNode.has(l), 'the lever is left'); g.add(leaf); leaf.position.set(-3, 0, 0); leaf.quaternion.identity(); leaf.updateWorldMatrix(true, true);
    const back = phys.addJoint(leaf, JSON.parse(leaf.userData.hs), { kind: 'static', body: null, node: null }, 'hall'); for (const c of leaf.children) phys.addUnder(c, back); const n = back.joint; ok(n.lever?.node === l && n.latched, 'latched, with its lever'); const hand = n.grab(0.7); for (let i = 0; i < 90; i++) { n.handTo(Math.min(1, i / 60)); k.run(1 / 60); } n.letGo(); ok(n.value > 30 && hand, `opens to ${fmt(n.value, 0)}`);
    phys.roomUnloaded({ id: 'hall' }); ok(!phys.list.length && !phys.props.size, count(k)); ok(!k.problems.length, `${early}: ${k.problems[0]}`);
  }
});

await run();
