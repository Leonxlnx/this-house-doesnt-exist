// Nothing is computed twice: pictures and tables that are the same at every visit come finished out of build/made (app/made.mjs runs the very functions of the page once and writes down what comes out). They are fetched,
// unpacked and, when a file is missing or old, computed beside the page (made_worker.js), so the page never stands still for them.
//   ahead('lawn')                      the file is asked for already, before anybody knows the numbers it depends on. When it is there by the time of take(), done() is called at once: what arrives after the first picture
//                                      waits until the card has built its programs (28 Dec, first visit: 13 s without grass)
//   take('lawn', input, make, done)    done({info, lists, from}) when it is there. make(input): the function itself. from: 'file', 'worker' or 'page'. make = null: done(null) when there is nothing that fits
// Stills, tests in node and ?no=made: done() is called at once, with what make() gives in the page.
import { inputOf } from './made_digest.js';
const page = typeof Worker !== 'undefined' && typeof document !== 'undefined' && typeof location !== 'undefined', query = page ? new URLSearchParams(location.search) : null;
const here = !page || query.get('shot') === '1' || (query.get('no') ?? '').split(',').includes('made'), open = new Map(), there = new Map();          // there: files that came ahead and wait for somebody to take them
/** What came from where and how long it took, ms. */
export const stats = {};
let worker = null, broken = false, count = 0, end = 0;

/** The addresses go along whole: a worker may start from a blob, there '/build/' leads nowhere. */
function staff() {
  clearTimeout(end); if (worker || broken) return worker;
  try { worker = new Worker(new URL('./made_worker.js', import.meta.url), { type: 'module' }); worker.onmessage = ({ data }) => { if (data.early) { const e = data.r; if (!e) { lull(); return; } for (const [id, j] of open) if (j.name === data.early && inputOf(j.input) === e.input) { open.delete(id); lull(); j.come({ info: e.info, lists: e.lists, from: 'file' }); return; } there.set(data.early, e); lull(); return; } const j = open.get(data.id); open.delete(data.id); lull(); if (j) j.come(data.error ? null : data.r); }; worker.onerror = (e) => { e?.preventDefault?.(); lost(); }; worker.postMessage({ base: new URL('/build/', location.href).href, sources: new URL('/src/', location.href).href }); } catch { lost(); }
  return worker;
}
/** Without the worker the page does it itself. */
function lost() { broken = true; worker?.terminate(); worker = null; const l = [...open.values()]; open.clear(); for (const j of l) j.come(null); }
function lull() { clearTimeout(end); if (!open.size) end = setTimeout(() => { if (!open.size) { worker?.terminate(); worker = null; } }, 30000); }

export function ahead(...names) { if (!here) for (const name of names) staff()?.postMessage({ ahead: name }); }
export function take(name, input, make, done) {
  const t0 = performance.now(), end_ = (r) => { stats[name] = { from: r?.from ?? 'nowhere', ms: Math.round(performance.now() - t0) }; done(r); }, self = () => end_(make ? { ...make(input), from: 'page' } : null); if (here) { self(); return; }
  const e = there.get(name); if (e) { there.delete(name); if (e.input === inputOf(input)) { end_({ info: e.info, lists: e.lists, from: 'file' }); return; } } if (!staff()) { self(); return; }
  const id = ++count; open.set(id, { name, input, come: (r) => { if (r) end_(r); else self(); } }); worker.postMessage({ id, name, input });
}
