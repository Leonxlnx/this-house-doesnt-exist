// Slices for the start. While the house is put together somebody walks around in it already (start/first.js), so no piece of that work may take a picture away from him.
//   await sys.breath()        goes on at once while the present slice has time left, otherwise after the next picture
//   await sys.breath.idle()   always lets one picture pass
//   sys.breath.name('ui')     what the time from here on is spent for: breath.stats.long lists the longest pieces with their names (waiting for a file counts too: for the page thread ask tools/start_time.mjs)
// Before anybody can see a picture (breath.on = false) nothing waits: then every millisecond counts and nobody notices a pause.
const SLICE = 8;                // ms of one slice while somebody moves
const STAND = 20;               // while nobody moves: breath.calm() says so
const SHARE = 0.5, MOST = 32;   // on a full machine a picture takes 90 ms whatever the page does: 8 ms of it were 9 % of the time and the house took a minute. Half of what the picture takes by itself, never more than this
const HIDDEN = 200;             // ms: a tab in the background gets no pictures, the work goes on all the same
const LATE = 28, NEXT = 4;      // ms: a picture that has not come after LATE waits for the card and not for this page: work goes on, a slice every NEXT ms, until it is there (28 Dec 10:45, card shared with others: 104 ms from picture to picture, 30 of them used)

export function createBreath({ slice = SLICE, most = Math.max(slice, MOST), now = () => performance.now(), frame = globalThis.requestAnimationFrame?.bind(globalThis) ?? ((f) => setTimeout(f, 16)) } = {}) {
  const waiting = [], idle = [], port = globalThis.MessageChannel && globalThis.document ? new MessageChannel() : null, stats = { slices: 0, longest: 0, long: [] };
  let from = now(), piece = from, asked = from, span = slice, open = false, ordered = false, label = 'start', on = false, late = false;
  const after = (f) => { if (port) { port.port1.onmessage = f; port.port2.postMessage(0); } else setTimeout(f, 0); };
  const note = () => { const ms = now() - piece; if (ms > slice) { stats.long.push([label, Math.round(ms)]); if (stats.long.length > 60) { stats.long.sort((a, b) => b[1] - a[1]); stats.long.length = 30; } if (ms > stats.longest) stats.longest = Math.round(ms); } };
  /** After a picture has been handed over: whoever waits goes on, one after the other, until the slice is used up. */
  function order() { if (ordered) return; ordered = true; asked = now(); let done = false; const go = () => { if (done) return; done = true; after(begin); }; frame(() => { late = false; go(); }); const t = setTimeout(() => { if (!done) late = true; go(); }, globalThis.document?.hidden || !globalThis.document ? HIDDEN : breath.patient ? HIDDEN : late ? NEXT : LATE); t?.unref?.(); }
  function begin() { ordered = false; for (const w of idle.splice(0)) waiting.push(w); from = piece = now(); span = Math.min(most, Math.max(breath.slice, breath.calm?.() ? STAND : 0, (from - asked) * SHARE)); stats.slices++; open = true; pump(); }
  function pump() { const next = waiting.shift(); if (!next) { open = false; return; } piece = now(); next(); after(() => { if (now() - from < span) pump(); else if (waiting.length) { open = false; order(); } else open = false; }); }
  const wait = () => new Promise((ok) => { waiting.push(ok); if (!open) order(); });
  const DONE = Promise.resolve();
  const breath = () => { if (!on) return DONE; note(); piece = now(); return now() - from < span && open ? DONE : wait(); };
  breath.patient = false; breath.slice = slice; breath.stats = stats;
  // patient: waits for every picture, however long it takes ('?no=overlap')
  breath.idle = () => { if (!on) return DONE; note(); return new Promise((ok) => { idle.push(ok); order(); }); }; Object.defineProperty(breath, 'name', { value: (n) => { if (on) note(); label = n; piece = now(); } });          // a function has a name of its own that cannot simply be written over
  Object.defineProperty(breath, 'on', { get: () => on, set: (v) => { on = !!v; from = piece = now(); if (!on) for (const w of [...idle.splice(0), ...waiting.splice(0)]) w(); } });
  return breath;
}
