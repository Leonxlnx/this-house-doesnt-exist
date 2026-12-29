// Stills, measurements and scripted tests in a real browser on the real GPU. One browser at a time for everybody (queue).
//
//   node tools/shot.mjs --shot S01 --out cook/stills/r01/S01.png       a preset; several: --shot S01,S02 --out cook/stills/r01/
//   node tools/shot.mjs --pos 5,6,1.6 --target 2,9,1 --fov 69 --res 1600x900 --out build/shots/a.png
//   node tools/shot.mjs --eval "house.joint('fridge', 0.7)" --shot S03 an expression or statements; runs before the picture. In scope:
//                                                                      house (= __house), sys, THREE, await. The result is printed
//   node tools/shot.mjs --script test.mjs                              export default async ({page, house, still, evaluate, log, args, sleep}) => {}
//   node tools/shot.mjs --live 5 --pos ... --target ...                real time for 5 s, then frame rate and frame cost
//   node tools/shot.mjs --list                                         names of the presets
//
// Coordinates are BLENDER axes in metres. fov = angle of the longer image side in degrees (24 mm phone lens 73.7, 26 mm 69.4).
// More options: --dir x,y,z (instead of --target), --roll deg, --time afternoon|evening|night, --converge 96 (frames of accumulation),
// --page /build/tmp_dist/index.html (another page than the dev server's, for example a production build under build/),
// --step seconds (simulate before the picture), --post "<js>" (after the picture), --quality high, --room id, --params "synthetic=1&no=audio"
// (added to the address), --synthetic, --dpr 1, --gpu (cost of a frame), --console (print everything the page logs), --ui (page with
// its interface, running in real time), --no-image, --strict (exit code 1 when the page reported errors), --timeout 240 (seconds of work once the page
// is ready; the start has 300 s of its own because the machine is often busy)
//
// Presets: cook/shots.json  {"defaults": {...}, "shots": {"S01": {"name", "pos", "target", "fov", "res", "time", "converge", "step",
//   "groups": {"f1_kitchen_main": 1}, "joints": {"fridge/left door": 0.7}, "use": ["sink_faucet"], "eval": "..."}}}
import os from 'node:os';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { acquire, ROOT } from './slots.mjs';
import { ensure, URL_BASE } from './serve.mjs';
import { stopIfPaused } from './paused.mjs';
if (!process.argv.includes('--list') && !process.argv.includes('--help')) stopIfPaused('shot.mjs');

const FLAGS = new Set(['console', 'ui', 'gpu', 'list', 'strict', 'synthetic', 'no-image', 'help']);
const DEFAULTS = { fov: 69.4, res: '1600x900', time: 'afternoon', converge: 96 };

/** Used when cook/shots.json is missing or does not have the name. The t_ ones look at the synthetic test world. */
const BUILTIN = {
  t_room: { name: 'test world, wide', pos: [4.8, 0.45, 1.6], target: [1.2, 3.3, 0.95], fov: 73.7 },
  t_cabinet: { name: 'test world, cabinet', pos: [2.7, 2.2, 1.45], target: [2.85, 3.9, 0.75], fov: 69.4 },
  t_hall: { name: 'test world, through the door', pos: [0.9, 1.0, 1.6], target: [5.4, 3.1, 1.05], fov: 69.4 },
  t_out: { name: 'test world, from outside', pos: [-3.2, -0.6, 1.5], target: [0.4, 2.3, 1.3], fov: 69.4 },
  kitchen: { name: 'kitchen from the dining side', pos: [6.9, 6.4, 1.6], target: [1.2, 9.4, 1.0] },
  sink: { name: 'sink and window', pos: [1.9, 7.0, 1.55], target: [0.2, 8.1, 1.15] },
  living: { name: 'living room', pos: [9.4, 10.6, 1.6], target: [15.2, 7.4, 1.1] },
  dining: { name: 'dining table', pos: [5.6, 6.3, 1.6], target: [8.0, 9.4, 1.0] },
  foyer: { name: 'foyer and stair', pos: [5.4, 0.8, 1.6], target: [8.0, 4.6, 1.9] },
  street: { name: 'the house from the street', pos: [4.0, -18.5, 0.85], target: [10.0, 2.0, 3.6] },
};

