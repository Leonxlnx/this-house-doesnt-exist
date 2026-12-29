// The legs: jumping, landing, soft ground, climbing, crawling, pushing. Run: node app/test/body.move.test.mjs [part of a test name]
import { at, bed, chair, cm, door, floor, fmt, jerk, kit, near, ok, run, say, sofa, step, test, trampoline } from './body.kit.mjs';

const G = 9.81;
/** Highest point of the feet over where they started. */
const apex = (k, seconds, fn) => { const y0 = k.p.position.y; let top = 0; k.run(seconds, (t) => { fn?.(t); top = Math.max(top, k.p.position.y - y0); }); return top; };

test('a jump lifts the feet by 0.42 m, after a small dip, with weight in the landing', async () => {
  const k = await kit(); floor(k, 'wood'); k.build(); const { p } = k; p.teleport(at(0, 0, 0), 0, 0); k.run(0.3); const n0 = k.count('footstep');
  k.press('Space'); let up = 0, top = 0; const ys = k.trace(1.6, (t) => { if (!p.grounded && !up) up = t; top = Math.max(top, p.position.y); return p.eye.y; }); const dip = 1.68 - Math.min(...ys.slice(0, 12)), i = ys.indexOf(Math.max(...ys)), low = 1.68 - Math.min(...ys.slice(i));
  say(`feet ${cm(top)}, off the ground after ${fmt(up + 1 / 60, 2)} s, dip before ${cm(dip)}, eye up ${cm(ys[i] - 1.68)}, knees bend ${cm(low)}, largest kink ${cm(jerk(ys))}`); near(top, 0.42, 0.015, 'height'); ok(up > 0.05 && up < 0.13, 'a moment to bend the knees'); ok(dip > 0.03 && dip < 0.12, 'dip'); ok(low > 0.06 && low < 0.18, 'landing'); ok(jerk(ys) < 0.035, 'no cut');
  near(ys.at(-1), 1.68, 0.003, 'stands straight again'); ok(k.count('land') === 1 && k.count('footstep') >= n0 + 2, 'both feet are heard'); ok(k.last('land').mat === 'wood', 'on wood');
});

test('no jumping in the air; a key pressed just before landing counts; a running jump carries', async () => {
  const k = await kit(); floor(k, 'wood'); k.build(); const { p, inp } = k; p.teleport(at(0, 0, 3.5), 0, 0); k.press('Space'); k.run(0.3); ok(!p.grounded, 'in the air'); k.press('Space'); let n = 0, was = p.grounded; k.run(1.5, () => { if (was && !p.grounded) n++; was = p.grounded; }); ok(n === 0, 'no second jump in the air');
  k.press('Space'); k.run(0.56); ok(!p.grounded, 'still falling'); k.press('Space'); n = 0; was = p.grounded; k.run(0.4, () => { if (was && !p.grounded) n++; was = p.grounded; }); ok(n === 1, `the early key counts (${n})`); k.run(1);
  p.teleport(at(0, 0, 3.5), 0, 0); inp.move.y = 1; inp.keys.add('ShiftLeft'); k.run(0.8); near(p.speed, 2.6, 0.06, 'running'); k.press('Space'); k.until(() => !p.grounded); const z0 = p.position.z; let v = 9; k.until(() => p.grounded, 3, () => { if (!p.grounded) v = Math.min(v, Math.hypot(p.velocity.x, p.velocity.z)); }); say(`running jump carries ${fmt(z0 - p.position.z, 2)} m, slowest ${fmt(v, 2)} m/s`); ok(z0 - p.position.z > 1.4 && z0 - p.position.z < 1.9, 'length'); ok(v > 2.4, 'keeps its speed');
  k.stop(); k.run(1); p.teleport(at(0, 0, 0), 0, 0); k.press('Space'); k.until(() => !p.grounded); inp.move.y = 1; const z1 = p.position.z; k.until(() => p.grounded); say(`steering in the air: ${cm(z1 - p.position.z)}`); ok(z1 - p.position.z < 0.5, 'hardly any steering'); k.stop();
  p.teleport(at(0, 0, 0), 0, 0); inp.keys.add('ControlLeft'); k.run(0.5); k.press('Space'); ok(p.grounded, 'not while crouching');
});

