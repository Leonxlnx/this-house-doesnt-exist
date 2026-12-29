// The ball on a string from the garage ceiling (hs "hang" + "tether"): node app/test/tumble.tether.test.mjs
import { kit, THREE } from './tumble.lib.mjs';
const ok = (x, t) => { if (!x) { console.error('FAIL', t); process.exitCode = 1; } else console.log('ok  ', t); };
const k = await kit(), up = 1.7955, top = [0, 3.15, 0];
k.box('col_floor', [6, 0.1, 6], [0, -0.05, 0], k.node('floor', [0, 0, 0], k.scene, { mat: 'concrete' }));
k.box('col_glass', [5, 4.6, 0.02], [0, 2.3, 0.056], k.node('glass', [0, 0, 0], k.scene, { mat: 'glass' }));      // a pane right behind it, 12 mm of air, larger than the circle of the ball
const ball = k.node('ball', top, k.scene, { prop: true, mass: 0.061, mat: 'rubber', name: 'parking ball', hang: [0, 0, 0], tether: true, friction: 0.6, restitution: 0.72, com: [0, 0, -up] });
k.box('col_ball', [0.0666, 0.0666, 0.0666], [0, -up, 0], ball); k.box('line', [0.002, up, 0.002], [0, -up / 2, 0], ball); k.go();
const at = () => { const r = k.rec(ball); return new THREE.Vector3(0, -up, 0).applyQuaternion(r.q1).add(r.p1); }, H = () => [...k.T.hung.values()][0];
k.run(2); const rest = at(); ok(H()?.joint, 'it hangs on a joint'); ok(rest.distanceTo(new THREE.Vector3(0, 3.15 - up, 0)) < 0.004, `rests below the hook (${rest.toArray().map((x) => x.toFixed(4))})`);
// pushed along the pane and into it: swings, comes back, does not go through
let far = 0, z = -9, len = 0; k.push(ball, [1.1, 0, 0.5], at().toArray()); k.run(8, () => { const p = at(); far = Math.max(far, Math.abs(p.x)); z = Math.max(z, p.z); len = Math.max(len, Math.abs(p.distanceTo(new THREE.Vector3(...top)) - up)); });
ok(far > 0.2 && far < 0.8, `swings ${far.toFixed(2)} m out`); ok(z < 0.02, `stays in front of the glass (z ${z.toFixed(4)})`); ok(len < 0.01, `the string keeps its length (${(len * 1000).toFixed(1)} mm)`);
let still = 0; k.run(2, () => { still = Math.max(still, Math.abs(at().x)); }); ok(still > 0.03, `after ten seconds it still swings (${still.toFixed(3)} m)`);
// a hard knock and a hand do not take it off
k.push(ball, [9, 0, 0], at().toArray()); k.run(0.5); ok(H().joint, 'a hard knock leaves it on the string'); k.sys.events.emit('grab', { node: ball }); k.run(0.1); ok(H().joint, 'so does a hand'); k.sys.events.emit('drop', { node: ball, thrown: false }); k.run(90);
ok(at().distanceTo(rest) < 0.05, `hangs down again (${at().toArray().map((x) => x.toFixed(3))})`); console.log('awake after 92 s:', !k.rec(ball).body.isSleeping());
process.exit(process.exitCode ?? 0);
