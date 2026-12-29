// Numbers behind the effects, without a browser: node app/test/fx.test.mjs
import * as THREE from 'three';
import * as axes from '../src/core/axes.js';
import { createFx } from '../src/fx/index.js';
import { Vessel } from '../src/fx/liquid.js';
import { jet } from '../src/fx/stream.js';
import { blackbody } from '../src/fx/shading.js';

let bad = 0, n = 0;
const cpu = () => process.cpuUsage().user / 1000;           // ms of this process: the machine is shared, wall time says nothing
const ok = (name, cond, info = '') => { n++; if (!cond) bad++; console.log(`${cond ? 'ok  ' : 'FAIL'} ${name}${info !== '' ? `  (${info})` : ''}`); };
const near = (name, v, want, tol) => ok(name, Math.abs(v - want) <= tol, `${(+v).toPrecision(4)}, expected ${want} +- ${tol}`);

/** floor: height of the only solid thing. */
function make({ floor = 0 } = {}) {
  const problems = [], scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 1.6, 0.03, 100); camera.position.set(0, 1.2, 1); camera.updateMatrixWorld();
  const sys = { THREE, scene, camera, axes, quality: 'high', time: 0, report: (w, e) => { problems.push(`${w}: ${e.stack}`); }, player: { enabled: false, position: new THREE.Vector3(9, 0, 9), velocity: new THREE.Vector3() }, grab: { held: null },
    physics: { raycast(o, d, max) { const u = d.clone().normalize(); if (u.y >= 0 || o.y <= floor) return null; const s = (o.y - floor) / -u.y; return s > max ? null : { node: scene, distance: s, point: o.clone().addScaledVector(u, s), normal: new THREE.Vector3(0, 1, 0) }; } } };
  const fx = createFx(sys), run = (t, fn) => { for (let i = 0, k = Math.round(t * 60); i < k; i++) { fn?.(i / 60); scene.updateMatrixWorld(); fx.update(1 / 60); } };
  const node = (x, y, z) => { const o = new THREE.Object3D(); o.position.set(x, y, z); scene.add(o); o.updateMatrixWorld(); return o; };
  return { sys, fx, run, node, problems, scene };
}
const mug = { r: 0.04, r2: 0.036, h: 0.09, floor: 0.005 };