test('the deeper the fall, the deeper the knees; a low ceiling stops the head', async () => {
  const k = await kit(); floor(k, 'wood'); const f = k.node('blocks', [0, 0, 0], k.scene, { mat: 'wood' }), hs = [0.36, 0.75, 1.1, 1.8]; hs.forEach((h, i) => k.box('col_' + i, [0.9, h, 0.9], [-3 + i * 2, h / 2, -2], f)); k.box('col_lid', [1, 0.1, 1], [2, 2.0, 2.4], f); k.build(); const { p, inp } = k, bends = [];
  hs.forEach((h, i) => { p.teleport(at(-3 + i * 2, h, -2), Math.PI, 0); k.run(0.2); inp.move.y = 1; k.until(() => !p.grounded); k.until(() => p.grounded); k.stop(); const v = k.last('land').speed, ys = k.trace(2.2), low = 1.68 - Math.min(...ys), over = Math.max(...ys) - 1.68; bends.push(low); say(`from ${fmt(h, 2)} m: ${fmt(v, 1)} m/s, knees ${cm(low)}, back after ${fmt(ys.findLastIndex((y) => Math.abs(y - 1.68) > 0.01) / 60, 2)} s, overshoot ${cm(over)}`); near(v, Math.sqrt(2 * G * h), 0.25, 'speed'); ok(over < 0.01, 'no bouncing'); near(ys.at(-1), 1.68, 0.004, 'straight'); });
  ok(bends.every((b, i) => !i || b > bends[i - 1] * 1.15), 'deeper every time'); ok(bends[3] > 0.33 && bends[3] < 1.0, 'nearly down to the ground from 1.8 m');
  p.teleport(at(2, 0, 2.4), 0, 0); const top = (k.press('Space'), apex(k, 0.9)); say(`under a 1.95 m ceiling: ${cm(top)}`); ok(top < 0.25, 'the head stops'); near(p.position.y, 0, 0.005, 'back on the floor');
});

test('sofa: jumps onto it, sinks in, comes to rest, cushions hop; stepping on it is slow', async () => {
  const k = await kit(); floor(k, 'wood'); sofa(k); const pillow = k.box('pillow', [0.45, 0.14, 0.45], [0.75, 0.535, 0.05], k.scene, { prop: true, mass: 0.5, mat: 'fabric', collider: 'box' }); k.build(); const { p, inp } = k; p.teleport(at(0, 0, 1.6), 0, 0);
  inp.move.y = 1; k.run(0.35); let hop = 0, sink = 0; k.press('Space'); const ys = k.trace(1.0, () => { hop = Math.max(hop, pillow.position.y - 0.535); sink = Math.max(sink, p.legs.give.x); return p.eye.y; }); k.stop(); k.run(1.2);
  say(`on it at z ${fmt(p.position.z, 2)}, y ${fmt(p.position.y, 3)}, sank ${cm(sink)}, pillow hopped ${cm(hop)}, largest kink ${cm(jerk(ys))}`); ok(p.position.y > 0.36 && p.position.y < 0.46, 'stands on the cushion, a little sunk in'); ok(sink > 0.052 && sink < 0.2, 'sinks'); ok(k.sounds('cushion') > 0, 'heard'); ok(jerk(ys) < 0.04, 'no cut');
  const still = k.trace(0.5); ok(Math.max(...still) - Math.min(...still) < 1e-4, 'comes to rest'); hop = sink = 0; k.press('Space'); k.trace(1.4, () => { hop = Math.max(hop, pillow.position.y - 0.535); sink = Math.max(sink, p.legs.give.x); }); say(`jumping on it: sinks ${cm(sink)}, pillow hops ${cm(hop)}`); ok(sink > 0.1 && sink < 0.24, 'sinks deeper'); ok(hop > 0.005 && hop < 0.3, 'the pillow hops'); const x0 = p.position.x; inp.move.x = -1; k.run(0.6); const v = Math.abs(p.position.x - x0) / 0.6; k.stop(); say(`walks on it at ${fmt(v, 2)} m/s`); ok(v < 1.0 && v > 0.3, 'slow on a sofa');
  k.run(0.5); p.yaw = Math.PI; inp.move.y = 1; k.run(1.5); k.stop(); k.run(0.8); near(p.position.y, 0, 0.005, 'steps down in front of it'); near(p.eye.y, 1.68, 0.01, 'and stands');
});

