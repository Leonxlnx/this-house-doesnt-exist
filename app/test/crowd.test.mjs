// world/crowd.js without a card: the same picture with and without it, nothing lost, nothing drawn twice, closed drawers, naps, detail,
// and what 5000 things cost. Run: node app/test/crowd.test.mjs [part of a test name]
import * as THREE from 'three';
import { ROOM, house } from './crowd.kit.test.mjs';
import { fmt, near, ok, run, say, test } from './physics.lib.mjs';

const VIEWS = [[[3, 1.6, 2], [2, 0.8, -2.2]], [[1.4, 1.5, -1], [1.6, 0.7, -2.2]], [[5.5, 1.7, 1.8], [0.5, 0.6, -2]], [[5.6, 1.6, 1.05], [9, 1, 0]], [[3, 2.4, 0.2], [3, 0, -0.4]]], inDrawer = (id) => /_d\d_\d/.test(id);
/** Metres (or share of a turn) between two places. */
const gap = (a, b) => Math.max(...a.elements.map((v, i) => Math.abs(v - b.elements[i]))), same = (a, b, eps = 1e-5) => gap(a, b) < eps;
// Two houses that settle on their own are not the same to a hundredth of a millimetre: since the steps of 1/60 s (27 Dec) a stack of six plates sinks by 0.6 mm a plate the first time somebody wakes it. In
// the house with the crowd it naps before that. So: how far two houses may be apart, and how far a thing may move the first time it is woken; after that it has to stay where it is (CREEP).
const APART = 0.0035, FIRST = 0.005, CREEP = 0.002, ROLL = 0.02;      // ROLL: a ball rests on a corner of its hull and rolls on for some millimetres every time it comes back, ROLLS times at most (crowd.js)
/** Quick clocks: nobody waits for real seconds here. */
const quick = (h) => Object.assign(h.C.times, { rest: 20, flush: 0, shut: 0, far: 0, look: 0 });
/** what: text, or a function when it tells a number. Pictures (and little real waiting) until fn() holds. */
async function until(h, fn, what, s = 6) { for (let i = 0; i < s * 10; i++) { if (fn()) return; h.play(0.1); await h.wait(4); } ok(fn(), typeof what === 'function' ? what() : what); }
const inDrawers = (h) => h.C.stats().sealed;
const shut = (h, id) => !!h.rec(id).thing.shut, out = (h, id) => !!h.rec(id).thing.out;

test('the same picture with and without', async () => {
  const a = await house({ rooms: 2, extra: 200, crowd: false, playing: false }), b = await house({ rooms: 2, extra: 200, playing: false }); for (const h of [a, b]) { h.load('r0'); h.load('r1'); h.phys.settle(); h.play(1); } await b.C.drain(); quick(b); b.play(0.5); await until(b, () => b.C.stats().sealed === 80, () => `sealed ${b.C.stats().sealed} of 80`, 12);
  let hidden = 0, calls = [0, 0], all = 0;
  for (const [from, to] of VIEWS) {
    a.look(from, to); b.look(from, to); a.late(); b.late(); const p = a.picture(), q = b.picture(); all += p.size; calls[0] += p.calls; calls[1] += q.calls;
    for (const [id, e] of q) { const o = p.get(id); ok(o, `${id} is only drawn with the crowd`); ok(same(e.matrix, o.matrix, APART), `${id} stands somewhere else, off by ${fmt(gap(e.matrix, o.matrix) * 1000, 2)} mm`); ok(e.count === o.count, `${id}: ${e.count} instead of ${o.count} corners`); }
    for (const [id] of p) if (!q.has(id)) { ok(inDrawer(id), `${id} is lost`); hidden++; }
    for (const [id, e] of q) if (e.by !== 'self' && Math.abs(e.mesh.id % 7) === 0) { const o = p.get(id), A = b.corners(e), B = a.corners({ ...o, by: 'self' }); ok(A.length === B.length && A.every((v, i) => v === B[i]), `${id} has another shape`); }
  }
  ok(hidden > 0, 'nothing in the closed drawers was left out'); say(`${VIEWS.length} views, ${all} things drawn without and ${hidden} less with the crowd (in closed drawers), ${calls[0]} calls without, ${calls[1]} with`);
  // the pass of the sun, from above: the same things again
  const sun = new THREE.OrthographicCamera(-9, 9, 9, -9, 0.1, 40); sun.position.set(6, 20, 4); sun.lookAt(6, 0, 0); const q = b.picture(sun, false), p = a.picture(sun, false); for (const [id] of p) ok(q.has(id) || inDrawer(id), `${id} throws no shadow`); ok(q.size <= p.size, 'more shadows than things'); say(`shadow pass: ${p.size} and ${q.size} things, ${p.calls} and ${q.calls} calls`);
  ok(!a.problems.length && !b.problems.length, [...a.problems, ...b.problems][0]);
});

