// The audio engine in Node: the real house plan, the real DSP on the main thread, a stand-in for WebAudio. Part of audio.test.mjs.
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { createAudio } from '../src/audio/index.js';
import { housePlan } from '../src/world/plan.js';
import { MockContext, reach, settle } from './audio.mock.mjs';
import { mapLevel } from '../src/audio/engine/voices.js';

const H = JSON.parse(readFileSync(new URL('../../spec/house.json', import.meta.url), 'utf8')), dB = (x) => 20 * Math.log10(Math.max(1e-9, x));

/** sys as far as the audio needs it, plus helpers. */
export async function stage({ time = 'afternoon' } = {}) {
  const listeners = new Map(), problems = [], ctx = new MockContext(), camera = new THREE.PerspectiveCamera(65, 1.6, 0.02, 500), doors = [];
  const sys = {
    THREE, camera, time: 0, dt: 1 / 60, shot: false, world: { plan: housePlan(H) }, joints: { all: doors }, physics: null, state: new Map([['volume', 1]]), report: (w, e) => problems.push(`${w}: ${e?.message ?? e}`),
    events: { on(n, f) { (listeners.get(n) ?? listeners.set(n, new Set()).get(n)).add(f); return () => listeners.get(n).delete(f); }, emit(n, d) { listeners.get(n)?.forEach((f) => f(d)); } },
  };
  // a leaf for every door of the plan
  for (const p of sys.world.plan.portals) if (p.door) { const node = new THREE.Object3D(); node.userData = { id: p.door }; doors.push({ kind: 'hinge', node, feel: { name: 'door_int' }, hs: { joint: 'hinge' }, open01: 0 }); }
  const audio = await createAudio(sys, { context: ctx, worker: null, samples: {}, urls: {} }); sys.audio = audio;
  const k = {
    sys, ctx, audio, problems, door: (id) => doors.find((d) => d.node.userData.id === id),
    /** Puts the listener at a place of house.json (x, y north, height) and lets the engine notice. */
    async stand(x, y, z, look = [0, 0, -1]) { camera.position.set(x, z, -y); camera.lookAt(x + look[0], z + look[1], -y + look[2]); camera.updateMatrixWorld(true); await k.run(0.4); },
    at: (x, y, z) => new THREE.Vector3(x, z, -y),
    async run(seconds) { for (let t = 0; t < seconds; t += 1 / 30) { sys.time += 1 / 30; audio.update(1 / 30); ctx.tick(1 / 30); if (audio.bank.busy) await new Promise((r) => setTimeout(r, 0)); } },
    /** Renders these names now, so that a play answers at once. */
    async have(...names) { for (const n of names) { const s = audio.names().includes(n); if (!s) throw new Error(n); } for (const n of names) { const kind = (await import('../src/audio/catalog.js')).CATALOG[n]; if (kind.kind === 'loop') await new Promise((r) => audio.bank.when(`loop/${n}`, { k: 'loop', name: n }, r, -9)); else for (let v = 0; v < kind.n; v++) await new Promise((r) => audio.bank.when(`once/${n}/${v}`, { k: 'once', name: n, v }, r, -9)); } },
    /** Sources that play buffers of this key. */
    playing: (re) => [...ctx.playing].filter((s) => [...audio.bank.store].some(([key, e]) => re.test(key) && e.buffer && e.buffer === s.buffer)),
    /** Level at the ear in dBFS(A) of the newest source of this key. */
    level(re) { const s = k.playing(re).at(-1); if (!s) return null; const e = [...audio.bank.store].find(([key, x]) => re.test(key) && x.buffer === s.buffer)[1], r = reach(s, ctx); return { db: dB(r.g) + e.laf, ...r, rate: s.playbackRate.value, source: s }; },
  };
  sys.events.emit('time', { preset: time }); await k.run(0.1); return k;
}