function parse(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]; if (!a.startsWith('--')) throw new Error(`unexpected "${a}" (options start with --)`);
    const eq = a.indexOf('='), k = a.slice(2, eq > 0 ? eq : undefined);
    if (eq > 0) o[k] = a.slice(eq + 1);
    else if (FLAGS.has(k)) o[k] = true;
    else { if (i + 1 >= argv.length) throw new Error(`--${k} needs a value`); o[k] = argv[++i]; }
  }
  return o;
}
const vec = (s, what) => {
  if (Array.isArray(s)) return s; const v = String(s).split(/[,;\s]+/).map(Number);
  if (v.length !== 3 || v.some((x) => !Number.isFinite(x))) throw new Error(`--${what} needs x,y,z`); return v;
};
const size = (r) => { const [w, h] = Array.isArray(r) ? r : String(r).split(/[x,]/).map(Number); if (!(w > 0 && h > 0)) throw new Error('--res needs WIDTHxHEIGHT'); return { width: Math.round(w), height: Math.round(h) }; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const short = (x, n = 1500) => { const s = typeof x === 'string' ? x : JSON.stringify(x); return s && s.length > n ? `${s.slice(0, n)} ... (${s.length} characters)` : s; };

function presets() {
  const f = path.join(ROOT, 'cook', 'shots.json'); let file = {};
  if (fs.existsSync(f)) { try { file = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { console.error(`[shot] cook/shots.json is broken (${e.message}), using the built-in presets`); } }
  const list = file.shots ?? file, table = Array.isArray(list) ? Object.fromEntries(list.map((s) => [s.id, s])) : { ...list };
  delete table.defaults; return { defaults: file.defaults ?? {}, shots: { ...BUILTIN, ...table } };
}

const args = parse(process.argv.slice(2));
if (args.help) { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, '')); process.exit(0); }
const P = presets();
if (args.list) { for (const [k, v] of Object.entries(P.shots)) console.log(`${k.padEnd(12)} ${v.name ?? ''}  ${JSON.stringify(v.pos)} -> ${JSON.stringify(v.target)}`); process.exit(0); }

// ---------------------------------------------------------------- what to do
const ids = args.shot ? args.shot.split(',').map((s) => s.trim()).filter(Boolean) : [null];
const given = {};
for (const k of ['pos', 'target', 'dir']) if (args[k]) given[k] = vec(args[k], k);
for (const k of ['fov', 'converge', 'step', 'roll']) if (args[k] !== undefined) given[k] = +args[k];
for (const k of ['res', 'time', 'room']) if (args[k]) given[k] = args[k];
if (given.target) delete P.defaults.dir;
const jobs = ids.map((id) => {
  if (id && !P.shots[id]) { console.error(`[shot] no preset "${id}". Known: ${Object.keys(P.shots).join(', ')}`); process.exit(2); }
  return { id: id ?? 'shot', ...DEFAULTS, ...P.defaults, ...(id ? P.shots[id] : null), ...given };
});
const OUT = args.out ? path.resolve(ROOT, args.out) : path.join(ROOT, 'build', 'shots'), oneFile = /\.(png|jpe?g|webp)$/i.test(OUT);
const fileOf = (job, i) => (!oneFile ? path.join(OUT, `${job.id}.png`) : jobs.length === 1 ? OUT : OUT.replace(/(\.\w+)$/, `_${job.id ?? i}$1`));
const live = args.live !== undefined ? Math.max(1, +args.live || 5) : 0, ui = !!args.ui;
const script = args.script ? (await import(pathToFileURL(path.resolve(ROOT, args.script)).href)).default : null;
if (args.script && typeof script !== 'function') { console.error('[shot] the script needs a default export that is a function'); process.exit(2); }

