// Dishwasher, hood, trash pull-out. node app/test/kitchen.small.test.mjs [part of a name]
import { THREE, kitchen, suite } from './kitchen.kit.mjs';
import dishwasher from '../src/behaviors/dishwasher.js';
import hood from '../src/behaviors/hood.js';
import trash_pullout from '../src/behaviors/trash_pullout.js';
import { thermalOf } from '../src/behaviors/kitchen_util.js';

const { test, ok, near, say, run } = suite(); const press = (k, n, s = 0.12) => { k.hands.press(n, s); k.seconds(s + 0.15); };
function washer(k) {
  const root = k.node('dishwasher', [0, 0, -1.2], k.scene, { behavior: 'dishwasher' }), P = { root }; k.box('col_back', [0.6, 0.86, 0.03], [0, 0.43, -0.3], root); k.box('col_sump', [0.56, 0.1, 0.55], [0, 0.07, 0], root); for (const s of [-1, 1]) k.box('col_side', [0.02, 0.86, 0.58], [s * 0.29, 0.43, 0], root);
  P.door = k.part(root, 'door', [0, 0.13, 0.29], { joint: 'hinge', axis: 'x', min: 0, max: 88, name: 'dishwasher', feel: 'dishwasher_door' }, [0.59, 0.70, 0.05], [0, 0.35, 0.025]);
  for (const [n, y] of [['rack_low', 0.2], ['rack_up', 0.48], ['tray', 0.72]]) P[n] = k.part(root, n, [0, y, 0], { joint: 'slide', axis: '-y', min: 0, max: 0.45, name: n, feel: 'generic' }, [0.5, 0.01, 0.5]);
  P.spray_low = k.part(root, 'spray_low', [0, 0.15, 0]); k.box('arm', [0.45, 0.01, 0.04], [0, 0, 0], P.spray_low); ['btn_start', 'btn_mode'].forEach((n, i) => { P[n] = k.part(P.door, n, [0.1 + i * 0.06, 0.71, 0.03], { joint: 'press', axis: '-z', depth: 0.002, name: n, feel: 'button' }, [0.03, 0.008, 0.012]); });
  P.indicator = k.part(P.door, 'indicator', [0, 0.6, 0.051], { group: 'dw_led' }); k.part(root, 'light', [0, 0.8, 0], { light: { group: 'dishwasher', watts: 2 } }); return P;
}
test('dishwasher: programme from start to end, dishes hot and clean, steam', async () => {
  let plate; const k = await kitchen({ dishwasher }), P = washer(k); plate = k.prop('plate', [0.2, 0.02, 0.2], [0, 0.21, -1.2], { mass: 0.5 }); k.build(); k.frames(5); const b = k.one('dishwasher'), g = k.sys.lights.group('dw_led'); let washed = null; k.sys.events.on('washed', (e) => { washed = e; });
  press(k, P.btn_mode); ok(b.program === 'heavy', b.program); press(k, P.btn_mode); ok(b.program === 'quick', b.program); ok(b.prompt({ part: 'btn_start' }) === 'Start quick wash', b.prompt({ part: 'btn_start' })); press(k, P.btn_start); k.seconds(2); ok(b.what === 'fill' && g.level === 1, `${b.what}`); k.seconds(10); ok(b.what === 'wash' && b.speed > 3, `${b.what} ${b.speed}`); const y0 = P.spray_low.rotation.y; k.frames(3); ok(P.spray_low.rotation.y !== y0, 'arm stands');
  k.seconds(25); const T = thermalOf(k.sys).temperature(plate); say('plate', Math.round(T), 'C'); ok(T > 40, 'cold plate'); const n = k.sys.fx.of('puff').length; k.use(P.door); k.seconds(0.6); ok(b.state === 'paused' && k.sys.fx.of('puff').length === n + 1, 'no steam'); ok(b.speed > 0.1 && b.speed < 3.2, `arms coast ${b.speed}`); k.seconds(3); ok(b.speed < 0.2, 'arms stop'); const left = b.remaining; k.use(P.door); k.seconds(4.5); ok(b.state === 'running', b.state); ok(b.remaining <= left, 'goes on');
  let t = 0; while (b.state !== 'idle' && t < 90) { k.seconds(1); t++; } ok(b.finished && washed?.nodes.includes(plate), `finished ${b.finished}`); k.seconds(4); ok(k.heard('beep') >= 5, 'beeps'); k.clean();
});
test('dishwasher: racks and door never meet, start with an open door, cancel', async () => {
  const k = await kitchen({ dishwasher }), P = washer(k); k.build(); k.frames(5); const b = k.one('dishwasher'), J = (n) => k.joint(P[n]); ok(J('rack_low').locked, 'rack locked'); k.use(P.door); k.seconds(3); ok(J('door').value > 80 && !J('rack_low').locked, `door ${J('door').value}`); ok(k.sys.lights.group('dishwasher').level === 1, 'light'); k.use(P.rack_low); k.seconds(2); ok(J('rack_low').value > 0.3, `rack ${J('rack_low').value}`); press(k, P.btn_start); k.seconds(2); ok(b.state === 'waiting', b.state); k.use(P.door); k.seconds(4); near(J('rack_low').value, 0, 0.01, 'rack in'); near(J('door').value, 0, 0.5, 'closed'); ok(b.state === 'running', b.state);
  k.seconds(8); press(k, P.btn_start); ok(b.what === 'drain', `cancel pumps out: ${b.what}`); k.seconds(8); ok(b.state === 'idle' && !b.finished, 'stopped'); k.clean();
});
test('hood: three speeds, draft, light', async () => {
  const k = await kitchen({ hood }), root = k.node('hood', [0, 1.72, -1.2], k.scene, { behavior: 'hood', id: 'hood', group: 'hood_l', air: [0, -0.25, 0.03] }), fan = k.part(root, 'btn_fan', [0.1, 0, 0.2], { joint: 'press', axis: 'z', depth: 0.002, name: 'fan', feel: 'button' }, [0.02, 0.004, 0.02]), light = k.part(root, 'btn_light', [0.15, 0, 0.2], { joint: 'press', axis: 'z', depth: 0.002, name: 'light', feel: 'button' }, [0.02, 0.004, 0.02]); k.build(); k.frames(5);
  const b = k.one('hood'); press(k, fan); k.seconds(3); const low = b.wind, d = k.sys.fx.of('draft')[0]; ok(d.level > 0.2 && d.o.at.y < 1.72, 'draft'); near(d.o.at.z, -0.95, 0.001, 'place'); press(k, fan); press(k, fan); k.seconds(4); ok(b.wind > low * 2.5, `${low} ${b.wind}`); ok(b.prompt({ part: 'btn_fan' }) === 'Switch off fan', 'prompt'); press(k, fan); k.seconds(12); ok(b.wind === 0 && d.level === 0, `off ${b.wind}`); press(k, light); ok(k.sys.lights.group('hood_l').level === 1, 'light'); press(k, light); ok(k.sys.lights.group('hood_l').level === 0, 'light off'); k.clean();
});
function bins(k) {
  const root = k.node('trash', [0, 0, -1.2], k.scene, { behavior: 'trash_pullout' }), P = { root }; k.box('col_top', [0.45, 0.03, 0.6], [0, 0.89, 0], root); const D = (P.drawer = k.part(root, 'drawer', [0, 0.12, 0.29], { joint: 'slide', axis: '-y', min: 0, max: 0.52, name: 'trash pull-out', feel: 'drawer_soft' }, [0.445, 0.74, 0.02], [0, 0.37, 0.01]));
  for (const z of [-0.13, -0.40]) { k.box('col_b', [0.33, 0.006, 0.245], [0, 0.02, z], D); for (const s of [-1, 1]) { k.box('col_s', [0.006, 0.5, 0.245], [s * 0.16, 0.27, z], D); k.box('col_f', [0.33, 0.5, 0.006], [0, 0.27, z + s * 0.12], D); } }
  P.lid = k.part(D, 'lid', [0, 0.53, -0.255], { joint: 'hinge', axis: '-x', min: 0, max: 88, name: 'trash lid', feel: 'lid' }, [0.33, 0.01, 0.245], [0, 0, 0.125]); return P;
}
for (const [mat, bin, z] of [['food', 'trash', -0.13], ['metal', 'recycling', -0.40]]) test(`${mat} goes into the ${bin} bin`, async () => {
  const k = await kitchen({ trash_pullout }), P = bins(k); k.solid('table', [0.5, 0.8, 0.5], [0.9, 0.4, 0.4], 'wood'); const can = k.prop('can', [0.065, 0.1, 0.065], [0.75, 0.8, 0.4], { mat, mass: 0.05 }); k.build(); k.frames(5); k.stand(0.15, 0.25, [0, 0.5, -0.9]); k.sys.grab.take(can); k.seconds(1); const b = k.one('trash_pullout'); ok(k.hands.prompt === (bin === 'trash' ? 'Throw away' : 'Recycle'), k.hands.prompt); k.click('KeyE');
  k.seconds(1.2); say('drawer', k.joint(P.drawer).value.toFixed(2), 'lid', Math.round(k.joint(P.lid).value)); ok(k.joint(P.drawer).value > 0.4, 'drawer'); k.seconds(6); ok(k.sys.grab.held === null, 'still held'); near(k.joint(P.drawer).value, 0, 0.01, 'drawer closed'); near(k.joint(P.lid).value, 0, 1.5, 'lid closed'); const p = P.drawer.worldToLocal(can.getWorldPosition(new THREE.Vector3())); say('in', p.toArray().map((x) => x.toFixed(2)).join(' ')); ok(Math.abs(p.x) < 0.16 && Math.abs(p.z - z) < 0.12 && p.y < 0.3 && p.y > 0, 'missed the bin'); ok(b.bins[bin].length === 1, 'counted'); ok(k.joint(P.lid).locked, 'lid locked'); k.clean();
});
test('trash: too big, by hand, lid falls before the drawer goes in', async () => {
  const k = await kitchen({ trash_pullout }), P = bins(k), box = k.prop('box', [0.5, 0.4, 0.5], [2, 0, 1], { mat: 'cardboard', mass: 1 }); k.build(); k.frames(5); const b = k.one('trash_pullout'); ok(b.prompt({ held: box }) === 'Too big for the bin', b.prompt({ held: box })); k.use(P.drawer); k.seconds(2); ok(k.joint(P.drawer).value > 0.45, 'opens'); k.use(P.lid); k.seconds(1.5); ok(k.joint(P.lid).value > 60, `lid ${k.joint(P.lid).value}`); k.use(P.drawer); k.seconds(3); near(k.joint(P.drawer).value, 0, 0.01, 'closed'); near(k.joint(P.lid).value, 0, 1.5, 'lid'); k.clean();
});
test('nothing breaks without parts and effects', async () => { const k = await kitchen({ dishwasher, hood, trash_pullout }, { fx: false }); for (const n of ['dishwasher', 'hood', 'trash_pullout']) k.node(n, [0, 0, 0], k.scene, { behavior: n }); k.build(); k.seconds(1); k.clean(); });
run();