test('bed: more spring than a sofa, creaks, and does not throw anybody through the ceiling', async () => {
  const k = await kit(); floor(k, 'wood'); bed(k); const pillow = k.box('pillow', [0.6, 0.16, 0.4], [0.5, 0.685, -0.7], k.scene, { prop: true, mass: 0.8, mat: 'fabric', collider: 'box' }); k.build(); const { p } = k; p.teleport(at(0, 0.6, 0.1), 0, 0); k.run(1); const rest = p.position.y; say(`stands ${cm(0.6 - rest)} deep`); ok(rest < 0.57 && rest > 0.45, 'sinks in when standing');
  let hop = 0; const tops = []; k.press('Space'); for (let i = 0; i < 6; i++) { k.until(() => !p.grounded); let top = 0; k.until(() => p.grounded, 3, () => { top = Math.max(top, p.position.y - rest); hop = Math.max(hop, pillow.position.y - 0.685); }); tops.push(top); k.until(() => p.legs.give.v <= 0, 3, () => { hop = Math.max(hop, pillow.position.y - 0.685); }); k.press('Space'); }
  say(`jumps ${tops.map((t) => cm(t)).join(', ')}, pillow ${cm(hop)}, creaks ${k.sounds('bed_creak')}`); ok(Math.max(...tops) < 0.78, 'stays under the ceiling'); ok(hop > 0.015, 'pillow hops'); ok(k.sounds('bed_creak') > 2, 'creaks');
});

test('trampoline: grows with good timing, dies down by itself', async () => {
  const k = await kit(); floor(k, 'wood'); trampoline(k); k.build(); const { p } = k; p.teleport(at(0, 0.9, 0), 0, 0); k.run(2.5); const rest = p.position.y; const tops = [];
  k.press('Space'); for (let i = 0; i < 7; i++) { k.until(() => !p.grounded); let top = 0; k.until(() => p.grounded, 3, () => { top = Math.max(top, p.position.y - 0.9); }); tops.push(top); k.until(() => !(p.legs.give.v > 0)); k.press('Space'); }
  say(`well timed: ${tops.map((t) => fmt(t, 2)).join(' ')} m (rest ${fmt(rest, 2)})`); ok(tops[3] > tops[0] * 1.5, 'grows'); ok(Math.max(...tops) < 1.7 && Math.max(...tops) > 1.0, 'high, with a limit');
  const free = []; let up = 0; k.run(12, () => { if (!p.grounded) up = Math.max(up, p.position.y - 0.9); else if (up) { free.push(up); up = 0; } }); say(`then without a key: ${free.map((t) => fmt(t, 2)).join(' ')} m`); ok(free.length > 2 && free.at(-1) < 0.2 && free.every((t, i) => !i || t < free[i - 1] + 0.01), 'dies down'); ok(p.grounded, 'comes to rest');
});