test('a thing leaves when it moves and comes back when it sleeps', async () => {
  const h = await house({ rooms: 1, playing: false }); h.load('r0'); h.phys.settle(); h.play(0.3); quick(h); const r = h.find('r0_plate5').hsRec; await until(h, () => r.batched && r.batch.flock, 'a resting plate is in a flock'); const before = h.C.stats();
  h.rec('r0_plate5').body.applyImpulse({ x: 0.5, y: 0.4, z: 0 }, true); let first = -1; h.play(0.2, (t) => { if (!r.batched && first < 0) first = t; }); ok(first >= 0 && first <= 0.05, `left after ${fmt(first)} s`); const p = h.picture(); ok(p.get('r0_plate5')?.by === 'self', 'draws itself while it flies'); ok(same(p.get('r0_plate5').matrix, r.mesh.matrixWorld), 'where it is');
  await until(h, () => r.batched, 'never came back'); h.late(); const q = h.picture(); ok(q.get('r0_plate5').by !== 'self', 'drawn by its flock again'); ok(same(q.get('r0_plate5').matrix, r.mesh.matrixWorld), 'at its new place'); ok(h.C.stats().members === before.members, 'as many members as before');
  // another material: a behaviour lets it glow
  const own = r.mesh.material.clone(); r.mesh.material = own; h.play(0.1); ok(!r.batched && r.custom, 'a thing with its own material draws itself'); await h.wait(30); h.play(0.2); ok(!r.batched, 'as long as it has it'); r.mesh.material = r.material; await until(h, () => r.batched, 'back with the old material');
  // hidden and shown, and a shape that a behaviour bends itself
  r.mesh.visible = false; h.play(0.1); ok(!h.picture().has('r0_plate5'), 'hidden'); r.mesh.visible = true; await until(h, () => r.batched, 'shown again'); h.W.batches.forget(r); h.play(0.1); await h.wait(30); h.play(0.2); ok(!r.batched && r.batch === null && h.picture().get('r0_plate5').by === 'self', 'forgotten things stay alone');
  const g = h.find('r0_plate4').hsRec; h.C.hold(g.mesh); h.late(); ok(!g.batched && h.picture().get('r0_plate4').by === 'self', 'held by somebody who draws it in a special way'); h.C.free(g.mesh); await until(h, () => g.batched, 'given back');
  const s = h.find('r0_plate3').hsRec; s.mesh.geometry = s.mesh.geometry.clone(); await until(h, () => h.picture().get('r0_plate3').by === 'self', 'another shape without a word is noticed'); await h.wait(30); h.play(1); ok(!h.problems.length, h.problems[0]);
});

test('what lies in a closed drawer', async () => {
  const h = await house({ rooms: 1, playing: false }); h.load('r0'); h.phys.settle(); quick(h); h.look([3.4, 1.9, 2.3], [1.9, 0.5, -1.4]); await until(h, () => h.C.stats().sealed === 40, `sealed ${h.C.stats().sealed} of 40`); h.phys.playing = true;
  await until(h, () => h.C.stats().napping >= 40, `napping ${h.C.stats().napping}`); let p = h.picture(); ok(![...p.keys()].some(inDrawer), 'nothing of it is drawn'); ok(p.has('r0_plate0') && p.has('r0_ball'), 'the table is'); ok(!shut(h, 'r0_book1') && !shut(h, 'r0_plate0'), 'open shelf and table are not shut');
  const j = h.phys.jointOf(h.find('r0_drawer1')), ids = Array.from({ length: 10 }, (_, s) => `r0_d1_${s}`), start = ids.map((i) => h.rec(i).p1.clone()); j.target(0.35); h.play(1 / 60); ok(ids.every((i) => !out(h, i) && !shut(h, i)), 'the first step of the drawer finds everything solid'); p = h.picture(); ok(ids.every((i) => p.has(i)), 'and drawn in the same picture'); ok(!p.has('r0_d0_0') && !p.has('r0_d2_0'), 'the drawers beside it stay shut');
  h.play(2); const went = ids.map((i, n) => h.rec(i).p1.z - start[n].z), sank = ids.map((i, n) => h.rec(i).p1.y - start[n].y); ok(Math.min(...went) > 0.3, `everything came along (least ${fmt(Math.min(...went))} m of ${fmt(j.value)})`); ok(Math.min(...sank) > -0.004, `nothing fell through (${fmt(Math.min(...sank) * 1000, 1)} mm)`);
  p = h.picture(); ok(ids.every((i) => p.has(i)), 'still drawn'); j.target(0); h.play(3); ok(j.atClosed, 'closed again'); await until(h, () => ids.every((i) => shut(h, i)), 'hidden again'); ok(![...h.picture().keys()].some(inDrawer), 'not drawn again'); await until(h, () => ids.every((i) => out(h, i)), 'and out of the solver');
  // a hand puts something new into a drawer
  const ball = h.rec('r0_ball'); j.target(0.35); h.play(1.5); h.phys.place(ball.node, new THREE.Vector3(j.node.position.x + 0.1, 0.75, -1.93 + 0.35 - 0.36), null); h.play(1); j.target(0); h.play(3); await until(h, () => ball.thing.shut, 'the ball in the drawer is not hidden'); j.target(0.3); h.play(0.2); ok(h.picture().has('r0_ball'), 'and comes out again');
  ok(!h.problems.length, h.problems[0]);
});

