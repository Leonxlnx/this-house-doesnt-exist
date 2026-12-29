// The whole chain with the real effects: fill a pot at the tap, carry it to the range, boil it, lid, pour it out. node app/test/kitchen.cook.test.mjs [part of a name]
import { THREE, kitchen, suite } from './kitchen.kit.mjs';
import faucet from '../src/behaviors/faucet.js';
import range from '../src/behaviors/range.js';
import hood from '../src/behaviors/hood.js';
import cookpot from '../src/behaviors/cookpot.js';
import { thermalOf } from '../src/behaviors/kitchen_util.js';

const { test, ok, near, say, run } = suite();
const POT = [[0, 0], [0.1, 0], [0.105, 0.12], [0.102, 0.12], [0.098, 0.004], [0, 0.004]], C = { capacity: 3.6, inner: [0.098, 0.102, 0.115], base: 0.004, content: 'water' };
async function scene(level = 0) {
  const k = await kitchen({ faucet, range, hood, cookpot }, { fx: 'real' }), P = {}; k.solid('counter', [0.8, 0.9, 0.6], [-1, 0.45, -1], 'stone'); const R = k.node('range', [0, 0, -1], k.scene, { behavior: 'range' }); k.box('col_body', [0.9, 0.9, 0.6], [0, 0.45, 0], R);
  P.burner = k.part(R, 'burner_fl', [-0.2, 0.913, 0], { fx: 'flame', ring: 0.047, kw: 5.3, ports: 40 }); for (const [x, z, w, d] of [[-0.2, 0.05, 0.24, 0.012], [-0.2, -0.05, 0.24, 0.012]]) k.box('col_grate', [w, 0.02, d], [x, 0.937, z], R); P.knob = k.part(R, 'knob_fl', [-0.2, 0.82, 0.31], { joint: 'rotary', axis: '-y', min: 0, max: 270, detents: [0, 90], name: 'burner', feel: 'knob' }, [0.05, 0.05, 0.03]);
  const F = k.node('faucet', [-1, 0.9, -1.2], k.scene, { behavior: 'faucet', kind: 'kitchen' }); P.lever = k.part(F, 'lever', [0.05, 0.08, 0], { joint: 'rotary', axis: 'y', min: 0, max: 28, name: 'faucet', feel: 'faucet_lever' }, [0.014, 0.085, 0.014], [0, 0.06, 0]); P.outlet = k.part(F, 'outlet', [0, 0.3, 0.2], { fx: 'water_outlet', radius: 0.008 });
  P.pot = k.lathe('pot', POT, [-0.2, 0.948, -1], { prop: true, mass: 1.4, mat: 'metal', behavior: 'cookpot', container: { ...C, level } }); P.lid = k.lathe('lid', [[0, 0], [0.108, 0], [0.108, 0.006], [0.02, 0.02], [0, 0.02]], [0.6, 0.0, 0.5], { prop: true, mass: 0.4, mat: 'metal', lid_for: 'pot' }); k.build(); k.seconds(0.5); return [k, P, k.one('cookpot')];
}
test('a pot under the tap fills', async () => { const [k, P, c] = await scene(); ok(!c.liquid, 'empty pots are free'); k.phys.place(P.pot, { x: -1, y: 0.901, z: -1 }); c.fill(); k.seconds(0.3); k.joint(P.lever).set(28); k.seconds(9); say('litres', c.liquid.litres.toFixed(2)); near(c.liquid.litres, 1.0, 0.12, 'litres'); k.clean(); });
test('boils, bubbles, steams; with a lid less steam and a rattle; pan gap', async () => {
  const [k, P, c] = await scene(0.4), T = thermalOf(k.sys); k.joint(P.knob).set(90); let t = 0; while (T.temperature(P.pot) < 99.9 && t < 120) { k.seconds(1); t++; } say('1.4 litres boil after', t, 's'); ok(t > 20 && t < 90, `${t}`); k.seconds(4); const h = T.hot.get(P.pot), open = h.steam.rate; ok(open > 0.8, `steam ${open}`); ok(c.liquid.bubbles > 0.3, `bubbles ${c.liquid.bubbles}`); near(k.one('range').burners[0].flame.pan, 0.034, 0.01, 'gap');
  k.phys.place(P.lid, { x: -0.2, y: 1.072, z: -1 }); k.seconds(3); ok(c.lid === P.lid, 'lid not seen'); ok(h.steam.rate < open * 0.5, `lid lets steam out ${h.steam.rate}`); ok(k.heard('lid_rattle') > 3, `rattle ${k.heard('lid_rattle')}`); const p = P.lid.getWorldPosition(new THREE.Vector3()); ok(Math.hypot(p.x + 0.2, p.z + 1) < 0.03 && p.y > 1.05, `lid walked away ${p.toArray()}`); k.joint(P.knob).set(0); k.seconds(3); ok(c.boil < 0.1 || T.temperature(P.pot) < 100, 'boils without fire'); k.clean();
});
test('boils dry', async () => { const [k, P, c] = await scene(0.05); k.joint(P.knob).set(90); k.seconds(60); say('left', (c.liquid.litres * 1000).toFixed(0), 'ml', 'pot', Math.round(thermalOf(k.sys).temperature(P.pot)), 'C'); ok(c.liquid.litres < 0.1, 'nothing evaporates'); k.clean(); });
test('poured out with the right button', async () => { const [k, P, c] = await scene(0.5); k.stand(0, 0.3, [-0.2, 1, -1]); k.sys.grab.take(P.pot); k.seconds(1); const l = c.liquid.litres; k.down('Mouse2'); k.seconds(3); say('angle', Math.round(c.angle), 'left', c.liquid.litres.toFixed(2)); ok(c.liquid.litres < l * 0.5, `pours ${l} ${c.liquid.litres}`); k.up('Mouse2'); k.seconds(1); ok(c.angle === 0 && k.sys.grab.held === P.pot, 'upright and still held'); k.clean(); });
run();
