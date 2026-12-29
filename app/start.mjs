// The program of the page in ONE answer, and names for the files of the build that may stay in the browser for good. Part of the dev server (vite.config.js).
//
// Before: 483 requests for 47 MB (every module with its source map), one after the other found out by the one before: 100 s on a full machine (26 Dec, cook/lanes/E/fast_start.md).
// Now /start/pack holds all modules as the dev server has them: the same code, the same lines, the same error messages. The page (loader below) makes a blob of every
// module and an import map that leads to them, so `import('/src/world/x.js')` of a test finds the very same module. Vite keeps what it has translated, so after a
// change only that file is worked on. Nothing old can be handed out: the list is made anew for every page, from the module graph that the file watcher keeps right.
// A module that cannot be translated is left out: the page then asks for it alone and gets the error it always got. `?no=pack` = single modules, as before.
//
// /start/tags: {"tex/x.ktx2": tag} for the files of the build. The page asks for x.ktx2?v=tag, and that address may be kept for ever: another file has another tag.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { writeSmall } from './small.mjs';
import { late } from './first.mjs';
import { sourceKey } from './bundle.mjs';

const ENTRY = '/src/main.js', TREES = ['tex', 'rooms', 'lm', 'probes', 'sky', 'start', 'instant', 'frozen', 'rest', 'ready'], QUIET = 4000, CALM = 60000;      // QUIET: ms after the last change until the pack is made ready beside. CALM: the same for the small sizes of the pictures: the build writes for minutes
/** What a module asks for, as Vite writes it: always from the root of the server. */
const SPEC = /(\bfrom\s*|\bimport\s*\(\s*(?:\/\*[^*]*\*\/\s*)?|\bimport\s*)(["'])(\/(?!\/)[^"'\n]+)\2/g;
const WORKER = /new URL\((?:\/\*[^*]*\*\/\s*)?(["'])(\/[^"'\n]*\?worker_file[^"'\n]*)\1,\s*(?:''\s*\+\s*)?import\.meta\.url\)/g;
/** Only a finished page needs these (their addresses as single modules, 180 of them): asked for one by one if ever. */
const NOT = /\?import&url$|^\/src\/audio\/urls\.js$/;
const LIB = /^\/node_modules\//, bare = (url) => url.replace(/(\?|&)import=?(?:&|$)/, '$1').replace(/[?&]$/, ''), sha = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 16);
export const tagOf = (st) => `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`;

/** All modules of the page: {mods: [[address, text]], libs: [[address, tag]], left: [address]}. transform(url) -> {code, etag}. */
export function createPack(transform, entry = ENTRY) {
  const memo = new WeakMap(); let last = null;
  function look(r, key, origin) {
    let m = memo.get(r); if (m && m.origin === origin && m.key === key) return m; const deps = new Set(), workers = new Set();
    let text = r.code.replace(WORKER, (_, q, url) => { workers.add(url); return `globalThis.__start.worker(${JSON.stringify(url)})`; });
    text = text.replace(SPEC, (_, how, q, url) => { deps.add(url); return `${how}${q}${origin}${url}${q}`; });
    if (text.includes('import.meta.url')) text = text.replaceAll('import.meta.url', JSON.stringify(origin + key));
    m = { origin, key, deps: [...deps], workers: [...workers], etag: r.etag ?? sha(r.code), text: `${text}\n//# sourceURL=${origin}${bare(key)}\n` }; memo.set(r, m); return m;
  }
  return async function pack(origin) {
    const found = new Map(), left = [], workers = new Set(), open = [];
    const take = (key) => {
      if (found.has(key) || NOT.test(key)) return; found.set(key, null);
      open.push((async () => { let r = null; try { r = await transform(bare(key)); } catch { /* said by the server when the page asks for it alone */ } if (!r || typeof r.code !== 'string') { left.push(key); return; } const m = look(r, key, origin); found.set(key, m); for (const d of m.deps) take(d); for (const w of m.workers) { workers.add(w); take(w); } })());
    };
    take(entry); while (open.length) await open.pop();
    const mods = [], libs = []; for (const [key, m] of found) if (m) (LIB.test(key) ? libs : mods).push([key, m]); mods.sort((a, b) => (a[0] < b[0] ? -1 : 1)); libs.sort((a, b) => (a[0] < b[0] ? -1 : 1));
    const tag = sha(origin + mods.map(([k, m]) => k + m.etag).join() + libs.map(([k, m]) => k + m.etag).join() + left.sort().join()); if (last?.tag === tag) return last;
    const parts = [], list = []; let at = 0; for (const [key, m] of mods) { const b = Buffer.from(m.text, 'utf8'); parts.push(b); list.push([key, at, b.length]); at += b.length; }
    const head = Buffer.from(JSON.stringify({ entry, mods: list, libs: libs.map(([k, m]) => [k, sha(m.etag)]), workers: [...workers], left }), 'utf8');
    return (last = { tag, body: Buffer.concat([Buffer.from(String(head.length).padEnd(12), 'latin1'), head, ...parts]), count: mods.length, libs: libs.length, left });
  };
}

/** Runs in the page, before anything of the program. It has to work alone: its text is put into index.html. */
/* eslint-disable */
function loader(entry) {
  var S = (window.__start = { t: { page: Math.round(performance.now()) }, tags: {}, blobs: {}, worker: function (u) { return S.blobs[u] || new URL(u, location.origin); } });
  var mark = function (k) { S.t[k] = Math.round(performance.now()); };
  var run = function () { var s = document.createElement('script'); s.type = 'module'; s.src = entry; document.body.append(s); };
  var q = (new URLSearchParams(location.search).get('no') || '').split(',');
  var tags = q.indexOf('tags') >= 0 ? Promise.resolve({}) : fetch('/start/tags', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; });
  if (q.indexOf('pack') >= 0) { tags.then(function (t) { S.tags = t; run(); }); return; }
  (async function () {
    var r = await fetch('/start/pack', { cache: 'no-cache' }); if (!r.ok) throw new Error('pack ' + r.status);
    var all = await r.blob(), n = +(await all.slice(0, 12).text()), head = JSON.parse(await all.slice(12, 12 + n).text()), from = 12 + n, imports = {}, parts = {}; mark('pack');
    head.mods.forEach(function (m) { parts[m[0]] = all.slice(from + m[1], from + m[1] + m[2], 'text/javascript'); imports[m[0]] = URL.createObjectURL(parts[m[0]]); });
    head.libs.forEach(function (m) { imports[m[0]] = '/start/lib/' + m[1] + m[0]; });
    // the map before anything that loads a module: what a module asks for is decided when it arrives
    var map = document.createElement('script'); map.type = 'importmap'; map.textContent = JSON.stringify({ imports: imports }); document.head.append(map);
    head.libs.forEach(function (m) { if (!/simplifier|EXRLoader|fflate|SkeletonUtils|env\.mjs/.test(m[0])) { var l = document.createElement('link'); l.rel = 'modulepreload'; l.href = imports[m[0]]; document.head.append(l); } });
    // import maps do not reach into workers: what a worker needs is linked by hand, the modules without imports first
    var linked = {}, link = async function (key, above) {
      if (!parts[key] || above.indexOf(key) >= 0) return imports[key] && !parts[key] ? new URL(imports[key], location.origin).href : new URL(key, location.origin).href; if (linked[key]) return linked[key];
      var text = await parts[key].text(), names = [], re = /(\bfrom\s*|\bimport\s*)(["'])(https?:\/\/[^"'\n]+)\2/g, x; while ((x = re.exec(text))) if (x[3].indexOf(location.origin + '/') === 0) names.push(x[3]);
      for (var i = 0; i < names.length; i++) { var to = await link(names[i].slice(location.origin.length), above.concat(key)); text = text.split('"' + names[i] + '"').join('"' + to + '"').split("'" + names[i] + "'").join("'" + to + "'"); }
      return (linked[key] = URL.createObjectURL(new Blob([text], { type: 'text/javascript' })));
    };
    await Promise.all(head.workers.map(async function (w) { try { S.blobs[w] = await link(w, []); } catch (e) { /* then from the server */ } }));
    S.tags = await tags; mark('linked'); S.packed = head.mods.length; S.left = head.left;
    await import(imports[entry]);
  })().catch(function (e) { console.warn('[start] single modules instead: ' + (e && e.message)); if (!window.__house) tags.then(function (t) { S.tags = t; run(); }); });
}

/**
 * The same for the finished program (bundle.mjs): L is its list. The first second (src/start/first.js) goes ahead, the engine is fetched meanwhile and started behind it.
 * Runs in the page too, so it has to work alone.
 */
function program(L) {
  var S = (window.__start = { t: { page: Math.round(performance.now()) }, tags: {}, blobs: {}, program: L.key, worker: function (u) { return new URL(u, location.origin); } }), base = '/build/start/app/', q = new URLSearchParams(location.search);
  var mark = function (k) { S.t[k] = Math.round(performance.now()); }, off = (q.get('no') || '').split(',');
  S.ready = off.indexOf('tags') >= 0 ? Promise.resolve({}) : fetch('/start/tags', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }).then(function (t) { S.tags = t; mark('tags'); return t; });
  // only fetched: reading 2 MB of program takes the page 50 ms, and those belong to the first picture
  L.soon.forEach(function (f) { var l = document.createElement('link'); l.rel = 'modulepreload'; l.rel = 'preload'; l.as = 'script'; l.crossOrigin = ''; l.fetchPriority = 'low'; l.href = base + f; document.head.append(l); });
  var gone = false, go = function () { if (gone) return; gone = true; S.ready.then(function () { mark('linked'); return import(base + L.main); }).catch(function (e) { console.error(e); var s = document.querySelector('#load span'); if (s) s.textContent = 'This did not start: ' + (e && e.message); }); };
  if (!L.first || off.indexOf('quick') >= 0) { go(); return; }
  var early = function (u, how, p) { return fetch(u, { cache: 'no-cache', priority: p || 'low' }).then(function (r) { return r.ok ? r[how]() : null; }).catch(function () { return null; }); };
  // the server has put the script and the list of the small house into the page already (inline); without it both are asked for
  if (!window.__instantIndex) window.__instantIndex = early('/build/instant/index.json', 'json', 'high').then(function (j) { if (!j) throw new Error('no index.json'); return j; }), window.__instantIndex.catch(function () {});
  if (L.inline) { S.begun = function () { mark('script'); setTimeout(go, 0); }; setTimeout(go, 3000); return; }      // the engine comes in any case, also when the first script breaks
  var s = document.createElement('script'); s.type = 'module'; s.src = base + L.first; s.onload = s.onerror = function () { mark('script'); setTimeout(go, 0); }; document.head.append(s);
}
/* eslint-enable */
/** As a script of the page. "<" in the texts would end it. */
export const programText = (list) => `(${program})(${JSON.stringify({ key: list.key, main: list.main, first: list.first, soon: list.soon, inline: !!list.inline })});`.replace(/<\//g, '<\\/').replace(/<!--/g, '<\\!--');
export const loaderText = (entry = ENTRY) => `(${loader})(${JSON.stringify(entry)});`;

/**
 * {path: tag} of everything below the given folders of the build. Reading 1100 times of change took 7 s on the full machine, so they are kept: a watcher takes out what has changed, and
 * that is read anew before the next answer. What is not known yet is simply not in the answer: the page then asks as it always did.
 */
export function createTags(build, trees = TREES, changed = () => {}) {
  const known = new Map(), dirty = new Set(), skip = /\.(tmp|log|png|part)$/; let text = '{}', stale = true, all = null;
  const one = async (p) => { try { const st = await fs.promises.stat(path.join(build, p)); if (st.isFile()) known.set(p, tagOf(st)); else known.delete(p); } catch { known.delete(p); } stale = true; };
  const many = (list) => { let i = 0; return Promise.all(Array.from({ length: 8 }, async () => { while (i < list.length) await one(list[i++]); })); };
  async function read() { for (const tree of trees) { let l = []; try { l = await fs.promises.readdir(path.join(build, tree), { withFileTypes: true }); } catch { continue; } await many(l.filter((d) => d.isFile() && !skip.test(d.name)).map((d) => `${tree}/${d.name}`)); } }
  const start = () => (all ??= read().finally(() => { all = null; })), watchers = [];
  for (const tree of trees) try { const w = fs.watch(path.join(build, tree), (_, name) => { if (!name) { known.clear(); stale = true; start(); return; } const p = `${tree}/${String(name).replace(/\\/g, '/')}`; if (skip.test(p)) return; known.delete(p); stale = true; dirty.add(p); changed(p); }); w.on('error', () => { for (const k of [...known.keys()]) if (k.startsWith(`${tree}/`)) known.delete(k); stale = true; }); w.unref?.(); watchers.push(w); } catch { /* no such folder: nothing of it is kept */ }
  return {
    start, close() { for (const w of watchers) w.close(); }, get size() { return known.size; },
    /** JSON text. */
    async text() { if (dirty.size) { const l = [...dirty]; dirty.clear(); await many(l); } if (stale) { stale = false; text = JSON.stringify(Object.fromEntries(known)); } return text; },
  };
}

/** The files with the small sizes of the pictures (small.mjs) follow the build by themselves. soon(force): once nothing has changed for a while; force: a picture is another one. */
export function createKeeper(build, log, calm = CALM) {
  let timer = 0, busy = false, all = false, eye = null; const soon = (force = false, ms = calm) => { all ||= force; clearTimeout(timer); timer = setTimeout(run, ms); timer.unref?.(); };
  async function run() { if (busy) { soon(); return; } busy = true; const force = all; all = false; try { const r = await writeSmall(build, { force, parallel: 2, log: (m) => log(`small pictures, ${m}`) }); if (!r.same) log(`small pictures: ${r.pictures} in ${r.files} files, ${r.read} read anew`); } catch (e) { log(`small pictures: ${e.message}`); } finally { busy = false; } }
  try { eye = fs.watch(build, (_, name) => { if (name === 'manifest.json' || name === 'materials.json') soon(); }); eye.on('error', () => {}); eye.unref?.(); } catch { /* no build yet */ }
  return { soon, close() { clearTimeout(timer); eye?.close(); } };
}

/**
 * The finished program (bundle.mjs) follows the sources by itself, in a process of its own beside the server: nobody waits for it, the last good one is handed out meanwhile. list: what is handed out
 * now or null. ask(fresh): somebody opens the page; fresh: wait for the newest (tests in a driven browser, they want to see what was saved a second ago).
 */
export function createProgram(app, build, log, { quiet = 1500, lazy = 45000, current = null, make = () => spawn(process.execPath, [path.join(app, 'bundle.mjs')], { stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true, env: { ...process.env, HOUSE_PROGRAM: '1' } }) } = {}) {
  const file = path.join(build, 'start', 'app', 'index.json'); let list = null, busy = null, dirty = true, timer = 0, asked = 0, saved = 1, from = 0;          // times: last visit, last change, the change up to which the program is made
  const read = () => { try { const l = JSON.parse(fs.readFileSync(file, 'utf8')); if (l.main && l.soon && [l.main, l.first].every((f) => !f || fs.existsSync(path.join(path.dirname(file), f)))) list = l; } catch { /* none yet */ } };
  function run() {
    clearTimeout(timer); if (busy) return busy; dirty = false; let said = ''; const upTo = Date.now();
    busy = new Promise((ok) => { let c; try { c = make(); } catch (e) { log(e.message); ok(); return; } for (const s of [c.stdout, c.stderr]) s?.on('data', (d) => { said = (said + d).slice(-4000); }); c.on('error', (e) => { said += e.message; ok(); }); c.on('exit', (code) => { if (code) log(`the finished program could not be made, the last good one stays: ${said.trim().slice(0, 1500)}`); else { read(); from = upTo; if (!/nothing has changed/.test(said)) log(said.trim().split('\n')[0]); } ok(); }); }).finally(() => { busy = null; if (dirty) soon(); });
    return busy;
  }
  /** While somebody uses the house a change is in the program after some seconds, otherwise when nobody has saved for a while. */
  function soon(now = false) { clearTimeout(timer); timer = setTimeout(run, now ? 0 : Date.now() - asked < 600000 ? quiet : lazy); timer.unref?.(); }
  read(); let eye = null; try { fs.mkdirSync(path.dirname(file), { recursive: true }); eye = fs.watch(path.dirname(file), (_, name) => { if (name === 'index.json') setTimeout(read, 50); }); eye.on('error', () => {}); eye.unref?.(); } catch { /* then it is read after the next change */ }      // a build runs apart from the server and ends when it ends
  return {
    /** Is this program made of the sources as they are? A test that opens the page right after a save gets the single modules instead of waiting for the next program. */
    current: (l) => !dirty && !busy && (!current || current(l)),
    get list() { return list; }, get dirty() { return dirty || !!busy; }, run,
    changed() { dirty = true; saved = Date.now(); if (!busy) soon(); },
    async ask(fresh = false, longest = 45000) {
      const before = asked, need = saved, end = Date.now() + longest; asked = Date.now(); if (dirty && !busy && (fresh || asked - before > 600000)) soon(true);
      if (fresh) for (let tries = 0; from < need && tries < 2 && Date.now() < end; tries++) await Promise.race([run(), new Promise((ok) => setTimeout(ok, end - Date.now()))]); return list;      // what others save meanwhile is not waited for
    },
    close() { clearTimeout(timer); eye?.close(); },
  };
}

/** index.html as the page gets it: the loader above instead of the module, nothing of Vite's own in it (hot reload is off). */
/** inline: {first: the text of the first script, index: the list of the small house with the tags of this server}: then the first picture asks for nothing but its rooms. */
const pageOf = (html, list = null, inline = null) => html.replace(/\s*<script type="module" src="\/@vite\/client"><\/script>/, '').replace(/<script type="module" src="(\/src\/main\.js)(?:\?[^"]*)?"><\/script>/, (_, e) => (list ? `<script>window.__program = 1; ${inline ? `window.__instantIndex = ${JSON.stringify(inline.index).replace(/</g, '\\u003c')}; ` : ''}${programText({ ...list, inline: !!inline })}</script>${inline ? `\n  <script type="module">${inline.first.replace(/<\/script/gi, '<\\/script').replace(/<!--/g, '<\\!--')}\n__start.begun?.();</script>` : ''}` : `<script>${loaderText(e)}</script>`));
/** Who gets the finished program: everybody, but not stills (they compare and swap single modules) and not `?no=one`, `?no=pack` (single modules under their own addresses, for tests that import them). */
export const finished = (url) => { const q = new URLSearchParams(url.split('?')[1] ?? ''), no = (q.get('no') ?? '').split(','); return q.get('shot') !== '1' && !no.includes('one') && !no.includes('pack'); };

/** What the first picture needs, for the page itself. null when there is no small house. finish(): the finished file of the first picture (first.mjs) is missing in the list, because the small house was made anew. */
export function createInline(build, finish = () => {}) {
  let name = '', text = ''; const dir = path.join(build, 'instant');
  return async (list) => {
    if (!list?.first) return null; try {
      if (name !== list.first) { text = await fs.promises.readFile(path.join(build, 'start', 'app', list.first), 'utf8'); name = list.first; if (/(?:^|[;}])import\s*[{"'*\w]/.test(text.slice(0, 2000))) text = ''; } if (!text) return null;      // with an import of its own it is not a script for a page
      const index = JSON.parse(await fs.promises.readFile(path.join(dir, 'index.json'), 'utf8')), all = [index.sun, ...Object.values(index.rooms ?? {})].filter((e) => e?.file); if (!index.first) finish();
      await Promise.all(all.map(async (e) => { try { e.tag = tagOf(await fs.promises.stat(path.join(dir, e.file))); } catch { /* asked for with the tag of its maker */ } })); return { first: text, index };
    } catch { return null; }
  };
}

/** The part of the server. app, build: folders. */
export function startPlugin({ app, build }) {
  let pack = null; let finished1 = 0; const inline = createInline(build, () => { if (Date.now() - finished1 < 60000) return; finished1 = Date.now(); try { spawn(process.execPath, [path.join(app, 'first.mjs')], { stdio: 'ignore', windowsHide: true }).on('error', () => {}); } catch { /* the page takes the small files */ } });
  return {
    name: 'house-start', apply: 'serve',
    configureServer(server) {
      // this process needs next to nothing (220 s of processor time in 3 hours), but on a full machine every small answer waited 0.5 to 2 s for its turn: a step above the usual one it is served at once
      try { os.setPriority(os.constants.priority.PRIORITY_ABOVE_NORMAL); } catch { /* then as before */ }
      for (const d of ['instant', 'frozen', 'rest', 'ready']) try { fs.mkdirSync(path.join(build, d), { recursive: true }); } catch { /* then it is not watched */ }
      const env = server.environments.client, src = `${path.join(app, 'src').replace(/\\/g, '/')}/`; pack = createPack((url) => env.transformRequest(url)); let timer = 0, origin = `http://localhost:${server.config.server.port}`; const keeper = createKeeper(build, (m) => server.config.logger.info(`[start] ${m}`)), program = createProgram(app, build, (m) => server.config.logger.info(`[start] ${m}`), { current: (l) => { try { return l.key === sourceKey(app); } catch { return false; } } }), tags = createTags(build, TREES, (p) => { if (p.startsWith('tex/')) keeper.soon(true); });
      const warm = () => { timer = 0; pack(origin).catch((e) => server.config.logger.warn(`[start] ${e.message}`)); }, soon = () => { clearTimeout(timer); timer = setTimeout(warm, QUIET); timer.unref?.(); };
      const mine = (f) => f.replace(/\\/g, '/').startsWith(src), part = (f) => mine(f) || /\/(?:spec\/house\.json|app\/bundle\.mjs)$/.test(f.replace(/\\/g, '/'));
      for (const what of ['add', 'unlink', 'change']) server.watcher.on(what, (f) => { if (part(f)) program.changed(); });
      // import.meta.glob has to notice files that appear or vanish. With hot reload off Vite does not do that: the modules with such a list are translated anew, and no others
      const fresh = (f) => { if (!mine(f)) return; for (const m of env.moduleGraph.idToModuleMap.values()) if (m.transformResult?.code && /Object\.assign\(\{"\.\.?\/|__vite_glob_/.test(m.transformResult.code)) env.moduleGraph.invalidateModule(m); soon(); };
      server.watcher.on('add', fresh); server.watcher.on('unlink', fresh); server.watcher.on('change', (f) => { if (mine(f)) soon(); });
      setTimeout(() => { warm(); tags.start(); program.run(); }, 500).unref?.(); keeper.soon(false, 20000);
      // the finished files of the first rooms follow the build by themselves (first.mjs: late): looked at every two minutes, made by a process of its own
      let making = null; const rooms = setInterval(() => { try { if (making || !late(build)) return; making = spawn(process.execPath, [path.join(app, 'ready.mjs')], { stdio: 'ignore', windowsHide: true }); making.on('error', () => { making = null; }); making.on('exit', () => { making = null; }); } catch { /* the page takes the rooms the usual way */ } }, 120000); rooms.unref?.(); server.httpServer?.once('close', () => { clearInterval(rooms); tags.close(); keeper.close(); program.close(); });
      // the page itself without Vite's way for it (it reads the whole text as a tree, asks every plugin and looks at the program again): the first picture hangs on this answer
      server.middlewares.use(async (req, res, next) => {
        if (req.method !== 'GET' || !/^\/(?:index\.html)?(?:\?|$)/.test(req.url ?? '')) { next(); return; }
        try {
          const test = /HeadlessChrome/.test(req.headers['user-agent'] ?? ''), made = finished(req.url) ? await program.ask(/[?&]fresh=1/.test(req.url)) : null, list = test && made && !program.current(made) && !/[?&]fresh=1/.test(req.url) ? null : made, quick = list && !/[?&]no=[^&]*quick/.test(req.url) ? await inline(list) : null, body = pageOf(await fs.promises.readFile(path.join(app, 'index.html'), 'utf8'), list, quick), tag = `"${sha(body)}"`; res.setHeader('ETag', tag); res.setHeader('Cache-Control', 'no-cache'); res.setHeader('Content-Type', 'text/html; charset=utf-8'); if (req.headers['if-none-match'] === tag) { res.statusCode = 304; res.end(); return; } res.statusCode = 200; res.end(body); } catch { next(); }
      });
      server.middlewares.use('/start', async (req, res) => {
        const url = (req.url || '/').split('?')[0], say = (code, type, body, extra = {}) => { res.statusCode = code; res.setHeader('Content-Type', type); for (const [k, v] of Object.entries(extra)) res.setHeader(k, v); res.end(req.method === 'HEAD' ? undefined : body); };
        const again = (tag, type, body) => (req.headers['if-none-match'] === `"${tag}"` ? say(304, type, '', { ETag: `"${tag}"`, 'Cache-Control': 'no-cache' }) : say(200, type, body(), { ETag: `"${tag}"`, 'Cache-Control': 'no-cache' }));
        try {
          if (url === '/pack') { origin = `http://${req.headers.host ?? new URL(origin).host}`; const p = await pack(origin); again(p.tag, 'application/octet-stream', () => p.body); return; }
          if (url === '/tags') { const s = await tags.text(); again(sha(s), 'application/json; charset=utf-8', () => s); return; }
          const lib = /^\/lib\/(\w+)(\/node_modules\/.+)$/.exec(url); if (lib) { const r = await env.transformRequest(lib[2]); if (!r) { say(404, 'text/plain', 'not found'); return; } say(200, 'text/javascript; charset=utf-8', r.code, { 'Cache-Control': sha(r.etag ?? sha(r.code)) === lib[1] ? 'public, max-age=31536000, immutable' : 'no-cache' }); return; }
          say(404, 'text/plain', 'not found');
        } catch (e) { server.config.logger.error(`[start] ${url}: ${e.stack ?? e}`); say(500, 'text/plain', String(e.message ?? e)); }
      });
    },
    transformIndexHtml: { order: 'post', handler: pageOf },
  };
}