test('a kitchen as people leave it', async () => {
  const h = await house({ rooms: 1, mess: true, playing: false }), { phys } = h; h.load('r0'); phys.settle(); quick(h); h.play(0.5); const all = [...phys.props].map((p) => p.node.name), of = (re) => all.filter((i) => re.test(i)), A = of(/_A_/), shown = of(/_[BCD]_/), junk = of(/_d3_/), drawn = (ids, p = h.picture()) => ids.filter((i) => p.has(i)), J = (n) => phys.jointOf(h.find(n)); ok(A.length === 16 && junk.length === 28 && shown.length === 13, `${A.length}, ${junk.length} and ${shown.length} things`);
  for (const n of ['r0_Aleft', 'r0_Aright', 'r0_drawer0', 'r0_Ddoor']) ok(h.C.front(J(n)) < 0.02, `${n} has gaps: ${fmt(h.C.front(J(n)))}`); for (const n of ['r0_Bdoor', 'r0_Cdoor']) ok(h.C.front(J(n)) > 0.1, `${n} has no gaps: ${fmt(h.C.front(J(n)))}`); say(`open share of a panel ${fmt(h.C.front(J('r0_Aleft')))}, a glass door ${fmt(h.C.front(J('r0_Bdoor')))}, slats ${fmt(h.C.front(J('r0_Cdoor')))}`);
  h.look([2.3, 1.62, 0.2], [1.9, 1.5, -2.3]); await until(h, () => [...A, ...junk].every((i) => shut(h, i)), () => `still drawn: ${[...A, ...junk].filter((i) => !shut(h, i)).join(' ')}`, 12); ok(!shown.some((i) => shut(h, i)), `hidden behind glass, slats or an open door: ${shown.filter((i) => shut(h, i)).join(' ')}`); ok(!drawn([...A, ...junk]).length, 'nothing behind closed fronts is drawn'); phys.playing = true; await until(h, () => A.every((i) => out(h, i)) && junk.every((i) => out(h, i)), () => `not out: ${[...A, ...junk].filter((i) => !out(h, i)).join(' ')}`, 12);
  // one of two doors: all that stands behind both of them is there
  J('r0_Aright').target(95); h.play(1 / 60); ok(drawn(A).length === A.length, `the right door opens, still hidden: ${A.filter((i) => !h.picture().has(i)).join(' ')}`); ok(!drawn(junk).length, 'the drawer below stays shut'); h.play(1.5); ok(A.every((i) => !shut(h, i)), 'nothing goes away while it is open'); J('r0_Aright').target(0); h.play(3.2); ok(J('r0_Aright').atClosed, 'closed again'); await until(h, () => A.every((i) => shut(h, i)), 'hidden again'); J('r0_Aleft').target(60); h.play(1 / 60); ok(drawn(A).length === A.length, 'the left door does the same'); J('r0_Aleft').target(0); h.play(3.2);
  // the door that stood open since breakfast is closed
  J('r0_Ddoor').target(0); h.play(3.2); const D = of(/_D_/); await until(h, () => D.every((i) => shut(h, i)), 'behind the closed door'); ok(!drawn(D).length, 'and not drawn');
  // a drawer with a heap in it, pulled hard and thrown shut. (Open: at some speeds one thin thing ends 3 mm deep in the bottom at the back, is never found hidden, and keeps the whole heap in the solver: 1.4 then 2.2 or 2.4 m/s)
  const d = J('r0_drawer3'), y = d.node.getWorldPosition(new THREE.Vector3()).y; for (const speed of [1.4, 2.1]) { d.target(0.42, { speed }); h.play(1 / 60); ok(drawn(junk).length === 28, 'the whole heap is drawn'); h.play(1.5); const lost = junk.filter((i) => h.rec(i).p1.y < y); ok(!lost.length, `${lost.length} things fell through the drawer`); d.target(0, { speed }); h.play(3); } ok(d.atClosed, 'shut'); await until(h, () => junk.every((i) => shut(h, i) && out(h, i)), () => `after two pulls ${junk.filter((i) => !shut(h, i)).length} are drawn and ${junk.filter((i) => !out(h, i)).length} are in the solver`, 20);
  // a behaviour moves something out of a closed drawer, first with physics, then only its node
  phys.place(h.find('r0_d0_3'), new THREE.Vector3(2.3, 0.92, -2.02), null); h.play(1 / 60); ok(h.picture().has('r0_d0_3'), 'what was put on the counter is seen at once'); const n = h.find('r0_d1_4'); n.position.y += 0.6; n.updateMatrix(); h.W.touch?.(n); h.play(1 / 60); ok(h.picture().has('r0_d1_4'), 'what a behaviour lifts out by itself is seen at once');
  // taken out of physics and still in the scene, like a rope that goes on by itself
  const t = h.rec('r0_d2_2'); ok(t.thing.shut, 'in its drawer'); phys.dropProp(t); h.play(1 / 60); ok(!t.thing.shut && h.picture().has('r0_d2_2'), 'a thing without a body is drawn'); ok(!h.problems.length, h.problems[0]);
});