// ---------------------------------------------------------------- browser
await ensure();
const { chromium } = createRequire(path.join(ROOT, 'app', 'package.json'))('playwright-core');
const lock = await acquire('shot', os.freemem() > 10 * 2 ** 30 ? 2 : 1, process.argv.slice(2).join(' ').slice(0, 200));
const START = (+args.start || 300) * 1000, limit = Math.min(+args.timeout || 240, 1800) * 1000; /* 26 Dec: one session held the only browser for more than an hour while four builders waited, so 30 minutes is the most */ let t0 = Date.now(), end = t0 + START, ctx = null, browserPid = 0, failed = 0, watchdog = null;
const left = () => Math.max(1000, end - Date.now()), since = () => `${((Date.now() - t0) / 1000).toFixed(1)} s`;
/** Whatever hangs: the slot is given back and the browser of this run ends (only this one, by its process id). */
function arm(ms, what) { clearTimeout(watchdog); end = Date.now() + ms; watchdog = setTimeout(() => { console.error(`[shot] stopped: ${what} took longer than ${ms / 1000} s`); process.exit(1); }, ms + 15000); }
process.on('exit', () => { if (browserPid) spawnSync('taskkill', ['/PID', String(browserPid), '/T', '/F'], { stdio: 'ignore', windowsHide: true, timeout: 20000 }); });
arm(START, 'the start');

const PROFILES = path.join(ROOT, 'build', 'browser');
/** A profile that no browser is using: Chrome keeps its lockfile open while it runs. */
function free(dir) { const f = path.join(dir, 'lockfile'); if (!fs.existsSync(f)) return true; try { fs.closeSync(fs.openSync(f, 'r+')); fs.unlinkSync(f); return true; } catch { return false; } }
/** Chrome first, Edge second. The profiles stay on disk so that compiled shaders are reused by the next run. */
async function open() {
  const opts = {
    headless: true, viewport: size(jobs[0].res), deviceScaleFactor: +args.dpr || 1, timeout: 120000, reducedMotion: 'no-preference',
    args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--mute-audio', '--hide-scrollbars', '--force-color-profile=srgb', '--no-first-run', '--no-default-browser-check',
      '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-features=CalculateNativeWinOcclusion',
      '--enable-webgl-developer-extensions', '--gpu-disk-cache-size-kb=524288'],
  };
  for (let t = 0; os.freemem() < 3.5 * 2 ** 30 && t < 40; t++) { if (t % 4 === 0) console.log("[shot] waits for memory, free GB " + (os.freemem() / 2 ** 30).toFixed(1)); await new Promise((r) => setTimeout(r, 15000)); }      // at most ten minutes
  const errors = [];
  for (const channel of ['chrome', 'msedge']) for (const n of [0, 1, 2]) {
    const dir = path.join(PROFILES, `${channel}${n || ''}`); fs.mkdirSync(dir, { recursive: true }); if (!free(dir)) { errors.push(`${channel}${n || ''}: in use`); continue; }
    try {
      const c = await chromium.launchPersistentContext(dir, { ...opts, channel }); c.hsName = `${channel}${n || ''}`;
      try { const s = await c.browser().newBrowserCDPSession(), { processInfo } = await s.send('SystemInfo.getProcessInfo'); browserPid = processInfo.find((p) => p.type === 'browser')?.id ?? 0; } catch (e) { if (args.console) console.log(`[shot] no process id: ${e.message.split('\n')[0]}`); }
      if (errors.length) console.log(`[shot] profiles: ${errors.join('; ')}`); return c;
    } catch (e) { errors.push(`${channel}${n || ''}: ${e.message.split('\n').filter((l) => l.trim()).slice(0, 2).join(' ').slice(0, 300)}`); }
  }
  throw new Error(`no browser could be started\n  ${errors.join('\n  ')}`);
}

