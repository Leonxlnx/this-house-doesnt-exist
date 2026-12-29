// The program of the page as finished files: build/start/app/<hash>.js, minified, few of them, and build/start/app/index.json that says which. Run by the dev server beside itself after every change
// (start.mjs), or by hand: node app/bundle.mjs [--force]. What lies there is only replaced when the new one is complete, and the files of the last two programs stay for pages that are still loading.
//
//   first.js      the first second alone (src/start/first.js with world/instant.js, input.js): no import
//   main-*.js     the engine: three.js, core, world. The parts (render, physics, interact, ui, fx, audio) and everything a behaviour needs are files of their own
//   rapier-*.js   without its machine code: that comes as build/start/rapier.wasm and is translated while it arrives (index.html)
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import os from 'node:os';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { programText } from './start.mjs';
import { stale } from './first.mjs';

const APP = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(APP, '..'), OUT = path.join(ROOT, 'build', 'start', 'app'), KEEP = 3, sha = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 12);
export const LIST = path.join(OUT, 'index.json');

/** One word for everything the program is made of: names, sizes and times of the sources. Takes 20 ms. */
export function sourceKey(app = APP) {
  const l = []; const walk = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) { if (e.name !== 'samples') walk(p); } else if (/\.(js|css|json|glsl)$/.test(e.name)) { const s = fs.statSync(p); l.push(`${p} ${s.size} ${Math.floor(s.mtimeMs)}`); } } };
  walk(path.join(app, 'src')); l.push(sha(fs.readFileSync(path.join(app, 'bundle.mjs')))); for (const f of ['package-lock.json', '../spec/house.json']) try { const s = fs.statSync(path.join(app, f)); l.push(`${f} ${s.size} ${Math.floor(s.mtimeMs)}`); } catch { /* not there */ }
  return sha(l.sort().join('\n'));
}