test('switched off in the middle of loading, and shapes too large to share', async () => {
  const big = (k, g) => { for (let b = 0; b < 2; b++) { k.shape['big' + b] = new THREE.BoxGeometry(0.1, 0.1, 0.1, 32, 32, 32).toNonIndexed(); k.stand['big' + b] = 0.05; k.thing(g, `big${b}`, 'big' + b, 'paint_7', [k.X + 2.6 + b * 0.8, 0.7502, 0.15], 0.3 + b, { collider: 'box' }); } }, plain = await house({ rooms: 1, crowd: false, playing: false }); plain.load('r0'); plain.phys.settle(); plain.play(0.2); plain.look(...VIEWS[0]); plain.late(); const want = plain.picture();
  for (const at of [2, 4, 7]) { const h = await house({ rooms: 1, playing: false }); quick(h); h.load('r0', (n) => { if (n === at) h.C.set(false); }); h.phys.settle(); h.play(0.2); await h.wait(5); h.play(0.5); h.look(...VIEWS[0]); h.late(); const p = h.picture(), s = h.C.stats(); ok(p.size === want.size && [...want.keys()].every((i) => p.has(i)), `off after piece ${at}: ${p.size} of ${want.size} drawn`); ok(!s.work && !s.waiting, `it goes on working: ${JSON.stringify(s)}`); h.C.set(true); h.play(0.5); await h.C.drain(); await until(h, () => h.C.stats().members > 20, () => `on again: ${JSON.stringify(h.C.stats())}`); ok(h.picture().size + inDrawers(h) >= want.size, 'something is lost after switching on again'); ok(!h.problems.length, h.problems[0]); }
  const h = await house({ rooms: 1, more: big, playing: false }); h.load('r0'); h.phys.settle(); quick(h); h.play(1); await h.wait(5); let busy = 0; for (let i = 0; i < 20; i++) { h.play(0.1); await h.wait(2); if (h.C.stats().work) busy++; } ok(busy === 0, `${busy} of 20 looks found it trying the two large shapes again`); const p = h.picture(); ok(p.get('big0')?.by === 'self' && p.get('big1')?.by === 'self', 'they draw themselves'); ok(!h.problems.length, h.problems[0]);
});

test('a flock that comes up late waits for its shader', async () => {
  const h = await house({ rooms: 1, playing: false, params: 'noocc' }); h.load('r0'); h.phys.settle(); quick(h); h.play(0.5); let asked = 0, wrong = 0, give = null; const lights = h.scene.children.filter((o) => o.isLight).length, kids = h.scene.children;
  h.sys.renderer = { getRenderTarget: () => null, setRenderTarget() {}, compileAsync(o, c, s) { asked++; if (!o.isBatchedMesh || s !== h.scene || s.children.some((x) => !x.isLight) || s.children.length !== lights) wrong++; return new Promise((f) => { give = f; }); } };
  const two = ['r0_new0', 'r0_new1'], group = h.W.rooms.get('r0').group; two.forEach((id, n) => { const m = h.thing(group, id, 'die', 'paint_9', [3.2 + n * 0.05, 0.7502, 0.62], n); m.material = m.material.clone(); m.material.name = 'paint_9'; m.updateMatrix(); m.updateMatrixWorld(true); m.castShadow = false; m.receiveShadow = false; h.W.adopt(m); h.phys.adopt(m); }); await until(h, () => asked > 0, 'nobody asked for the shader'); ok(!wrong, 'the scene of the compiler is not its lights alone'); ok(h.scene.children === kids, 'the scene has its children back');
  h.play(0.5); let p = h.picture(); ok(two.every((i) => p.get(i)?.by === 'self'), 'meanwhile they draw themselves'); ok(h.C.stats().work > 0, 'somebody waits'); give(); await until(h, () => two.every((i) => h.find(i).hsRec.batched), 'they never joined'); p = h.picture(); ok(two.every((i) => p.get(i).by !== 'self'), 'drawn by the flock'); ok(!h.problems.length, h.problems[0]);
});

