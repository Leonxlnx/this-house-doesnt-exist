// Range and its oven: ignition, flame sizes, pans, thermostat, broiler, display. node app/test/kitchen.range.test.mjs [part of a name]
import { kitchen, suite } from './kitchen.kit.mjs';
import range, { gasAt } from '../src/behaviors/range.js';
import { thermalOf } from '../src/behaviors/kitchen_util.js';

const { test, ok, near, say, run } = suite();
const BX = { l: -0.287, c: 0, r: 0.287 }, BZ = { f: 0.139, r: -0.146 };

export function stove(k) {
  const root = k.node('range', [0, 0, -1.2], k.scene, { behavior: 'range', fuel: 'gas' }), P = { root };
  k.box('body', [0.908, 0.62, 0.62], [0, 0.58, -0.05], root); k.box('col_body', [0.908, 0.25, 0.60], [0, 0.765, -0.01], root); k.box('col_low', [0.908, 0.15, 0.60], [0, 0.1, 0], root); k.box('col_back', [0.908, 0.9, 0.05], [0, 0.45, -0.33], root);
  for (const id of ['fl', 'fc', 'fr', 'rl', 'rc', 'rr']) {
    const at = [BX[id[1]], 0.913, BZ[id[0]]]; P['burner_' + id] = k.part(root, 'burner_' + id, at, { fx: 'flame', ring: 0.047, kw: 5.3, ports: 40 }); k.box('col_grate', [0.26, 0.02, 0.012], [at[0], 0.937, at[2]], root);
    const i = ['fl', 'rl', 'fc', 'rc', 'rr', 'fr'].indexOf(id); P['knob_' + id] = k.part(root, 'knob_' + id, [-0.38 + i * 0.11, 0.82, 0.31], { joint: 'rotary', axis: '-y', min: 0, max: 270, detents: [0, 90], name: id + ' burner', feel: 'knob', burner: 'burner_' + id }, [0.05, 0.05, 0.03], [0, 0, 0.015]);
  }
  P.knob_oven = k.part(root, 'knob_oven', [0.36, 0.82, 0.31], { joint: 'rotary', axis: '-y', min: 0, max: 290, detents: [0, 40, 75, 110, 145, 180, 215, 250, 290], name: 'oven temperature', feel: 'knob', scale: { 200: 40, 500: 250, broil: 290 } }, [0.05, 0.05, 0.03], [0, 0, 0.015]);
  P.door = k.part(root, 'oven_door', [0, 0.2, 0.3], { joint: 'hinge', axis: 'x', min: 0, max: 88, name: 'oven door', feel: 'oven_door' }, [0.9, 0.42, 0.04], [0, 0.21, 0.02]);
  P.btn_light = k.part(root, 'btn_light', [0.44, 0.88, 0.31], { joint: 'press', axis: 'y', depth: 0.0025, name: 'oven light', feel: 'button' }, [0.012, 0.012, 0.004], [0, 0, 0.002]);
  P.element = k.part(root, 'oven_element', [0, 0.6, 0], {}, null); k.box('tile', [0.5, 0.006, 0.4], [0, 0, 0], P.element); k.part(root, 'oven_light', [0.2, 0.55, -0.2], { light: { group: 'range_oven', watts: 5 } });
  for (const i of [1, 2]) P['rack_' + i] = k.part(root, 'rack_' + i, [0, 0.2 + i * 0.12, 0], { joint: 'slide', axis: '-y', min: 0, max: 0.32, name: 'oven rack', feel: 'generic' }, [0.7, 0.009, 0.5], [0, 0, 0]);
  P.display = k.part(root, 'display', [0, 0.88, 0.31], { screen: [0.14, 0.0421] }); return P;
}
const cook = async (more) => { const k = await kitchen({ range }), P = stove(k); more?.(k, P); k.build(); k.frames(5); return [k, P, k.one('range')]; };
const dial = (k, n, deg) => { k.joint(n).set(deg); k.frames(2); };

