// Sound measured as numbers. Nobody listened to any of this.
// node app/test/audio.test.mjs [once|loops|physics|rooms|piano|samples|engine|house|contacts] (all parts without an argument)
import * as C from '../src/audio/dsp/core.js';
import { once, ONCE } from '../src/audio/dsp/mechanisms.js';
import { loop, LOOPS } from '../src/audio/dsp/loops.js';
import { impact, hit, contactTime, SOUND, SIZES, TAUS, modes } from '../src/audio/dsp/impact.js';
import { step, FLOORS } from '../src/audio/dsp/steps.js';
import { acoustics, response, measureRt, SOFTNESS } from '../src/audio/dsp/rooms.js';
import * as P from '../src/audio/dsp/piano.js';
import { CATALOG, ALIASES, lookup, floorOf } from '../src/audio/catalog.js';
import { mapLevel, levelGain } from '../src/audio/engine/voices.js';

const parts = process.argv.slice(2), want = (p) => !parts.length || parts.includes(p); let good = 0; const bad = [];
const ok = (name, v, info = '') => { if (v) good++; else { bad.push(name); console.log('FAIL', name, info); } };
const between = (name, x, a, b, unit = '') => ok(name, x >= a && x <= b, `${x.toFixed?.(3) ?? x}${unit}, wanted ${a}..${b}`);
/** Spectral centroid in Hz (from the slope of the signal, exact for one sine). */
const centroid = (x, sr = C.SR) => { let n = 0, d = 1e-20; for (let i = 1; i < x.length; i++) { d += x[i] * x[i]; const v = x[i] - x[i - 1]; n += v * v; } return (Math.asin(Math.min(1, Math.sqrt(n / d) / 2)) / Math.PI) * sr; };
/** Time until the level has dropped by `db` below its maximum, for good. */
const drop = (x, db, sr = C.SR) => { const w = Math.round(sr * 0.004), e = []; for (let i = 0; i + w <= x.length; i += w) e.push(C.rms(x, i, i + w)); const m = Math.max(...e), k = e.indexOf(m); let j = k; e.forEach((v, i) => { if (i > k && v > m * 10 ** (-db / 20)) j = i; }); return ((j - k + 1) * w) / sr; };
/** Power at one frequency (Goertzel). */
const power = (x, f, sr = C.SR, a = 0, n = x.length - a) => { const w = (2 * Math.PI * f) / sr, c = 2 * Math.cos(w); let p = 0, q = 0; for (let i = 0; i < n; i++) { const h = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / n), s = x[a + i] * h + c * p - q; q = p; p = s; } return (p * p + q * q - c * p * q) / (n * n); };
const clean = (name, x, { edge = 0.012, top = 0.9 } = {}) => { ok(name + ' finite', x.every(Number.isFinite)); ok(name + ' no clipping', C.peak(x) <= top, C.peak(x)); ok(name + ' not empty', C.rms(x) > 1e-4); ok(name + ' no DC', Math.abs(C.mean(x)) < 0.004, C.mean(x)); if (edge) ok(name + ' starts and ends at zero', Math.abs(x[0]) < edge && Math.abs(x[x.length - 1]) < edge, `${x[0]} ${x[x.length - 1]}`); };