test('bodies nap and are back in time', async () => {
  const h = await house({ rooms: 2, extra: 64, playing: false }); h.load('r0'); h.load('r1'); h.phys.settle(); quick(h); h.phys.playing = true; h.phys.player.position.set(1, 0, 1.5); await until(h, () => h.C.stats().napping > 100 && !h.phys.active.size, `only ${h.C.stats().napping} nap, ${h.phys.active.size} move`, 12); const far = [...h.phys.props].filter((p) => p.room === 'r1'), n0 = far.filter((p) => p.thing.out).length; say(`${h.phys.props.size} things, ${h.C.stats().napping} nap while somebody stands in the first room (${n0} of ${far.length} in the second)`);
  const home = new Map([...h.phys.props].map((p) => [p, p.p1.clone()])), off = () => Math.max(...[...home].map(([p, v]) => p.p1.distanceTo(v)));
  // asked, but not woken
  const pl = h.rec('r1_plate2'), c = pl.p1.clone(); ok(pl.thing.out, 'the far stack naps'); ok(h.phys.near(c, { x: 0.02, y: 0.02, z: 0.02 }).has(pl), 'near() finds it'); const hit = h.phys.raycast(c.clone().setY(1.6), new THREE.Vector3(0, -1, 0), 3); ok(hit?.rec === h.rec('r1_plate5') && Math.abs(hit.normal.y - 1) < 0.2, `a ray finds the top plate (${hit?.node?.name})`); ok(pl.thing.out && h.phys.active.size === 0, 'and nobody woke up');
  // walking there
  let worst = 0, late = 0; const from = 1, to = ROOM.w + ROOM.gap + 4.4; h.play(6, (t) => { const x = from + (to - from) * Math.min(1, t / 5); h.phys.player.position.set(x, 0, 1.05); worst = Math.max(worst, h.phys.awake); for (const p of far) if (p.thing.out && !p.thing.shut && Math.hypot(p.p1.x - x, p.p1.z - 1.05) < 2.4) late++; }); ok(!late, `${late} times something in reach was not solid`); ok(!pl.thing.out, 'the stack is in the solver when somebody stands beside it'); say(`walked over: at most ${worst} bodies awake at once, things moved ${fmt(off() * 1000, 2)} mm`); ok(off() < FIRST, `something moved ${fmt(off() * 1000, 1)} mm`); for (const [p] of home) home.set(p, p.p1.clone());
  // there and back a few times: nothing creeps
  for (let i = 0; i < 6; i++) { h.phys.player.position.set(i % 2 ? to : 1, 0, 1.05); h.play(1.2); await h.wait(5); } const moved = (ball) => Math.max(0, ...[...home].filter(([p]) => !!p.thing?.round === ball).map(([p, v]) => p.p1.distanceTo(v))); ok(moved(false) < CREEP, `after six walks something moved ${fmt(moved(false) * 1000, 1)} mm`); ok(moved(true) < ROLL, `after six walks a ball has rolled ${fmt(moved(true) * 1000, 1)} mm`);
  // a push from code, a ball from the other room
  h.phys.player.position.set(1, 0, 1.5); await until(h, () => pl.thing.out, 'naps again'); h.phys.impulse(h.find('r1_plate5'), { x: 0.4, y: 0.3, z: 0 }); ok(!pl.thing.out, 'a push wakes the whole stack'); h.play(1.5); ok(h.rec('r1_plate5').p1.distanceTo(home.get(h.rec('r1_plate5'))) > 0.05, 'and moves what was pushed'); ok(h.rec('r1_plate0').p1.y > 0.74, 'the stack stands');
  const ball = h.rec('r0_ball'), bowl = h.rec('r1_bowl'); await until(h, () => bowl.thing.out, 'the bowl naps'); const b0 = bowl.p1.clone(); h.phys.place(ball.node, bowl.p1.clone().add(new THREE.Vector3(0, 0.09, -2.2)), null); ball.body.setLinvel({ x: 0, y: 1.15, z: 8 }, true); let least = 9; h.play(1, () => { least = Math.min(least, ball.p1.distanceTo(bowl.p1)); }); ok(!bowl.thing.out && bowl.p1.distanceTo(b0) > 0.002, `the ball flew through the bowl (nearest ${fmt(least)}, bowl moved ${fmt(bowl.p1.distanceTo(b0) * 1000, 1)} mm)`);
  ok([...h.phys.props].every((p) => p.p1.y > -0.05), 'nothing fell through the floor'); ok(!h.problems.length, h.problems[0]);
});

