// The short way to rest (physics/index.js settle, sitOut) against the long one it replaced: every loose thing of a built room has to lie
// where it lay before, or nearer to where the file puts it (the long way let cupboard doors swing around freely, they swept the shelves next to them).
// node app/test/quiet.settle.test.mjs [room]        one room at a time, a kitchen takes a while. Without a room: the small piles and the study
import { BOWL, PLATE, ROOMS, TUMBLER, drawer, floor, fmt as f, kit, near, ok, room, run, say, test } from './tumble.lib.mjs';
import { Physics } from '../src/physics/index.js';

/** settle() as it was until 25 December: up to 130 ordinary steps, three rounds of them with tumble.js around it. */
const long = { settle() {
  if (!this.unsettled.size) return; const rooms = new Set(this.unsettled); this.unsettled.clear();
  const props = [...this.props].filter((p) => p.body && (rooms.has(p.room) || this.active.has(p))), joints = this.list.filter((j) => j.body && (rooms.has(j.room) || !j.idle));
  let awake = 1; this.world.timestep = 1 / 120; for (let i = 0; i < 130 && awake; i++) { this.world.step(this.queue); this.settled = (this.settled ?? 0) + 1; if (i > 55 && i % 6 === 0) { awake = 0; this.world.forEachActiveRigidBody(() => awake++); } } this.queue.clear();
  for (const j of joints) j.writeBody(false);
  for (const p of props) { this.read(p); p.p0.copy(p.p1); p.q0.copy(p.q1); this.active.add(p); p.awake = false; }
} };
const deg = (a, b) => (2 * Math.acos(Math.min(1, Math.abs(a.dot(b)))) * 180) / Math.PI, name = (r) => r.node.userData?.id ?? r.node.name, asleep = (k) => { let n = 0; k.phys.world.forEachActiveRigidBody(() => n++); return n; };

/** A house with this in it, at rest. old: with the long way. fill( k ) builds it. */
async function rested(fill, old) {
  const p = Physics.prototype, was = p.settle; if (old) p.settle = long.settle; let k;
  try { k = await kit(); k.hooks.length = 0; await fill(k); k.scene.updateMatrixWorld(true); k.phys.addTree(k.scene, 'test'); const c = process.cpuUsage(); k.phys.settle(); k.ms = process.cpuUsage(c).user / 1000; } finally { p.settle = was; }
  k.at = new Map([...k.phys.props].filter((r) => r.body).map((r) => [name(r), { p: r.p1.clone(), q: r.q1.clone(), r }])); k.up = asleep(k); return k;
}
/** Everything is woken once and watched. -> how far each thing went */
function shake(k, seconds) {
  for (const { r } of k.at.values()) if (r.body) r.body.wakeUp(); const h = 1 / 120; for (let i = 0; i < seconds * 120; i++) { k.T.fixed(h); k.phys.fixed(h); }
  return new Map([...k.at].map(([n, a]) => [n, a.r.body ? a.r.p1.distanceTo(a.p) : 0]));
}
async function compare(fill, seconds) {
  const a = await rested(fill, true), b = await rested(fill, false), rows = [];
  for (const [n, x] of a.at) { const y = b.at.get(n); ok(y, `${n} is gone`); rows.push([n, x.p.distanceTo(y.p), deg(x.q, y.q), y.p.distanceTo(y.r.home.p), x.p.distanceTo(x.r.home.p)]); }
  rows.sort((p, q) => q[1] - p[1]); const over = (mm) => rows.filter((r) => r[1] > mm / 1000).length;
  say(`${a.at.size} loose things. long way: ${a.phys.settled} steps, ${f(a.ms, 0)} ms, ${a.up} still awake. short way: ${b.phys.settled} steps, ${f(b.ms, 0)} ms, ${b.up} still awake`);
  say(`lies somewhere else: ${over(1)} by more than 1 mm, ${over(5)} by more than 5 mm, ${over(20)} by more than 20 mm`);
  for (const r of rows.slice(0, 8)) if (r[1] > 0.002) say(`   ${r[0]}: ${f(r[1] * 1000, 1)} mm, ${f(r[2], 1)} deg between the two; from the file ${f(r[4] * 1000, 1)} mm the long way, ${f(r[3] * 1000, 1)} mm the short way`);
  if (seconds) { const [p, q] = [shake(a, seconds), shake(b, seconds)], far = (m) => [...m].filter(([, d]) => d > 0.002), text = (m) => far(m).sort((x, y) => y[1] - x[1]).slice(0, 5).map(([n, d]) => `${n} ${f(d * 1000, 1)}`).join(', ');
    say(`woken once and watched for ${seconds} s, went more than 2 mm: long way ${far(p).length} (${text(p)}), short way ${far(q).length} (${text(q)})`); b.shaken = far(q).length; a.shaken = far(p).length; }
  return { a, b, over, rows };
}
const prop = (hs) => ({ prop: true, ...hs });

