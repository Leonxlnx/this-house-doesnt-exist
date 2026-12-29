// How long is the longest piece of work when a room arrives while somebody is walking around, and when it leaves? Runs inside the start test, one room at a time:
//   node app/test/join/boot.mjs "rooms=f1_foyer,f2_office&room=f1_foyer&no=audio,ui,fx,interact" --frames 2 --script app/test/fast.arrive.mjs --of f2_office [--times 6]
// The card is imitated there (its calls cost nothing), so this is the work of the page alone. The room comes several times and the best time of each single piece counts:
// other programs keep this machine busy, and a pause of theirs says nothing. The house stands still meanwhile, the work queue runs without pictures.
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; }, LIMIT = 8;
export default async ({ sys, say }) => {
  const W = sys.world, id = arg('of', 'f2_office'), now = () => performance.now(), wait = (ms) => new Promise((ok) => { setTimeout(ok, ms); }), best = new Map(); let inside = [], step = 0;
  say(`start: ${[...W.rooms.values()].filter((r) => r.ready).map((r) => `${r.id} ${r.ms} ms ${JSON.stringify(r.longest)}`).join(', ')}`); say(`files: ${JSON.stringify(W.files.stats)}`); if (!W.rooms.get(id)) { say(`${id}: not in this run`); return; }
  sys.paused = true; const calm = async () => { for (let k = 0; k < 6000 && (W.work.waiting || W.work.spare || [...W.rooms.values()].some((r) => !r.ready)); k++) await wait(3); }; await calm();
  // names of what runs inside a piece
  const wrap = (o, name) => { const f = o[name]; if (typeof f !== 'function') return; o[name] = function (...a) { inside.push(name); const r = f.apply(this, a); if (typeof r?.next !== 'function') return r; return (function* () { for (;;) { inside.push(name); const s = r.next(); if (s.done) return s.value; yield s.value; } })(); }; };
  for (const [o, n] of [[W.records, 'fill'], [W.records, 'retint'], [W.lights, 'addRoom'], [W.lights, 'addEmpties'], [W.batches, 'build'], [W.occlusion, 'build'], [sys.renderer, 'initTexture'], [sys.renderer, 'compileAsync'], [sys.renderer, 'render']]) wrap(o, n);
  const NAMES = ['read', 'prepare', 'shaders', 'first draw', 'show'], run = W.work.run; W.work.run = (gen, seen, note) => { const label = NAMES[step++] ?? 'more'; let k = 0; return run.call(W.work, (function* () { for (;;) { inside = []; const t = now(), r = gen.next(), ms = now() - t, key = `${label}|${k++}`, b = best.get(key); if (!b || ms < b.ms) best.set(key, { ms, label, inside: [...new Set(inside)].join('+') }); if (r.done) return r.value; yield r.value; } })(), seen, note); };
  let away = Infinity, hooks = []; for (let turn = 0; turn < +arg('times', 6); turn++) {
    const t = now(); W.unloadRoom(id); away = Math.min(away, now() - t); await calm2(); step = 0; await W.loadRoom(id); const r = W.rooms.get(id); r.hooks.forEach((v, i) => { hooks[i] = Math.min(hooks[i] ?? Infinity, v); });
  }
  async function calm2() { for (let k = 0; k < 3000 && (W.work.waiting || W.work.spare); k++) await wait(2); }
  for (const label of [...new Set([...best.values()].map((b) => b.label))]) { const l = [...best.values()].filter((b) => b.label === label).sort((a, b) => b.ms - a.ms); say(`${label}: ${l.length} pieces, together ${l.reduce((s, b) => s + b.ms, 0).toFixed(0)} ms, longest ${l.slice(0, 4).map((b) => `${b.ms.toFixed(1)}${b.inside ? ` (${b.inside})` : ''}`).join(', ')}`); }
  const over = [...best.values()].filter((b) => b.ms > LIMIT); say(`${over.length ? 'OVER' : 'ok  '} ${id}: ${over.length} pieces over ${LIMIT} ms; other modules, longest piece each: ${hooks.join(' ')} ms; leaving ${away.toFixed(1)} ms in one go`); sys.paused = false;
};