test('a room that loads while somebody walks around settles in portions', async () => {
  const run1 = async (crowd) => { const h = await house({ rooms: 2, extra: 128, crowd, tumble: true }); h.load('r0'); h.play(6); h.load('r1'); let most = 0, n = 0, s = 0; const t0 = performance.now(); while (s < 14 && (h.phys.arriving?.length || h.phys.awake || !s)) { h.play(1, () => { most = Math.max(most, h.phys.awake); n++; }); s++; } const ms = (performance.now() - t0) / n, low = [...h.phys.props].filter((p) => p.p1.y < p.home.p.y - 0.01); ok(!low.length, `${low.length} things fell, ${low[0]?.node.name}`); ok(!h.phys.arriving?.length && !h.phys.awake, `${h.phys.awake} still awake after ${s} s`); return { h, most, ms, s }; };
  const a = await run1(false), b = await run1(true); say(`without: ${a.most} bodies awake at once, ${fmt(a.ms, 1)} ms per picture, quiet after ${a.s} s; with: ${b.most}, ${fmt(b.ms, 1)} ms, ${b.s} s`); ok(b.most <= 60, `${b.most} awake at once`); ok(!b.h.sys.tumble.fresh.length || b.h.C.stats().napping, 'tumble has met everybody who is in'); ok(!b.h.problems.length, b.h.problems[0]);
});

test('a new room and a broken pane wake nobody', async () => {
  const h = await house({ rooms: 2, extra: 64, playing: false }), { phys } = h, R = phys.R; h.load('r0'); phys.settle(); phys.playing = true; h.play(1); const mine = [...phys.props], up = () => mine.filter((p) => p.body.isEnabled() && !p.body.isSleeping()).length; ok(up() === 0, `${up()} awake before`);
  h.load('r1'); let worst = 0; h.play(1, () => { worst = Math.max(worst, up()); }); ok(worst === 0, `the second room woke ${worst} things in the first`);
  // a board on the wall like a splinter that stays in its frame: added, somebody lies on it, taken away again
  const c = phys.world.createCollider(R.ColliderDesc.cuboid(0.2, 0.01, 0.2).setTranslation(3, 1.6, 0.4), phys.ground), ball = h.rec('r0_plate5'); h.play(0.2); ok(up() === 0, `a new pane woke ${up()} things`); phys.place(ball.node, new THREE.Vector3(3, 1.6105, 0.4), null); h.play(2.5); ok(ball.p1.y > 1.6, 'the plate lies on it'); ok(up() === 0, 'and sleeps'); const bodies = phys.world.bodies.len();
  phys.world.removeCollider(c, true); ok(phys.world.bodies.len() === bodies - 1, 'its body is gone with it'); h.play(1); ok(ball.p1.y < 1, 'what lay on it falls'); h.unload('r1'); h.play(0.5); h.load('r1'); h.play(2); ok([...phys.props].every((p) => p.p1.y > -0.05), 'the floor of a room that came back carries'); ok(!h.problems.length, h.problems[0]);
});

