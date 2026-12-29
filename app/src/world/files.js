// Files of the build for the world: rooms, light maps, probes. Three things make them quick:
//  - tools/web_files.mjs puts a gzip copy (x.glb.gz) beside every one and names it in manifest.zip: rooms 32 -> 16 MB, light maps 9 -> 4 MB. It works with
//    any server that sends files as they are (the dev server, `vite preview`, plain static hosting): the page unpacks them itself. A server that unpacks .gz on
//    the way (Content-Encoding) is fine too, and where the copies are missing the plain file is taken.
//  - fetching, unpacking and reading happen in a worker. While it is not there (its first moments, no workers, node tests) the page does the same itself.
//    Three of them until the first picture is there: unpacking the seven rooms of the first picture takes seconds of processor time, and on a full machine one thread gets one share of it
//    (27 Dec: 15 to 30 s for files that had arrived long ago). Afterwards one, so that somebody who walks around keeps the processor.
//  - a room comes as numbers and short texts that the page turns into objects in portions (roomfile.js) instead of 0.9 s of GLTFLoader for the kitchen.
//  - app/start.mjs tells the page the tag of every file; x.glb.gz?v=tag stays in the browser for good, without a question to the server. Without tags every file is asked for anew.
// Switches: ?no=tags (no tags), ?no=packed (plain files), ?no=reader (GLTFLoader reads the rooms), ?no=beside (no worker).
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { without } from '../render/config.js';
import { inflate, unpackRoom } from './packed.js';

const PATIENCE = 800;            // ms the first file waits for the worker to start, counted from start()
const QUIET = 30000;             // ms without a file before the worker is let go
const HANDS = 3, EACH = 2;      // workers at the start; files each of them has in hand: one is on its way while the other is unpacked
const TRIES = 3, AGAIN = 1200;   // a file that did not arrive (no net, not: not there) is asked for again

/** The address of a file of the build: with its tag when the server has told it (index.html, app/start.mjs), or as it is. path: as in the manifest. */
export const tagged = (base, path) => { const t = globalThis.__start?.tags?.[path]; return t ? `${base}${path}?v=${t}` : base + path; };
/** An address with a tag may come out of the cache, any other one is asked for. */
export const cacheOf = (url) => (/[?&]v=/.test(url) ? 'default' : 'no-cache');

