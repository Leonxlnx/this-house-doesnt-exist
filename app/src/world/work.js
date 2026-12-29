// Getting a room ready is a lot of work: records, materials, shaders, uploads. Here such a job is a generator that yields often. While somebody walks around it gets a few milliseconds per picture
// (how many says budget.js, one purse for the whole house), before the first picture (and for stills) it runs without a pause.
// The card gets its share in portions too: nothing new is sent before it has taken in the last portions, so that a full queue never stops the page in the middle of a picture.
import { createBudget } from './budget.js';
import { without } from '../render/config.js';

const MIX = 3;                                    // jobs that may be under way at the same time. Only one of them works: the others wait for the card (warmup.js). '?no=mix': one after the other, and then every room stood in line behind the uploads of all rooms before it
const BETWEEN = 8;                                // ms of one piece of work between two pictures that the card keeps waiting
const BESIDE = new Set(['room read', 'room clear', 'room prepare']);      // jobs that send nothing to the card: they go on while it has its hands full

export function createWork(sys) {
  const jobs = [], spare = [], B = (sys.budget ??= createBudget(sys)), old = without(sys).has('budget'), mix = without(sys).has('mix') ? 1 : MIX, patient = without(sys).has('overlap'), book = []; let timer = 0, last = -1e9, quiet = 0, blocked = 0, due = false, nr = 0;
  const live = B.live, things = () => { const i = sys.renderer?.info; return i ? i.memory.textures * 1e6 + i.memory.geometries * 1e3 + i.render.calls : 0; };

  /**
   * The job that goes on: the oldest one that has begun and has something to do, it stays at the front until it is done. When all of them wait for the card (their last word in this turn was 'wait') another one begins,
   * what somebody is looking at first, and after that the oldest. beside: only those that send nothing to the card. null: nothing to do before the next picture.
   */
  function front(list, beside) {
    let n = 0; for (; n < list.length && list[n].begun; n++) { const j = list[n]; if (j.slept !== nr && (!beside || BESIDE.has(j.name))) return j; } if (n >= (list === jobs ? mix : 1)) return null;
    let k = -1; for (let i = n; i < list.length; i++) { if (beside && !BESIDE.has(list[i].name)) continue; if (k < 0) k = i; if (list[i].seen?.()) { k = i; break; } } if (k < 0) return null;
    const j = list.splice(k, 1)[0]; list.splice(n, 0, j); j.begun = performance.now(); return j;
  }
  /**
   * Works for at most ms milliseconds. When the last job ends, the next one of its room is only just being ordered: spare work waits for the next turn.
   * A step is not begun when the one before it says that it would take longer than what is left: a picture gets one step too long at most, and only as its first.
   * A job that yields 'wait' has nothing to do before the next picture. Returns true when that was all there was.
   */
  function turn(ms, beside = false) {
    const begun = performance.now(), end = begun + ms, list = jobs.length ? jobs : spare, before = things(); last = begun; nr++; let n = 0, slept = 0, idle = false;
    while (list.length) {
      const j = front(list, beside), t = performance.now(); if (!j) { idle = n > 0 && slept === n; break; } if (n > slept && (live() || B.early()) && !old && t + j.like > end) break; let r;
      try { r = j.gen.next(); } catch (e) { list.splice(list.indexOf(j), 1); j.no(e); continue; }
      const now = performance.now(), took = now - t; n++; j.like = Math.max(took * 0.7, j.like * 0.6); j.ms += took; if (took > j.most) j.most = took; B.spend(j.name, took); if (r.done) { list.splice(list.indexOf(j), 1); tell(j, now); j.note?.(j.most); j.ok(r.value); }
      if (!r.done && r.value === 'wait') { j.slept = nr; j.waits++; slept++; idle = slept === n; if (mix < 2) break; } if (now >= end) break;
    }
    if (things() !== before) B.mark();          // something went to the card
    return idle;
  }
  /** What a job of a room cost, for the measurements: [name, asked for at, ms in line, ms until its end, ms of work, turns in which it waited for the card]. The last 200. */
  function tell(j, now) { if (j.name === 'spare') return; book.push([j.name, Math.round(j.born), Math.round(j.begun - j.born), Math.round(now - j.begun), +j.ms.toFixed(1), j.waits]); if (book.length > 200) book.shift(); }
  /** Keeps going while there are no pictures: at the start, in a hidden tab, for stills. */
  function tick() {
    timer = 0; if (!jobs.length && !spare.length && !B.waiting) return;
    if (B.early()) { B.fresh(); B.pump(jobs.length ? 0.5 : 1); const ms = B.left(); if (ms > 0) turn(jobs.length ? ms : Math.min(4, ms)); picture(); return; }
    if (!live()) { const sent = B.pump(), idle = turn(jobs.length ? 40 : 8); timer = setTimeout(tick, idle && !sent ? 4 : 0); return; }          // who only waits is not asked a thousand times a second
    const now = performance.now(), hidden = typeof document === 'undefined' || document.hidden; if (now - last > 250 && now - quiet > (hidden ? 250 : 1500)) { B.pump(6); turn(jobs.length ? 30 : 8); } timer = setTimeout(tick, 250);
  }
  /** On after the next picture of the small house, or after 200 ms when the tab has none. */
  function picture() { let done = false; const go = () => { if (done) return; done = true; clearTimeout(timer); timer = setTimeout(tick, 0); }; timer = setTimeout(go, 200); globalThis.requestAnimationFrame?.(go); }
  /**
   * The next picture does not come because the card (shared with others, or with its hands full) is slow and not because the page is: then the time until it comes belongs to the rooms, in pieces of BETWEEN ms, as long as one looks at
   * the small house or a room in the picture is missing. 28 Dec 10:45: 104 ms from picture to picture, and the page did 4.2 s of work in 8.3 s.
   */
  let gap = 0; function between() {
    clearTimeout(gap); if (old || patient || !(sys.first || B.lacks)) return; const n = sys.loop?.frames;
    const go = () => { if (!live() || sys.loop.frames !== n || document.hidden || !jobs.length) return; B.after = true; try { turn(BETWEEN, !B.ready()); } finally { B.after = false; } gap = setTimeout(go, 4); }; gap = setTimeout(go, 28);
  }
  function after() {
    due = false; if (!live()) return; if (typeof document !== 'undefined') between(); B.after = true; try {
      if (B.waiting) B.pump(jobs.length ? (B.lacks ? 0.8 : 0.5) : 1); if (!jobs.length && !spare.length) return;
      const ms = B.left(); if (ms <= 0) { if (++blocked < 8) return; } else if (!B.ready()) { if (mix > 1 && jobs.length) turn(ms, true); return; } blocked = 0;          // others had it all: at least every eighth picture something goes on. The card has its hands full: only what it has no part in
      turn(jobs.length ? Math.max(1, ms) : Math.min(4, Math.max(1, ms)));
    } finally { B.after = false; }
  }
  const wake = (B.wake = () => { if (!timer) timer = setTimeout(tick, 0); });
  const add = (list, gen, seen, note, name) => new Promise((ok, no) => { list.push({ gen, ok, no, seen, note, name: name ?? (list === jobs ? 'room' : 'spare'), most: 0, like: 0, begun: 0, born: performance.now(), ms: 0, waits: 0, slept: -1 }); wake(); });
  return {
    /**
     * Runs a generator to its end. A yield is a place where the rest may wait for the next picture. Resolves with its return value.
     * note(ms): told its longest piece when it is done: that is what a picture may have had to wait.
     * seen(): true while somebody can see that it is missing (a room behind an open door). Asked when a job begins. Two jobs that both have something to do are never mixed. name: for the lists of tools/hitch.mjs.
     */
    run(gen, seen = null, note = null, name = null) { return add(jobs, gen, seen, note, name); },
    /** The same for what nobody waits for: it only goes on while no other job is there. So the house may change between two of its steps. */
    idle(gen, seen = null, note = null, name = null) { return add(spare, gen, seen, note, name); },
    /**
     * Once per picture, called by the world. The work itself is done when the picture has been handed to the card (the end of this callback of the browser, a microtask): so the card has something to do
     * meanwhile, and nobody waits for the picture because of it (under the small house in a piece of its own: that one draws in between). First what goes to the card in rows, then the jobs.
     */
    frame() { if (!live()) return; quiet = performance.now(); B.begin(); if (!due && (B.waiting || jobs.length || spare.length)) { due = true; if (sys.first) setTimeout(after, 0); else queueMicrotask(after); } },
    get waiting() { return jobs.length; }, get spare() { return spare.length; }, live, book,
  };
}
