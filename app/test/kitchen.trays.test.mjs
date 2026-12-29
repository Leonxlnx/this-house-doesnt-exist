// Pantry cupboard: roll-out trays and doors never stand in each other. Real numbers of blender/assets/kitchen/pantry_tall.py. Run: node app/test/kitchen.trays.test.mjs
import { fmt, kit, ok, run, say, test } from './physics.lib.mjs';
import trays from '../src/behaviors/pantry_trays.js';

const W = 0.472, HINGE = 0.4735, HALF = 0.428, T = 0.02, REST = 0.026, DEPTH = 0.53, DEG = Math.PI / 180;
async function pantry() {
  const k = await kit(); k.sys.hs = (n) => { try { return JSON.parse(n.userData?.hs ?? '{}'); } catch { return {}; } };
  const root = k.node('pantry', [0, 0, 0], k.scene, { behavior: 'pantry_trays', edge: 0.0455, rest: REST, door: T }), D = {}, R = [];
  for (const [s, id, axis, max] of [[-1, 'l', '-z', 105], [1, 'r', 'z', 92]]) {
    const d = k.node('door_' + id, [s * HINGE, 1, T], root, { joint: 'hinge', axis, min: 0, max, feel: 'cabinet_soft', part: 'door_' + id, name: 'door ' + id });
    k.box('leaf', [W, 1.73, T], [-s * W / 2, 0, -T / 2], d); k.box('col_' + id, [W, 1.73, T], [-s * W / 2, 0, -T / 2], d); D[id] = d;
  }
  for (let i = 0; i < 3; i++) { const t = k.node('tray' + i, [0, 0.13 + i * 0.305, -REST], root, { joint: 'slide', axis: '-y', min: 0, max: 0.44, feel: 'drawer_soft', part: 'tray_' + (i + 1), name: 'tray ' + i }); k.box('wood', [2 * HALF, 0.1, DEPTH], [0, 0.05, -DEPTH / 2], t); k.box('col_t' + i, [2 * HALF, 0.1, DEPTH], [0, 0.05, -DEPTH / 2], t); R.push(t); }
  k.build(); const b = Object.create(trays); b.setup(root, k.sys.hs(root), k.sys); k.hooks.push((h) => b.fixed(h)); k.run(0.1);
  const j = (n) => k.sys.joints.of(n), out = { k, l: j(D.l), r: j(D.r), trays: R.map(j), deepest: 0 };
  /** Overlap in plan of a door with the trays, metres (separating axes of two rectangles). */
  const over = (door, s) => {
    const a = door.value * DEG, c = Math.cos(a), n = Math.sin(a), P = [[0, 0], [W, 0], [W, -T], [0, -T]].map(([x, y]) => [-HINGE + x * c - y * n, T + x * n + y * c]).map(([x, y]) => [x * s, y]); let worst = 0;
    for (const t of out.trays) {
      const Q = [[-HALF, t.value - REST], [HALF, t.value - REST], [HALF, t.value - REST - DEPTH], [-HALF, t.value - REST - DEPTH]]; let least = 1e9;
      for (const [ax, ay] of [[1, 0], [0, 1], [c * s, n], [-n * s, c]]) { const p = P.map(([x, y]) => x * ax + y * ay), q = Q.map(([x, y]) => x * ax + y * ay); least = Math.min(least, Math.min(Math.max(...p), Math.max(...q)) - Math.max(Math.min(...p), Math.min(...q))); }
      worst = Math.max(worst, least);
    }
    return worst;
  };
  out.go = (sec, fn) => k.run(sec, (t) => { fn?.(t); out.deepest = Math.max(out.deepest, over(out.l, 1), over(out.r, -1)); });
  out.open = () => { out.l.target(105); out.r.target(92); out.go(2.5); for (const t of out.trays) t.target(0.44); out.go(2); };
  return out;
}
const mm = (x) => `${fmt(x * 1000, 1)} mm`;

test('trays roll out between open doors and the doors stay where they are', async () => {
  const p = await pantry(); p.open(); say(`doors ${fmt(p.l.value, 1)} and ${fmt(p.r.value, 1)}, trays ${p.trays.map((t) => fmt(t.value)).join(' ')}, overlap ${mm(p.deepest)}`);
  ok(p.l.value > 103 && p.r.value > 90, 'a door moved'); ok(p.trays.every((t) => t.value > 0.435), 'a tray did not come out'); ok(p.deepest < 0.001, `overlap ${mm(p.deepest)}`);
});
test('a door that is closed takes all trays home first', async () => {
  const p = await pantry(); p.open(); p.deepest = 0; p.l.target(0); let t0 = 0; p.go(3.5, (t) => { if (!t0 && p.l.value < 1) t0 = t; }); say(`left door closed after ${fmt(t0, 2)} s, overlap ${mm(p.deepest)}, right door ${fmt(p.r.value, 1)}`);
  ok(p.l.value < 0.5, `door stands at ${fmt(p.l.value, 1)}`); ok(p.trays.every((t) => t.value < 0.004), 'a tray is still out'); ok(p.deepest < 0.002, `overlap ${mm(p.deepest)}`); ok(p.r.value > 85, 'the other door moved');
  p.r.target(0); p.go(3); ok(p.r.value < 0.5, 'right door does not close');
});
test('both doors at once', async () => {
  const p = await pantry(); p.open(); p.deepest = 0; p.l.target(0); p.r.target(0); p.go(4); ok(p.l.value < 0.5 && p.r.value < 0.5, `doors at ${fmt(p.l.value, 1)} and ${fmt(p.r.value, 1)}`); ok(p.deepest < 0.002, `overlap ${mm(p.deepest)}`); say(`overlap ${mm(p.deepest)}`);
});
test('closing by hand pushes the trays in', async () => {
  const p = await pantry(); p.open(); p.deepest = 0; p.l.grab(0.4); const from = p.l.value; p.go(2.2, (t) => p.l.handTo(Math.max(0, from - t * 70) * DEG)); p.l.letGo(); p.go(2); say(`door ${fmt(p.l.value, 2)}, trays ${p.trays.map((t) => fmt(t.value)).join(' ')}, overlap ${mm(p.deepest)}`);
  ok(p.l.value < 0.6, 'door is not closed'); ok(p.trays.every((t) => t.value < 0.004), 'a tray is still out'); ok(p.deepest < 0.004, `overlap ${mm(p.deepest)}`);
});
test('a tray pulled against half open doors pushes them open', async () => {
  const p = await pantry(); p.l.target(50); p.r.target(60); p.go(2); p.deepest = 0; const t = p.trays[1]; t.grab(1); p.go(1.6, (s) => t.handTo(Math.min(0.44, s * 0.4))); t.letGo(); p.go(1); say(`doors ${fmt(p.l.value, 1)} and ${fmt(p.r.value, 1)}, tray ${fmt(t.value)}, overlap ${mm(p.deepest)}`);
  ok(t.value > 0.42, `tray only came out ${fmt(t.value)}`); ok(p.l.value > 84 && p.r.value > 84, 'doors were not pushed'); ok(p.deepest < 0.004, `overlap ${mm(p.deepest)}`);
});
await run();