{ // ------------------------------------------------ containers
  const v = new Vessel([[0.04, 0], [0.04, 0.1]]); near('volume of a cylinder, ml', v.volume * 1e6, Math.PI * 16 * 10, 1);
  for (const deg of [0, 30, 60, 85]) { const a = (deg * Math.PI) / 180, d = v.plane(2e-4, Math.sin(a), Math.cos(a)); near(`plane holds 200 ml at ${deg} degrees`, v.below(d, Math.sin(a), Math.cos(a)) * 1e6, 200, 0.5); }
}
{ // ------------------------------------------------ jet
  near('radius after a fall from 0.5 to 2 m/s', jet.radius(0.005, 0.5, 2), 0.0025, 1e-6); near('time to fall 0.3 m', jet.timeTo({ y: 0.3 }, { y: 0 }, 0), 0.2473, 0.001);
  const T = jet.breakTime(0.002, 0.4, { x: 0, y: -0.4, z: 0 }, 0.004, 2); ok('a 4 mm jet breaks after 5 to 40 cm', T * 0.4 + 4.905 * T * T > 0.05 && T * 0.4 + 4.905 * T * T < 0.4, `${((T * 0.4 + 4.905 * T * T) * 100).toFixed(1)} cm`);
}
{ // ------------------------------------------------ tap into a sink
  const { fx, run, node, problems } = make(), sink = fx.basin(node(0, 0.7, 0), { shape: { type: 'rect', size: [0.5, 0.4], depth: 0.2 }, max: 30, drain: { rate: 0.5 } }), tap = fx.water({ from: node(0, 1.05, 0), radius: 0.007, flow: 0.12 });
  run(10); near('10 s at 0.12 l/s, litres in the sink', sink.litres, 1.2, 0.06); ok('the stream ends on the water', tap.target.receiver === sink); ok('it splashes', fx.stats().drops > 0, fx.stats().drops);
  tap.flow = 0; run(1); const l = sink.litres; run(12); ok('after closing it drips a little', sink.litres - l > 0.00005 && sink.litres - l < 0.002, `${((sink.litres - l) * 1000).toFixed(2)} ml`);
  sink.level = 0.5; sink.open = true; let t = 0; while (sink.litres > 0.05 && t < 120) { run(1); t++; } ok('15 litres drain in 25 to 70 s', t > 25 && t < 70, `${t} s`); ok('no vortex is left', (run(3), sink.vortex < 0.05), sink.vortex.toFixed(3));
  sink.open = false; sink.level = 0.999; let over = 0; sink.onOverflow = (x) => { over += x; }; tap.flow = 0.12; run(3); ok('overflow is reported', over > 0.2, over.toFixed(2)); ok('no errors', !problems.length, problems[0]);
}
{ // ------------------------------------------------ dripping
  const { fx, run, node } = make(), pan = fx.liquid(node(0, 0, 0), { shape: { r: 0.1, h: 0.08 }, level: 0.2 }), tap = fx.water({ from: node(0, 0.4, 0), radius: 0.006, flow: 0.0005 }); let drops = 0; const emit = fx.particles.drops.emit.bind(fx.particles.drops); fx.particles.drops.emit = (...a) => { if (a[6] > 0.002) drops++; return emit(...a); };
  const l = pan.litres; run(20); ok('0.5 ml/s falls in drops, 3 to 8 a second', drops > 60 && drops < 160, drops / 20); near('what drips arrives, ml', (pan.litres - l) * 1000, 10, 1.2);
}
{ // ------------------------------------------------ pouring from a mug into a glass
  const { fx, run, node, problems } = make(), a = node(-0.14, 0.30, 0), b = node(0, 0, 0), src = fx.liquid(a, { shape: mug, level: 0.8, color: 'coffee' }), dst = fx.liquid(b, { shape: { r: 0.06, h: 0.12, floor: 0.004 }, level: 0, color: 'water' }), all = src.litres;
  run(6, (t) => { a.rotation.z = -Math.min(t / 2.4, 1) * 1.75; a.updateMatrixWorld(); }); run(3);
  const spilled = fx.puddles.list.reduce((s, p) => s + (p.film ? 0 : p.volume * 1000), 0); near('nothing is lost, ml', (src.litres + dst.litres + spilled) * 1000, all * 1000, all * 1000 * 0.03);
  ok('most of it is in the glass', dst.litres > all * 0.6, `${(dst.litres * 1000).toFixed(0)} of ${(all * 1000).toFixed(0)} ml, spilled ${(spilled * 1000).toFixed(0)}`); ok('the mug is nearly empty', src.litres < all * 0.08, (src.litres * 1000).toFixed(1)); ok('it took the colour', dst.liquid.sigma[2] > 300, dst.liquid.sigma[2]); ok('no errors', !problems.length, problems[0]);
}
{ // ------------------------------------------------ sloshing
  const { fx, run, node } = make(), a = node(0, 1, 0), l = fx.liquid(a, { shape: mug, level: 0.6 }); run(0.5); l.shake({ x: 3, z: 0 }); let up = 0, last = 0, max = 0; run(1, () => { if (last <= 0 && l.slope.x > 0) up++; last = l.slope.x; max = Math.max(max, Math.abs(last)); });
  ok('a mug sloshes 3 to 4 times a second', up >= 3 && up <= 5, up); ok('visible but not wild', max > 0.05 && max < 0.6, max.toFixed(2)); run(7); ok('and calms down', Math.abs(l.slope.x) < 0.004, l.slope.x.toFixed(4)); ok('then it is not redrawn', l.mesh.userData.reactive === false);
}
{ // ------------------------------------------------ heat, flames
  const { fx, run, node, scene } = make(), m = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.01, 0.01), new THREE.MeshStandardMaterial()); scene.add(m); const h = fx.heat(m, { max: 1150, rise: 5 }); h.level = 1; run(3); const t3 = h.T; run(30); near('toaster wire at full power, K', h.T, 1150, 12); ok('it glows after some seconds', t3 > 800, t3.toFixed(0)); h.level = 0; run(10); ok('dark again 10 s later', h.T < 720, h.T.toFixed(0));
  const c = blackbody(2042), L = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b; near('platinum at 2042 K, cd/m2', L, 6e5, 3e4); const f = fx.flame({ at: node(0, 1, 0), ring: 0.04 }); f.level = 1; run(1); ok('burner is on', f.mesh.visible && f.shown > 0.95); f.level = 0; run(0.5); ok('and off', !f.mesh.visible);
}
{ // ------------------------------------------------ shower
  const { fx, run, node, problems } = make(), tub = fx.basin(node(0, 0.1, 0), { shape: { type: 'rect', size: [1.4, 0.7], depth: 0.4 }, max: 150 }), s = fx.shower({ from: node(0, 2.05, 0), jets: 64, level: 1 }); run(10); near('10 s of shower in the tub, litres', tub.litres, 1.3, 0.05);
  ok('it falls 0.4 to 0.6 s', s.fall[0] > 0.35 && s.fall[0] < 0.6, s.fall[0].toFixed(2)); s.level = 0; run(2); ok('stops', !s.mesh.visible); ok('no errors', !problems.length, problems[0]);
}
{ // ------------------------------------------------ cloth
  for (const [kind, size, extra] of [['towel', [0.45, 1.1], {}], ['curtain', [1.6, 2.1], {}], ['hook', [0.5, 0.8], {}], ['flag', [0.9, 0.6], {}], ['net', [0, 0.45], {}]]) {
    const { sys, fx, run, node, problems } = make(); if (kind === 'flag') sys.world = { roomAt: () => null }; const t = cpu(), c = fx.cloth({ at: node(0, 2, 0), kind, size, ...extra }), made = cpu() - t; sys.camera.position.set(0, 1.5, 2); const s = cpu(); run(4); const cost = (cpu() - s) / 240;
    const { x, links: L } = c.sheet; let worst = 0, sum = 0, m = 0; for (let e = 0; e < L.n; e++) if (L.k[e] === 1) { const a = L.a[e], b = L.b[e], d = Math.hypot(x[a] - x[b], x[a + 1] - x[b + 1], x[a + 2] - x[b + 2]) / L.l[e]; worst = Math.max(worst, d); sum += d; m++; }
    let low = 9; for (let i = 1; i < x.length; i += 3) low = Math.min(low, x[i]);
    ok(`${kind}: threads keep their length`, worst < (kind === 'hook' || kind === 'flag' ? 1.2 : 1.12) && sum / m > 0.93 && sum / m < 1.04, `mean ${(sum / m).toFixed(3)}, longest ${worst.toFixed(3)}, lowest point ${low.toFixed(2)} m, ${c.sheet.n} points, ${made.toFixed(0)} ms to make, ${cost.toFixed(2)} ms a frame`); ok(`${kind}: no errors`, !problems.length, problems[0]); if (kind !== 'flag') { run(6); ok(`${kind}: goes to sleep`, c.asleep, c.sheet.moved.toFixed(4)); }
  }
  const { sys, fx, run, node } = make(), c = fx.cloth({ at: node(0, 2, 0), kind: 'curtain', size: [1.6, 2] }); sys.player = { enabled: true, position: new THREE.Vector3(0, 0, 0.6), velocity: new THREE.Vector3(0, 0, -0.8) }; const mid = (Math.floor(c.sheet.ny / 2) * c.sheet.nx + (c.sheet.nx >> 1)) * 3 + 2, z0 = c.sheet.x[mid]; run(1.0, () => { sys.player.position.z -= 0.8 / 60; }); ok('the player pushes a curtain', c.sheet.x[mid] < z0 - 0.08, `${(c.sheet.x[mid] - z0).toFixed(2)} m`);
  c.open = 1; run(2); let w0 = 9, w1 = -9; for (let i = 0; i < c.sheet.nx; i++) { w0 = Math.min(w0, c.sheet.x[i * 3]); w1 = Math.max(w1, c.sheet.x[i * 3]); } ok('and it can be drawn aside', w1 - w0 < 0.35, (w1 - w0).toFixed(2));
}
{ // ------------------------------------------------ many curtains in a draught
  const { sys, fx, run, node, problems } = make(); sys.camera.position.set(0, 1.5, 7); sys.camera.updateMatrixWorld(); const list = Array.from({ length: 6 }, (_, i) => fx.cloth({ at: node(i * 2 - 5, 2.2, 0), kind: 'curtain', size: [1.6, 2] })); fx.draft({ at: [0, 1.4, -0.4], dir: new THREE.Vector3(0, 0, 1), speed: 1.5, radius: 9 }); let steps = 0; const from = list.map((c) => c.sheet.x.slice());
  for (const c of list) { const s = c.sheet.step.bind(c.sheet); c.sheet.step = (...a) => { steps++; s(...a); }; } run(3); const went = list.map((c, i) => c.sheet.x.reduce((m, v, k) => Math.max(m, Math.abs(v - from[i][k])), 0)); ok('six curtains blow at half the work', steps / 180 < 6.6 && Math.min(...went) > 0.05, `${(steps / 360).toFixed(2)} of 6 at a time, moved ${went.map((v) => v.toFixed(2)).join(' ')} m`); ok('no errors', !problems.length, problems[0]);
}
{ // ------------------------------------------------ rest, hidden and doubly disposed things
  const { fx, run, node, problems } = make(), cups = Array.from({ length: 40 }, (_, i) => fx.liquid(node((i % 8) * 0.15 - 0.5, 0.8, Math.floor(i / 8) * 0.15 - 0.5), { shape: mug, level: 0.7, color: 'tea' })), [a] = cups; run(3); let solved = 0; const solve = a.solve.bind(a); a.solve = (dt) => { solved++; solve(dt); };
  const t = cpu(); run(4); ok('a mug at rest computes nothing', solved === 0, `40 of them: ${((cpu() - t) / 240).toFixed(3)} ms a frame`); a.node.position.x += 0.02; run(0.2); ok('and wakes when it is moved', solved > 5 && a.slope.length() > 0.01, a.slope.length().toFixed(3));
  a.node.visible = false; run(0.1); ok('a hidden mug takes its tea with it', !a.mesh.visible && !a.catches(a.pos.clone().setY(a.pos.y + 0.2))); a.node.visible = true; run(0.1); ok('and brings it back', a.mesh.visible);
  const at = node(0, 1, 0), list = [fx.water({ from: at, flow: 0.1, hot: 1 }), fx.basin(at), fx.toilet(at), a, fx.flame({ at, ring: 0.04, level: 1 }), fx.candle({ at, level: 1 }), fx.fire({ at, level: 1 }), fx.steam({ at }), fx.shower({ from: at, level: 1, hot: 1 }), fx.heat(new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1))), fx.cloth({ at, kind: 'towel', size: [0.3, 0.5] }), fx.cloth({ at, kind: 'net', size: [0, 0.4] })]; run(0.5);
  let twice = ''; for (const x of list) { try { x.dispose(); x.dispose(); } catch (e) { twice += `${x.constructor.name}: ${e.message}; `; } } run(0.2); ok('everything can be disposed twice', !twice, twice); ok('no errors', !problems.length, problems[0]);
}
{ // ------------------------------------------------ everything at once, twice, and gone again
  const { sys, fx, run, node, problems, scene } = make(), at = node(0, 1, 0), list = [fx.candle({ at, level: 1 }), fx.fire({ at, level: 1 }), fx.steam({ at }), fx.smoke({ at }), fx.sprinkler({ at, level: 1 }), fx.sprinkler({ kind: 'swing', at, level: 1 }), fx.toilet(at), fx.water({ from: at, flow: 0.05, hot: 1 })]; list[6].flush(); list[0].out();
  fx.crumbs({ at }); fx.crumbs({ at, kind: 'glass' }); fx.sparks({ at }); fx.puff({ at }); fx.spill({ at: [0.4, 0, 0], litres: 0.1, liquid: 'milk' }); run(10); near('toilet water is back at rest', list[6].level, 0.45, 0.01); const w = fx.wipe([0.4, 0, 0], 0.1); ok('a cloth takes some of the puddle', w.litres > 0.02, w.litres.toFixed(3)); ok('no errors', !problems.length, problems[0]);
  const t = cpu(); run(4); console.log(`     ${((cpu() - t) / 240).toFixed(2)} ms a frame for all of these`); fx.dispose(); ok('nothing is left in the scene', !scene.children.includes(fx.root) && fx.live.size === 0); void sys;
}
console.log(`\n${n - bad} of ${n} passed`); process.exit(bad ? 1 : 0);