test('climbs: chair and sofa height by a jump, a counter with the hands, nothing without room above', async () => {
  const k = await kit(); floor(k, 'wood'); const w = k.node('kitchen', [0, 0, 0], k.scene, { mat: 'stone' }); k.box('col_counter', [1.2, 0.93, 0.64], [-2.5, 0.465, -2], w); k.box('col_counter2', [1.2, 0.93, 0.64], [0, 0.465, -2], w); k.box('col_upper', [1.2, 0.75, 0.33], [0, 1.75, -2.15], w); k.box('col_tub', [1.5, 0.52, 0.08], [2.5, 0.26, -1.5], w); k.box('col_high', [1.2, 1.3, 0.7], [2.6, 0.65, 2], w); k.box('col_wall', [1.4, 2.4, 0.1], [-2.5, 1.2, 1.6], w); k.box('col_behind', [1.4, 0.9, 0.8], [-2.5, 0.45, 2.05], w); k.build(); const { p, inp } = k;
  p.teleport(at(-2.5, 0, -1.2), 0, 0); inp.move.y = 1; k.run(0.3); k.press('Space'); let T = 0, up = 0; const ys = k.trace(1.6, (t) => { if (p.legs.climb) T += 1 / 60; else if (T && !up) { up = t; k.stop(); } return p.eye.y; }); k.run(0.6); say(`counter: ${fmt(T, 2)} s, stands at y ${fmt(p.position.y, 2)}, z ${fmt(p.position.z, 2)}, eye kink ${cm(jerk(ys))}, step ${cm(step(ys))}`); near(p.position.y, 0.93, 0.005, 'on the counter'); ok(T > 0.6 && T < 1.15, 'takes a moment'); ok(k.count('climb') === 1, 'event'); ok(jerk(ys) < 0.025, 'no cut'); near(p.eye.y, 0.93 + 1.68, 0.01, 'stands');
  p.teleport(at(0, 0, -1.2), 0, 0); inp.move.y = 1; k.run(0.3); k.press('Space'); k.run(1.6); k.stop(); k.run(0.6); say(`under wall cabinets: y ${fmt(p.position.y, 2)}, crouch ${fmt(p.crouch, 2)}`); ok(p.position.y < 0.01 || (p.position.y > 0.9 && p.eye.y < 0.93 + 1.7), 'either no climb or a place with room');
  p.teleport(at(2.6, 0, 1.0), Math.PI, 0); inp.move.y = 1; k.run(0.3); k.press('Space'); k.run(1.5); k.stop(); k.run(0.3); ok(p.position.y < 0.01, `1.3 m is too high (${fmt(p.position.y, 2)})`);
  p.teleport(at(-2.5, 0, 0.9), Math.PI, 0); inp.move.y = 1; k.run(0.6); k.press('Space'); k.run(1.6); k.stop(); k.run(0.4); ok(p.position.z < 1.4 && p.position.y < 0.01, `not through a wall onto a counter behind it (z ${fmt(p.position.z, 2)}, y ${fmt(p.position.y, 2)})`);
  p.teleport(at(2.5, 0, -0.8), 0, 0); inp.move.y = 1; k.run(0.2); k.press('Space'); k.run(1.6); k.stop(); k.run(0.5); say(`over the rim of the tub: z ${fmt(p.position.z, 2)}, y ${fmt(p.position.y, 2)}`); ok(p.position.z < -1.5, 'gets over 0.52 m');
});

test('a jump at a table with a chair in front, and up from a chair onto the table', async () => {
  const k = await kit(); floor(k, 'wood'); const t = k.node('table', [0, 0, -2], k.scene, { mat: 'wood' }); k.box('col_top', [1.8, 0.04, 1.0], [0, 0.73, 0], t); const g = k.box('glass', [0.06, 0.12, 0.06], [0.5, 0.811, -1.9], k.scene, { prop: true, mass: 0.25, mat: 'glass', collider: 'box' }); k.build(); const { p, inp } = k; p.teleport(at(0, 0, -0.9), 0, 0); inp.move.y = 1; k.run(0.2); k.press('Space'); k.run(1.3); k.stop(); k.run(0.6); say(`on the table: y ${fmt(p.position.y, 3)}, glass at y ${fmt(g.position.y, 3)}`); near(p.position.y, 0.75, 0.006, 'on the table'); ok(g.position.y > 0.78, 'the glass is still there');
  k.press('Space'); let hop = 0; k.run(1.2, () => { hop = Math.max(hop, g.position.y - 0.81); }); say(`landing on the table: glass hops ${cm(hop)}`); ok(hop > 0.0005 && hop < 0.05, 'the glass jingles');
  p.yaw = Math.PI; inp.move.y = 1; k.until(() => !(p.position.y > 0.7)); k.until(() => p.grounded); k.stop(); const low = 1.68 - Math.min(...k.trace(1)); say(`down from the table: knees ${cm(low)}`); ok(low > 0.15 && low < 0.45, 'knees');
});

test('crawls under a table on all fours and stands up behind it', async () => {
  const k = await kit(); floor(k, 'wood'); const t = k.node('table', [0, 0, -2], k.scene, { mat: 'wood' }); k.box('col_top', [1.8, 0.06, 1.1], [0, 0.73, 0], t); k.build(); const { p, inp } = k; p.teleport(at(0, 0, -0.6), 0, 0); inp.move.y = 1; k.run(1); ok(p.position.z > -1.3, 'upright: stops at the edge'); inp.keys.add('ControlLeft'); let low = 9; const zs = k.trace(4.6, () => { low = Math.min(low, p.eye.y); return p.position.z; }); say(`crawled to z ${fmt(p.position.z, 2)}, lowest eye ${fmt(low, 2)}, crawl now ${fmt(p.crawl, 2)}`); ok(p.position.z < -3, 'came out behind it'); ok(low < 0.52 && low > 0.4, 'eyes under the table top'); ok(p.crawl === 0, 'off the knees again'); ok(step(zs) < 0.03, 'even');
  k.stop(); k.run(0.8); near(p.eye.y, 1.68, 0.01, 'stands'); p.teleport(at(0, 0, -0.6), 0, 0); inp.move.y = 1; inp.keys.add('ControlLeft'); k.run(2.6); k.stop(); k.run(1); say(`key let go under the table: eye ${fmt(p.eye.y, 2)} at z ${fmt(p.position.z, 2)}`); ok(p.position.z < -1.6 && p.position.z > -2.7, 'is under it'); ok(p.eye.y < 0.55, 'stays down');
});