test('gas curve', () => { ok(gasAt(0) === 0 && gasAt(20) === 0, 'closed'); ok(gasAt(60) === 1 && gasAt(90) === 1, 'high'); ok(gasAt(180) < 0.8 && gasAt(180) > 0.3, `medium ${gasAt(180)}`); near(gasAt(270), 0.16, 0.01, 'low'); for (let a = 90; a < 270; a += 10) ok(gasAt(a + 10) <= gasAt(a) + 1e-9, 'never rises'); });

test('a click lights a burner after some sparks, more clicks turn it down and off', async () => {
  const [k, P, r] = await cook(), b = r.burners[0]; ok(r.prompt({ part: 'knob_fl' }) === 'Light front left burner', r.prompt({ part: 'knob_fl' }));
  k.use(P.knob_fl); k.seconds(0.35); const f = k.sys.fx.of('flame')[0]; ok(f && f.level === 0, 'burns too early'); ok(f.sparks >= 1, 'no spark'); k.seconds(1.2); ok(f.level === 1, `high ${f.level}`); near(k.joint(P.knob_fl).value, 90, 1, 'knob'); say('sparks', f.sparks); const s = f.sparks; k.seconds(1); ok(f.sparks === s, 'sparks after ignition');
  k.use(P.knob_fl); k.seconds(1); ok(f.level > 0.3 && f.level < 0.8, `medium ${f.level}`); k.use(P.knob_fl); k.seconds(1); ok(f.level < 0.2 && f.level > 0.1, `low ${f.level}`); ok(r.prompt({ part: 'knob_fl' }) === 'Turn off front left burner', 'prompt off');
  k.use(P.knob_fl); k.seconds(1.2); ok(f.level === 0 && !b.lit, 'off'); ok(k.sys.fx.of('flame').length === 1, 'only one flame was made'); k.clean();
});

test('the wheel goes through four stops', async () => { const [k, P] = await cook(), j = k.joint(P.knob_fl); k.stand(-0.38, 0, [-0.38, 0.82, -0.88]); const at = []; for (let i = 0; i < 3; i++) { k.frame({ wheel: 1 }); k.seconds(0.9); at.push(Math.round(j.value)); } say(at.join(' ')); near(at[0], 90, 2, 'high'); near(at[1], 180, 3, 'medium'); near(at[2], 270, 3, 'low'); k.clean(); });

test('a pan over the flame gets hot, flattens the flame and cools again', async () => {
  let pan; const [k, P, r] = await cook((k) => { pan = k.prop('pan', [0.24, 0.05, 0.24], [BX.l, 0.9475, -1.2 + BZ.f], { mat: 'metal', mass: 1.4 }); });
  k.seconds(0.5); dial(k, P.knob_fl, 90); k.seconds(2); const f = k.sys.fx.of('flame')[0], T = thermalOf(k.sys); near(f.pan, 0.034, 0.008, 'gap to the pan'); k.seconds(8); const hot = T.temperature(pan); say('pan', Math.round(hot)); ok(hot > 120 && hot < 340, `pan ${hot}`);
  dial(k, P.knob_fl, 0); k.seconds(20); ok(T.temperature(pan) < hot - 15, 'does not cool'); near(f.pan, 0, 0, 'pan forgotten'); k.clean();
});

test('a litre of water boils in half a minute, steams and stays at 100', async () => {
  let pot, liq; const [k, P] = await cook((k) => { pot = k.prop('pot', [0.22, 0.13, 0.22], [BX.r, 0.9475, -1.2 + BZ.f], { mat: 'metal', mass: 1.5 }); });
  liq = k.sys.fx.liquid(pot, { capacity: 3, level: 1 / 3 }); dial(k, P.knob_fr, 90); let t = 0; const T = thermalOf(k.sys); while (T.temperature(pot) < 99.9 && t < 90) { k.seconds(1); t++; } say('boils after', t, 's'); ok(t > 10 && t < 60, `${t} s`); k.seconds(5);
  near(T.temperature(pot), 100, 0.5, 'temperature'); ok(k.sys.fx.of('steam').some((s) => s.rate > 0.5), 'no steam'); ok(liq.bubbles > 0.3, 'no bubbles'); ok(liq.litres < 1 && liq.litres > 0.9, `litres ${liq.litres}`); k.clean();
});