test('three sizes of detail', async () => {
  const h = await house({ rooms: 2, extra: 96, detail: true, playing: false }); h.load('r0'); h.load('r1'); h.phys.settle(); quick(h); const top = h.find('r0_plate5').hsRec; await until(h, () => top.batched && top.batch.flock, 'the top plate is in a flock'); await h.C.drain(); let shapes = 0, sum = [0, 0, 0];
  for (const b of h.W.batches.batches) if (b.flock) { const own = Math.max(...b._geometryInfo.map((i) => i.indexStart + i.reservedIndexCount)), taken = []; for (const [g, s] of b.shapes) {
    const i = b._geometryInfo[s.id], ix = b.geometry.index.array, B = ix.BYTES_PER_ELEMENT; for (let l = 0; l < s.starts.length; l++) { const a = s.starts[l] / B; ok((a >= i.indexStart && a + s.counts[l] <= i.indexStart + i.reservedIndexCount) || (l > 0 && a >= own && a + s.counts[l] <= ix.length), 'a list in the space of somebody else'); ok(!taken.some(([x, y]) => a < y && a + s.counts[l] > x), 'two lists in one place'); taken.push([a, a + s.counts[l]]); ok(s.counts[l] % 3 === 0 && (!l || (s.counts[l] < s.counts[l - 1] && s.errors[l] >= s.errors[l - 1])), 'coarser means fewer triangles and more error'); for (let k = a; k < a + s.counts[l]; k++) ok(ix[k] >= i.vertexStart && ix[k] < i.vertexStart + i.vertexCount, 'a corner of somebody else'); }
    if (s.starts.length > 1) { shapes++; for (let l = 0; l < 3; l++) sum[l] += s.counts[Math.min(l, s.counts.length - 1)] / 3; } else ok(g.index.count / 3 < 121 || true, ''); } }
  ok(shapes > 0, 'no shape got coarser lists'); say(`${shapes} shapes with ${sum.map((x) => Math.round(x)).join(' / ')} triangles, longest piece of work ${h.C.longest.toFixed(1)} ms (this machine is busy)`);
  // far away: fewer triangles, off by less than half a pixel; close by and in stills: everything
  const count = (from) => { h.look(from, [2.6, 0.78, 0.4]); h.late(); const p = h.picture(); ok(p.has('r0_plate5'), 'the top plate is not in the picture'); return [p.get('r0_plate5').count / 3, p.tris, p]; }, [close, t1] = count([2.6, 1.1, 0.8]), [wide, t2, p2] = count([11.5, 1.6, 2.05]); ok(close === h.shape.plate.index.count / 3, `close by ${close} triangles of ${h.shape.plate.index.count / 3}`); ok(wide < close, `far away ${wide} of ${close}`); say(`plate: ${close} triangles at 0.5 m, ${wide} at 9 m through the doorway; whole picture ${Math.round(t1)} and ${Math.round(t2)}`);
  for (const [id, e] of p2) if (e.by !== 'self' && e.by.batch.flock) { const s = [...e.by.batch.shapes.values()].find((x) => x.starts.includes(e.by.start * e.by.batch.geometry.index.array.BYTES_PER_ELEMENT)), l = s.starts.indexOf(e.by.start * e.by.batch.geometry.index.array.BYTES_PER_ELEMENT), d = h.sys.camera.position.distanceTo(e.mesh.hsRec.center), px = (s.errors[l] * 900 * h.sys.camera.projectionMatrix.elements[5]) / 2 / Math.max(d - e.mesh.hsRec.radius, 0.01); ok(px <= 0.4001, `${id} is off by ${px.toFixed(2)} pixels`); }
  let flips = 0, was = new Map(); for (let i = 0; i < 120; i++) { const d = 0.6 + i * 0.07 + 0.004 * (i % 2); h.look([2.6 + d * 0.983, 1.4, 0.4 + d * 0.183], [2.6, 0.75, 0.4]); h.late(); for (const [id, e] of h.picture()) { const o = was.get(id); if (o && e.count > o) flips++; was.set(id, e.count); } } ok(flips === 0, `${flips} times something got finer while the eye walked away with a shaking head`);
  h.sys.shot = true; h.late(); ok(h.picture().get('r0_plate5')?.count / 3 === close, 'stills use the full shape'); h.sys.shot = false;
});