test('standing on a chair: holds in the middle, tips at the edge', async () => {
  const k = await kit(); floor(k, 'wood'); const c = chair(k); k.build(); const { p, inp } = k; p.teleport(at(0, 0.47, 0), 0, 0); k.run(1.5); say(`stands at y ${fmt(p.position.y, 3)}, chair up ${fmt(k.phys.body(c).rotation().w, 3)}`); near(p.position.y, 0.46, 0.012, 'stands on the seat'); ok(1 - 2 * (c.quaternion.x ** 2 + c.quaternion.z ** 2) > 0.995, 'chair stands');
  p.yaw = Math.PI; inp.keys.add('ShiftLeft'); inp.move.y = 1; let tilt = 1; k.run(1.6, () => { tilt = Math.min(tilt, 1 - 2 * (c.quaternion.x ** 2 + c.quaternion.z ** 2)); }); say(`running off it to the front it tips to ${fmt((Math.acos(Math.max(-1, tilt)) * 180) / Math.PI, 0)} deg and slides ${cm(c.position.length())}, person at y ${fmt(p.position.y, 2)}`); ok(tilt < 0.99 || c.position.length() > 0.03, 'reacts'); ok(p.position.y < 0.01, 'and the person is down');
  const k3 = await kit(); floor(k3, 'wood'); const c3 = chair(k3); k3.build(); k3.p.teleport(at(0, 0.47, 0), Math.PI, 0); k3.run(0.5); k3.inp.move.y = 1; tilt = 1; k3.press('Space'); k3.run(1.4, () => { tilt = Math.min(tilt, 1 - 2 * (c3.quaternion.x ** 2 + c3.quaternion.z ** 2)); }); say(`jumping off it: tips to ${fmt((Math.acos(Math.max(-1, tilt)) * 180) / Math.PI, 0)} deg, slides ${cm(c3.position.length())}`); ok(tilt < 0.98 || c3.position.length() > 0.1, 'the jump kicks it back');
  const k2 = await kit(); floor(k2, 'wood'); const c2 = chair(k2); k2.build(); k2.p.teleport(at(0, 0, 1.1), 0, 0); k2.inp.move.y = 1; k2.run(0.15); k2.press('Space'); k2.run(0.9); k2.stop(); k2.run(1); say(`jumped onto the chair: y ${fmt(k2.p.position.y, 2)}, chair upright ${fmt(1 - 2 * (c2.quaternion.x ** 2 + c2.quaternion.z ** 2), 3)}, moved ${cm(c2.position.length())}`); near(k2.p.position.y, 0.46, 0.02, 'on the chair'); ok(1 - 2 * (c2.quaternion.x ** 2 + c2.quaternion.z ** 2) > 0.98, 'it stands');
});