test('piles, a drawer with spoons, a book that leans, a ball that rolls', async () => {
  const { a, b, over } = await compare((k) => {
    floor(k, 'wood'); drawer(k, {}, [2, 0.7, 0]); for (let i = 0; i < 4; i++) k.box('spoon' + i, [0.02, 0.008, 0.16], [1.85 + i * 0.09, 0.7145, -0.25], k.scene, prop({ mass: 0.05, mat: 'metal', collider: 'box' }));
    for (let i = 0; i < 8; i++) k.lathe('plate' + i, PLATE, [0, 0.0005 + i * 0.0097, 0], prop({ mass: 0.45, mat: 'ceramic', collider: 'hull' })); for (let i = 0; i < 5; i++) k.lathe('glass' + i, TUMBLER, [0.4 + i * 0.09, 0.0005, 0], prop({ mass: 0.28, mat: 'glass', collider: 'hull' }));
    k.lathe('bowl', BOWL, [0, 0.0005, 0.5], prop({ mass: 0.6, mat: 'ceramic', collider: 'hull' })); for (let i = 0; i < 4; i++) k.box('brick' + i, [0.2, 0.06, 0.1], [-0.6, 0.0305 + i * 0.0602, 0], k.scene, prop({ mass: 1.5, mat: 'wood', collider: 'box' }));
    const lean = k.box('leans', [0.03, 0.22, 0.16], [-0.465, 0.114, 0], k.scene, prop({ mass: 0.5, mat: 'paper', collider: 'box' })); lean.rotation.z = 0.12;
    k.ball('ball', 0.05, [1, 0.0505, 1], prop({ mass: 0.2, mat: 'rubber', collider: 'sphere', rolls: true })); k.box('drops', [0.1, 0.1, 0.1], [-1.5, 0.35, 0], k.scene, prop({ mass: 0.5, mat: 'wood', collider: 'box' }));
  }, 3);
  ok(b.up === 0, `${b.up} still awake`); ok(b.phys.settled <= a.phys.settled, 'longer than before'); ok(over(5) === 0, 'things lie somewhere else'); ok(b.shaken <= a.shaken, 'less stable than before'); near(b.at.get('drops').p.y, 0.05, 0.001, 'what hung in the air has fallen'); ok(!b.problems.length, b.problems[0]);
  // the drawer and the spoons in it work as ever
  const j = b.phys.list[0], z = b.at.get('spoon1').r.p1.z; j.target(0.4); b.run(1.5); near(j.value, 0.4, 0.01, 'drawer'); near(b.at.get('spoon1').r.p1.z - z, 0.4, 0.05, 'spoon'); b.run(4); ok(b.phys.awake === 0, 'rests again');
});

const only = process.argv[2];
for (const id of ROOMS.filter((x) => (only ? x === only : x === 'f1_study'))) test(id, async () => {
  const { a, b, over, rows } = await compare(async (k) => { const g = await room(id); k.scene.add(g.clone(true)); }, +(process.env.SECONDS ?? 4)); if (!rows.length) return;
  ok(b.up <= a.up, `${b.up} still awake, the long way ${a.up}`); const worse = rows.filter((r) => r[3] - r[4] > 0.02); ok(worse.length <= Math.max(1, rows.length * 0.01), 'farther from where the file puts them than before: ' + worse.map((r) => r[0]).join(', ')); ok(b.ms < 0.7 * a.ms || a.ms < 100, 'not much shorter'); ok(b.shaken <= a.shaken + 2, 'less stable than before'); ok(b.problems.length <= a.problems.length, b.problems[0]);
});
run();
