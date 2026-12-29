// Furniture behind shut fronts (world/tucked.js) with the real records, batches and joints: not drawn while the front is shut, there in the very picture in which it starts to open.
//   node app/test/fast.tucked.test.mjs        no card, no page
import * as THREE from 'three';
import { house } from './crowd.kit.test.mjs';
import { createTucked } from '../src/world/tucked.js';

let bad = 0; const ok = (x, m) => { console.log(`${x ? 'ok  ' : 'FAIL'} ${m}`); if (!x) { bad++; process.exitCode = 1; } };
/** A wire basket and a pipe, both fixed in the room, as the pack step writes them: extras.tuck names the fronts. orphan: its front is not in the file. */
function more({ flat }, g, i) { for (const [name, tuck, x] of [['basket', [1], 1], ['pipe', [1, 2], 1.3], ['orphan', [77], 1.6]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.2, 0.1), flat.paint_4); m.name = `${name}${i}`; m.position.set(x, 1.2, -1.9); m.userData = { fromFile: true, tuck }; g.add(m); } }
const h = await house({ rooms: 1, mess: true, more }), rec = (n) => { let r = null; h.scene.traverse((o) => { if (o.name === n && o.isMesh) r = o.hsRec; }); return r; };
const T = createTucked(h.sys); h.sys.world ??= h.W; h.load('r0');
const fronts = h.phys.list.filter((j) => j.closes && j.atClosed && h.W.rooms.get('r0').group.getObjectById(j.node.id)).slice(0, 2); ok(fronts.length === 2, `two shut fronts: ${fronts.map((j) => j.name).join()}`); fronts.forEach((j, k) => { j.node.userData.lid = k + 1; });
T.rooms.clear(); const T2 = createTucked(h.sys);      // the numbers were written after the room came: a module that starts now finds the room by itself
const pic = () => { h.scene.updateMatrixWorld(); T2.update(); h.late(); const p = h.picture(); return (n) => [...p.keys()].some((k) => k.endsWith(`/${n}`)); }, turn = (j, q) => { j.target(q); h.phys.playing = true; for (let i = 0; i < 60 && j.atClosed && j.q <= j.lo + 0.002; i++) { h.phys.fixed(1 / 120); h.phys.update(1 / 120, 1); } };      // stops at the first step after which the crack is wider than 2 mm
h.look([1.3, 1.5, 1.5], [1.3, 1.2, -2]); let p = pic(); ok(!p('basket0') && !p('pipe0') && p('orphan0'), 'both fronts shut: basket and pipe are not drawn, the one without a front is'); ok(JSON.stringify(T2.stats()) === '{"tucked":2,"hidden":2}', JSON.stringify(T2.stats())); ok(!rec('basket0').batched, 'and it left its batch');
turn(fronts[0], 0.6); ok(fronts[0].q > 0.002 && fronts[0].q < 0.02, `the first front has just begun to move (${fronts[0].q.toFixed(3)})`); p = pic(); ok(p('basket0') && p('pipe0'), 'basket and pipe are there in the same picture');
await h.wait(1650); pic(); p = pic(); ok(rec('basket0').batched && p('basket0'), 'at rest it is in a batch again, and drawn');
const was = fronts[0].node.parent; h.phys.byNode.get(fronts[0].node).joint = null; p = pic(); ok(p('basket0'), 'a front that lost its joint counts as open'); h.phys.byNode.get(fronts[0].node).joint = fronts[0];
fronts[0].q = fronts[0].lo; fronts[0].atClosed = true; p = pic(); ok(!p('basket0') && !p('pipe0'), 'shut again: gone again, out of the batch as well'); was.remove(fronts[0].node); p = pic(); ok(p('basket0') && p('pipe0'), 'the front was taken away: everything shows'); was.add(fronts[0].node);
T2.set(false); p = pic(); ok(p('basket0'), 'set(false): everything is drawn'); T2.set(true); p = pic(); ok(!p('basket0'), 'and back');
console.log(bad ? `${bad} FAILED` : 'all fine'); process.exit();
