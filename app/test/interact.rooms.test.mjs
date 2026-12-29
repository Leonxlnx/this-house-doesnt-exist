// Hands and behaviours in rooms that come in pieces, go again, or are used too early. Run: node app/test/interact.rooms.test.mjs [part of a name]
import { house, suite } from './interact.kit.mjs';

const { test, ok, near, say, run } = suite(), f = (x, n = 3) => (+x).toFixed(n), J = (k, n) => k.sys.joints.of(n);
/** The same order as in world/index.js: physics gets to know the room, then the hands. */
function* load(k, room) { k.scene.updateMatrixWorld(true); yield* k.phys.roomLoaded(room); yield 'hands'; yield* k.hands.roomLoaded(room); }
const unload = (k, room) => { k.phys.roomUnloaded(room); k.hands.roomUnloaded(room); room.group.removeFromParent(); };
const finish = (g) => { let n = 0; while (!g.next().done) n++; return n; }, prop = (more = {}) => ({ prop: true, mass: 0.2, mat: 'wood', collider: 'box', ...more });
function chest(k, g) {
  const d = k.node('drawer', [0, 0.6, -1], g, { joint: 'slide', axis: '-y', min: 0, max: 0.45, name: 'Top drawer', feel: 'drawer_soft' }), part = (i, s, p) => { k.box('m' + i, s, p, d); k.box('col_' + i, s, p, d); };
  part(1, [0.6, 0.18, 0.02], [0, 0.08, 0.01]); part(2, [0.54, 0.01, 0.5], [0, 0.005, -0.25]); part(3, [0.012, 0.11, 0.5], [-0.27, 0.06, -0.25]); part(4, [0.012, 0.11, 0.5], [0.27, 0.06, -0.25]); part(5, [0.54, 0.11, 0.012], [0, 0.06, -0.494]); return d;
}
async function start(defs) { const k = await house(defs); k.solid('floor', [8, 0.4, 8], [0, -0.2, 0]); k.build(); k.phys.settle(); k.phys.playing = true; return k; }
const watcher = (log) => ({ name: 'watcher', setup(node) { this.id = node.name; this.runs = 0; log.push('+' + this.id); }, update() { if (this.gone) log.push('late ' + this.id); this.runs++; }, fixed() { if (this.gone) log.push('late step ' + this.id); }, dispose() { this.gone = true; log.push('-' + this.id); } });

test('what the person carries keeps its behaviours and its lid when its room goes, also when it was put down in another room', async () => {
  const log = [], k = await start({ watcher: watcher(log) }), room = { id: 'kitchen', group: k.node('kitchen', [0, 0, 0]) }, jars = ['held', 'moved', 'stays'].map((n, i) => { const jar = k.box(n, [0.08, 0.1, 0.08], [i * 0.4 - 0.4, 0.0505, -0.8], room.group, prop({ behavior: 'watcher' })), lid = k.node(n + '_lid', [0, 0.05, 0], jar, { joint: 'rotary', axis: 'z', min: 0, max: 180, feel: 'knob', behavior: 'watcher' }); k.box('m', [0.07, 0.02, 0.07], [0, 0.01, 0], lid); return { jar, lid }; });
  finish(load(k, room)); k.stand(0, 0.4, [0, 0, -0.8]); k.seconds(1); k.sys.world = { rooms: new Map(), roomAt: (p) => (p.x > 1.5 ? 'hall' : 'kitchen') }; k.phys.place(jars[1].jar, new k.THREE.Vector3(2, 0.06, 0)); k.seconds(0.5); ok(k.sys.grab.take(jars[0].jar), 'taken'); k.seconds(0.5); unload(k, room); k.seconds(0.3); say(log.join(' '));
  ok(log.filter((x) => x[0] === '-').join() === '-stays,-stays_lid', log.join(' ')); ok(k.sys.grab.held === jars[0].jar, 'still in the hand'); for (const { jar, lid } of jars.slice(0, 2)) { ok(J(k, lid), `the lid of ${jar.name} is dead`); const b = k.hands.registry.byNode.get(jar)[0], was = b.runs; k.frames(8); ok(b.runs > was && b.room === (jar === jars[0].jar ? null : 'hall'), `${jar.name} ${b.room}`); }
  k.phys.removeRoom('hall'); k.hands.roomUnloaded({ id: 'hall' }); ok(log.includes('-moved') && log.includes('-moved_lid') && !log.includes('-held'), log.join(' ')); ok(!k.problems.length, k.problems[0]);
});