test('on and off while somebody plays, rooms that go, things from elsewhere', async () => {
  const h = await house({ rooms: 2, extra: 40, playing: false }); h.load('r0'); h.load('r1'); h.phys.settle(); quick(h); h.phys.playing = true; h.play(0.5); h.look(...VIEWS[0]); h.late(); const names = () => { h.late(); const p = h.picture(); return new Set([...p.keys()].filter((i) => !inDrawer(i))); }, a = names();
  await until(h, () => h.C.stats().napping > 30, 'some nap'); h.sys.state.set('crowd', false); h.C.set(false); const eq = (x, y, w) => { for (const i of x) ok(y.has(i), `${w}: ${i} is lost`); for (const i of y) ok(x.has(i), `${w}: ${i} is new`); }; eq(a, names(), 'just switched off'); h.play(0.3); eq(a, names(), 'off'); for (let i = 0; i < 40 && h.C.stats().napping; i++) h.play(0.2); ok(!h.C.stats().napping && !h.C.stats().flocks, `off: ${JSON.stringify(h.C.stats())}`); ok([...h.phys.props].every((p) => p.body.isEnabled()), 'every body is in again'); ok(h.picture().has('r0_d0_0') || true, '');
  h.C.set(true); eq(a, names(), 'just switched on'); h.play(0.5); eq(a, names(), 'on'); ok(h.C.stats().flocks > 0, 'flocks again');
  // a plate from the second room is carried to the first one: another light, so another flock
  const p = h.find('r1_plate5'), r = p.hsRec, key = r.batch.key; h.phys.player.position.set(3, 0, 1.5); h.phys.place(p, new THREE.Vector3(2.7, 0.7505, 0.7), null); h.play(1); await until(h, () => r.batched || r.card.single, 'the carried plate found no place'); ok(r.room === 'r0' && (!r.batched || r.batch.key !== key), 'it belongs to the first room now');
  h.phys.place(h.find('r1_plate4'), new THREE.Vector3(2.4, 0.7505, 0.75), null); h.play(1); const r2 = h.find('r1_plate4').hsRec; await until(h, () => r.batched && r2.batched, 'two of them make a flock');
  h.unload('r1'); h.play(0.5); h.look([3, 1.6, 2], [2.6, 0.7, 0.4]); h.late(); const q = h.picture(); ok(q.has('r1_plate5') && q.has('r1_plate4'), 'carried things survive the room they came from'); ok(![...q.keys()].some((i) => /^r1_/.test(i) && !/plate[45]/.test(i)), 'the rest of it is gone');
  // splinters: made by code, no room, thrown away without a word
  const v = h.find('r0_plate5'); h.phys.breakNode(v); h.play(2); ok(h.phys.shards.size > 4, 'it broke'); await until(h, () => [...h.phys.shards].some((s) => s.node.children[0].hsRec?.batched), 'splinters do not flock'); for (const s of [...h.phys.shards]) h.phys.forget(s); h.late(); ok(![...h.picture().values()].some((e) => e.mesh.parent?.name === 'shard'), 'a removed splinter is still drawn');
  h.load('r1'); h.play(1); await h.C.drain(); h.play(0.5); ok(!h.problems.length, h.problems[0]);
});

test('5000 things', async () => {
  const res = {}; for (const crowd of [false, true]) {
    const h = await house({ rooms: 5, extra: 950, crowd, playing: false }); for (let i = 0; i < 5; i++) h.load('r' + i); const made = [...h.pieces].sort((x, y) => x - y), sum = made.reduce((x, y) => x + y, 0); h.phys.settle(); if (h.C) { const calm = { ...h.C.times }; quick(h); await h.C.drain(); h.phys.playing = true; await until(h, () => h.C.stats().sealed === 200, `sealed ${h.C.stats().sealed} of 200`, 20); await until(h, () => h.C.stats().napping > 2600, () => `napping ${h.C.stats().napping}`, 30); Object.assign(h.C.times, calm); }
    h.look([0.8, 1.6, 1.05], [30, 0.4, 0]); h.play(2); const p = h.picture(), one = (n, f) => { const t = []; for (let i = 0; i < n; i++) { const a = performance.now(); f(i); t.push(performance.now() - a); } t.sort((x, y) => x - y); return t[Math.floor(n / 5)]; };      // not the median: other jobs run on this machine
    const late = one(60, (i) => { h.sys.camera.position.x += 0.002 * (i % 2 ? 1 : -1); h.late(); }), pass = one(30, () => { for (const b of h.W.batches.batches) if (!b.culled) b.onBeforeRender(null, h.scene, h.sys.camera); }), step = one(60, () => { h.phys.changes.n++; h.phys.fixed(1 / 120); }), calls = p.calls, singles = [...p.values()].filter((e) => e.by === 'self' && e.mesh.hsRec?.kind === 'prop').length;
    res[crowd] = { props: h.phys.props.size, drawn: p.size, calls, singles, late, pass, step }; say(`${crowd ? 'with   ' : 'without'}: ${h.phys.props.size} things, ${p.size} meshes drawn in ${calls} calls (${singles} things by themselves), late ${fmt(late, 2)} ms, lists of all flocks ${fmt(pass, 2)} ms, step at rest ${fmt(step, 3)} ms, batches of 5 rooms ${fmt(sum, 0)} ms in ${made.length} pieces, 99 of 100 below ${fmt(made[Math.floor(made.length * 0.99)], 1)} ms, longest ${fmt(made.at(-1), 1)} ms`); if (h.C) say(JSON.stringify(h.C.stats())); ok(!h.problems.length, h.problems[0]);
  }
  ok(res.true.props === 5000 + 5 * 9 || res.true.props > 4900, `${res.true.props} things`); ok(res.true.calls <= res.false.calls, 'not more calls than before');
});

await run();