if (want('once')) {
  for (const n of Object.keys(CATALOG)) ok('maker ' + n, (CATALOG[n].kind === 'once' ? ONCE : LOOPS).includes(n)); for (const a in ALIASES) ok('alias ' + a, !!CATALOG[ALIASES[a]] && !CATALOG[a], ALIASES[a]);
  for (const n of ONCE) { const x = once(n, 0), y = once(n, 1); clean(`${n}/0`, x); clean(`${n}/1`, y); between(`${n} length`, Math.max(x.length, y.length) / C.SR, 0.008, 9.2, 's'); if (CATALOG[n].n > 1) { let d = 0; for (let i = 0; i < Math.min(x.length, y.length); i++) d = Math.max(d, Math.abs(x[i] - y[i])); ok(n + ' varies', d > 0.01, d); } }
  // facts about the real things
  between('switch click is over quickly', drop(once('switch_flip'), 30), 0.003, 0.05, 's'); between('latch', drop(once('latch_door'), 30), 0.015, 0.15, 's'); between('door slam is low', centroid(once('door_slam')), 90, 900, 'Hz'); between('car door is a thud', centroid(once('car_door_close')), 50, 350, 'Hz'); between('spark is bright', centroid(once('spark')), 4000, 14000, 'Hz');
  const chime = once('doorbell_chime'); ok('chime plays E5 then C5', power(chime, 659.3, C.SR, 4800, 9600) > 20 * power(chime, 600, C.SR, 4800, 9600) && power(chime, 523.3, C.SR, 34000, 9600) > 5 * power(chime, 480, C.SR, 34000, 9600)); between('chime rings', drop(chime, 30), 1, 3.4, 's');
  ok('fridge gasket duller than its tap', centroid(once('fridge_close')) < centroid(once('knob_click'))); between('drip pitch', centroid(once('drip')), 900, 3500, 'Hz');
}
if (want('loops')) for (const n of LOOPS) {
  const x = loop(n); clean(n, x, { edge: 0 }); let step_ = 0; for (let i = 1; i < x.length; i++) step_ = Math.max(step_, Math.abs(x[i] - x[i - 1])); ok(n + ' seam', Math.abs(x[0] - x[x.length - 1]) <= step_ + 1e-6, `${Math.abs(x[0] - x[x.length - 1])} against ${step_}`); between(n + ' length', x.length / C.SR, 1.9, 16.1, 's');
  const w = 2400, e = []; const two = new Float32Array(w * 2); two.set(x.subarray(x.length - w)); two.set(x.subarray(0, w), w); for (let i = 0; i + w * 2 < x.length; i += w) e.push(C.rms(x, i, i + w * 2)); ok(n + ' level at the seam', C.rms(two) <= Math.max(...e) * 1.15 && C.rms(two) >= Math.min(...e) * 0.8, C.rms(two));
}
if (want('physics')) {
  for (const mat of Object.keys(SOUND)) for (const s of SIZES) for (const t of [TAUS[0], TAUS[2]]) clean(`${mat} ${s} ${t}`, impact({ mat, size: s, tau: t }), { edge: 0.02 });
  const c = (mat, size, tau = 0.0005) => centroid(impact({ mat, size, tau })), d = (mat, size, tau = 0.0005) => drop(impact({ mat, size, tau }), 30);
  ok('soft hits are duller', c('ceramic', 0.065, 0.0018) < c('ceramic', 0.065, 0.00014)); ok('big things are lower', c('glass', 0.15) < c('glass', 0.028)); ok('metal rings longer than wood', d('metal', 0.065) > 3 * d('wood', 0.065)); ok('glass rings longer than plastic', d('glass', 0.065) > 3 * d('plastic', 0.065)); ok('fabric is the quietest', hit({ mat: 'fabric', mass: 0.5 }, { mat: 'fabric' }, 0.7)[0].db < 50);
  between('mug: lowest mode', modes('ceramic', 0.055)[0].f, 1200, 2600, 'Hz'); between('contact time steel on stone', contactTime('metal', 'stone', 0.05, 2) * 1e3, 0.05, 0.3, 'ms'); between('contact time rubber on wood', contactTime('rubber', 'wood', 0.06, 4) * 1e3, 1, 8, 'ms');
  const L = (a, b, m, h) => hit({ mat: a, mass: m }, { mat: b }, m * Math.sqrt(19.62 * h) * 1.3)[0].db; between('mug put down on stone, 5 mm', L('ceramic', 'stone', 0.35, 0.005), 52, 72, 'dB'); between('fork dropped on tile, 0.9 m', L('metal', 'ceramic', 0.045, 0.9), 68, 90, 'dB'); between('book dropped on wood, 0.5 m', L('paper', 'wood', 0.7, 0.5), 58, 84, 'dB'); between('pillow dropped on wood', L('fabric', 'wood', 0.7, 0.6), 20, 60, 'dB'); between('pan put down on stone, 1 cm', L('metal_thin', 'stone', 1.2, 0.01), 62, 84, 'dB');
  for (const f of Object.keys(FLOORS)) for (let v = 0; v < 3; v++) { const x = step(f, v); clean(`step ${f}/${v}`, x, { edge: 0.02 }); between(`step ${f} length`, drop(x, 25), 0.03, 0.5, 's'); } ok('carpet duller than tile', centroid(step('carpet')) < centroid(step('stone')));
  ok('floors', floorOf('wood') === 'wood' && floorOf('stone', 'driveway') === 'concrete' && floorOf('food_soft', 'lawn') === 'grass' && floorOf('fabric', 'rug') === 'carpet');
}
if (want('rooms')) {
  const R = { f1_powder: [2.1, 2.95, 2.5], f2_primary_bath: [4.4, 2.7, 3.1], f1_kitchen: [15.8, 2.95, 6.9], f2_closet: [4.4, 2.7, 3.1], f2_primary: [5.4, 2.7, 5.3], garage: [6.8, 3.1, 7] }, rt = {};
  for (const k in R) { const a = acoustics(R[k], SOFTNESS[k]), [l, r] = response(R[k], SOFTNESS[k]); rt[k] = measureRt(l); between(`${k} measured against Sabine`, rt[k] / a.rt[1], 0.6, 1.25); let e = 0, el = 0, er = 0; for (let i = 0; i < l.length; i++) { e += l[i] * r[i]; el += l[i] ** 2; er += r[i] ** 2; } between(k + ' ears differ', Math.abs(e / Math.sqrt(el * er)), 0, 0.45); between(k + ' energy', (el + er) / 2, 0.98, 1.02); ok(k + ' ends quietly', Math.abs(l[l.length - 1]) < 1e-4); }
  // furnished homes: 0.3-0.6 s, bathrooms 0.6-1.2 s, closets dead
  between('bedroom', rt.f2_primary, 0.25, 0.6, 's'); between('bathroom', rt.f2_primary_bath, 0.55, 1.3, 's'); between('closet', rt.f2_closet, 0.08, 0.3, 's'); between('great room', rt.f1_kitchen, 0.5, 1.3, 's');
}
if (want('piano')) {
  for (const m of [21, 40, 60, 69, 88, 108]) { const sr = 48000, x = P.note(m, 0.6, { sr }); clean('note ' + m, x, { top: 0.9 }); const f0 = P.freq(m), n = Math.min(x.length - 2000, 48000); let best = 0, fb = 0; const h = m < 40 ? 4 : 1; for (let c = -60; c <= 60; c += 2) { const f = f0 * h * 2 ** (c / 1200), p = power(x, f, sr, 1000, n); if (p > best) { best = p; fb = c; } } between(`note ${m} is in tune, cents`, fb - P.stretch(m), m < 40 ? -25 : -8, m < 40 ? 45 : 14); }
  ok('hard blows are brighter', centroid(P.note(60, 1).subarray(0, 14400)) > 1.15 * centroid(P.note(60, 0.28).subarray(0, 14400))); ok('bass rings longer', drop(P.note(33, 0.6), 25) > 2 * drop(P.note(81, 0.6), 25)); between('partials are stretched: B at A4', P.inharmonicity(69) * 1e4, 1, 12);
  // two-stage decay: the first half second falls faster than the next
  const a4 = P.note(69, 0.6), l = (t) => C.toDb(C.rms(a4, Math.round(t * C.SR), Math.round((t + 0.1) * C.SR))), r1 = (l(0.05) - l(0.4)) / 0.35, r2 = (l(0.9) - l(1.5)) / 0.6; ok('decay has two stages', r1 > r2 * 1.05, `${r1.toFixed(1)} then ${r2.toFixed(1)} dB/s`); between('A4 falls in the first second', l(0.05) - l(1.05), 8, 26, 'dB'); clean('release', P.release(60)); clean('pedal', P.pedal(true)); clean('resonance', P.resonance(4));
}
if (want('samples')) {
  const { readFileSync, readdirSync, statSync } = await import('node:fs'), dir = new URL('../src/audio/', import.meta.url), list = JSON.parse(readFileSync(new URL('samples.json', dir), 'utf8')), files = new Set([...readdirSync(new URL('samples', dir)), ...readdirSync(new URL('samples/piano', dir)).map((f) => 'piano/' + f)].filter((f) => /ogg$/.test(f))), groups = {}, used = new Set(); let mb = 0;
  for (const k in list) { const e = list[k], [kind, name, n] = k.split('/'); used.add(e.f); ok(k + ' file', files.has(e.f), e.f); between(k + ' loudness', e.laf, -34, -8, ' dBFS'); if (kind === 'once' || kind === 'loop') ok(k + ' is in the catalogue', CATALOG[name]?.kind === kind); if (kind === 'step') ok(k + ' is a floor', !!FLOORS[name]); if (kind === 'loop') ok(k + ' can be looped', e.xf > 0.1); if (kind !== 'loop' && kind !== 'piano') (groups[`${kind}/${name}`] ??= []).push(+n); mb += statSync(new URL('samples/' + e.f, dir)).size / 1e6; }
  for (const g in groups) ok(g + ' variants count from 0', groups[g].sort((a, b) => a - b).every((v, i) => v === i), groups[g]); ok('no stray files', [...files].every((f) => used.has(f))); between('size of all recordings', mb, 2, 9, ' MB');
  const cuts = JSON.parse(readFileSync(new URL('../../assets-src/audio/tools/cut_list.json', import.meta.url), 'utf8')), credits = readFileSync(new URL('../../assets-src/CREDITS_A.md', import.meta.url), 'utf8'); for (const k in cuts) for (const id of cuts[k].src) ok(`${k} credits ${id}`, credits.includes(`freesound.org/s/${id}/`));
}
if (want('engine') || want('house') || want('contacts')) { const m = await import('./audio.engine.mjs'); await m.run({ ok, between, part: want }); }
ok('louder things are louder', mapLevel(86) - mapLevel(60) > 12 && mapLevel(110) < 6); ok('level gain', Math.abs(20 * Math.log10(levelGain(60, -27))) < 1e-9); ok('unknown names', lookup('no such sound') === null);
console.log(`${good} checks passed, ${bad.length} failed`); process.exit(bad.length ? 1 : 0);