test('a thing that is gone before its behaviours start never gets any', async () => {
  const log = [], k = await start({ watcher: watcher(log) }), room = { id: 'late', group: k.node('late', [0, 0, 0]) }, cups = [0, 1, 2, 3].map((i) => k.box('cup' + i, [0.05, 0.05, 0.05], [i * 0.3, 0.0252, -1], room.group, prop({ behavior: 'watcher' })));
  const g = load(k, room); while (g.next().value !== 'hands'); while (!log.length) ok(!g.next().done, 'nothing was set up'); k.phys.remove(cups[3]); k.phys.adopt(cups[2]); finish(g); k.frames(5); say(log.join(' ')); ok(!log.includes('+cup3'), 'a ghost has a behaviour'); ok(k.hands.byBehavior('watcher').length === 3, 'one too many'); ok(!k.problems.length, k.problems[0]);
});

test('a behaviour that takes another thing away: the other one is not asked again after its end', async () => {
  const log = [], k = await start({ watcher: watcher(log), eater: { name: 'eater', update() { if (this.now) { this.now = false; for (const n of this.food) this.sys_.physics.remove(n); } }, setup(node, hs, sys) { this.sys_ = sys; } } }), room = { id: 'late', group: k.node('late', [0, 0, 0]) };
  k.box('mouse', [0.05, 0.05, 0.05], [1, 0.0252, -1], room.group, prop({ behavior: 'eater' })); const food = [0, 1].map((i) => k.box('crumb' + i, [0.05, 0.05, 0.05], [i * 0.3, 0.0252, -1], room.group, prop({ behavior: 'watcher' }))); finish(load(k, room)); k.frames(3); const e = k.hands.byBehavior('eater')[0]; e.food = food; e.now = true; k.frames(3); say(log.join(' ')); ok(log.filter((x) => x[0] === '-').length === 2 && !log.some((x) => x.startsWith('late')), log.join(' ')); ok(!k.problems.length, k.problems[0]);
});

test('a drawer pulled by hand while its room is half there: what lies in it comes along', async () => {
  const k = await start(), room = { id: 'late', group: k.node('late', [0, 0, 0]) }, d = chest(k, room.group); k.box('col_under', [0.6, 0.02, 0.5], [0, 0.3, -1.25], room.group); for (let i = 0; i < 40; i++) k.box('c' + i, [0.06, 0.06, 0.06], [(i % 10) * 0.2 - 1, 0.0302, 1 + Math.floor(i / 10) * 0.2], room.group, prop()); const fork = k.box('fork', [0.02, 0.008, 0.16], [0, 0.6145, -1.2], room.group, prop({ mat: 'metal', mass: 0.05 }));
  const g = load(k, room); while (!J(k, d)) g.next(); k.stand(0, 0, [0, 0.68, -1]); ok(k.hands.aim.target?.joint === J(k, d), 'aimed'); k.down('Mouse0'); let piece = 0; k.frames(70, () => { g.next(); piece++; return { dy: 9 }; }); k.up('Mouse0'); finish(g); k.seconds(1); const p = d.worldToLocal(k.at(fork));
  say(`drawer ${f(J(k, d).value)}, fork ${f(p.z)} behind its front, ${f(p.y * 1000, 0)} mm high`); ok(J(k, d).value > 0.35, 'open'); ok(p.y > 0.01 && p.y < 0.03 && p.z < 0 && p.z > -0.5, 'it stayed behind'); ok(!k.problems.length, k.problems[0]);
});

test('the room goes while a hand is on its drawer, a finger on its button and a lever on its way back', async () => {
  const k = await start(); for (let round = 0; round < 3; round++) {
    const room = { id: 'late', group: k.node('late', [0, 0, 0]) }, d = chest(k, room.group), b = k.node('btn', [0.5, 1.4, -1], room.group, { joint: 'press', axis: 'y', depth: 0.003, feel: 'button' }), t = k.node('tap', [-0.5, 1.2, -1], room.group, { joint: 'rotary', axis: 'x', min: 0, max: 40, feel: 'lever_handle' }); k.box('bm', [0.02, 0.02, 0.01], [0, 0, 0], b); k.box('tm', [0.02, 0.02, 0.12], [0, 0, 0.06], t);
    const g = load(k, room); if (round) finish(g); else while (!J(k, d)) g.next(); k.stand(0, 0, [0, 0.68, -1]); k.down('Mouse0'); k.frames(12, () => ({ dy: 9 })); ok(k.hands.pull.active, 'pulling'); const jt = J(k, t), jd = J(k, d); if (round) { k.hands.press(b, 0.2); k.hands.use(t); } if (round === 2) { k.up('Mouse0'); k.frame(); jd.target(0.4); }
    unload(k, room); finish(g); k.seconds(0.6); ok(!k.hands.pull.active && !k.hands.act?.owner, 'still pulling'); jd.target(0.2); jd.wake(); jd.set(0.1); jt?.wake(); k.up('Mouse0'); k.seconds(0.3); ok(k.phys.list.length === 0, 'a joint is left'); ok(!k.problems.length, `round ${round}: ${k.problems[0]}`);
  }
});

run();