export function createFiles(sys, base, { get = (u) => fetch(u, { cache: cacheOf(u) }), make = () => new Worker(new URL('./files_worker.js', import.meta.url), { type: 'module' }), again = AGAIN, patience = PATIENCE, hands = Math.max(1, Math.min(HANDS, (globalThis.navigator?.hardwareConcurrency ?? 4) >> 1)) } = {}) {
  const off = without(sys), open = new Map(), early = new Map(), S = { beside: 0, page: 0, packed: 0, plain: 0, again: 0 }; const wait = []; let zip = {}, crew = [], most = hands, up = null, born = 0, count = 0, timer = 0, told = false;
  const pause = (ms) => new Promise((ok) => { setTimeout(ok, ms); }), gone = (name, status) => Object.assign(new Error(`${name}: ${status}`), { status }), lost = () => Object.assign(new Error('worker gone'), { lost: true });

  /** Starts the workers. Called early, so that they are there when the first room is asked for. */
  function start() {
    if (crew.length || off.has('beside') || up === false) return; born = performance.now(); up = null;
    try { for (let i = 0; i < most; i++) hire(); } catch { close(); up = false; }
  }
  function hire() {
    const w = make(), h = { w, up: false, busy: 0 }; crew.push(h);
    w.onmessage = ({ data }) => { if (data.ready) { h.up = up = true; give(); return; } const j = open.get(data.id); if (!j) return; open.delete(data.id); h.busy--; give(); rest(); if (data.error) j.no(data.status ? gone(j.name, data.status) : new Error(`${j.name}: ${data.error}`)); else j.ok(data); };
    w.onerror = (e) => { e?.preventDefault?.(); close(); up = false; };          // it cannot be loaded or it broke: from now on the page does it
  }
  /** What waits goes to whoever has a hand free, in the order in which it was asked for. */
  function give() { for (const h of crew.slice(0, most)) while (wait.length && h.up && h.busy < EACH) { const j = wait.shift(); h.busy++; open.set(j.id, j); h.w.postMessage({ id: j.id, url: new URL(tagged(base, j.name), globalThis.location?.href ?? 'http://house/').href, what: j.what }); } }
  function close() { clearTimeout(timer); const l = [...open.values(), ...wait]; for (const h of crew) h.w.terminate?.(); crew = []; up = null; open.clear(); wait.length = 0; for (const j of l) j.no(lost()); }
  function rest() { clearTimeout(timer); if (open.size || wait.length) return; timer = setTimeout(() => { if (!open.size && !wait.length) close(); }, QUIET); timer?.unref?.(); }
  /** Is the worker there? Waits a moment while it is still starting. */
  async function beside() { start(); while (crew.length && up === null && performance.now() - born < patience) await pause(15); return crew.length > 0 && up === true; }

  async function one(name, what) {
    if (await beside()) try { const r = await new Promise((ok, no) => { wait.push({ id: ++count, ok, no, name, what }); clearTimeout(timer); give(); }); S.beside++; return r; } catch (e) { if (!e.lost) throw e; }
    const r = await get(tagged(base, name)); if (!r.ok) throw gone(name, r.status); const bytes = await inflate(await r.arrayBuffer()); S.page++; if (what !== 'room') return { bytes };
    await MeshoptDecoder.ready; const parts = unpackRoom(bytes, MeshoptDecoder); return parts ? { parts } : { bytes };
  }
  async function take(path, what) {
    if (what === 'bytes') { const own = await sys.world?.ready?.bytes(path); if (own) return { bytes: own }; }      // a finished file has it already (ready.js)
    const list = zip[path] && !off.has('packed') ? [`${path}.gz`, path] : [path];
    for (const name of list) for (let n = 1; ; n++) try { const r = await one(name, what); S[name === path ? 'plain' : 'packed']++; return r; } catch (e) {
      if (!e.status && n < TRIES) { S.again++; await pause(again * n); continue; } if (name === path) throw e; if (!told) { told = true; console.info(`[files] ${e.message}, plain files instead`); } break;
    }
  }
  /** Somebody asked for it before it was needed: that answer, once. */
  const get1 = (path, what) => { const k = `${what}|${path}`, p = early.get(k); if (!p) return take(path, what); early.delete(k); return p; }, kind = (what) => (what === 'room' && off.has('reader') ? 'bytes' : what);
  return {
    /** Asks for a file early. The next one who wants it gets this answer. what: 'bytes' or 'room'. */
    ahead(path, what = 'bytes') { const k = `${kind(what)}|${path}`; let p = early.get(k); if (!p) { p = take(path, kind(what)); p.catch(() => {}); early.set(k, p); } return p; },
    start, stats: S,
    /** How many workers get files from now on. The first in the row that is there keeps going. */
    set hands(n) { most = Math.max(1, Math.min(n, hands)); const up1 = crew.findIndex((h) => h.up); if (up1 > 0) crew.unshift(...crew.splice(up1, 1)); give(); }, get hands() { return most; },
    set zip(v) { zip = v ?? {}; }, get zip() { return zip; }, close,
    /** ArrayBuffer of a file, without gzip. path: as in the manifest. */
    bytes: async (path) => (await get1(path, 'bytes')).bytes,
    json: async (path) => JSON.parse(new TextDecoder().decode((await get1(path, 'bytes')).bytes)),
    /** A room: {parts} for buildRoom() of roomfile.js, or {bytes} when only GLTFLoader can read it. */
    room: (path) => get1(path, kind('room')),
  };
}
