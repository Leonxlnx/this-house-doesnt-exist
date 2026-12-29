// The size of the picture against made up cards and pages: does it settle, on what, and does it stay there? node app/src/render/check/pace.mjs
import { Pace, ladder, HOLD } from '../pace.js';
const best = { scale: 0.67, soft: 0.6, minScale: 0.55 }; let bad = 0, seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
/** a: ms that do not depend on points, b: ms of the whole canvas, page: ms of the page, noise: share, spikes: share of samples that take four times as long. */
function play(name, { a = 2, b = 10, page = 6, draws = 3, noise = 0.12, spikes = 0.04, looks = 2400 }, want) {
  const p = new Pace(best), seen = []; let late = 0;
  for (let i = 0; i < looks; i++) { const r = p.rung, k = typeof b === 'function' ? b(i / looks) : b, ms = (a + k * r.scale ** 2 * (r.lite ? 0.8 : 1)) * (1 + (rnd() - 0.5) * 2 * noise) * (rnd() < spikes ? 4 : 1), was = p.steps; p.look(Math.max(ms, draws * 1.02), page, draws); if (p.steps !== was && i > looks / 2) late++; seen.push(p.at); }
  const r = p.rung, card = a + (typeof b === 'function' ? b(1) : b) * r.scale ** 2 * (r.lite ? 0.8 : 1), ok = want(r, late, card, p); if (!ok) bad++;
  console.log(`${ok ? 'ok ' : 'BAD'} ${name}: ends at ${r.scale}${r.lite ? ' lite' : ''}, card ${card.toFixed(1)} ms, ${p.steps} steps, ${late} of them in the second half`);
}
play('strong card', { a: 1, b: 4 }, (r, late) => r.scale === 1 && late === 0);
play('this laptop, idle', { a: 3, b: 17 }, (r, late, c) => r.scale >= 0.67 && c < 15 && late <= 1);
play('this laptop, busy, slow page', { a: 6, b: 40, page: 60, draws: 24 }, (r, late, c) => !r.lite && c < 30 && late <= 2);
play('weak card', { a: 5, b: 34 }, (r, late, c) => r.scale === 0.6 && c < HOLD && late <= 2);
play('very weak card', { a: 6, b: 90 }, (r, late, c, p) => r.scale <= 0.55 && late <= 8);
play('time does not come from points', { a: 24, b: 2 }, (r, late) => r.scale >= 0.6 && late <= 4);
play('just at the border', { a: 2, b: 26.5, noise: 0.2 }, (r, late) => r.scale >= 0.6 && late <= 6);
play('kitchen after the empty hall', { a: 3, b: (t) => (t < 0.4 ? 10 : 30) }, (r, late, c) => r.scale <= 0.67 && r.scale >= 0.6 && late <= 4);
play('another program goes away', { a: 3, b: (t) => (t < 0.4 ? 60 : 12) }, (r, late, c) => r.scale >= 0.77 && !r.lite);
const l = ladder({ scale: 1, minScale: 1 }); if (l.length !== 1) { bad++; console.log('BAD a level with one size has a ladder'); }
console.log(bad ? `${bad} wrong` : 'all right'); process.exitCode = bad ? 1 : 0;