export async function run({ ok, between, part }) {
  if (part('engine')) {
    const k = await stage(), { audio, ctx, sys } = k; sys.events.emit('ready', {}); await k.stand(2.5, 9, 1.6);   // kitchen
    ok('mix is there', audio.stats().state === 'running'); ok('kitchen is one space with living room', audio.space.zoneOf.get('f1_kitchen') === audio.space.zoneOf.get('f1_living') && audio.space.zone === audio.space.zoneOf.get('f1_kitchen')); ok('study is its own space', audio.space.zoneOf.get('f1_study') !== audio.space.zone);
    const verb = audio.mix.verbs[audio.mix.active].v; await new Promise((r) => setTimeout(r, 300)); await k.run(0.2); ok('reverberation is set', !!audio.mix.verbs[audio.mix.active].v.buffer, verb.kind);
    await k.have('latch_door', 'cabinet_close', 'water_stream', 'fridge_hum', 'gas_flame', 'dryer', 'beep', 'doorbell_chime', 'slide_wood');

    // levels: the caller's typical gain gives the level of the catalogue at one metre
    const lvl = async (name, x, y, z, gain) => { const h = audio.play(name, { at: k.at(x, y, z), gain }); const l = k.level(new RegExp(`^once/${name}/`)); ok(name + ' plays', !!l && h.playing); await k.run(0.5); h.stop(0.01); await k.run(2.5); return l; };
    const near = await lvl('cabinet_close', 3.5, 9, 1.6, 0.3); between('cabinet at 1 m', near.db, mapLevel(54) - 0.5, mapLevel(54) + 0.5, ' dBFS'); between('no occlusion in the same room', near.cut, 19000, 20001, 'Hz');
    const far = await lvl('cabinet_close', 6.5, 9, 1.6, 0.3); between('four metres are 12 dB less', near.db - far.db, 11, 13, 'dB'); const loud = await lvl('cabinet_close', 3.5, 9, 1.6, 0.6); between('twice the gain is 6 dB in the real thing, 3.9 dB after squeezing the range', loud.db - near.db, 3.5, 4.3, 'dB'); between('reverberation of the kitchen against direct sound at 1 m', dB(near.send / near.g), -8, 6, 'dB');
    const point = audio.play('beep', { at: [3.5, 1.6, -9] }), node = new THREE.Object3D(); node.position.set(3.5, 1.6, -9); node.updateMatrixWorld(true); ok('places can be arrays', point.playing); ok('places can be nodes', audio.play('beep', { at: node }).playing); ok('places can be missing', audio.play('beep').playing); await k.run(1);

    // unknown names, foolish numbers
    const warn = console.warn; let warned = 0; console.warn = () => warned++; const u = audio.play('no_such_thing', {}); audio.play('no_such_thing'); const ul = audio.loop('neither_this', { gain: 1 }); ul.gain = 0.5; ul.rate = 2; ul.stop(); u.stop(); console.warn = warn; ok('unknown names are harmless and reported once', !u.playing && warned === 2, warned);
    const odd = audio.loop('fridge_hum', { at: k.at(3, 9, 1), gain: 0.5 }); odd.gain = NaN; odd.rate = NaN; await k.run(0.2); ok('NaN is taken as silence', odd.gain === 0 && odd.rate === 1); odd.stop(); audio.setVolume(3); ok('volume is clamped', audio.volume === 1);

    // loops: nodes only while they can be heard
    const w = audio.loop('water_stream', { at: k.at(0.5, 8, 1.1), gain: 0 }); await k.run(0.3); ok('a silent loop costs nothing', k.playing(/^loop\/water_stream/).length === 0); w.gain = 0.6; await k.run(0.3); const wl = k.level(/^loop\/water_stream/); between('tap at 2.3 m', wl.db, mapLevel(60) - 9.5, mapLevel(60) - 6, ' dBFS'); w.rate = 1.2; await k.run(0.2); between('rate follows', k.level(/^loop\/water_stream/).rate, 1.19, 1.21);
    await k.stand(3, 1.5, 1.6); const ws = k.level(/^loop\/water_stream/); ok('tap in the study with the door closed is faint', !ws || ws.db < wl.db - 14, ws?.db); if (ws) between('and dull', ws.cut, 200, 1500, 'Hz'); k.door('door_study').open01 = 1; await k.run(0.6); const wo = k.level(/^loop\/water_stream/); ok('an open door lets it in', wo && wo.db > (ws?.db ?? -80) + 6 && wo.cut > 5000, `${ws?.db} -> ${wo?.db} ${wo?.cut}`); k.door('door_study').open01 = 0;
    await k.stand(12, 80, 1.6); await k.run(0.5); ok('far away the loop sleeps', !w.path); await k.stand(2.5, 9, 1.6); await k.run(0.5); ok('and wakes again', !!w.path); w.stop(); await k.run(0.6); ok('stopped loops are gone', !audio.mix.loops.has(w) && k.playing(/^loop\/water_stream/).length === 0);

    // limits
    const many = Array.from({ length: 40 }, (_, i) => audio.loop('gas_flame', { at: k.at(2 + (i % 8) * 0.3, 8 + i * 0.05, 1), gain: 0.5 })); await k.run(2.2); ok('at most 21 loops sound', audio.stats().loops <= 21, audio.stats().loops); many.forEach((m) => m.stop()); await k.run(0.6);
    for (let i = 0; i < 120; i++) audio.play('beep', { at: k.at(2.5, 8.5, 1.5) }); ok('at most 44 single sounds', audio.mix.once.size <= 44, audio.mix.once.size); await k.run(1.5); ok('all of them end', audio.mix.once.size === 0, audio.mix.once.size);
    const before = ctx.nodes.size; for (let i = 0; i < 30; i++) audio.play('beep', { at: k.at(2.5, 8.5, 1.5) }); await k.run(2); ok('nodes are released', ctx.nodes.size <= before + 2, `${before} -> ${ctx.nodes.size}`);

    // footsteps, hits, building blocks
    await new Promise((r) => audio.bank.when('step/stone/5', { k: 'step', floor: 'stone', v: 5 }, r, -9)); await settle(audio.bank, 200); for (let i = 0; i < 4; i++) { sys.events.emit('footstep', { mat: 'wood', position: k.at(2.5, 9, 0), gain: 1, speed: 1.3 }); await k.run(0.4); } ok('footsteps sound', ctx.total > 0); sys.events.emit('footstep', { mat: 'wood', position: [2.5, 0, -9], gain: 1, speed: 1.3 }); const st = k.level(/^step\/wood/); between('step on wood under the ear', st?.db ?? -99, mapLevel(52) - 9, mapLevel(52) - 0.5, ' dBFS'); await k.run(1);
    audio.impact('ceramic', 'stone', 0.35 * 0.4, k.at(3.5, 9, 0.93)); for (let i = 0; i < 40 && !k.level(/^impact\/ceramic/); i++) await new Promise((r) => setTimeout(r, 10)); const im = k.level(/^impact\/ceramic/); ok('mug on stone sounds', !!im); if (im) between('mug on stone, 1.2 m', im.db, -34, -12, ' dBFS'); await k.run(2);
    const t = audio.tone({ at: k.at(3.5, 9, 1.6), freq: 1000, db: 56, hold: Infinity }); const osc = [...ctx.playing].find((s) => s.kind === 'osc'); ok('tone sounds', !!osc); t.freq = 500; ok('tone can be tuned', Math.abs(osc.frequency.value - 500) < 1); t.stop(); await k.run(1); ok('tone ends', ![...ctx.playing].some((s) => s.kind === 'osc')); audio.tone({ freq: 800, partials: [1, 0.4, 0.2], glide: 300, hold: 0.05 }); await k.run(1); ok('short tone ends by itself', ![...ctx.playing].some((s) => s.kind === 'osc'));
    const nz = audio.noise({ at: k.at(3.5, 9, 1.6), color: 'pink', gain: 0.5 }); for (let i = 0; i < 100 && !nz.path; i++) { await new Promise((r) => setTimeout(r, 10)); await k.run(0.05); } ok('noise sounds', !!nz.path); nz.stop();

    // piano
    await k.stand(1.7, 3.3, 1.5); const P = audio.piano; P.prepare(-5); const seen = (m) => k.level(new RegExp(`^piano/${m}`)); for (const a of P.anchors.filter((x) => Math.abs(x.midi - 60) < 5)) for (const l of a.layers) await new Promise((r) => audio.bank.when(l.key, l.job, r, -9));
    const n = P.note(60, 0.6, { at: k.at(1.5, 4.2, 1) }); ok('a note sounds', !!n.voice); const nl = k.level(/^piano\/\d+\/m/); between('middle C at a metre', nl.db, mapLevel(64), mapLevel(88), ' dBFS'); between('right pitch', nl.rate, 2 ** (-2.1 / 12), 2 ** (2.1 / 12)); const soft = P.note(62, 0.2, { at: k.at(1.5, 4.2, 1) }); between('soft notes are softer', nl.db - k.level(/^piano\/\d+\/m/).db, 6, 26, 'dB'); n.release(); soft.release(); await k.run(1); ok('released notes stop', k.playing(/^piano\/\d+\/m/).length === 0);
    P.setPedal(1); const s = P.note(64, 0.6, { at: k.at(1.5, 4.2, 1) }); s.release(); await k.run(0.5); ok('the pedal holds', k.playing(/^piano\/\d+\/m/).length === 1); P.setPedal(0); await k.run(1); ok('until it is let go', k.playing(/^piano\/\d+\/m/).length === 0); void seen;
    ok('nothing was reported', k.problems.length === 0, k.problems.join('; '));
  }
  if (part('house')) {
    const k = await stage(), { audio, sys } = k; const T = {};
    await k.have('dryer', 'doorbell_chime', 'cabinet_close', 'dishwasher', 'leaves', 'birds', 'street', 'mower', 'room_tone', 'crickets', 'car_door_close');
    // walk through every room: the engine must always know where it is
    for (const r of H.rooms) { const x = (r.x[0] + r.x[1]) / 2, y = (r.y[0] + r.y[1]) / 2; await k.stand(x, y, H.levels[r.level].floor + 1.6); ok('zone of ' + r.id, audio.space.zone === audio.space.zoneOf.get(r.id), audio.space.zone); T[r.id] = { rt: audio.space.here.ac.rt[1], out: audio.space.outdoors.gain }; }
    between('closets are dead', T.f2_closet.rt, 0.05, 0.3, 's'); between('bathroom rings', T.f2_primary_bath.rt, 0.5, 1.4, 's');
    // the dryer from everywhere: loud in the laundry, a murmur in the mudroom hall, nearly nothing in the bedroom upstairs
    const d = audio.loop('dryer', { at: k.at(15, 1, 0.5), gain: 0.5 }), hear = async (x, y, z) => { await k.stand(x, y, z); await k.run(0.4); return k.level(/^loop\/dryer/); };
    const l0 = await hear(13, 1.2, 1.6), l1 = await hear(13, 3.8, 1.6), l2 = await hear(3, 9, 1.6), l3 = await hear(3, 9, 5); ok('dryer: laundry > hall > kitchen > bedroom', l0 && l1 && l0.db > l1.db + 12 && l1.db > (l2?.db ?? -90) && (l2?.db ?? -90) >= (l3?.db ?? -90), [l0, l1, l2, l3].map((l) => l?.db.toFixed(1)).join(' ')); ok('through the door it is dull', l1.cut < 2000, l1.cut); k.door('door_laundry').open01 = 1; const l4 = await hear(13, 3.8, 1.6); between('opening the laundry door', l4.db - l1.db, 8, 22, 'dB'); d.stop(); k.door('door_laundry').open01 = 0;
    // through an open doorway a thing is heard where it is, next to it from the doorway
    k.door('door_study').open01 = 1; await k.stand(3.2, 2.8, 1.6); audio.play('cabinet_close', { at: k.at(5.8, 2.8, 1.6), gain: 0.3 }); const s1 = k.level(/^once\/cabinet_close/); ok('straight through a doorway: nothing in the way', s1 && s1.cut > 19000, s1?.cut); await k.run(1); await k.stand(4.2, 0.4, 1.6); audio.play('cabinet_close', { at: k.at(5.8, 4.4, 1.2), gain: 0.5 }); const s2 = k.level(/^once\/cabinet_close/); const pan = s2 && [...s2.source.outs][0]; ok('round the corner it comes from the doorway', !!pan && s2.dist < 2.8, s2?.dist); await k.run(1); k.door('door_study').open01 = 0;
    // outdoors
    const bedLevel = (n) => { const b = audio.ambience.beds.get(n); return b?.gain ? b.gain.gain.value : 0; }; await k.stand(8, -8, 1.6); await k.run(2); ok('outside: all around', audio.ambience.open.gain.value === 1 && audio.ambience.gap.gain.value === 0); ok('birds sing', bedLevel('birds') > 0); ok('no crickets in the afternoon', bedLevel('crickets') === 0); ok('no room tone', bedLevel('room_tone') === 0);
    await k.stand(3, 9, 5); await k.run(2); const shut = audio.ambience.gap.gain.value; ok('inside: through the window, dull', audio.ambience.open.gain.value === 0 && shut > 0 && shut < 0.2 && audio.ambience.lp.frequency.value < 1500, `${shut} ${audio.ambience.lp.frequency.value}`); ok('room tone inside', bedLevel('room_tone') > 0); await k.stand(8, 10, 1.6); await k.run(1); const g0 = audio.ambience.gap.gain.value; const patio = k.door('door_patio'); patio.hs.joint = 'slide'; patio.open01 = 1; await k.run(2); const g1 = audio.ambience.gap.gain.value; between('patio door open', dB(g1 / g0), 5, 25, 'dB'); patio.open01 = 0;
    sys.events.emit('time', { preset: 'night' }); await k.run(1); ok('crickets at night', bedLevel('crickets') > 0 && bedLevel('birds') === 0);
    // the chime is heard in the whole house, weakest behind doors
    const chime = async (x, y, z) => { await k.stand(x, y, z); const h = audio.play('doorbell_chime', { at: k.at(6.5, 3, 2.6), gain: 0.9 }), l = k.level(/^once\/doorbell_chime/); h.stop(0.01); await k.run(0.3); return l; }; const c0 = await chime(6.5, 2, 1.6), c1 = await chime(14, 9, 5); ok('chime upstairs behind a door is still heard', c1 && c1.db > -75 && c0.db > c1.db + 10, `${c0?.db} ${c1?.db}`);
    ok('nothing was reported', k.problems.length === 0, k.problems.join('; '));
    console.log('  reverberation', Object.entries(T).map(([r, v]) => `${r} ${v.rt.toFixed(2)}`).join(', '));
  }
  if (part('contacts')) {        // the real physics engine makes the hits, the sliding and the rolling
    const { kit, floor } = await import('./physics.lib.mjs'), k = await kit(), ctx = new MockContext(); const audio = await createAudio(k.sys, { context: ctx, worker: null, samples: {}, urls: {} }); k.sys.audio = audio; k.sys.physics = k.phys; k.sys.camera.position.set(0, 1.5, 1.5); k.sys.camera.updateMatrixWorld(true);
    let n = 0; k.hooks.push(() => { if (n++ & 1) { audio.update(1 / 60); ctx.tick(1 / 60); } }); const names = ['slide_wood', 'roll_wood', 'roll_hard', 'slide_ceramic', 'slide_hard']; for (const m of names) await new Promise((r) => audio.bank.when('loop/' + m, { k: 'loop', name: m }, r, -9));
    floor(k, 'wood'); const box = k.box('crate', [0.2, 0.1, 0.2], [0, 0.051, 0], k.scene, { prop: true, mass: 1.2, mat: 'wood', collider: 'hull' }), mug = k.lathe('mug', [[0, 0], [0.04, 0], [0.04, 0.09], [0.036, 0.09], [0.036, 0.005], [0, 0.005]], [1.2, 0.5, 0], { prop: true, mass: 0.35, mat: 'ceramic', collider: 'hull' }), ball = k.ball('ball', 0.04, [-1, 0.041, 0], { prop: true, mass: 0.1, mat: 'wood', collider: 'sphere' }); k.start();
    const heard = []; const real = audio.contacts.impact.bind(audio.contacts); audio.contacts.impact = (a, b, j, p, i) => { heard.push([a, b, j]); real(a, b, j, p, i); }; k.run(1.2); const mugHit = heard.filter((h) => h.includes('ceramic')); ok('a falling mug is heard', mugHit.length >= 1, JSON.stringify(heard.slice(0, 5))); between('with a plausible number of hits', mugHit.length, 1, 25); ok('its own buffer is asked for', [...audio.bank.store.keys()].some((x) => x.startsWith('impact/ceramic/'))); ok('resting things are silent', audio.contacts.slides.size === 0, audio.contacts.slides.size);
    const gains = () => [...audio.contacts.slides.values()].map((q) => [q.name, q.h.gain, q.h.rate]); const top = {}; const watch = () => { for (const [m, g, r] of gains()) if (g > (top[m]?.g ?? 0)) top[m] = { g, r }; };
    k.phys.body(box).setLinvel({ x: 1.4, y: 0, z: 0 }, true); k.run(0.25, watch); ok('a pushed box scrapes', top.slide_wood?.g > 0.15, JSON.stringify(top)); const fast = top.slide_wood?.g ?? 0; k.run(1.5); ok('and is silent when it has stopped', audio.contacts.slides.size === 0, JSON.stringify(gains())); delete top.slide_wood; k.phys.body(box).setLinvel({ x: 0.5, y: 0, z: 0 }, true); k.run(0.15, watch); ok('slower is quieter', (top.slide_wood?.g ?? 0) < fast * 0.8, `${top.slide_wood?.g} against ${fast}`); k.run(1);
    for (const m in top) delete top[m]; k.phys.body(ball).setLinvel({ x: 0, y: 0, z: 0.8 }, true); k.phys.body(ball).setAngvel({ x: 20, y: 0, z: 0 }, true); k.run(0.4, watch); ok('a rolling ball rolls', top.roll_wood?.g > 0.03, JSON.stringify(top)); ok('physics reported nothing', k.problems.length === 0, k.problems.join('; '));
  }
}
