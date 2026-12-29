// What the page asks the server for at the start comes in few questions, because on a full machine each one takes 0.5 to 2 s and only six are under way at a time.
//  - The small sizes of the pictures come in a few files instead of one request each (app/small.mjs makes them, build/start/small.json says what lies where). pictures.js asks for the
//    beginning of every picture with a range request; those are answered from here, and nothing else changes for it. The tag of the picture has to be the one the server has told the page for
//    the file as it is now (app/start.mjs): a file that was made for other pictures, or none at all, means one request per picture as before. `?no=bundle` leaves it out.
//  - The lists that index.html has asked for already while the program was on its way (manifest, materials ...) go to whoever asks for them first. `?no=early` leaves it out.
const FIRST = 'bytes=0-65535';  // the first request of pictures.js (its HEAD). Only that one: a picture that comes back into sight is asked for from 0 to its end, and with the small sizes alone it was black (27 Dec)
const HOLD = 30000;             // ms a file stays in memory after somebody took a picture out of it

export function createSmall({ get = globalThis.fetch.bind(globalThis), base = '/build/', tags = () => globalThis.__start?.tags, early = globalThis.__early ?? {}, bundle = true } = {}) {
  const files = new Map(), S = { pictures: 0, files: 0, alone: 0, early: 0 }, tree = `${base}tex/`, pathOf = (url) => url.slice(base.length).replace(/\?.*$/, ''); let list = null, timer = 0;
  /** The answer that is on its way already, once. Afterwards everybody asks for himself. */
  function first(url, options) { const e = early[url]; if (!e) return null; delete early[url]; S.early++; return e.then((r) => r ?? get(url, options)); }
  /** With the tag of the file when the server knows one, or asked for anew: the name of a file says what is in it, so "not changed" is the usual answer. */
  async function load(path) { const t = tags()?.[path], r = await (first(base + path) ?? get(t ? `${base}${path}?v=${t}` : base + path, { cache: t ? 'default' : 'no-cache' })); if (!r.ok) throw new Error(`${path}: ${r.status}`); return r; }
  /** The list, once. null: there is none. Called early, it is wanted by the first picture. */
  const start = () => (list ??= !bundle ? Promise.resolve(null) : load('start/small.json').then((r) => r.json()).then((l) => (l?.pictures && l.files ? l : null)).catch(() => null));
  function file(name) { let p = files.get(name); if (!p) { S.files++; files.set(name, (p = load(`start/${name}`).then((r) => r.arrayBuffer()))); p.catch(() => files.delete(name)); } clearTimeout(timer); timer = setTimeout(() => files.clear(), HOLD); timer?.unref?.(); return p; }
  async function answer(url, options) {
    const path = pathOf(url), l = await start(), e = l?.pictures[path];
    if (e && e[4] === tags()?.[path]) try {
      const [n, from, length, total] = e, all = await file(l.files[n]); if (all.byteLength < from + length) throw new Error('short'); S.pictures++; const own = all.slice(from, from + length);
      return { ok: true, status: 206, headers: { get: (k) => (/^content-range$/i.test(k) ? `bytes 0-${length - 1}/${total}` : null) }, arrayBuffer: async () => own };
    } catch { /* then alone */ }
    S.alone++; return get(url, options);
  }
  return {
    stats: S, start,
    /** A promise like that of fetch, or null when this request is none of ours. */
    take(url, options) {
      if (typeof url !== 'string' || !url.startsWith(base)) return null; const f = first(url, options); if (f) return f;
      const r = bundle && url.startsWith(tree) ? options?.headers?.Range : null; return r === FIRST && tags()?.[pathOf(url)] ? answer(url, options) : null;
    },
    /** The others ask with fetch(url, options), as ever: what is ours goes through take(). */
    install() { globalThis.fetch = (url, options) => this.take(url, options) ?? get(url, options); return this; },
  };
}