/** Rapier carries 4 MB of machine code as text. The page has it from build/start/rapier.wasm already (main.js, loadRapier), so here the text is left out. */
const slim = { name: 'house-rapier', transform: { filter: { id: /rapier3d-compat/ }, handler(code) { const out = code.replace(/"AGFzbQ[A-Za-z0-9+/=]+"/, '""'); return out === code ? null : { code: out, map: null }; } } };
/** Addresses of files that stay where they are (the 180 sounds): relative to the module in the source tree and not to the finished file. Workers are found by Vite itself. */
const places = { name: 'house-places', enforce: 'pre', transform: { filter: { id: /[\\/]app[\\/]src[\\/].*\.js$/, code: /import\.meta\.url/ }, handler(code, id) { const at = `/src/${path.relative(path.join(APP, 'src'), id.split('?')[0]).replace(/\\/g, '/')}`; const out = code.replace(/new URL\((\s*'[^']*'\s*\+[^,]*),\s*import\.meta\.url\)/g, (_, what) => `new URL(${what}, new URL(${JSON.stringify(at)}, location.origin))`); return out === code ? null : { code: out, map: null }; } } };

/**
 * What gives the same numbers at every visit is worked out here, once: the blue noise of render/noise.js took the page 0.4 s (0.9 on a full machine) in the middle of the start. The real function is run and its
 * ranks are written down, so whoever changes it changes this too. When the call is not found any more it is computed in the page as in the source.
 */
const computed = { name: 'house-computed', transform: { filter: { id: /[\\/]render[\\/]noise\.js$/ }, async handler(code) {
  const { voidAndCluster } = await import(`${pathToFileURL(path.join(APP, 'src/render/noise.js')).href}?${sha(code)}`), seeds = []; if (!voidAndCluster) return null;
  const cut = code.indexOf('export function blueNoiseTexture'); if (cut < 0) return null; const tail = code.slice(cut).replace(/voidAndCluster\((\d+)\)/g, (_, n) => { seeds.push(+n); return `stored(${seeds.length - 1})`; }); if (!seeds.length) return null;
  const list = seeds.map((n) => { const r = voidAndCluster(n), u = Uint16Array.from(r, (x) => Math.round(x * r.length - 0.5)); if (!r.every((x, i) => x === Math.fround((u[i] + 0.5) / r.length))) throw new Error('noise.js: ranks are no whole numbers'); return Buffer.from(u.buffer).toString('base64'); });
  return { code: `${code.slice(0, cut)}const STORED = ${JSON.stringify(list)}, stored = (k) => { const s = atob(STORED[k]), n = s.length >> 1, r = new Float32Array(n); for (let i = 0; i < n; i++) r[i] = (s.charCodeAt(i * 2) + s.charCodeAt(i * 2 + 1) * 256 + 0.5) / n; return r; };\n${tail}`, map: null };
} } };
/** The 230 behaviours come as one file: asked for one by one they would be 230 questions to the server. */
const ALL = 'virtual:house-behaviors', together = { name: 'house-behaviors', enforce: 'pre',
  resolveId: (id) => (id === ALL ? `\0${ALL}.js` : null), load: (id) => (id === `\0${ALL}.js` ? "export const all = import.meta.glob('/src/behaviors/*.js', { eager: true });" : null),
  transform: { filter: { id: /[\\/]interact[\\/]registry\.js$/ }, handler(code) { const names = fs.readdirSync(path.join(APP, 'src/behaviors')).filter((f) => f.endsWith('.js')), out = code.replace(/import\.meta\.glob\('\.\.\/behaviors\/\*\.js'\)/, () => `Object.fromEntries(${JSON.stringify(names)}.map((n) => ['../behaviors/' + n, () => import('${ALL}').then((m) => m.all['/src/behaviors/' + n])]))`); return out === code ? null : { code: out, map: null }; } } };

export async function bundle({ force = false, log = console.log } = {}) {
  const key = sourceKey(); let old = null; try { old = JSON.parse(fs.readFileSync(LIST, 'utf8')); } catch { /* the first time */ }
  if (old?.key === key && !force && [old.main, old.first].every((f) => !f || fs.existsSync(path.join(OUT, f)))) return { ...old, same: true };
  const { build } = await import(pathToFileURL(path.join(APP, 'node_modules/vite/dist/node/index.js')).href), t0 = performance.now(), tmp = path.join(ROOT, 'build', 'start', `app.${process.pid}.tmp`); fs.mkdirSync(OUT, { recursive: true });
  const common = { root: APP, configFile: false, publicDir: false, logLevel: 'error', base: '/build/start/app/', mode: 'development', resolve: { dedupe: ['three'] }, define: { 'import.meta.env.PROD': 'false', 'import.meta.env.DEV': 'true' } };
  const options = (input, dir, extra = {}) => ({ target: 'es2022', outDir: dir, emptyOutDir: true, minify: true, sourcemap: false, modulePreload: false, assetsInlineLimit: 0, reportCompressedSize: false, chunkSizeWarningLimit: 9000, rolldownOptions: { input, checks: { pluginTimings: false, ineffectiveDynamicImport: false }, output: { entryFileNames: '[name]-[hash].js', chunkFileNames: '[name]-[hash].js', assetFileNames: '[name]-[hash][extname]', minifyInternalExports: false, ...extra } } });
  try {
    // one after the other: together they would take 0.7 GB
    const big = [].concat(await build({ ...common, plugins: [places, slim, together, computed], worker: { format: 'es', plugins: () => [] }, build: options({ main: path.join(APP, 'src/main.js') }, tmp, { strictExecutionOrder: true, codeSplitting: { includeDependenciesRecursively: false, groups: [{ name: 'three', test: /node_modules[\\/](?:three|meshoptimizer)[\\/](?!.*(?:EXRLoader|HDRLoader|simplifier|fflate|SkeletonUtils))/, priority: 9 }, { name: 'behaviors', test: /[\\/]src[\\/]behaviors[\\/]/, priority: 5 }, { name: 'engine', test: /[\\/]src[\\/](?:core|world|start|render|physics)[\\/](?!synthetic|\w+_worker|fallback|wear|damage|panes|occlusion_worker)|[\\/]spec[\\/]house\.json/, priority: 7 }] } }) }))[0];
    const small = [].concat(await build({ ...common, build: { ...options({ first: path.join(APP, 'src/start/first.js') }, `${tmp}1`), write: false } }))[0], first = small.output.find((c) => c.isEntry);
    const late = sourceKey() !== key;      // somebody saved meanwhile: it is taken all the same (its key is the one from before, so the server makes the next one)
    const files = [], sizes = {}; for (const c of big.output) { files.push(c.fileName); sizes[c.fileName] = Buffer.byteLength(c.code ?? c.source); } const main = big.output.find((c) => c.isEntry && c.name === 'main'), part = (n) => big.output.find((c) => c.type === 'chunk' && c.facadeModuleId?.replace(/\\/g, '/').endsWith(`/src/${n}/index.js`))?.fileName;
    for (const f of files) { const to = path.join(OUT, f); if (!fs.existsSync(to)) { fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(path.join(tmp, f), to); } }      // the name holds what is in it
    let name = null; if (first?.code) { name = first.fileName; for (const c of small.output) { const to = path.join(OUT, c.fileName); files.push(c.fileName); if (!fs.existsSync(to)) { fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, c.code ?? c.source); } } }
    // asked for at once by index.html: the engine and the parts that stand before the first real picture
    const chunk = new Map(big.output.filter((c) => c.type === 'chunk').map((c) => [c.fileName, c])), soon = [], need = (f) => { if (!f || soon.includes(f) || !chunk.has(f)) return; soon.push(f); for (const i of chunk.get(f).imports) need(i); }; for (const f of [main.fileName, ...['render', 'physics'].map(part), big.output.find((c) => /^rapier/.test(c.fileName))?.fileName]) need(f);
    const list = { key, made: new Date().toISOString(), ms: Math.round(performance.now() - t0), main: main.fileName, first: name, soon, files, before: [old?.files, ...(old?.before ?? [])].filter(Boolean).slice(0, KEEP - 1) };
    fs.writeFileSync(path.join(OUT, 'page.js'), programText(list));      // for ?try=bundle with a server of before (index.html)
    fs.writeFileSync(`${LIST}.tmp`, JSON.stringify(list)); fs.renameSync(`${LIST}.tmp`, LIST);
    const stay = new Set([...list.files, ...list.before.flat(), 'index.json']); for (const f of fs.readdirSync(OUT)) if (!stay.has(f) && /-[\w-]{8,}\.\w+$/.test(f)) try { fs.rmSync(path.join(OUT, f)); } catch { /* somebody reads it */ }
    log(`${files.length} files, ${(Object.values(sizes).reduce((a, b) => a + b, 0) / 1e6).toFixed(1)} MB, first ${first?.code ? (first.code.length / 1e3).toFixed(0) : 0} KB, ${list.ms} ms${late ? ', files changed meanwhile' : ''}`); return { ...list, late };
  } finally { for (const d of [tmp, `${tmp}1`]) fs.rmSync(d, { recursive: true, force: true }); }
}

/**
 * How the server asks (no argument): it must never wait for a build, because everybody who opens the page in a test waits with it (27 Dec 21:00: 45 s a page, a build took 280 s on the full machine). So this
 * only looks: the same sources, or somebody is building already: done. Otherwise a process of its own begins (--now) and tells the server when it has finished by touching this file: the server looks again then.
 */
const LOCK = path.join(ROOT, 'build', 'start', 'app.building'), CALM = 60000, LATEST = 600000, SELF = fileURLToPath(import.meta.url), alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
function look() {
  if (stale()) try { spawn(process.execPath, [path.join(APP, 'first.mjs')], { detached: true, stdio: 'ignore', windowsHide: true }).unref(); } catch { /* then the page takes the small files */ }      // the finished file of the first picture follows the small house (first.mjs): the server asks here after every change and at its start
  let list = null; try { list = JSON.parse(fs.readFileSync(LIST, 'utf8')); } catch { /* the first time */ } if (list?.key === sourceKey()) return 'nothing has changed';
  try { const l = JSON.parse(fs.readFileSync(LOCK, 'utf8')); if (alive(l.pid) && Date.now() - l.at < 1500000) return 'nothing has changed: a build is under way'; } catch { /* nobody */ }
  const c = spawn(process.execPath, [SELF, '--now'], { detached: true, stdio: 'ignore', windowsHide: true }); fs.writeFileSync(LOCK, JSON.stringify({ pid: c.pid, at: Date.now() })); c.unref(); return 'nothing has changed: a build begins';
}
async function now() {
  const pause = (ms) => new Promise((ok) => setTimeout(ok, ms)), hold = () => fs.writeFileSync(LOCK, JSON.stringify({ pid: process.pid, at: Date.now() })), say = (t) => fs.writeFileSync(path.join(ROOT, 'build', 'start', 'app.log'), `${new Date().toISOString()} ${t}\n`); hold();
  try {
    for (let round = 0; round < 20; round++) {          // somebody saves all the time: made once nobody has saved for a minute, after ten minutes in any case, and again when something was saved meanwhile
      let key = sourceKey(), since = Date.now(); const born = since; while (Date.now() - since < CALM && Date.now() - born < LATEST) { await pause(10000); const k = sourceKey(); if (k !== key) { key = k; since = Date.now(); } } hold();
      const said = [], cpu = process.cpuUsage(); await bundle({ log: (m) => said.push(m) }); const c = process.cpuUsage(cpu); say(`${said.join(' ')}, processor ${((c.user + c.system) / 1e6).toFixed(1)} s`);
      if (!process.env.HOUSE_PROGRAM) { const t = new Date(); fs.utimesSync(SELF, t, t); }      // a server that watches the finished program itself (start.mjs since 27 Dec 22:05) says so
      if (JSON.parse(fs.readFileSync(LIST, 'utf8')).key === sourceKey()) break;
    }
  } catch (e) { say(`FAILED, the last good one stays: ${e.message}`); process.exitCode = 1; } finally { fs.rmSync(LOCK, { force: true }); }
}

if (process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url) {
  try { os.setPriority(os.constants.priority.PRIORITY_NORMAL); } catch { /* as it is */ }      // below the others it got 0.8 s of processor time in two minutes on the full machine, and a child inherits that
  if (process.argv.includes('--now')) await now(); else if (process.argv.includes('--force')) await bundle({ force: true }).then((r) => console.log(`main ${r.main}, first ${r.first}, at once: ${r.soon.join(' ')}`), (e) => { console.error(e.message ?? e); process.exitCode = 1; }); else console.log(look());
}
