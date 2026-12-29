// Fastest of several identical runs per picture: the machine is shared, single timings mean nothing. node app/test/panes.cost.mjs [runs] [seconds] [tempered]
import { rng } from '../src/physics/fracture.js';
import { fling, ground, kit, sash, thing } from './panes.lib.mjs';
const runs = +(process.argv[2] ?? 6), secs = +(process.argv[3] ?? 2), tempered = process.argv[4] === 'tempered', best = [];
for (let q = 0; q < runs; q++) {
  Math.random = rng(5); const k = await kit(); ground(k); if (tempered) sash(k, { name: 'door_patio_leaf', at: [0, 1.15, 0], w: 0.88, h: 2.1 }); else sash(k); const n = tempered ? thing(k, 'chair', { mat: 'wood', mass: 5, size: [0.42, 0.85, 0.42], at: [0, 1.1, 1.6] }) : thing(k, 'mug', { mat: 'ceramic', mass: 0.35, size: [0.085, 0.095, 0.085], at: [0.1, 1.5, 2] }); k.build();
  const w = k.phys.world, P = k.panes; const cell = { rapier: 0, fixed: 0, update: 0, phys: 0 }; const wrap = (o, name, key) => { const f = o[name].bind(o); o[name] = (...a) => { const t = performance.now(), r = f(...a); cell[key] += performance.now() - t; return r; }; }; wrap(w, 'step', 'rapier'); wrap(P, 'fixed', 'fixed'); wrap(P, 'update', 'update'); wrap(k.phys, 'fixed', 'phys'); wrap(k.phys, 'update', 'phys');
  fling(k, n, tempered ? [0, 1.5, -7] : [0, 1.5, -9]); let i = 0; k.run(secs, () => { if (i % 2 === 0 && i) { const f = i / 2 - 1, b = (best[f] ??= { rapier: 1e9, fixed: 1e9, update: 1e9, phys: 1e9, awake: k.phys.awake, shards: k.phys.shards.size }); for (const x of Object.keys(cell)) { b[x] = Math.min(b[x], cell[x]); cell[x] = 0; } } i++; });
}
const f = (x) => x.toFixed(2).padStart(6); const sum = (a, b, key) => { const l = best.slice(a, b); return l.reduce((s, x) => s + x[key], 0) / l.length; };
const top = best.map((b, i) => [i, b]).sort((a, b) => b[1].phys - a[1].phys).slice(0, 8); console.log('slowest pictures (fastest of', runs, 'runs): time | all physics | rapier | panes fixed | panes update | awake | shards'); for (const [i, b] of top) console.log((i / 60).toFixed(2), f(b.phys), f(b.rapier), f(b.fixed), f(b.update), b.awake, b.shards);
for (let a = 0; a < best.length; a += 15) console.log(`${(a / 60).toFixed(2)}..`, f(sum(a, a + 15, 'phys')), f(sum(a, a + 15, 'rapier')), f(sum(a, a + 15, 'fixed')), f(sum(a, a + 15, 'update')), best[a].awake, best[a].shards);