test('pushing: light things at once, a heavy chair only with E, a ball leaves the foot, a latched door holds', async () => {
  const k = await kit(); floor(k, 'wood'); const arm = k.box('lounge', [0.8, 0.8, 0.8], [0, 0.401, -1.2], k.scene, { prop: true, mass: 14, mat: 'wood', collider: 'box' }), box = k.box('carton', [0.4, 0.3, 0.4], [2, 0.151, -1], k.scene, { prop: true, mass: 1.5, mat: 'plastic', collider: 'box' }), ball = k.ball('ball', 0.11, [-2, 0.1105, -1], { prop: true, mass: 0.4, mat: 'rubber', collider: 'sphere' }), d = door(k); d.position.set(3, 0, 1.5); k.build(); const { p, inp } = k, j = k.sys.joints.of(d); ok(!p.legs.pushing, 'at rest');
  p.teleport(at(0, 0, 0), 0, 0); inp.move.y = 1; k.run(0.6); near(arm.position.z, -1.2, 0.01, 'bumping into it does not move it'); inp.keys.add('KeyE'); k.run(0.2); const z0 = arm.position.z, t0 = k.sys.time; k.run(1.2); const v = (z0 - arm.position.z) / (k.sys.time - t0); say(`14 kg chair with E: ${fmt(v, 2)} m/s, pushing ${p.legs.pushing}, y ${fmt(arm.position.y, 3)}`); ok(v > 0.2 && v < 0.8, 'slides under a real push'); ok(p.legs.pushing, 'effort'); near(arm.position.y, 0.4, 0.02, 'does not tip'); k.stop(); k.run(0.6);
  p.teleport(at(2, 0, 0.4), 0, 0); inp.move.y = 1; k.run(1.5); ok(box.position.z < -1.3, 'a carton gives way'); p.teleport(at(-2, 0, 0.3), 0, 0); k.run(0.8); const vb = -k.phys.body(ball).linvel().z; k.stop(); say(`ball leaves the foot with ${fmt(vb, 2)} m/s`); ok(vb > 1.5 && vb < 4, 'faster than the walker'); ok(k.log.some((l) => l[0] === 'impact' && l[1] === 'rubber'), 'heard');
  p.teleport(at(3.5, 0, 2.6), 0, 0); inp.move.y = 1; k.run(1.5); say(`shut door: ${fmt(j.value, 1)} deg, z ${fmt(p.position.z, 2)}`); ok(p.position.z > 1.6 || j.value > 30, 'holds or opens, never lets anybody through');
  ok(!k.problems.length, k.problems[0]);
});

test('filmed by hand: small, never still at once, exactly still after a while, off means off', async () => {
  const k = await kit(); floor(k, 'wood'); k.build(); const { p, inp } = k, cam = k.sys.camera; p.teleport(at(0, 0, 3), 0, 0); const E = k.THREE.Euler, look = () => new E().setFromQuaternion(cam.quaternion, 'YXZ'), range = (a) => Math.max(...a) - Math.min(...a);
  k.run(0.2); let ys = [], xs = [], rs = []; k.trace(2, () => { const e = look(); ys.push(cam.position.y); xs.push(e.y); rs.push(e.z); }); say(`standing: ${fmt(range(ys) * 1000, 1)} mm up and down, ${fmt((range(xs) * 180) / Math.PI, 2)} deg side to side`); ok(range(ys) > 0.0005 && range(ys) < 0.01, 'breathes'); ok(range(xs) > 0.0005 && range(xs) < 0.02, 'drifts');
  k.run(4.5); if (!p.still) say('not still:', JSON.stringify({ v: p.speed, knee: p.legs.knee, give: p.legs.give, lean: p.lean, s: p.seats.sinkV, g: p.grounded, y: p.position.y })); const a = cam.position.clone(), q = cam.quaternion.clone(); k.run(0.5); ok(a.equals(cam.position) && q.equals(cam.quaternion), 'stops exactly'); ok(p.still, 'says so');
  inp.move.y = 1; k.run(1); ys = []; xs = []; rs = []; k.trace(2, () => { const e = look(); ys.push(cam.position.y); xs.push(e.y); rs.push(e.z); }); say(`walking: ${fmt(range(ys) * 1000, 1)} mm up and down, yaw ${fmt((range(xs) * 180) / Math.PI, 2)} deg, roll ${fmt((range(rs) * 180) / Math.PI, 2)} deg`); ok(range(ys) > 0.01 && range(ys) < 0.05, 'steps'); ok(range(xs) < 0.026 && range(rs) < 0.026, 'never seasick'); k.stop(); k.run(0.5);
  p.yaw += 1; k.run(1 / 60); const lag = p.yaw - look().y; k.run(0.4); say(`fast turn: hand behind by ${fmt((lag * 180) / Math.PI, 0)} deg in the first picture, ${fmt(((p.yaw - look().y) * 180) / Math.PI, 2)} deg after 0.4 s`); ok(Math.abs(p.yaw - look().y) < 0.02, 'has caught up');
  p.handheld = 0; k.run(0.2); inp.move.y = 1; k.run(0.8); xs = []; ys = []; k.trace(1, () => { const e = look(); xs.push(e.y); ys.push(cam.position.y); }); ok(range(xs) < 1e-6 && range(ys) < 1e-6, 'tripod while walking');
});

await run();