test('an egg sizzles in a hot pan', async () => {
  let egg; const [k, P, r] = await cook((k) => { k.prop('pan', [0.24, 0.02, 0.24], [BX.l, 0.9475, -1.2 + BZ.f], { mat: 'metal', mass: 1.2 }); egg = k.prop('egg', [0.08, 0.012, 0.08], [BX.l, 0.969, -1.2 + BZ.f], { mat: 'food', mass: 0.05 }); });
  dial(k, P.knob_fl, 90); k.seconds(14); ok(r.burners[0].food === 1, 'food not seen'); ok(r.burners[0].sizzle?.gain > 0.05, `gain ${r.burners[0].sizzle?.gain}`); ok(thermalOf(k.sys).temperature(egg) > 60, 'egg is cold'); k.clean();
});

test('oven: clock, preheat, beeps, thermostat, broiler, light', async () => {
  const [k, P, r] = await cook(); ok(r.led.face.main === '4:07', r.led.face.main); k.use(P.knob_oven); k.seconds(0.8); near(k.joint(P.knob_oven).value, 145, 1.5, 'knob at 350'); ok(r.led.face.main === '350' && r.led.face.unit === '°F', r.led.face.main); k.seconds(4); const first = +r.led.face.main; ok(first < 200, `rising: ${first}`); ok(r.led.face.left[1] === 'Preheating', 'word');
  let t = 0; while (!r.oven.ready && t < 200) { k.seconds(1); t++; } say('350 after', t + 5, 's'); ok(t > 30 && t < 110, `${t} s`); k.seconds(2); ok(k.heard('beep') === 3, `beeps ${k.heard('beep')}`); ok(r.led.face.main === '350', 'shows the setting'); let lo = 1e9, hi = 0; k.seconds(60, () => { lo = Math.min(lo, r.oven.T); hi = Math.max(hi, r.oven.T); }); say('holds', Math.round(lo), 'to', Math.round(hi), 'C'); ok(hi - lo < 14 && lo > 165 && hi < 188, `${lo} ${hi}`);
  dial(k, P.knob_oven, 290); k.seconds(1); ok(r.led.face.main === 'HI' && r.led.face.left[0] === 'Broil', 'broil'); ok(k.sys.fx.of('heat')[0]?.level === 1, 'no glow');
  const g = k.sys.lights.group('range_oven'); ok(g.level === 0, 'lamp is on'); k.hands.press(P.btn_light); k.seconds(0.5); ok(g.level === 1, 'button'); k.hands.press(P.btn_light); k.seconds(0.5); ok(g.level === 0, 'button off'); g.set(1); k.frames(2); ok(g.level === 0, 'evening switches the oven lamp on');
  const T0 = r.oven.T; dial(k, P.knob_oven, 0); k.use(P.door); k.seconds(2.5); ok(g.level === 1, 'door lamp'); ok(k.joint(P.door).value > 60, 'door'); k.seconds(15); ok(r.oven.T < T0 * 0.7, `open door cools: ${T0} ${r.oven.T}`); ok(r.led.face.main.startsWith('4:'), 'clock again'); k.clean();
});

test('racks go in before the door closes, food on a rack gets hot', async () => {
  let pie; const [k, P, r] = await cook((k) => { pie = k.prop('pie', [0.2, 0.05, 0.2], [0, 0.33, -1.2], { mat: 'food', mass: 0.6 }); });
  k.use(P.door); k.seconds(2.5); k.joint(P.rack_2).target(0.3); k.seconds(1); ok(k.joint(P.rack_2).value > 0.25, 'rack out'); k.use(P.door); k.seconds(4); near(k.joint(P.rack_2).value, 0, 0.01, 'rack in'); near(k.joint(P.door).value, 0, 1, 'door shut');
  dial(k, P.knob_oven, 145); k.seconds(100); const T = thermalOf(k.sys).temperature(pie); say('pie', Math.round(T), 'C'); ok(T > 60, 'cold pie'); k.clean();
});

test('nothing breaks without effects, screens and parts', async () => { const k = await kitchen({ range }, { fx: false }); const root = k.node('range', [0, 0, 0], k.scene, { behavior: 'range' }); k.part(root, 'burner_fl', [0, 0.9, 0]); k.build(); k.seconds(1); k.clean(); });

run();