/** Prints what the page has collected in __house.errors. */
async function pageErrors(page) {
  const errs = await page.evaluate(() => (window.__house?.errors ?? []).map((e) => ({ where: e.where, message: e.message, count: e.count, stack: e.stack })));
  for (const e of errs.slice(0, 25)) console.log(`[error] ${e.where}: ${short(e.message, 1200)}${e.count > 1 ? ` (${e.count} times)` : ''}${e.stack ? `\n    ${e.stack.split('\n').slice(1, 4).map((l) => l.trim().replace(URL_BASE, '')).join('\n    ')}` : ''}`);
  return errs;
}
const logs = new Map(), note = (kind, text) => { const k = `${kind}: ${short(text, 1200)}`; const n = (logs.get(k) ?? 0) + 1; logs.set(k, n); if (args.console && n < 4) console.log(`  [page ${kind}] ${short(text, 600)}`); };
try {
  ctx = await open();
  const page = ctx.pages()[0] ?? (await ctx.newPage()); page.setDefaultTimeout(START + limit);
  page.on('console', (m) => { if (!/^Failed to load resource/.test(m.text())) note(m.type(), m.text()); }); page.on('pageerror', (e) => note('pageerror', e.stack ?? e.message)); page.on('crash', () => { console.error('[shot] the page crashed'); process.exit(1); });
  page.on('requestfailed', (r) => note('request', `${r.url()} ${r.failure()?.errorText}`)); page.on('response', (r) => { if (r.status() >= 400 && !/\/build\/(manifest\.json|synthetic\/)/.test(r.url())) note('request', `${r.status()} ${r.url()}`); });
  const cdp = await ctx.newCDPSession(page); await cdp.send('Storage.clearDataForOrigin', { origin: URL_BASE, storageTypes: 'local_storage' }).catch(() => {});

  const q = new URLSearchParams(args.params ?? ''); if (!ui && !live && !q.has('shot')) q.set('shot', '1');
  if (args.synthetic) q.set('synthetic', '1'); if (args.quality) q.set('quality', args.quality); if (jobs[0].room && !q.has('room')) q.set('room', jobs[0].room);
  // the dev server hands out build/ as data files: a page from there needs the types of its page and style sheet
  if (args.page) await page.route(/\/build\/[^?]*\.(html|css)(\?|$)/, async (r) => { const x = await r.fetch(), e = new URL(r.request().url()).pathname.split('.').pop(); await r.fulfill({ response: x, headers: { ...x.headers(), 'content-type': e === 'css' ? 'text/css' : 'text/html; charset=utf-8' } }); });
  await page.goto(`${URL_BASE}${args.page ?? '/'}?${q}`, { waitUntil: 'domcontentloaded', timeout: left() });
  await page.waitForFunction(() => !!window.__house, null, { timeout: left(), polling: 200 });
  const ok = await Promise.race([page.evaluate(() => window.__house.ready.then(() => true)), sleep(left()).then(() => false)]);
  if (!ok) throw new Error('the page did not get ready in time');
  const gpu = await page.evaluate(() => { const gl = window.__house.sys.renderer?.getContext?.(); if (!gl) return 'no WebGL'; const x = gl.getExtension('WEBGL_debug_renderer_info'); return x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER); });
  const boot = await page.evaluate(() => Object.entries(window.__house.boot ?? {}).map(([k, v]) => `${k} ${(v / 1000).toFixed(1)}`).join(', '));
  console.log(`[shot] ${ctx.hsName}, ready after ${since()} (waited ${lock.waited.toFixed(0)} s in the queue; page: ${boot}), ${gpu}`);
  arm(limit, 'the work');
  if (/swiftshader|basic render/i.test(gpu)) console.warn('[shot] WARNING: software rendering, timings mean nothing');

  // -------------------------------------------------------------- tools for jobs and scripts
  const evaluate = (code, arg) => (typeof code === 'function' ? page.evaluate(code, arg) : page.evaluate(async (src) => {
    const A = Object.getPrototypeOf(async function f() {}).constructor, house = window.__house, names = ['house', 'sys', 'THREE']; let f;
    try { f = new A(...names, `return (${src}\n)`); } catch { f = new A(...names, src); }
    const r = await f(house, house.sys, house.sys.THREE); if (r === undefined || r === null) return r ?? null;
    try { return JSON.parse(JSON.stringify(r)); } catch { return String(r); }
  }, code));
  const house = (method, ...a) => page.evaluate(async ([m, p]) => { const r = await window.__house[m](...p); try { return r === undefined ? null : JSON.parse(JSON.stringify(r)); } catch { return String(r); } }, [method, a]);
  /** Prepares the view and the state of a job, without taking the picture. */
  async function prepare(job) {
    const v = size(job.res ?? jobs[0].res), now = page.viewportSize(); if (now.width !== v.width || now.height !== v.height) { await page.setViewportSize(v); await sleep(150); }
    if (job.time) await house('time', job.time, 0);
    let seen = null; if (job.pos) seen = await house('view', { pos: job.pos, target: job.target, dir: job.target ? undefined : job.dir, fov: job.fov, room: job.room, roll: job.roll });
    for (const [id, level] of Object.entries(job.groups ?? {})) await house('group', id, level);
    for (const [id, value] of Object.entries(job.joints ?? {})) await house('joint', id, value);
    for (const id of [].concat(job.use ?? [])) await house('use', id);
    if (job.eval) { const r = await evaluate(job.eval); if (r !== null) console.log(`[eval ${job.id ?? ''}] ${short(r, 4000)}`); }
    if (job.step) await house('step', job.step);
    return seen;
  }
  async function save(file) {
    fs.mkdirSync(path.dirname(file), { recursive: true }); const jpg = /\.jpe?g$/i.test(file);
    await page.screenshot({ path: file, type: jpg ? 'jpeg' : 'png', ...(jpg ? { quality: 92 } : null), timeout: Math.max(60000, left()), animations: 'allow', caret: 'initial' }); return file;
  }
  /** One finished picture: still('a.png', {pos, target, fov, res, time, converge, step, eval, groups, joints, use}). Paths from the root of the repository. */
  async function still(file, job = {}) { await prepare(job); await house('converge', job.converge ?? DEFAULTS.converge); return save(path.resolve(ROOT, file)); }

  if (script) {
    const r = await script({ page, house, still, prepare, save: (f) => save(path.resolve(ROOT, f)), evaluate, log: (...a) => console.log(...a), args, jobs, sleep, ROOT });
    if (r !== undefined) console.log(`[script] ${short(r, 8000)}`);
  } else for (const [i, job] of jobs.entries()) {
    if (args.eval) job.eval = [job.eval, args.eval].filter(Boolean).join(';\n');
    const s = Date.now(), seen = await prepare(job);
    if (live) { await evaluate('house.play()'); await sleep(live * 1000); console.log(`[live ${job.id}] ${short(await house('stats'), 4000)}`); }
    if (!args['no-image']) { if (!live) await house('converge', job.converge); const f = await save(fileOf(job, i)); console.log(`[shot] ${job.id}: ${path.relative(ROOT, f).replace(/\\/g, '/')} ${size(job.res).width}x${size(job.res).height}, ${((Date.now() - s) / 1000).toFixed(1)} s${seen ? `, in ${seen.room ?? 'the open'}, sees ${seen.visible.join(' ') || 'nothing'}` : ''}`); }
    if (args.gpu) console.log(`[gpu ${job.id}] ${short(await house('gpu', 30))}`);
    if (args.post) console.log(`[post ${job.id}] ${short(await evaluate(args.post), 4000)}`);
  }

  if (!live) console.log(`[stats] ${short(await house('stats'), 4000)}`);
  const errs = await pageErrors(page);
  const seenBefore = errs.map((e) => String(e.message).slice(0, 80));
  for (const [text, n] of logs) if (/^(error|pageerror|request|warning)/.test(text) && !seenBefore.some((m) => m && text.includes(m))) console.log(`[page] ${text}${n > 1 ? ` (${n} times)` : ''}`);
  if (errs.length && args.strict) failed = 1;
} catch (e) {
  failed = 1; console.error(`[shot] failed after ${since()}: ${e.stack ?? e}`); if (ctx?.pages()[0]) await Promise.race([pageErrors(ctx.pages()[0]).catch(() => {}), sleep(10000)]);
  for (const [text, n] of [...logs].slice(-30)) if (!/^(debug|info)/.test(text)) console.error(`[page] ${text}${n > 1 ? ` (${n} times)` : ''}`);
} finally {
  clearTimeout(watchdog); const closed = ctx ? await Promise.race([ctx.close().then(() => true, () => false), sleep(15000).then(() => false)]) : true;
  if (closed) browserPid = 0; lock.release();
}
// pipes are written in the background on Windows: let them finish
await Promise.all([process.stdout, process.stderr].map((o) => new Promise((ok) => o.write('', ok)))); process.exit(failed);
